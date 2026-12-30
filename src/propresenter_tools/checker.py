"""Check presentations against rules.toml, or your own rules."""

import re
import tomllib
import unicodedata
from collections import Counter
from pathlib import Path
from typing import NamedTuple

from google.protobuf import unknown_fields

from .files import arrangements, groups, load, slides, text_boxes

DEFAULT_RULES = Path(__file__).with_name('rules.toml')
RULES = {
    'names',
    'name_alphabets',
    'slide_size',
    'fonts',
    'min_font_size',
    'max_lines',
    'line_end',
    'line_start_capital',
    'stray_spaces',
    'typed_capitals',
    'mixed_alphabets',
    'letters',
    'hidden_text',
    'repeated_text',
    'text_in_videos',
    'first_slide_empty',
    'group_names',
    'unique_groups',
    'arrangement_names',
    'arrangement_required',
    'arrangement_edges',
    'opens_on_master',
}
ALPHABETS = {'LATIN', 'CYRILLIC', 'GREEK'}


class Problem(NamedTuple):
    rule: str
    message: str
    is_error: bool


def has_unknown(m):
    return bool(len(unknown_fields.UnknownFieldSet(m))) or any(
        has_unknown(x) for f, v in m.ListFields() if f.type == f.TYPE_MESSAGE for x in (v if f.is_repeated else [v])
    )


def load_rules(path=DEFAULT_RULES):
    """{rule: (value, True for an error or False for a warning)}"""
    data = tomllib.loads(Path(path).read_text('utf-8'))
    unknown = data.keys() - {'errors', 'warnings'}
    for level in ('errors', 'warnings'):
        unknown |= data.get(level, {}).keys() - RULES
    if unknown:
        raise ValueError(f'{path}: unknown settings: {", ".join(sorted(unknown))}')
    found = {k: (v, False) for k, v in data.get('warnings', {}).items()} | {
        k: (v, True) for k, v in data.get('errors', {}).items()
    }
    return {k: v for k, v in found.items() if v[0] is not False}


def matches(name, patterns):
    return any(re.fullmatch(p, name) for p in patterns)


def alphabets(text):
    return ALPHABETS & {unicodedata.name(c, '').partition(' ')[0] for c in text}


def check_text(text, limits):
    lines = text.split('\n')
    if text != text.strip() or any(x != x.strip() for x in lines):
        yield 'stray_spaces', 'spaces or empty lines around the text'
    if any(x.strip().endswith(tuple(limits.get('line_end', ''))) for x in lines if x.strip()):
        yield 'line_end', f'a line ends with one of {limits.get("line_end")}'
    if any(x.strip()[:1].islower() for x in lines):
        yield 'line_start_capital', 'a line starts with a small letter'
    if len(lines) > limits.get('max_lines', len(lines)):
        yield 'max_lines', f'{len(lines)} lines, the limit is {limits["max_lines"]}'
    if text.isupper() and len(text) > 3:
        yield 'typed_capitals', 'typed in capitals; use the All Caps setting'
    for word in dict.fromkeys(re.findall(r'[^\W\d_]+', text)):
        if len(alphabets(word)) > 1:
            yield 'mixed_alphabets', f'"{word}" mixes letters of two alphabets'
        if set(word.lower()) - set(limits.get('letters', word.lower())):
            yield 'letters', f'"{word}" has a letter that is not in the list'


def check_song(song, rules):
    """A list of Problem for one Song. rules come from load_rules()."""
    p, problems, videos, seen = song.presentation, [], set(), {}
    limits = {k: v for k, (v, _) in rules.items()}

    def report(rule, message):
        if rule in rules:
            problems.append(Problem(rule, message, rules[rule][1]))

    if not matches(song.name, limits.get('names', ())):
        report('names', f'the name "{song.name}" is not allowed')
    if has_unknown(p):
        problems.append(Problem('schema', 'fields the schema does not know: newer ProPresenter?', False))
    parts = groups(p)
    for name, n in Counter(g for g, _ in parts).items():
        if n > 1:
            report('unique_groups', f'group "{name}" exists {n} times: repeat it in the arrangement instead')
        if not matches(name, limits.get('group_names', ())):
            report('group_names', f'group name "{name}" is not allowed')
    for index, (group, cues) in enumerate(parts):
        for number, cue in enumerate(cues, 1):
            where, texts = f'{group or "(no name)"} slide {number}', []
            for a in cue.actions:
                if a.WhichOneof('ActionTypeData') != 'media':
                    continue
                file = a.media.element.url.local.path
                if a.media.element.WhichOneof('TypeProperties') == 'video':
                    videos.add(file)
                if song.bundled is not None and file not in song.bundled:
                    problems.append(Problem('missing_media', f'{where}: {file} is not in the bundle', True))
            for slide in slides(cue):
                size = [slide.size.width, slide.size.height]
                if size != limits.get('slide_size'):
                    report(
                        'slide_size',
                        f'{where}: {size[0]:.0f}x{size[1]:.0f}, must be {"x".join(map(str, limits.get("slide_size", ())))}',
                    )
                for element, text in text_boxes(slide):
                    texts.append(text)
                    if not text.strip():
                        continue
                    font, corner = element.text.attributes.font, element.bounds.origin
                    if corner.y >= size[1] or corner.x >= size[0] or element.opacity == 0:
                        report('hidden_text', f'{where}: the text is hidden or outside the slide')
                    if not font.name.startswith(tuple(limits.get('fonts', ()))):
                        report('fonts', f'{where}: font {font.name}, allowed: {", ".join(limits.get("fonts", ()))}')
                    if font.size < limits.get('min_font_size', 0):
                        report('min_font_size', f'{where}: font size {font.size:.0f}, the minimum is {limits["min_font_size"]}')
                    for rule, message in check_text(text, limits):
                        report(rule, f'{where}: {message}')
            text = '\n'.join(texts)
            if not text.strip():
                continue
            if index == 0 and number == 1:
                report('first_slide_empty', 'the first slide must be empty')
            if seen.setdefault(text, group) != group:
                report('repeated_text', f'{where}: same text as in {seen[text]}')
    used = Counter(a for t in seen for c in t for a in alphabets(c))
    missing = {a for a, n in used.items() if n > used.total() / 10} - alphabets(song.name)
    if missing:
        report(
            'name_alphabets', f'the name has no {" or ".join(sorted(missing)).title()} title, but the slides use that alphabet'
        )
    if not p.arrangements:
        report('arrangement_required', 'no arrangement')
    if p.selected_arrangement.string in {a.uuid.string for a in p.arrangements}:
        report('opens_on_master', 'opens on an arrangement, not on Master')
    edge = limits.get('arrangement_edges')
    for name, order in arrangements(p):
        if not matches(name, limits.get('arrangement_names', ())):
            report('arrangement_names', f'arrangement name "{name}" is not allowed')
        if None in order:
            problems.append(Problem('missing_group', f'arrangement "{name}": points to a missing group', True))
        elif order and {order[0], order[-1]} != {edge}:
            report('arrangement_edges', f'arrangement "{name}": should start and end with {edge}')
    slide_count = sum(len(x) for _, x in parts)
    if len(videos) > 3 and len(videos) > slide_count / 2:
        report('text_in_videos', f'{len(videos)} videos on {slide_count} slides: the words are probably inside the videos')
    return problems


def check(path, rules=None):
    """{song name: [Problem, ...]} for a .pro, .proBundle or .proPlaylist file."""
    rules = load_rules() if rules is None else rules
    return {song.name: check_song(song, rules) for song in load(path)}
