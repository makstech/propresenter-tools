"""Animated text over one looping background. Usage: animated.py <video.mp4> <length in seconds>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ppbuild import build, slide_action, video_action

video, seconds = Path(sys.argv[1]), float(sys.argv[2])
look = dict(font='Montserrat-ExtraBold', caps=True, gradient=((1, 1, .96), (1, .80, .42)), glow=(1, .72, .25))
fade = dict(name='Fade Reveal', grouping='line', duration=1)
blur = dict(name='Blur Reveal', grouping='word', duration=1, motion='grow', style='subtle')
print(build('Example animated', [
    ('Blank', [[slide_action('', 'Background starts here'), video_action(video, seconds)]]),
    ('Verse 1', [[slide_action('Lines fade in\nOne after another', animation=fade, **look)]]),
    ('Chorus 1', [[slide_action('Words come into focus\nAnd slowly grow', animation=blur, **look)]]),
], media=[video]))
