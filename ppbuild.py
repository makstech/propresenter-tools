"""Build ProPresenter 22 bundles: text slides, groups, arrangements, text animations, video, audio, timing.

Slides and media actions are cloned from a real export (reference.pro), so the structure matches the app.
"""
import sys
import tomllib
import uuid
import zipfile
from dataclasses import dataclass, field, fields
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'gen'))
import action_pb2
import effects_pb2
import presentation_pb2

SIZE = (1920, 1080)
WHITE = (1, 1, 1)
GRAY = (.5, .5, .5)
GROUP_COLORS = {  # "Verse 1" and "Verse 1 ES" get the color of "Verse"
    'Blank': (0, 0, 0), 'Verse': (0, 0, 1), 'PreChorus': (.8, .2, .5), 'Chorus': (1, 0, 0), 'Bridge': (0, .8, .8), 'Tag': (.7, .2, .2),
    'Intro': (.7, .6, .1), 'Interlude': (.3, .6, .3), 'Outro': (.4, .4, .2), 'Ending': (.4, .4, .2)}
ALIGN = {'left': (0, 'ql'), 'right': (1, 'qr'), 'center': (2, 'qc')}
VALIGN = {'top': 0, 'middle': 1, 'bottom': 2}
GROUPING = {'character': 1, 'word': 2, 'line': 4, 'all': 8}
MOTION = {'none': 1, 'grow': 2, 'shrink': 4, 'up': 8, 'down': 16}
STYLE = {'subtle': 1, 'standard': 2, 'dramatic': 4}
DIRECTION = {'left': 8, 'center': 16, 'right': 32, 'bottom': 128}
ANIMATIONS = {  # name: (render id, settings it has, allowed directions)
    'Fade Reveal': ('D455B154-7036-4F88-8242-0D6B9B4F9418', 'grouping direction motion style', 56),
    'Blur Reveal': ('8448FC67-6E70-4B7F-AC7A-A423952E69FC', 'grouping direction motion style', 56),
    'Blur Reveal Random': ('E33DBC2C-502B-4D1E-8C97-95B51D1E9E60', 'grouping motion style', 0),
    'Zoom Reveal': ('4CD58DE3-5427-477E-A549-F88B09C025B8', 'grouping motion style', 0),
    'Zoom Blur Reveal': ('FD363A7E-3204-46BD-B2DB-43F8BD842091', 'grouping motion style', 0),
    'Mask Reveal': ('1F5074C8-6F81-45F6-ABC9-BF6EDBEDF1A2', 'grouping direction', 495)}
PLAY = {'once': 0, 'loop': 1, 'count': 2, 'time': 3}
NEXT = {'next': 1, 'random': 2, 'first': 4}


def new_id():
    return str(uuid.uuid4()).upper()


def _load():
    ref = presentation_pb2.Presentation()
    ref.ParseFromString((HERE / 'reference.pro').read_bytes())
    slides = [a for c in ref.cues for a in c.actions if a.type == action_pb2.Action.ACTION_TYPE_PRESENTATION_SLIDE]
    slide = next(a for a in slides if a.slide.presentation.base_slide.elements)
    media = {a.media.element.WhichOneof('TypeProperties'): a for c in ref.cues for a in c.actions if a.WhichOneof('ActionTypeData') == 'media'}
    return ref, slide, media['video'], media['audio']


REF, REF_SLIDE, REF_VIDEO, REF_AUDIO = _load()
DISSOLVE = effects_pb2.Transition()
DISSOLVE.effect.name = DISSOLVE.effect.behavior_description = 'Dissolve'
DISSOLVE.effect.render_id, DISSOLVE.effect.category, DISSOLVE.effect.enabled = 'EC52A828-AD85-4602-B70C-1DEE7C904DB6', 'Dissolves', True


