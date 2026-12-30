# propresenter-tools for AI agents

Turns lyrics into ProPresenter `.proBundle` files and checks existing ones.

## Make a song

1. Write the lyrics to a UTF-8 text file:

   ```text
   Title: Song name
   Arrangement Short: Verse 1, Chorus

   [Verse 1]
   First line of slide one
   Second line of slide one

   First line of slide two

   [Chorus]
   ...
   ```

   - `[Name]` starts a group, an empty line starts the next slide, a line with only `-` is an empty slide.
   - Write each group once. `[Chorus]` again without text is a repeat.
   - `Arrangement` lines are optional. Without them, repeats become an arrangement called `Default`.
   - Two short lines per slide read best. Don't invent or change lyrics: ask for the text if you don't have it.

2. Build and check it:

   ```shell
   uvx --from git+https://github.com/makstech/propresenter-tools propresenter-tools build song.txt
   ```

   Use the person's own `--style style.toml` and `--rules rules.toml` if they have them. `init` writes both files with every setting explained.

3. Fix every error. Tell the person about the warnings.

4. Give them the `.proBundle` to import into ProPresenter, and ask them to click through it.

If you can't run commands, give the person the text file and the command from step 2.

## Work with existing songs

- `propresenter-tools check FILE...` reads `.pro`, `.proBundle` and `.proPlaylist`. A playlist export can hold a whole library.
- `propresenter-tools text FILE... -o FOLDER` writes the lyrics as text files. Only the words, groups and arrangements are kept, not the look, media or timing.
- Never edit ProPresenter's database or library files. New files go in through an import.

## Python

`from propresenter_tools import Style, build, slide_action, text_box, video_action, audio_action`. Start from the scripts in `examples/`: text boxes, animations, backgrounds, timing. Pass media files to `build(media=[...])`, or the bundle won't contain them.

## Change this repo

- `uv run pytest`, `uv run ruff check` and `uv run ruff format` must pass.
- Keep it generic: personal preferences belong in a style or rules file, not in defaults.
- `src/propresenter_tools/schema/` is generated. Run `uv run tools/update_schema.py` instead of editing it.
- `reference.pro` is a real export that new slides are cloned from. Copy structure from real exports, don't guess it.
