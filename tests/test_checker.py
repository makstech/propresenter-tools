import re
import tomllib

import pytest

from propresenter_tools import build, load_rules, slide_action, video_action
from propresenter_tools.checker import DEFAULT_RULES, RULES

OK = {'Blank': [''], 'Verse 1': ['First line\nSecond line']}


def one(text):
    return OK | {'Verse 1': [text]}


@pytest.mark.parametrize(
    ('rule', 'value', 'content', 'arrangements'),
    [
        ('names', "['[A-Z]+']", OK, None),
        ('name_alphabets', 'true', one('Первая строка'), None),
        ('slide_size', '[3840, 2160]', OK, None),
        ('fonts', '["Montserrat"]', OK, None),
        ('min_font_size', '120', OK, None),
        ('max_lines', '1', OK, None),
        ('line_end', '",."', one('First line,'), None),
        ('line_start_capital', 'true', one('first line'), None),
        ('stray_spaces', 'true', one('First line \nSecond'), None),
        ('typed_capitals', 'true', one('FIRST LINE'), None),
        ('mixed_alphabets', 'true', one('Cлово'), None),
        ('letters', '"abc"', OK, None),
        ('repeated_text', 'true', OK | {'Verse 2': OK['Verse 1']}, None),
        ('first_slide_empty', 'true', {'Verse 1': ['Text']}, None),
        ('group_names', "['Blank']", OK, None),
        ('arrangement_names', "['EN']", OK, {'New Arrangement': ['Blank']}),
        ('arrangement_required', 'true', OK, None),
        ('arrangement_edges', '"Blank"', OK, {'EN': ['Verse 1']}),
    ],
)
def test_rule(make, problems, rule, value, content, arrangements):
    path = make(content, arrangements)
    assert problems(path, f'[errors]\n{rule} = {value}') == {rule}
    assert problems(path, '') == set(), 'rules that are not listed are off'


def test_opens_on_master(make, problems):
    path = make(OK, {'EN': ['Verse 1']}, opens_on='EN')
    assert problems(path, '[errors]\nopens_on_master = true') == {'opens_on_master'}


def test_unusual_slides(tmp_path, problems):
    hidden = [slide_action('Hidden', box=(0, 1080, 1920, 100))]
    videos = [[video_action(f'{i}.mp4', 5)] for i in range(5)]
    path = build('Song', [('Verse 1', [hidden, *videos])], out_dir=tmp_path)
    assert problems(path, '[errors]\nhidden_text = true\ntext_in_videos = true') == {
        'hidden_text',
        'text_in_videos',
        'missing_media',
    }


def test_every_rule_is_documented_and_valid():
    text = re.sub(r'(?m)^# (\w+ = )', r'\1', DEFAULT_RULES.read_text('utf-8'))
    assert {rule for level in tomllib.loads(text).values() for rule in level} == RULES


def test_typo_in_a_rules_file_is_refused(tmp_path):
    (tmp_path / 'rules.toml').write_text('[errors]\nslide_sizes = [1, 2]', 'utf-8')
    with pytest.raises(ValueError, match='slide_sizes'):
        load_rules(tmp_path / 'rules.toml')
