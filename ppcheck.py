"""Check ProPresenter files (.pro or .proBundle) against rules.toml, or your own rules. Exit code 1 if there are errors."""
import argparse
import re
import sys
import tomllib
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'gen'))
import presentation_pb2
from google.protobuf import unknown_fields

RULES = {'names', 'name_alphabets', 'slide_size', 'fonts', 'min_font_size', 'max_lines', 'line_end', 'line_start_capital', 'stray_spaces',
         'typed_capitals', 'mixed_alphabets', 'letters', 'hidden_text', 'repeated_text', 'text_in_videos', 'first_slide_empty',
         'group_names', 'unique_groups', 'arrangement_names', 'arrangement_required', 'arrangement_edges', 'opens_on_master'}
ALPHABETS = {'LATIN', 'CYRILLIC', 'GREEK'}
SKIP = re.compile(r'\{\\(\*|fonttbl|colortbl|stylesheet|info)')
TOKEN = re.compile(r"\\u(-?\d+) ?|\\'([0-9a-fA-F]{2})|\\([a-zA-Z]+)(-?\d+)? ?|\\(.)|([{}])|([^\\{}]+)", re.S)


def rtf_text(data):
    s, out, depth, skip, i, drop = data.decode('latin1'), [], 0, None, 0, 0
    while i < len(s):
        m = TOKEN.match(s, i)
        if m[6] == '{':
            depth += 1
            if skip is None and SKIP.match(s, i):
                skip = depth
        elif m[6] == '}':
            skip, depth = (None if skip == depth else skip), depth - 1
        elif skip is None:
            if m[1]:
                out.append(chr(int(m[1]) % 65536))
                drop = 1
            elif m[2] and not drop:
                out.append(bytes([int(m[2], 16)]).decode('cp1252', 'replace'))
            elif m[2]:
                drop = 0
            elif m[3] in ('par', 'line'):
                out.append('\n')
            elif m[5] and m[5] in '\\{}\n~':
                out.append({'~': '\u00a0'}.get(m[5], m[5]))
            elif m[7]:
                out.append(m[7][drop:].replace('\r', '').replace('\n', ''))
                drop = 0
        i = m.end()
    return ''.join(out)


def load(path):
    if path.suffix.lower() == '.pro':
        return path.read_bytes(), None
    z = zipfile.ZipFile(path)
    return z.read(next(n for n in z.namelist() if n.endswith('.pro'))), set(z.namelist())


def has_unknown(m):
    return bool(len(unknown_fields.UnknownFieldSet(m))) or any(
        has_unknown(x) for f, v in m.ListFields() if f.type == f.TYPE_MESSAGE for x in (v if f.is_repeated else [v]))


def load_rules(path):
    """Returns {rule: value} and the names of the rules that are only warnings."""
    data = tomllib.loads(Path(path).read_text('utf-8'))
    errors, warnings = data.get('errors', {}), data.get('warnings', {})
    unknown = (errors.keys() | warnings.keys()) - RULES
    if unknown or data.keys() - {'errors', 'warnings'}:
        raise SystemExit(f'{path}: unknown settings: {", ".join(sorted(unknown | (data.keys() - {"errors", "warnings"})))}')
    return {k: v for k, v in (warnings | errors).items() if v is not False}, warnings.keys() - errors.keys()


def matches(name, patterns):
    return any(re.fullmatch(p, name) for p in patterns)


def alphabets(text):
    return ALPHABETS & {unicodedata.name(c, '').partition(' ')[0] for c in text}


def check_text(text, rules):
    lines = text.split('\n')
    if text != text.strip() or any(x != x.strip() for x in lines):
        yield 'stray_spaces', 'spaces or empty lines around the text'
    if any(x.strip().endswith(tuple(rules.get('line_end', ''))) for x in lines if x.strip()):
        yield 'line_end', f'a line ends with one of {rules.get("line_end")}'
    if any(x.strip()[:1].islower() for x in lines):
        yield 'line_start_capital', 'a line starts with a small letter'
    if len(lines) > rules.get('max_lines', len(lines)):
        yield 'max_lines', f'{len(lines)} lines, the limit is {rules["max_lines"]}'
    if text.isupper() and len(text) > 3:
        yield 'typed_capitals', 'typed in capitals; use the All Caps setting'
    for word in dict.fromkeys(re.findall(r'[^\W\d_]+', text)):
        if len(alphabets(word)) > 1:
            yield 'mixed_alphabets', f'"{word}" mixes letters of two alphabets'
        if set(word.lower()) - set(rules.get('letters', word.lower())):
            yield 'letters', f'"{word}" has a letter that is not in the list'


