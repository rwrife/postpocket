"""Command-line interface for postpocket."""

import argparse
import platform
from pathlib import Path

from . import __version__
from . import bundle


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="postpocket", description=__doc__)
    parser.add_argument("--version", action="version", version=f"postpocket {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Show environment information")
    pack = commands.add_parser("pack", help="Pack a file into posts")
    pack.add_argument("file", type=Path)
    pack.add_argument("--output-dir", type=Path, default=Path("bundle"))
    unpack = commands.add_parser("unpack", help="Rebuild a file from posts")
    unpack.add_argument("posts", type=Path)
    unpack.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args(argv)

    if args.command == "doctor":
        print(f"Postpocket {__version__}: ready to help your bytes travel.")
        print(f"Python {platform.python_version()} on {platform.system()}")
        return 0

    try:
        if args.command == "pack":
            bundle.pack(args.file, args.output_dir)
        else:
            bundle.unpack(args.posts, args.output)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(1, f"postpocket: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
