"""Command line: propresenter-tools build | check | text | init"""

import argparse
import re
import sys
from pathlib import Path

from .bundle import build
from .checker import DEFAULT_RULES, check, load_rules
from .files import load
from .songtext import dump, parse
from .style import Style

TEMPLATES = {'style.toml': Path(__file__).with_name('style.toml'), 'rules.toml': DEFAULT_RULES}


def file_name(title):
    return re.sub(r'[<>:"/\\|?*]', ' ', title).strip() or 'Untitled'


def show(name, problems):
    print(f'{"FAIL" if any(p.is_error for p in problems) else "OK  "} {name}')
    for p in sorted(problems, key=lambda p: not p.is_error):
        print(f'   {"error" if p.is_error else "warning"}: {p.message} [{p.rule}]')


def run_build(args):
    style, rules, ok = Style.load(args.style) if args.style else Style(), load_rules(args.rules), True
    args.out.mkdir(parents=True, exist_ok=True)
    for path in args.files:
        try:
            song = parse(path.read_text('utf-8'))
        except ValueError as e:
            raise ValueError(f'{path}: {e}') from None
        groups = [(name, [style.slide(t) for t in texts]) for name, texts in song.groups]
        out = build(file_name(song.title or path.stem), groups, song.arrangements, args.out, colors=style.group_colors)
        for name, problems in check(out, rules).items():
            show(name, problems)
            ok &= not any(p.is_error for p in problems)
        print(f'   {out}')
    return ok


def run_check(args):
    rules = load_rules(args.rules)
    results = [r for path in args.files for r in check(path, rules).items()]
    failed = sum(any(p.is_error for p in problems) for _, problems in results)
    for name, problems in results:
        show(name, problems)
    if len(results) > 1:
        print(f'\n{len(results)} presentations, {failed} with errors')
    return not failed


def run_text(args):
    songs = [song for path in args.files for song in load(path)]
    for song in songs:
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            out = args.out / f'{file_name(song.name)}.txt'
            out.write_text(dump(song), 'utf-8')
            print(out)
        else:
            print(dump(song))
    return True


def run_init(args):
    for name, template in TEMPLATES.items():
        target = args.folder / name
        if target.exists():
            print(f'{target} exists, not changed')
        else:
            target.write_text(template.read_text('utf-8'), 'utf-8')
            print(target)
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(prog='propresenter-tools', description='Build and check ProPresenter presentations.')
    commands = parser.add_subparsers(required=True, metavar='command')

    def command(name, run, summary):
        c = commands.add_parser(name, help=summary, description=summary)
        c.set_defaults(run=run)
        return c

    c = command('build', run_build, 'Turn text files with lyrics into .proBundle files, and check them.')
    c.add_argument('files', nargs='+', type=Path)
    c.add_argument('--style', type=Path, help='your style.toml')
    c.add_argument('--rules', type=Path, default=DEFAULT_RULES, help='your rules.toml')
    c.add_argument('-o', '--out', type=Path, default=Path(), help='output folder')
    c = command('check', run_check, 'Check .pro, .proBundle or .proPlaylist files against rules.')
    c.add_argument('files', nargs='+', type=Path)
    c.add_argument('--rules', type=Path, default=DEFAULT_RULES, help='your rules.toml')
    c = command('text', run_text, 'Get the lyrics out of .pro, .proBundle or .proPlaylist files.')
    c.add_argument('files', nargs='+', type=Path)
    c.add_argument('-o', '--out', type=Path, help='write one text file per presentation to this folder')
    c = command('init', run_init, 'Write a style.toml and a rules.toml to start from.')
    c.add_argument('folder', nargs='?', type=Path, default=Path())
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(errors='replace')
    try:
        return 0 if args.run(args) else 1
    except (OSError, ValueError) as e:
        print(f'error: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
