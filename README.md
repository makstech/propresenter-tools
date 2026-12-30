# propresenter-tools

Build and check ProPresenter 22 presentations from Python. You get a `.proBundle` with real, editable text that you import like any other bundle.

- `ppbuild.py` builds bundles: any slide size, several text boxes, groups, arrangements, text animations, video, audio, slides that advance by themselves.
- `ppcheck.py` checks a `.pro` or `.proBundle` against rules you choose: slide size, fonts and their size, file, group and arrangement names, stray spaces, letters from the wrong alphabet, hidden text, missing media and more.

## Use

```shell
uv run --with protobuf examples/song.py
uv run --with protobuf ppcheck.py "Example song.proBundle"
```

```python
from ppbuild import build, slide_action

build('My presentation', [
    ('Intro', [[slide_action('Welcome!')]]),
    ('Verse 1', [[slide_action('First line\nSecond line', font='Arial-BoldMT', size=180)]]),
])
```

`examples/` also shows text boxes and colors, animations, and timing. The defaults are 1080p slides and white Arial text.

## Your own look

Keep it in one file, for example `my-style.toml`:

```toml
slide_size = [3840, 2160]
font = "Montserrat-Bold"
font_file = "Montserrat-Bold.ttf"   # breaks long lines in a good place; needs Pillow
size = 220
max_lines = 4
margin = 0.1                        # free space at each side

[group_colors]
"Verse" = [0.1, 0.4, 0.8]
```

```python
style = Style.load('my-style.toml')
build('My presentation', [('Verse 1', [style.slide('First line\nSecond line')])], colors=style.group_colors)
```

Every setting is optional.

## Your own rules

`rules.toml` lists every rule the checker knows. Copy it, change it, and pass it in:

```shell
uv run --with protobuf ppcheck.py --rules my-rules.toml *.proBundle
```

## Good to know

- Import the bundle in ProPresenter. Don't edit its database or library files.
- Keep a backup, and click through every imported file before you use it live.
- Made for ProPresenter 22.2. Other versions may work, but they are not tested.

The format definitions in `proto/` come from [greyshirtguy/ProPresenter7-Proto](https://github.com/greyshirtguy/ProPresenter7-Proto) (MIT). `gen/` is generated from them:

```shell
uv run --with grpcio-tools python -m grpc_tools.protoc -I proto --python_out=gen proto/*.proto
```

This project is unofficial and not supported by Renewed Vision.
