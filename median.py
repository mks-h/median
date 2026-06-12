#!/usr/bin/env python3

import argparse
import errno
import os
from dataclasses import dataclass
import sys
from typing import Callable, Literal, cast


@dataclass
class Args(argparse.Namespace):
    func: Callable[[Args], None]


@dataclass
class ImportArgs(argparse.Namespace):
    library_type: Literal["movies", "shows"]
    library: str
    path: str


def validate_or_exit(args: ImportArgs) -> None:
    exit_code = 0

    if not os.path.isdir(args.library):
        print("The library path is not a directory", file=sys.stderr)
        exit_code = errno.EINVAL

    if not os.path.exists(args.path):
        print("The media path does not exist", file=sys.stderr)
        exit_code = errno.ENOENT

    if exit_code:
        exit(exit_code)


def import_movies(args: ImportArgs):
    print(args)


def import_media(args: ImportArgs):
    validate_or_exit(args)

    if args.library_type == "movies":
        import_movies(args)


def parse_args() -> Args:
    parser = argparse.ArgumentParser(
        description="A media library manager for Jellyfin")

    subparsers = parser.add_subparsers(required=True)

    import_parser = subparsers.add_parser(
        "import", help="Import media to a Jellyfin library")

    _ = import_parser.add_argument("library_type",
                                   choices=["movies", "shows"],
                                   help="the type of library used")

    _ = import_parser.add_argument("path",
                                   help="path to the media file or directory")

    _ = import_parser.add_argument("-l",
                                   "--library",
                                   required=True,
                                   help="path to the Jellyfin library")

    import_parser.set_defaults(func=import_media)

    return cast(Args, parser.parse_args())


def main():
    args = parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
