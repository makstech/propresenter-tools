# /// script
# requires-python = ">=3.11"
# dependencies = ["propresenter-tools"]
# [tool.uv.sources]
# propresenter-tools = { git = "https://github.com/makstech/propresenter-tools" }
# ///
"""Slides that advance by themselves. Usage: timing.py <video.mp4> <length in seconds, at least 6>"""

import sys
from pathlib import Path

from propresenter_tools import build, slide_action, video_action

video, seconds = Path(sys.argv[1]), float(sys.argv[2])
delayed = dict(name='Fade Reveal', grouping='line', duration=1, delay=1.5)
slides = [
    ([slide_action('Next after 3 seconds')], 3, 'next'),
    ([slide_action('Dissolves in for 2 seconds', dissolve=2)], 4, 'next'),
    ([slide_action('Text waits 1.5 seconds', animation=delayed)], 5, 'next'),
    (
        [
            slide_action('Plays from 2 to 6, then next'),
            video_action(video, seconds, background=False, play='once', start=2, end=6),
        ],
        0,
        'next',
    ),
    (
        [slide_action('Plays 3 seconds twice'), video_action(video, seconds, background=False, play='count', count=2, end=3)],
        0,
        'next',
    ),
    ([slide_action('Back to the first slide')], 3, 'first'),
]
print(build('Example timing', [('Blank', [[slide_action('')]]), ('Timed', slides)], media=[video]))