def rtf(lines, font, size, bold, color=WHITE, align='qc'):
    def esc(t):
        return ''.join(f'\\u{ord(c)} ?' if ord(c) > 126 else '\\' + c if c in '\\{}' else c for c in t)
    colors = [(*color, 1)] + [(1, 1, 1, 1)] * (tuple(color) != WHITE) + [(1, 1, 1, 0)]
    stroke, highlight = len(colors) - 1, len(colors)
    table = ''.join('\\red{:.0f}\\green{:.0f}\\blue{:.0f};'.format(*(x * 255 for x in c[:3])) for c in colors)
    exact = ''.join('\\csgenericrgb\\c{:.0f}\\c{:.0f}\\c{:.0f}\\c{:.0f};'.format(*(x * 100000 for x in c)) for c in colors)
    weight = '\\b' if bold else '\\b0'
    par = f'\\pard\\li0\\fi0\\ri0\\{align}\\sb0\\sa0\\sl20\\slmult0\\slleading0\\f0{weight}\\i0\\ul0\\strike0\\fs{round(size * 2)}' \
          f'\\expnd0\\expndtw0\\CocoaLigature1\\cf1\\strokewidth0\\strokec{stroke}\\nosupersub\\ulc0\\highlight{highlight}\\cb{highlight} '
    head = '{\\rtf0\\ansi\\ansicpg1252{\\fonttbl\\f0\\fnil ' + font + ';}{\\colortbl;' + table + '}{\\*\\expandedcolortbl;' + exact + '}' \
           '{\\*\\listtable}{\\*\\listoverridetable}\\uc1\\paperw76800\\margl0\\margr0\\margt0\\margb0'
    return (head + '\\par'.join(par + esc(t) for t in lines) + '}').encode('ascii')


def _color(c, rgb):
    (c.red, c.green, c.blue), c.alpha = rgb, 1


def _animate(el, name, grouping='line', duration=1, delay=0, motion='none', style='subtle', direction=None):
    render_id, settings, directions = ANIMATIONS[name]
    b = el.build_in
    b.uuid.string, b.elementUUID.string = new_id(), el.element.uuid.string
    b.start, b.delayTime, b.transition.duration = b.START_WITH_SLIDE, delay, duration
    e = b.transition.effect
    e.uuid.string, e.render_id, e.category = new_id(), render_id, 'None'
    e.name = e.behavior_description = name
    if 'grouping' in settings:
        v = e.variables.add(name='Grouping', description='How parts of text are grouped in the animation').grouping
        v.grouping, v.default_grouping, v.available_groupings = GROUPING[grouping], GROUPING['line'], 15
    if 'direction' in settings:
        v = e.variables.add(name='Direction', description='Order of the text animation' if directions == 56 else 'Direction of the reveal').direction
        v.default_direction, v.available_directions = DIRECTION['left' if directions == 56 else 'bottom'], directions
        v.direction = DIRECTION[direction] if direction else v.default_direction
    if 'motion' in settings:
        v = e.variables.add(name='Motion', description='Motion of text after transitioning in').motion
        v.motion, v.default_motion, v.available_motions = MOTION[motion], MOTION['none'], 31
    if 'style' in settings:
        v = e.variables.add(name='Motion Style', description='Intensity of text motion after transitioning in').motion_style
        v.motion_style, v.default_motion_style, v.available_motion_styles = STYLE[style], STYLE['subtle'], 7
    return b


def text_box(text, font='ArialMT', size=100, color=WHITE, align='center', valign='middle', box=None,
             caps=False, gradient=None, glow=None, animation=None):
    """font: PostScript name, such as Arial-BoldMT; colors: RGB from 0 to 1; box: (x, y, width, height), the whole slide if empty;
    gradient: two colors, top and bottom; animation: dict(name, grouping, duration, delay, motion, style, direction)."""
    el = type(REF_SLIDE.slide.presentation.base_slide.elements[0])()
    el.CopyFrom(REF_SLIDE.slide.presentation.base_slide.elements[0])
    el.element.uuid.string = new_id()
    b = el.element.bounds
    b.origin.x, b.origin.y, b.size.width, b.size.height = box or (0, 0, 0, 0)
    t, at = el.element.text, el.element.text.attributes
    lines = text.split('\n')
    family, _, face = font.partition('-')
    at.font.name, at.font.size, at.font.family, at.font.face, at.font.bold = font, size, family, face or 'Regular', 'Bold' in face
    _color(at.text_solid_fill, color)
    at.paragraph_style.alignment, rtf_align = ALIGN[align]
    t.vertical_alignment = VALIGN[valign]
    t.rtf_data = rtf(lines, font, size, at.font.bold, color, rtf_align)
    if caps:
        at.capitalization = at.CAPITALIZATION_ALL_CAPS
    if gradient:
        g = at.text_gradient_fill.gradient
        g.angle = 90
        for i, rgb in enumerate(gradient):
            stop = g.stops.add()
            _color(stop.color, rgb)
            stop.position = i
    if glow:
        t.shadow.radius, t.shadow.offset, t.shadow.opacity, t.shadow.enable = 44, 0, .75, True
        _color(t.shadow.color, glow)
    del at.custom_attributes[:]
    pos = 0
    for line in lines:
        n = at.custom_attributes.add()
        n.range.start, n.range.end, n.original_font_size = pos, pos + len(line), size
        if gradient:
            g = at.custom_attributes.add()
            g.range.start, g.range.end = pos, pos + len(line)
            g.text_gradient_fill.CopyFrom(at.text_gradient_fill)
        pos += len(line) + 1
    if animation and text:
        _animate(el, **animation)
    return el


