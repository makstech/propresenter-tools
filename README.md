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

`balanced_box()` gives a long line a good place to break, so the last word isn't left alone. It needs Pillow and the font file:

```python
slide_action(text, box=balanced_box(text, 'Montserrat-Regular.ttf'))
```

`examples/` also shows text boxes and colors, animations, and timing. The defaults are 4K slides and white Montserrat text.

## Your own rules

`rules.toml` lists every rule the checker knows. Copy it, change it, and pass it in:

```shell
uv run --with protobuf ppcheck.py --rules my-rules.toml *.proBundle
```

## Good to know

- Import the bundle in ProPresenter. Don't edit its database or library files.
- Keep a backup, and click through every imported file before you use it live.
- Made for ProPresenter 22.2 on Windows. Other versions may work, but they are not tested.

The format definitions in `proto/` come from [greyshirtguy/ProPresenter7-Proto](https://github.com/greyshirtguy/ProPresenter7-Proto) (MIT). `gen/` is generated from them:

```shell
uv run --with grpcio-tools python -m grpc_tools.protoc -I proto --python_out=gen proto/*.proto
```

This project is unofficial and not supported by Renewed Vision.