def check(path, rules, only_warn=()):
    raw, names = load(path)
    p = presentation_pb2.Presentation()
    p.ParseFromString(raw)
    errors, warnings, videos, seen = [], [], set(), {}

    def report(rule, message):
        """Broken files are always errors, so they have no rule."""
        if rule is None or rule in rules:
            (warnings if rule in only_warn else errors).append(message)

    cues = {c.uuid.string: c for c in p.cues}
    groups = [(g.group.name, [cues[i.string] for i in g.cue_identifiers if i.string in cues]) for g in p.cue_groups]
    if not matches(path.stem, rules.get('names', ())):
        report('names', f'the name "{path.stem}" is not allowed')
    if has_unknown(p):
        warnings.append('fields the schema does not know: newer ProPresenter?')
    for name, n in Counter(g for g, _ in groups).items():
        if n > 1:
            report('unique_groups', f'group "{name}" exists {n} times: repeat it in the arrangement instead')
        if not matches(name, rules.get('group_names', ())):
            report('group_names', f'group name "{name}" is not allowed')
    for index, (group, slides) in enumerate(groups):
        for number, cue in enumerate(slides, 1):
            where, texts = f'{group or "(no name)"} slide {number}', []
            for a in cue.actions:
                kind = a.WhichOneof('ActionTypeData')
                if kind == 'media':
                    file = a.media.element.url.local.path
                    if a.media.element.WhichOneof('TypeProperties') == 'video':
                        videos.add(file)
                    if names is not None and file not in names:
                        report(None, f'{where}: {file} is not in the bundle')
                if kind != 'slide':
                    continue
                base = a.slide.presentation.base_slide
                size = [base.size.width, base.size.height]
                if size != rules.get('slide_size'):
                    report('slide_size', f'{where}: {size[0]:.0f}x{size[1]:.0f}, must be {"x".join(map(str, rules.get("slide_size", ())))}')
                for e in base.elements:
                    text, box, font = rtf_text(e.element.text.rtf_data), e.element.bounds, e.element.text.attributes.font.name
                    texts.append(text)
                    if not text.strip():
                        continue
                    if box.origin.y >= size[1] or box.origin.x >= size[0] or e.element.opacity == 0:
                        report('hidden_text', f'{where}: the text is hidden or outside the slide')
                    if not font.startswith(tuple(rules.get('fonts', ()))):
                        report('fonts', f'{where}: font {font}, allowed: {", ".join(rules.get("fonts", ()))}')
                    if (points := e.element.text.attributes.font.size) < rules.get('min_font_size', 0):
                        report('min_font_size', f'{where}: font size {points:.0f}, the minimum is {rules["min_font_size"]}')
            text = '\n'.join(texts)
            if not text.strip():
                continue
            if index == 0 and number == 1:
                report('first_slide_empty', 'the first slide must be empty')
            for box_text in filter(str.strip, texts):
                for rule, message in check_text(box_text, rules):
                    report(rule, f'{where}: {message}')
            if seen.setdefault(text, group) != group:
                report('repeated_text', f'{where}: same text as in {seen[text]}')
    used = Counter(a for t in seen for c in t for a in alphabets(c))
    missing = {a for a, n in used.items() if n > used.total() / 10} - alphabets(path.stem)
    if missing:
        report('name_alphabets', f'the name has no {" or ".join(sorted(missing)).title()} title, but the slides use that alphabet')
    group_ids = {g.group.uuid.string: g.group.name for g in p.cue_groups}
    if not p.arrangements:
        report('arrangement_required', 'no arrangement')
    if p.selected_arrangement.string in {a.uuid.string for a in p.arrangements}:
        report('opens_on_master', 'opens on an arrangement, not on Master')
    edge = rules.get('arrangement_edges')
    for a in p.arrangements:
        order = [group_ids.get(i.string) for i in a.group_identifiers]
        if not matches(a.name, rules.get('arrangement_names', ())):
            report('arrangement_names', f'arrangement name "{a.name}" is not allowed')
        if None in order:
            report(None, f'arrangement "{a.name}": points to a missing group')
        elif order and {order[0], order[-1]} != {edge}:
            report('arrangement_edges', f'arrangement "{a.name}": should start and end with {edge}')
    slides = sum(len(x) for _, x in groups)
    if len(videos) > 3 and len(videos) > slides / 2:
        report('text_in_videos', f'{len(videos)} videos on {slides} slides: the words are probably inside the videos')
    return errors, warnings


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+', type=Path)
    parser.add_argument('--rules', default=HERE / 'rules.toml', help='your own rules instead of rules.toml')
    args = parser.parse_args()
    rules, only_warn = load_rules(args.rules)
    failed = False
    for f in args.files:
        errors, warnings = check(f, rules, only_warn)
        failed |= bool(errors)
        print(f'{"FAIL" if errors else "OK  "} {f.name}')
        for label, items in (('error', errors), ('warning', warnings)):
            for x in items:
                print(f'   {label}: {x}')
    sys.exit(failed)
