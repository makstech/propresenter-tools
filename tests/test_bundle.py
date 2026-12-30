import zipfile

import pytest

from propresenter_tools import audio_action, build, load, slide_action, text_box, video_action
from propresenter_tools.checker import has_unknown
from propresenter_tools.files import arrangements, groups, slides, text_boxes


def test_text_groups_and_arrangements(make):
    song = load(
        make({'Blank': [''], 'Verse 1': ['Первая {строка}\nOtrā \\ rinda', 'Two']}, {'EN': ['Blank', 'Verse 1', 'Blank']})
    )[0]
    p = song.presentation
    assert [(name, [text_boxes(slides(c)[0])[0][1] for c in cues]) for name, cues in groups(p)] == [
        ('Blank', ['']),
        ('Verse 1', ['Первая {строка}\nOtrā \\ rinda', 'Two']),
    ]
    assert arrangements(p) == [('EN', ['Blank', 'Verse 1', 'Blank'])]
    assert p.selected_arrangement.string not in {a.uuid.string for a in p.arrangements}, 'opens on Master'
    ids = [c.uuid.string for c in p.cues] + [a.uuid.string for c in p.cues for a in c.actions]
    assert len(ids) == len(set(ids))
    assert not has_unknown(p)


def test_can_open_on_an_arrangement(make):
    p = load(make({'Verse 1': ['One']}, {'EN': ['Verse 1']}, opens_on='EN'))[0].presentation
    assert p.selected_arrangement.string == p.arrangements[0].uuid.string


def test_same_group_twice_is_refused(tmp_path):
    with pytest.raises(ValueError, match='Verse 1'):
        build('Song', [('Verse 1', [[slide_action('a')]]), ('Verse 1', [[slide_action('b')]])], out_dir=tmp_path)


def test_look_of_a_slide(tmp_path):
    boxes = [
        text_box('Name', font='Arial-BoldMT', size=70, color=(1, 0.5, 0), align='left', valign='top', box=(10, 20, 300, 40)),
        text_box('Role', animation=dict(name='Fade Reveal', grouping='word', duration=2)),
    ]
    path = build('Look', [('Speakers', [[slide_action(boxes, slide_size=(3840, 2160))]])], out_dir=tmp_path)
    slide = slides(load(path)[0].presentation.cues[0])[0]
    first, second = (e.element for e in slide.elements)
    assert (slide.size.width, slide.size.height) == (3840, 2160)
    assert (first.bounds.origin.x, first.bounds.origin.y, first.bounds.size.width) == (10, 20, 300)
    assert (first.text.attributes.font.name, first.text.attributes.font.bold) == ('Arial-BoldMT', True)
    assert rb'\red255\green128\blue0;' in first.text.rtf_data and rb'\ql' in first.text.rtf_data
    assert second.bounds.size.width == 3840, 'fills the slide by default'
    build_in = slide.elements[1].build_in
    assert build_in.transition.duration == 2
    assert [i.string for i in slide.element_build_order_v2] == [build_in.uuid.string]


def test_media_and_timing(tmp_path):
    files = [tmp_path / 'loop.mp4', tmp_path / 'music.mp3']
    for f in files:
        f.write_bytes(b'media')
    video, audio = files
    path = build(
        'Media',
        [
            ('Blank', [([slide_action(''), video_action(video, 10)], 3, 'next')]),
            (
                'Verse 1',
                [
                    (
                        [audio_action(audio, 5), audio_action(audio, 1, track=False), video_action(video, 10, background=False)],
                        0,
                        'first',
                    )
                ],
            ),
        ],
        out_dir=tmp_path,
        media=files,
    )
    first, last = load(path)[0].presentation.cues
    assert (first.completion_time, first.completion_target_type, last.completion_target_type) == (3, 1, 4)
    track, sound, foreground = (a.media for a in last.actions)
    assert (track.audio.audio_type, sound.audio.audio_type) == (0, 1)
    assert (first.actions[1].media.layer_type, foreground.layer_type) == (0, 1)
    with zipfile.ZipFile(path) as z:
        assert {'Media.pro', 'Media/Assets/loop.mp4', 'Media/Assets/music.mp3'} == set(z.namelist())
