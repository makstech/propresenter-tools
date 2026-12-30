import re
import runpy
import sys
import zipfile
from pathlib import Path

import pytest

from propresenter_tools import load
from propresenter_tools.cli import main

ROOT = Path(__file__).parent.parent


@pytest.fixture(autouse=True)
def in_empty_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def test_from_text_to_bundle_and_back(tmp_path, capsys):
    songs = sorted(map(str, (ROOT / 'examples').glob('*.txt')))
    assert main(['init']) == 0
    assert main(['build', *songs, '--style', 'style.toml', '--rules', 'rules.toml', '-o', 'out']) == 0
    bundles = sorted(map(str, Path('out').glob('*.proBundle')))
    assert len(bundles) == len(songs)
    assert main(['check', *bundles]) == 0
    assert main(['text', *bundles, '-o', 'words']) == 0
    assert "We'll take a cup of kindness yet" in Path('words/Auld Lang Syne.txt').read_text('utf-8')
    capsys.readouterr()


def test_playlist(make, capsys):
    songs = [make({'Verse 1': ['One']}, name='First'), make({'Verse 1': ['Two ']}, name='Second')]
    with zipfile.ZipFile('library.proPlaylist', 'w') as playlist:
        playlist.writestr('data', b'')
        for song in songs:
            with zipfile.ZipFile(song) as z:
                playlist.writestr(f'{song.stem}.pro', z.read(f'{song.stem}.pro'))
    assert main(['check', 'library.proPlaylist']) == 1
    out = capsys.readouterr().out
    assert 'OK   First' in out and 'FAIL Second' in out and '[stray_spaces]' in out
    assert '2 presentations, 1 with errors' in out


def test_mistakes_are_explained(capsys):
    Path('song.txt').write_text('No heading', 'utf-8')
    assert main(['build', 'song.txt']) == 2
    assert main(['check', 'missing.pro']) == 2
    assert 'song.txt: line 1' in capsys.readouterr().err


@pytest.mark.parametrize('name', ['titles', 'animated', 'timing'])
def test_python_example(name, monkeypatch, capsys):
    Path('loop.mp4').write_bytes(b'media')
    monkeypatch.setattr(sys, 'argv', [name, 'loop.mp4', '10'])
    runpy.run_path(str(ROOT / f'examples/{name}.py'), run_name='__main__')
    assert main(['check', f'Example {name}.proBundle']) == 0
    capsys.readouterr()


def test_python_code_in_the_readme(capsys):
    main(['init'])
    capsys.readouterr()
    for code in re.findall(r'```python\n(.*?)```', (ROOT / 'README.md').read_text('utf-8'), re.S):
        exec(code, {})
    assert load('My song.proBundle')
