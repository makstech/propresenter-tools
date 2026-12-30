# /// script
# requires-python = ">=3.11"
# dependencies = ["propresenter-tools"]
# [tool.uv.sources]
# propresenter-tools = { git = "https://github.com/makstech/propresenter-tools" }
# ///
"""Animated text over one looping background. Usage: animated.py <video.mp4> <length in seconds>"""

import sys
from pathlib import Path

from propresenter_tools import build, slide_action, video_action

video, seconds = Path(sys.argv[1]), float(sys.argv[2])
look = dict(font='Arial-BoldMT', caps=True, gradient=((1, 1, 0.96), (1, 0.80, 0.42)), glow=(1, 0.72, 0.25))
fade = dict(name='Fade Reveal', grouping='line', duration=1)
blur = dict(name='Blur Reveal', grouping='word', duration=1, motion='grow', style='subtle')
print(
    build(
        'Example animated',
        [
            ('Blank', [[slide_action('', 'Background starts here'), video_action(video, seconds)]]),
            ('Verse 1', [[slide_action('Lines fade in\nOne after another', animation=fade, **look)]]),
            ('Chorus 1', [[slide_action('Words come into focus\nAnd slowly grow', animation=blur, **look)]]),
        ],
        media=[video],
    )
)
