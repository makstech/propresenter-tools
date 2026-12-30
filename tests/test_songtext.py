import pytest

from propresenter_tools import dump, load, parse


def test_repeats_become_an_arrangement():
    song = parse('Title: Song\n\n[Verse 1]\nOne\n Two \n\nThree\n\n[Chorus]\nFour\n\n[Verse 2]\nFive\n\n[Chorus]\n')
    assert song.title == 'Song'
    assert song.groups == [('Verse 1', ['One\nTwo', 'Three']), ('Chorus', ['Four']), ('Verse 2', ['Five'])]
    assert song.arrangements == {'Default': ['Verse 1', 'Chorus', 'Verse 2', 'Chorus']}


@pytest.mark.parametrize(
    ('text', 'message'),
    [
        ('Just a line', 'line 1'),
        ('Title: Empty', 'no \\[Group\\]'),
        ('[Chorus]\nOne\n\n[Chorus]\nTwo', 'two different texts'),
        ('Arrangement EN: Verse 9\n\n[Verse 1]\nOne', 'Verse 9'),
    ],
)
def test_mistakes_are_explained(text, message):
    with pytest.raises(ValueError, match=message):
        parse(text)


def test_bundle_to_text_and_back(make):
    content = {'Blank': [''], 'Verse 1': ['Первая строка\nOtrā rinda', '', 'Last'], 'Chorus': ['One']}
    order = {'EN': ['Blank', 'Verse 1', 'Chorus', 'Blank']}
    song = parse(dump(load(make(content, order | {'Empty': []}))[0]))
    assert (song.title, dict(song.groups), song.arrangements) == ('Song', content, order)