def balanced_box(text, font_file, size=100, slide_size=SIZE, weight=None, max_lines=None, margin=0):
    """A box, centered on the slide, that breaks long lines in a good place: near the middle, after punctuation, not after a short
    word. font_file: .ttf or .otf; weight: for a variable font, such as 400. It adds no lines, unless max_lines allows it.
    margin: the part of the slide width to keep free at each side, if possible. Needs Pillow."""
    from PIL import ImageFont
    font = ImageFont.truetype(str(font_file), 1000)
    if weight:
        font.set_variation_by_axes([weight])

    def length(t):
        return font.getlength(t) * size / 1000

    def wrap(width):
        result = []
        for line in text.split('\n'):
            rows = ['']
            for word in line.split():
                longer = f'{rows[-1]} {word}'.strip()
                if rows[-1] and length(longer) > width:
                    rows.append(word)
                else:
                    rows[-1] = longer
            result.append(tuple(rows))
        return tuple(result)

    def badness(lines):
        total = .25 * sum(map(len, lines))
        for rows in lines:
            widths = list(map(length, rows))
            total += 1 - min(widths) / (max(widths) or 1) + 5 * max(0, max(widths) / slide_size[0] - 1 + 2 * margin)
            if len(rows) > 1:
                total += .4 * sum(' ' not in row for row in rows)
            for row in rows[:-1]:
                last = row.split()[-1]
                total += -.3 if last[-1] in ',.;:!?—–' else .3 if len(last) <= 2 else 0
        return total

    longest_word = max(map(length, text.split()), default=0)
    options = {}
    for width in range(slide_size[0], int(longest_word), -10):
        options.setdefault(wrap(width), []).append(width)
    # Skip breaks that only work at one exact width, because ProPresenter measures text a little differently.
    full = wrap(slide_size[0])
    options = {lines: w for lines, w in options.items() if lines == full or w[0] - w[-1] >= size / 4}
    limit = max(max_lines or 0, min(sum(map(len, lines)) for lines in options))
    best = min((lines for lines in options if sum(map(len, lines)) <= limit), key=badness)
    width = slide_size[0] if best == full else (options[best][0] + options[best][-1]) / 2
    return (slide_size[0] - width) / 2, 0, width, slide_size[1]


def slide_action(content, label='', slide_size=SIZE, dissolve=None, **style):
    """content: a text with text_box() settings in style, or a list of text_box() results;
    dissolve: seconds, overrides the global slide transition."""
    a = action_pb2.Action()
    a.CopyFrom(REF_SLIDE)
    a.uuid.string, a.label.text = new_id(), label
    base = a.slide.presentation.base_slide
    base.uuid.string = new_id()
    base.size.width, base.size.height = slide_size
    del base.elements[:]
    base.elements.extend([text_box(content, **style)] if isinstance(content, str) else content)
    for el in base.elements:
        if not el.element.bounds.size.width:
            el.element.bounds.size.CopyFrom(base.size)
        if el.HasField('build_in'):
            for order in (base.element_build_order, base.element_build_order_v2):
                order.add().string = el.build_in.uuid.string
    if dissolve:
        a.slide.presentation.transition.CopyFrom(DISSOLVE)
        a.slide.presentation.transition.duration = dissolve
        a.slide.presentation.transition.effect.uuid.string = new_id()
    return a


@dataclass(frozen=True)
class Style:
    """The look of your slides, so that it lives in one place. Style.load() reads it from a TOML file."""
    slide_size: tuple = SIZE
    font: str = 'ArialMT'
    size: float = 100
    color: tuple = WHITE
    align: str = 'center'
    valign: str = 'middle'
    caps: bool = False
    font_file: str | None = None  # turns on balanced_box(), which needs it
    max_lines: int | None = None
    margin: float = 0
    group_colors: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path):
        """font_file is relative to the style file."""
        data = tomllib.loads(Path(path).read_text('utf-8'))
        unknown = data.keys() - {f.name for f in fields(cls)}
        if unknown:
            raise ValueError(f'{path}: unknown settings: {", ".join(sorted(unknown))}')
        if 'font_file' in data:
            data['font_file'] = str(Path(path).parent / data['font_file'])
        return cls(**{k: tuple(v) if isinstance(v, list) else v for k, v in data.items()})

    def slide(self, text='', label='', **settings):
        """A slide for build(). settings: anything that text_box() and slide_action() take."""
        look = {k: getattr(self, k) for k in ('font', 'size', 'color', 'align', 'valign', 'caps')} | settings
        if self.font_file and text and 'box' not in look:
            shown = text.upper() if look['caps'] else text
            look['box'] = balanced_box(shown, self.font_file, look['size'], self.slide_size, max_lines=self.max_lines, margin=self.margin)
        return [slide_action(text, label, self.slide_size, **look)]


