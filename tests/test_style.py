from pathlib import Path

import pytest

from propresenter_tools import Style, balanced_box
from propresenter_tools.cli import TEMPLATES

FONT = Path(__file__).parent / 'data/Montserrat-subset.ttf'
LONG = 'A long line that has to break, but not before the last word'


def test_balanced_box_is_narrower_and_centered():
    x, y, width, height = balanced_box(LONG, FONT)
    assert width < 1920 and x == (1920 - width) / 2 and (y, height) == (0, 1080)
    assert balanced_box('Short', FONT) == (0, 0, 1920, 1080)


def test_more_lines_and_margin_make_it_narrower():
    text = 'One two three four, five six seven'
    assert balanced_box(text, FONT, max_lines=4, margin=0.2)[2] < balanced_box(text, FONT)[2]


def test_style_file(tmp_path):
    (tmp_path / 'font.ttf').write_bytes(FONT.read_bytes())
    file = tmp_path / 'style.toml'
    file.write_text('font = "Montserrat-Regular"\nfont_file = "font.ttf"\n[group_colors]\n"Verse" = [0, 1, 0]\n', 'utf-8')
    style = Style.load(file)
    slide = style.slide(LONG)[0].slide.presentation.base_slide
    assert slide.elements[0].element.bounds.size.width < 1920
    assert style.group_colors == {'Verse': [0, 1, 0]}


def test_template_shows_the_defaults():
    assert Style.load(TEMPLATES['style.toml']) == Style()


def test_typo_in_a_style_file_is_refused(tmp_path):
    (tmp_path / 'style.toml').write_text('fnt = "Arial"', 'utf-8')
    with pytest.raises(ValueError, match='fnt'):
        Style.load(tmp_path / 'style.toml')
