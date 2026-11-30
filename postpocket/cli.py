"""Command-line interface for postpocket."""

import argparse
import getpass
import platform
import sys
import warnings
from pathlib import Path

from . import __version__
from . import bundle, data_url, presets, verify


def _passphrase(prompt: str) -> str:
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            return getpass.getpass(prompt)
        except getpass.GetPassWarning as exc:
            raise ValueError("cannot hide passphrase input; use an interactive terminal") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="postpocket", description=__doc__)
    parser.add_argument("--version", action="version", version=f"postpocket {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Show environment information")
    pack = commands.add_parser("pack", help="Pack a file or folder into posts")
    pack.add_argument("file", type=Path)
    pack.add_argument("--output-dir", type=Path)
    pack.add_argument("--mode", choices=["thread", "data-url"], default="thread")
    pack.add_argument("--platform", choices=[*presets.PRESETS, "custom"],
                      help="Use a platform's character limit")
    pack.add_argument("--limit", type=int, help="Override the post character limit")
    pack.add_argument("--max-posts", type=int, help="Maximum thread posts including the intro (default: 30)")
    pack.add_argument("--dry-run", action="store_true", help="Report size without writing a bundle")
    pack.add_argument("--codec", choices=["gzip", "lzma"], default="gzip")
    pack.add_argument("--stdout", action="store_true", help="Write posts to stdout instead of posts.txt")
    pack.add_argument("--password", action="store_true", help="Prompt for a passphrase to encrypt the bundle")
    unpack = commands.add_parser("unpack", help="Rebuild a file from posts")
    unpack.add_argument("posts", type=Path)
    unpack.add_argument("-o", "--output", type=Path, required=True)
    unpack.add_argument("--password", action="store_true", help="Prompt for the bundle passphrase")
    check = commands.add_parser("verify", help="Check a thread and its optional manifest")
    check.add_argument("posts", type=Path)
    check.add_argument("--password", action="store_true", help="Prompt for the bundle passphrase")
    args = parser.parse_args(argv)

    if args.command == "doctor":
        print(f"Postpocket {__version__}: ready to help your bytes travel.")
        print(f"Python {platform.python_version()} on {platform.system()}")
        return 0

    try:
        if args.command == "pack" and args.mode == "data-url" and args.password:
            raise ValueError("data-url mode does not support encryption")
        password = None
        if args.password:
            password = _passphrase("Passphrase: ")
            if not password:
                raise ValueError("passphrase must not be empty")
            if args.command == "pack" and password != _passphrase("Confirm passphrase: "):
                raise ValueError("passphrases do not match")
        if args.command == "pack":
            if args.mode == "data-url":
                if (args.platform is not None or args.limit is not None or args.max_posts is not None
                        or args.output_dir is not None or args.codec != "gzip"):
                    raise ValueError("data-url mode does not support thread limits, output directories, or LZMA")
                url = data_url.create(args.file)
                print(f"Data URL: {len(url)} characters" if args.dry_run else url)
            else:
                limit = presets.resolve(args.platform, args.limit)
                max_posts = 30 if args.max_posts is None else args.max_posts
                bundle.pack(args.file, args.output_dir or Path("bundle"), limit=limit, max_posts=max_posts,
                            dry_run=args.dry_run, method=args.codec, stdout=args.stdout, password=password)
        elif args.command == "unpack":
            bundle.unpack(args.posts, args.output, password=password)
        else:
            errors, count, has_manifest = verify.inspect(args.posts, password=password)
            if errors:
                for error in errors:
                    print(f"postpocket: {error}", file=sys.stderr)
                return 1
            integrity = "SHA-256 verified" if has_manifest else "no manifest; SHA-256 not checked"
            print(f"OK: {count} chunks; {integrity}.")
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(1, f"postpocket: {exc}\n")
    except EOFError:
        parser.exit(1, "postpocket: could not read passphrase\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
