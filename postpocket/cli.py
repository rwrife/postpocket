"""Command-line interface for postpocket."""

import argparse
import platform

from . import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="postpocket", description=__doc__)
    parser.add_argument("--version", action="version", version=f"postpocket {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Show environment information")
    commands.add_parser("pack", help="Pack a file into posts (coming soon)")
    commands.add_parser("unpack", help="Rebuild a file from posts (coming soon)")
    args = parser.parse_args(argv)

    if args.command == "doctor":
        print(f"Postpocket {__version__}: ready to help your bytes travel.")
        print(f"Python {platform.python_version()} on {platform.system()}")
        return 0

    parser.error(f"{args.command} is not implemented yet")


if __name__ == "__main__":
    raise SystemExit(main())
