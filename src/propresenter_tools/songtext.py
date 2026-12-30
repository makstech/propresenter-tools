"""Songs as plain text: write lyrics in any editor, or get them back out of ProPresenter."""

import re
from typing import NamedTuple

from .files import groups, slides, text_boxes

HEADING = re.compile(r'\[(.+)\]$')
SETTING = re.compile(r'(title|arrangement (?P<name>[^:]+)):\s*(?P<value>.+)$', re.I)
EMPTY = '-'


class SongText(NamedTuple):
    title: str | None
    groups: list  # [(group name, [slide text, ...]), ...]
    arrangements: dict  # {name: [group name, ...]}


def parse(text):
    """Read the text format. A heading that comes back without text, or with the same text, is a repeat."""
    title, orders, content, played = None, {}, {}, []
    blocks = [[None, []]]
    for number, line in enumerate(text.lstrip('\ufeff').splitlines(), 1):
        line = line.strip()
        if heading := HEADING.match(line):
            blocks.append([heading[1].strip(), []])
        elif blocks[-1][0] is not None:
            blocks[-1][1].append(line)
        elif setting := SETTING.match(line):
            if setting['name']:
                orders[setting['name'].strip()] = [g.strip() for g in setting['value'].split(',')]
            else:
                title = setting['value'].strip()
        elif line:
            raise ValueError(f'line {number}: expected a [Group] heading, "Title: ..." or "Arrangement NAME: ..."')
    for name, lines in blocks[1:]:
        parts = [p for p in re.split(r'\n\s*\n', '\n'.join(lines).strip()) if p]
        shown = ['' if p == EMPTY else p for p in parts]
        if name in content and shown and shown != content[name]:
            raise ValueError(f'[{name}] has two different texts: give one of them another name')
        content.setdefault(name, shown or [''])
        played.append(name)
    if not content:
        raise ValueError('no [Group] headings found')
    if not orders and len(played) > len(content):
        orders['Default'] = played
    for name, order in orders.items():
        if unknown := [g for g in order if g not in content]:
            raise ValueError(f'arrangement {name}: there is no [{unknown[0]}]')
    return SongText(title, list(content.items()), orders)


def dump(song):
    """The words of a Song in the text format, without stray spaces and empty lines."""
    names, content = [], []
    for name, cues in groups(song.presentation):
        unique, n = name or 'Group', 1
        while unique in names:
            n += 1
            unique = f'{name or "Group"} ({n})'
        names.append(unique)
        texts = ['\n'.join(t for _, t in text_boxes(s)) for cue in cues for s in slides(cue)]
        clean = ['\n'.join(' '.join(x.split()) for x in t.split('\n') if x.strip()) for t in texts]
        content.append(f'[{unique}]\n' + ('\n\n'.join(t or EMPTY for t in clean) + '\n' if any(clean) else ''))
    ids = dict(zip((g.group.uuid.string for g in song.presentation.cue_groups), names, strict=True))
    head = [f'Title: {song.name}']
    for a in song.presentation.arrangements:
        order = [ids[i.string] for i in a.group_identifiers if i.string in ids]
        if order:
            head.append(f'Arrangement {a.name.replace(":", " ")}: {", ".join(order)}')
    return '\n'.join(head) + '\n\n' + '\n'.join(content)
