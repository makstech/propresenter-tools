"""A song in two languages: one group per block, repeats only in the arrangements."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ppbuild import build, slide_action

SONG = {
    'Verse 1': ['First line of the verse\nSecond line of the verse', 'Third line of the verse\nFourth line of the verse'],
    'Chorus 1': ['First line of the chorus\nSecond line of the chorus'],
    'Verse 1 ES': ['Primera línea de la estrofa\nSegunda línea de la estrofa', 'Tercera línea de la estrofa\nCuarta línea de la estrofa'],
    'Chorus 1 ES': ['Primera línea del coro\nSegunda línea del coro'],
}
groups = [('Blank', [[slide_action('')]])] + [(name, [[slide_action(t)] for t in slides]) for name, slides in SONG.items()]
print(build('Example song', groups, {
    'EN': ['Blank', 'Verse 1', 'Chorus 1', 'Blank', 'Chorus 1', 'Blank'],
    'ES': ['Blank', 'Verse 1 ES', 'Chorus 1 ES', 'Blank', 'Chorus 1 ES', 'Blank'],
}))
