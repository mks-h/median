#!/usr/bin/env python3

import argparse
from dataclasses import dataclass
from typing import Callable, cast


@dataclass
class Args(argparse.Namespace):
    func: Callable[[Args], None]


def import_media(args: Args):
    print("hi")


def parse_args() -> Args:
    parser = argparse.ArgumentParser(
        description="A media library manager for Jellyfin")

    subparsers = parser.add_subparsers(required=True)

    import_parser = subparsers.add_parser(
        "import", help="Import media to a Jellyfin library")

    _ = import_parser.add_argument("path",
                                   help="Path to the media file or directory")

    _ = import_parser.add_argument("-l",
                                   "--library",
                                   help="Path to the Jellyfin library")

    _ = import_parser.add_argument("-t",
                                   "--library-type",
                                   help="The type of selected Jellyfin library")

    import_parser.set_defaults(func=import_media)

    return cast(Args, parser.parse_args())


def main():
    args = parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
