"""One look for all your slides, and line breaks in good places."""

import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path

from PIL import ImageFont

from .bundle import SIZE, WHITE, slide_action


def balanced_box(text, font_file, size=100, slide_size=SIZE, weight=None, max_lines=None, margin=0):
    """A box, centered on the slide, that breaks long lines in a good place: near the middle, after punctuation, not after a short
    word. font_file: .ttf or .otf; weight: for a variable font, such as 400. It adds no lines, unless max_lines allows it.
    margin: the part of the slide width to keep free at each side, if possible."""
    font = ImageFont.truetype(str(font_file), 1000)
    if weight:
        font.set_variation_by_axes([weight])

    def length(t):
        return font.getlength(t) * size / 1000

    def wrap(width):
        result = []
        for line in text.split('\n'):
            rows = ['']
            for word in line.split():
                longer = f'{rows[-1]} {word}'.strip()
                if rows[-1] and length(longer) > width:
                    rows.append(word)
                else:
                    rows[-1] = longer
            result.append(tuple(rows))
        return tuple(result)

    def badness(lines):
        total = 0.25 * sum(map(len, lines))
        for rows in lines:
            widths = list(map(length, rows))
            total += 1 - min(widths) / (max(widths) or 1) + 5 * max(0, max(widths) / slide_size[0] - 1 + 2 * margin)
            if len(rows) > 1:
                total += 0.4 * sum(' ' not in row for row in rows)
            for row in rows[:-1]:
                last = row.split()[-1]
                total += -0.3 if last[-1] in ',.;:!?—–' else 0.3 if len(last) <= 2 else 0
        return total

    longest_word = max(map(length, text.split()), default=0)
    options = {}
    for width in range(slide_size[0], int(longest_word), -10):
        options.setdefault(wrap(width), []).append(width)
    # Skip breaks that only work at one exact width, because ProPresenter measures text a little differently.
    full = wrap(slide_size[0])
    options = {lines: w for lines, w in options.items() if lines == full or w[0] - w[-1] >= size / 4}
    limit = max(max_lines or 0, min(sum(map(len, lines)) for lines in options))
    best = min((lines for lines in options if sum(map(len, lines)) <= limit), key=badness)
    width = slide_size[0] if best == full else (options[best][0] + options[best][-1]) / 2
    return (slide_size[0] - width) / 2, 0, width, slide_size[1]


@dataclass(frozen=True)
class Style:
    """The look of your slides, so that it lives in one place. Style.load() reads it from a TOML file."""

    slide_size: tuple = SIZE
    font: str = 'ArialMT'
    size: float = 100
    color: tuple = WHITE
    align: str = 'center'
    valign: str = 'middle'
    caps: bool = False
    font_file: str | None = None  # turns on balanced_box(), which needs it
    max_lines: int | None = None
    margin: float = 0
    group_colors: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path):
        """font_file is relative to the style file."""
        data = tomllib.loads(Path(path).read_text('utf-8'))
        unknown = data.keys() - {f.name for f in fields(cls)}
        if unknown:
            raise ValueError(f'{path}: unknown settings: {", ".join(sorted(unknown))}')
        if 'font_file' in data:
            data['font_file'] = str(Path(path).parent / data['font_file'])
        return cls(**{k: tuple(v) if isinstance(v, list) else v for k, v in data.items()})

    def slide(self, text='', label='', **settings):
        """A slide for build(). settings: anything that text_box() and slide_action() take."""
        look = {k: getattr(self, k) for k in ('font', 'size', 'color', 'align', 'valign', 'caps')} | settings
        if self.font_file and text and 'box' not in look:
            shown = text.upper() if look['caps'] else text
            look['box'] = balanced_box(
                shown, self.font_file, look['size'], self.slide_size, max_lines=self.max_lines, margin=self.margin
            )
        return [slide_action(text, label, self.slide_size, **look)]
