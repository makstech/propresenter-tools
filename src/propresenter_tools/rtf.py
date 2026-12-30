"""The RTF dialect that ProPresenter stores slide text in."""

import re

SKIP = re.compile(r'\{\\(\*|fonttbl|colortbl|stylesheet|info)')
TOKEN = re.compile(r"\\u(-?\d+) ?|\\'([0-9a-fA-F]{2})|\\([a-zA-Z]+)(-?\d+)? ?|\\(.)|([{}])|([^\\{}]+)", re.S)


def read_rtf(data):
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


def write_rtf(lines, font, size, bold, color=(1, 1, 1), align='qc'):
    def escape(t):
        return ''.join(f'\\u{ord(c)} ?' if ord(c) > 126 else '\\' + c if c in '\\{}' else c for c in t)

    colors = [(*color, 1)] + [(1, 1, 1, 1)] * (tuple(color) != (1, 1, 1)) + [(1, 1, 1, 0)]
    stroke, highlight = len(colors) - 1, len(colors)
    table = ''.join('\\red{:.0f}\\green{:.0f}\\blue{:.0f};'.format(*(x * 255 for x in c[:3])) for c in colors)
    exact = ''.join('\\csgenericrgb\\c{:.0f}\\c{:.0f}\\c{:.0f}\\c{:.0f};'.format(*(x * 100000 for x in c)) for c in colors)
    paragraph = ''.join(
        (
            f'\\pard\\li0\\fi0\\ri0\\{align}\\sb0\\sa0\\sl20\\slmult0\\slleading0\\f0',
            '\\b' if bold else '\\b0',
            f'\\i0\\ul0\\strike0\\fs{round(size * 2)}\\expnd0\\expndtw0\\CocoaLigature1\\cf1\\strokewidth0\\strokec{stroke}',
            f'\\nosupersub\\ulc0\\highlight{highlight}\\cb{highlight} ',
        )
    )
    head = ''.join(
        (
            '{\\rtf0\\ansi\\ansicpg1252{\\fonttbl\\f0\\fnil ',
            font,
            ';}{\\colortbl;',
            table,
            '}{\\*\\expandedcolortbl;',
            exact,
            '}',
            '{\\*\\listtable}{\\*\\listoverridetable}\\uc1\\paperw76800\\margl0\\margr0\\margt0\\margb0',
        )
    )
    return (head + '\\par'.join(paragraph + escape(t) for t in lines) + '}').encode('ascii')
