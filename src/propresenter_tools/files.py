"""Read presentations from .pro, .proBundle and .proPlaylist files."""

import zipfile
from pathlib import Path
from typing import NamedTuple

from .rtf import read_rtf
from .schema import presentation_pb2


class Song(NamedTuple):
    name: str
    presentation: presentation_pb2.Presentation
    bundled: set | None = None  # the files inside a .proBundle


def _parse(data):
    p = presentation_pb2.Presentation()
    p.ParseFromString(data)
    return p


def load(path):
    """All presentations in a file, as a list of Song."""
    path = Path(path)
    if path.suffix.lower() == '.pro':
        return [Song(path.stem, _parse(path.read_bytes()))]
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        songs = [n for n in names if n.endswith('.pro')]
        if path.suffix.lower() == '.probundle':
            return [Song(path.stem, _parse(z.read(songs[0])), set(names))]
        return [Song(Path(n).stem, _parse(z.read(n))) for n in songs]


def groups(presentation):
    """[(group name, [cue, ...]), ...]"""
    cues = {c.uuid.string: c for c in presentation.cues}
    return [(g.group.name, [cues[i.string] for i in g.cue_identifiers if i.string in cues]) for g in presentation.cue_groups]


def arrangements(presentation):
    """[(arrangement name, [group name, or None if the group is missing, ...]), ...]"""
    names = {g.group.uuid.string: g.group.name for g in presentation.cue_groups}
    return [(a.name, [names.get(i.string) for i in a.group_identifiers]) for a in presentation.arrangements]


def slides(cue):
    """The base slides of a cue: usually one, none for a cue that only plays media."""
    return [a.slide.presentation.base_slide for a in cue.actions if a.WhichOneof('ActionTypeData') == 'slide']


def text_boxes(slide):
    return [(e.element, read_rtf(e.element.text.rtf_data)) for e in slide.elements]
