<h1 align="center">🎤 propresenter-tools</h1>

<p align="center">
<b>Type the lyrics. Get a ProPresenter song.</b><br>
Build songs from plain text, and check your whole library in seconds.
</p>

<p align="center">
<a href="https://github.com/makstech/propresenter-tools/actions/workflows/ci.yml"><img src="https://github.com/makstech/propresenter-tools/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<a href="https://pypi.org/project/propresenter-tools/"><img src="https://img.shields.io/pypi/v/propresenter-tools.svg" alt="PyPI"></a>
<img src="https://img.shields.io/badge/ProPresenter-22-orange.svg" alt="ProPresenter 22">
<img src="https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white" alt="Python 3.11+">
<a href="https://github.com/makstech/propresenter-tools/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT"></a>
</p>

<p align="center">
<img src="https://raw.githubusercontent.com/makstech/propresenter-tools/main/docs/hero.png" alt="A text file with lyrics becomes a ProPresenter song with groups, colors and an arrangement" width="900">
</p>

Copying lyrics into slides one by one, fixing the same font again, hunting for stray spaces five minutes before you go live… Let a tool do that part. You get a normal `.proBundle` with real, editable text, made to look the way **you** want.

## ✨ What it does

- 📝 **Songs from plain text.** Write lyrics in any editor. Groups, colors and the arrangement are made for you.
- 🔍 **A check for your whole library.** Wrong size, stray spaces, missing media, duplicate groups, hidden text: found in one go.
- 📤 **Lyrics back out.** Turn existing songs into text files to fix, translate or archive them.
- 🎨 **One look everywhere.** Font, size, colors and margins live in one small file.
- ↩️ **Better line breaks.** No more single words left alone on the last line.
- 🤖 **Ready for AI.** Ask your assistant for a song and get a file that works.
- 🐍 **Scriptable.** Text animations, looping backgrounds, audio and slides that advance by themselves.

## 🚀 Quick start

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then the tool. It works on Windows, macOS and Linux.

   ```shell
   uv tool install propresenter-tools
   ```

2. Save your lyrics as `song.txt`:

   ```text
   Title: Auld Lang Syne

   [Verse 1]
   Should auld acquaintance be forgot
   And never brought to mind?

   [Chorus]
   For auld lang syne, my dear
   For auld lang syne

   [Verse 2]
   And there's a hand, my trusty friend
   And give us a hand of thine

   [Chorus]
   ```

3. Build it:

   ```shell
   propresenter-tools build song.txt
   ```

4. Import `Auld Lang Syne.proBundle` into ProPresenter. That's it! 🎉

### The text format

| Write | Get |
| --- | --- |
| `[Verse 1]` | a group |
| an empty line | the next slide |
| `[Chorus]` again, without text | a repeat in the arrangement |
| `[Blank]` without text | an empty slide |
| `Title: My song` at the top | the name of the presentation |
| `Arrangement Short: Verse 1, Chorus` at the top | an arrangement of your own, as many as you like |

## 🔍 Check your library

Put your songs in a playlist, export it from ProPresenter, and run:

```shell
propresenter-tools check "My library.proPlaylist"
```

```text
OK   Auld Lang Syne
FAIL Old song
   error: Verse 1 slide 2: spaces or empty lines around the text [stray_spaces]
   warning: group "Chorus" exists 3 times: repeat it in the arrangement instead [unique_groups]

2 presentations, 1 with errors
```

Need the words? `propresenter-tools text "My library.proPlaylist" -o lyrics` writes one text file per song, ready to edit and build again.

## 🎨 Make it yours

```shell
propresenter-tools init
```

This gives you two files to edit:

- **`style.toml`** sets the slide size, font, colors and margins.
- **`rules.toml`** decides what the check looks for, and what is an error or just a warning.

```shell
propresenter-tools build song.txt --style style.toml --rules rules.toml
```

Add your font file to `style.toml` and long lines break where a person would break them:

<p align="center">
<img src="https://raw.githubusercontent.com/makstech/propresenter-tools/main/docs/line-breaks.png" alt="The same lyrics with a full-width text box and with a fitted one" width="900">
</p>

## 🤖 Let an AI do it

Paste this into Claude, ChatGPT or another assistant, with your lyrics below it:

```text
Read https://raw.githubusercontent.com/makstech/propresenter-tools/main/AGENTS.md
and turn these lyrics into a ProPresenter bundle:
```

An assistant that can run commands gives you the finished bundle. Any other one writes the text file, and you build it with one command.

## 🐍 Use it from Python

```python
from propresenter_tools import Style, build

style = Style.load('style.toml')
build(
    'My song',
    [
        ('Verse 1', [style.slide('First line\nSecond line'), style.slide('Third line')]),
        ('Chorus', [style.slide('Sing it loud', animation=dict(name='Fade Reveal', duration=1))]),
    ],
    {'Default': ['Verse 1', 'Chorus', 'Chorus']},
)
```

| Example | Shows |
| --- | --- |
| [auld-lang-syne.txt](https://github.com/makstech/propresenter-tools/blob/main/examples/auld-lang-syne.txt) | a song as text |
| [two-languages.txt](https://github.com/makstech/propresenter-tools/blob/main/examples/two-languages.txt) | two languages, each with its own arrangement |
| [titles.py](https://github.com/makstech/propresenter-tools/blob/main/examples/titles.py) | name titles with several text boxes and colors |
| [animated.py](https://github.com/makstech/propresenter-tools/blob/main/examples/animated.py) | text animations over a looping background |
| [timing.py](https://github.com/makstech/propresenter-tools/blob/main/examples/timing.py) | slides that advance by themselves, video in and out points |

## 🔒 Safe for your library

The tool only reads the files you give it and writes new ones. It never touches ProPresenter's database. Import the result like any other bundle, and click through it before you go live.

Made for ProPresenter 22.2.

## 🤝 Contributing

Found a file that doesn't import, or have an idea? [Open an issue](https://github.com/makstech/propresenter-tools/issues). Pull requests are welcome too:

```shell
git clone https://github.com/makstech/propresenter-tools
cd propresenter-tools
uv run pytest
uv run ruff check
```

## 🙏 Credits

The file format comes from [greyshirtguy/ProPresenter7-Proto](https://github.com/greyshirtguy/ProPresenter7-Proto), which made all of this possible.

This is an unofficial project, not affiliated with or supported by Renewed Vision. ProPresenter is their trademark.