def _media(reference, path):
    a = action_pb2.Action()
    a.CopyFrom(reference)
    a.uuid.string, a.name = new_id(), Path(path).stem
    el = a.media.element
    el.uuid.string, el.asset_id.string = new_id(), new_id()
    props = getattr(el, el.WhichOneof('TypeProperties'))
    for url in (el.url, props.file.local_url, props.source.file.url):
        url.local.path = f'Media/Assets/{Path(path).name}'
    return a, props


def audio_action(path, seconds, track=True):
    """track: one at a time, stopped by Clear Audio. Otherwise a sound: it plays over anything, stopped by Clear Slide."""
    a, props = _media(REF_AUDIO, path)
    props.transport.out_point = props.transport.end_point = seconds
    kinds = action_pb2.Action.MediaType.Audio
    a.media.audio.audio_type = kinds.MEDIA_ACTION_AUDIO_TYPE_TUNE if track else kinds.MEDIA_ACTION_AUDIO_TYPE_SOUND
    return a


def video_action(path, seconds, background=True, play='loop', count=1, start=0, end=None):
    """seconds: length of the file; start and end: in and out points. A background stays until another one replaces it."""
    a, v = _media(REF_VIDEO, path)
    a.media.layer_type = action_pb2.Action.LAYER_TYPE_BACKGROUND if background else action_pb2.Action.LAYER_TYPE_FOREGROUND
    v.transport.in_point, v.transport.out_point, v.transport.end_point = start, end or seconds, seconds
    v.transport.playback_behavior, v.transport.times_to_loop = PLAY[play], count
    v.drawing.scale_behavior = 1  # fill
    v.video.soft_loop, v.video.soft_loop_duration = False, 0
    return a


def _group_color(name, colors):
    while name and name not in colors:
        name = name.rpartition(' ')[0]
    return colors.get(name, GRAY)


def build(name, groups, arrangements=None, out_dir='.', media=(), colors=None, opens_on=None):
    """groups: [(group name, [slide, ...])]; a slide is a list of actions, or (actions, seconds, target) to go on by itself.
    arrangements: {name: [group names in playing order]}; opens_on: one of them, Master if empty;
    media: the files that the actions use; colors: {group name: RGB}, added to GROUP_COLORS."""
    colors = GROUP_COLORS | (colors or {})
    p = presentation_pb2.Presentation()
    p.CopyFrom(REF)
    del p.cues[:], p.cue_groups[:], p.arrangements[:]
    p.uuid.string, p.name = new_id(), name
    ids, arrangement_ids = {}, {}
    for group_name, slides in groups:
        if group_name in ids:
            raise ValueError(f'group used twice: {group_name}')
        g = p.cue_groups.add()
        g.CopyFrom(REF.cue_groups[0])
        del g.cue_identifiers[:]
        ids[group_name] = g.group.uuid.string = new_id()
        g.group.name, g.group.application_group_identifier.string = group_name, new_id()
        _color(g.group.color, _group_color(group_name, colors))
        for slide in slides:
            actions, seconds, target = slide if isinstance(slide, tuple) else (slide, None, None)
            c = p.cues.add()
            c.CopyFrom(REF.cues[0])
            del c.actions[:]
            c.uuid.string, c.name = new_id(), ''
            c.actions.extend(actions)
            if target:
                c.completion_target_type = NEXT[target]
                c.completion_action_type = c.COMPLETION_ACTION_TYPE_AFTER_TIME
                c.completion_time = seconds
            g.cue_identifiers.add().string = c.uuid.string
    for arr_name, order in (arrangements or {}).items():
        a = p.arrangements.add()
        arrangement_ids[arr_name] = a.uuid.string = new_id()
        a.name = arr_name
        for n in order:
            a.group_identifiers.add().string = ids[n]
    # An id that matches no arrangement opens the presentation on Master.
    p.selected_arrangement.string = arrangement_ids[opens_on] if opens_on else new_id()
    out = Path(out_dir) / f'{name}.proBundle'
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(f'{name}.pro', p.SerializeToString())
        for f in media:
            z.write(f, f'Media/Assets/{Path(f).name}')
    return out
