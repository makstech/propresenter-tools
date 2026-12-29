"""1080p slides with several text boxes, colors and alignment, in groups of your own."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ppbuild import build, slide_action, text_box

HD = (1920, 1080)
ORANGE = (1, .6, .1)


def speaker(name, role):
    return [slide_action([
        text_box(name, font='Arial-BoldMT', size=70, align='left', valign='bottom', box=(120, 780, 1200, 100)),
        text_box(role, font='ArialMT', size=44, color=ORANGE, align='left', valign='top', box=(120, 890, 1200, 80)),
    ], label=name, slide_size=HD)]


print(build('Example titles', [
    ('Welcome', [[slide_action('Welcome!', font='Arial-BoldMT', size=160, slide_size=HD)]]),
    ('Speakers', [speaker('Alex Example', 'Host'), speaker('Sam Sample', 'Guest')]),
], colors={'Welcome': (.2, .7, .3), 'Speakers': ORANGE}))
