# /// script
# requires-python = ">=3.11"
# dependencies = ["propresenter-tools"]
# [tool.uv.sources]
# propresenter-tools = { git = "https://github.com/makstech/propresenter-tools" }
# ///
"""Slides with several text boxes, colors and alignment, in groups of your own."""

from propresenter_tools import build, slide_action, text_box

ORANGE = (1, 0.6, 0.1)


def speaker(name, role):
    return [
        slide_action(
            [
                text_box(name, font='Arial-BoldMT', size=70, align='left', valign='bottom', box=(120, 780, 1200, 100)),
                text_box(role, font='ArialMT', size=44, color=ORANGE, align='left', valign='top', box=(120, 890, 1200, 80)),
            ],
            label=name,
        )
    ]


print(
    build(
        'Example titles',
        [
            ('Welcome', [[slide_action('Welcome!', font='Arial-BoldMT', size=160)]]),
            ('Speakers', [speaker('Alex Example', 'Host'), speaker('Sam Sample', 'Guest')]),
        ],
        colors={'Welcome': (0.2, 0.7, 0.3), 'Speakers': ORANGE},
    )
)
