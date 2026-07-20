#!/usr/bin/env python3

import argparse
from enum import Enum
import errno
import os
from dataclasses import dataclass
from pathlib import Path
import re
from subprocess import run
from typing import Callable, Literal, TypeVar, cast
import logging

logger = logging.getLogger(__name__)


class Errors:
    __errors: list[int] = []

    def add(self, error: int | None, message: str | None):
        if not error:
            return None

        self.__errors.append(error)
        logger.error(message)

    def maybe_exit(self):
        if len(self.__errors) > 0:
            exit(self.__errors[-1])


@dataclass
class Args(argparse.Namespace):
    func: Callable[[Args], None]


@dataclass
class ImportCmd:
    library_type: Literal["movies", "shows"]
    library_path: Path
    content_paths: list[Path]
    use_symbolic: bool

    @staticmethod
    def from_args(args: argparse.Namespace) -> ImportCmd:
        return ImportCmd(
            library_type=args.library_type,  # pyright: ignore[reportAny]
            library_path=Path(args.library), # pyright: ignore[reportAny]
            content_paths= \
                list(map(Path, args.path)),  # pyright: ignore[reportAny]
            use_symbolic=args.symbolic       # pyright: ignore[reportAny]
        )

    def validate_paths_or_exit(self) -> None:
        err = Errors()

        err.add(path_exists(self.library_path, dir=True),
                "Library path %s is invalid" % self.library_path)

        for content_path in self.content_paths:
            err.add(path_exists(content_path),
                    "Content path %s doesn't exist" % content_path)

        err.maybe_exit()

    def unlink_movie(self, original_file: Path, movie_dir: Path):
        variants = [v for v in movie_dir.iterdir() if v.is_file()]

        links = filter(
            lambda v: v.is_symlink() and v.readlink().absolute() ==
            original_file or v.stat().st_ino == original_file.stat().st_ino,
            variants)

        for file in links:
            file.unlink()

    def link_movie(self, original_file: Path, movie_dir: Path,
                   movie_file: Path):
        library_path = self.library_path.absolute()
        movie_dir = library_path.joinpath(movie_dir)
        movie_file = movie_dir.joinpath(movie_file)
        original_file = original_file.absolute()

        movie_dir.mkdir(exist_ok=True)
        self.unlink_movie(original_file, movie_dir)

        if self.use_symbolic: movie_file.symlink_to(original_file)
        else: movie_file.hardlink_to(original_file)

    def import_movies(self):
        for path in self.content_paths:
            movie_data = MovieDataFromFilename.from_filename(path.name)
            movie_mediainfo = MovieDataFromMediainfo.from_path(path)
            logger.debug(movie_data)
            logger.debug(movie_mediainfo)

            movie_dir, movie_file = construct_import_paths(
                movie_data, movie_mediainfo)
            self.link_movie(path, movie_dir, movie_file)

    def run(self):
        if self.library_type == "movies":
            self.import_movies()


MovieQuality = Literal["BDRemux", "BDRip", "WEBDL", "WEBRip", "DVDRip"]
MovieCodec = Literal["HEVC", "AVC"]
MovieCodecs: list[MovieCodec] = ["HEVC", "AVC"]


class MovieScanType(Enum):
    Progressive = "p"
    Interlaced = "i"


@dataclass
class MovieDataFromMediainfo:
    codec: MovieCodec | None
    resolution: tuple[int, int]
    scan_type: MovieScanType | None

    @staticmethod
    def from_path(path: Path) -> MovieDataFromMediainfo | None:
        try:
            p = run([
                "mediainfo",\
            r"--Inform=Video;%Format%\n%Width%\n%Height%\n%ScanType%",
                path.absolute()
            ], capture_output=True, text=True)
        except:
            return None

        format, width, height, scan = str(p.stdout).splitlines()

        return MovieDataFromMediainfo(
            codec=format if format in MovieCodecs else None,
            resolution=(int(width), int(height)),
            scan_type=MovieScanType[scan] if scan else None)


@dataclass
class MovieDataFromFilename:
    filename: str
    basename: str
    extension: str
    title: str
    year: int | None = None
    resolution: str | None = None
    scan_type: MovieScanType | None = None
    quality: MovieQuality | None = None
    codec: MovieCodec | None = None
    tags: list[str] | None = None

    @staticmethod
    def from_filename(filename: str) -> MovieDataFromFilename:
        basename, ext = os.path.splitext(filename)

        def normalize(string: str) -> str:
            if not ' ' in string:
                if '.' in string:
                    return string.replace('.', ' ')
                elif '_' in string:
                    return string.replace('_', ' ')

            return string


        regex = \
    r"(?P<TITLE>.*?)[\s\.\_\-]?[\(]?(?P<YEAR>(?:18|19|20)\d{2})[\)]?[\s\.\_\-]?(?P<REST>.*)"

        m = re.match(str(regex), basename)
        if not m:
            return MovieDataFromFilename(filename,
                                         basename,
                                         ext,
                                         title=normalize(basename))

        title = m.group("TITLE")
        year = m.group("YEAR")
        rest = m.group("REST")

        title = normalize(title)

        res = None
        scan: MovieScanType | None = None
        res_m = re.search(r"(?P<RES>\d{3,4})(?P<SCAN>p|i)?", rest,
                          re.IGNORECASE)
        if res_m:
            rest = rest[:res_m.start()] + rest[res_m.end():]
            res = res_m.group("RES")
            scan_m = res_m.group("SCAN")
            scan = MovieScanType(scan_m) if scan_m else None

        T = TypeVar("T", bound=str)

        def regs(regs: list[tuple[T, str]]) -> str:
            return "|".join("(?P<%s>%s)" % pair for pair in regs)

        codec_regs: list[tuple[MovieCodec, str]] = [("HEVC", f"hevc|[hx]265"),
                                                    ("AVC", "h264")]
        codec = re.search(regs(codec_regs), rest, re.IGNORECASE)
        if codec:
            rest = rest[:codec.start()] + rest[codec.end():]
            codec = cast(MovieCodec, codec.lastgroup)

        sep = r"[\s\-_\.]?"
        qual_regs: list[tuple[MovieQuality,
                              str]] = [("BDRemux", f"bd{sep}remux"),
                                       ("BDRip", f"bd{sep}rip"),
                                       ("WEBDL", f"web{sep}dl"),
                                       ("WEBRip", f"web{sep}rip"),
                                       ("DVDRip", f"dvd{sep}rip")]
        qual = re.search(regs(qual_regs), rest, re.IGNORECASE)
        if qual:
            rest = rest[:qual.start()] + rest[qual.end():]
            qual = cast(MovieQuality, qual.lastgroup)

        tags = list(re.finditer(r"\[(.*?)\]", rest))
        offset = 0
        for tag in tags:
            rest = rest[:tag.start() - offset] + rest[tag.end() - offset:]
            offset = tag.end() - tag.start()

        tags = list(map(lambda v: v.group(1), tags))

        return MovieDataFromFilename(filename=filename,
                                     basename=basename,
                                     extension=ext,
                                     title=title,
                                     year=int(year) if year else None,
                                     resolution=res,
                                     scan_type=scan,
                                     quality=qual,
                                     codec=codec,
                                     tags=tags if tags else None)


def construct_import_paths(
        filename: MovieDataFromFilename,
        mediainfo: MovieDataFromMediainfo | None) -> tuple[Path, Path]:

    movie_dir = filename.title

    if filename.year:
        movie_dir += " (%s)" % filename.year

    movie_attrs: list[str] = []

    qual = filename.quality
    if qual: movie_attrs.append(qual)

    scan_type = mediainfo.scan_type if mediainfo else filename.scan_type
    codec = mediainfo.codec if mediainfo else filename.codec
    if not scan_type and codec == "HEVC":
        scan_type = MovieScanType.Progressive

    res = str(mediainfo.resolution[1]) if mediainfo else filename.resolution
    if res and scan_type: res += scan_type.value
    if res: movie_attrs.append(res)

    movie_file = \
        movie_dir + " - " + " ".join(movie_attrs) + filename.extension

    return (Path(movie_dir), Path(movie_file))


def path_exists(path: Path, dir: bool = False) -> int | None:
    if not path.exists():
        return errno.ENOENT

    if dir and not path.is_dir():
        return errno.ENOTDIR


def import_cmd(args: argparse.Namespace):
    cmd = ImportCmd.from_args(args)
    cmd.validate_paths_or_exit()
    cmd.run()


def harden_cmd(args: argparse.Namespace):
    library = Path(args.library)  # pyright: ignore[reportAny]
    err = Errors()
    err.add(path_exists(library), "Library path %s is invalid" % library)
    err.maybe_exit()

    for path in library.rglob("*"):
        if path.is_symlink() and path.is_file():
            link = path.readlink()
            path.unlink()
            path.hardlink_to(link)


def parse_args() -> Args:
    parser = argparse.ArgumentParser(
        description="A media library manager for Jellyfin")

    subparsers = parser.add_subparsers(required=True)

    import_parser = subparsers.add_parser(
        "import", help="import media to a Jellyfin library")

    _ = import_parser.add_argument("library_type",
                                   choices=["movies", "shows"],
                                   help="the type of library used")

    _ = import_parser.add_argument("path", nargs="*",                          \
            help="path to the media file or directory")

    _ = import_parser.add_argument("-s", "--symbolic", action="store_true",    \
            help="make symbolic links instead of hard links")

    _ = import_parser.add_argument("-l", "--library", required=True,           \
            help="path to the Jellyfin library")

    import_parser.set_defaults(func=import_cmd)

    harden_parser = subparsers.add_parser(
        "harden",
        help="irreversibly turn symlinks in a Jellyfin library into hardlinks")

    _ = harden_parser.add_argument("library",
                                   help="path to the Jellyfin library")

    harden_parser.set_defaults(func=harden_cmd)

    return cast(Args, parser.parse_args())


def main():
    logging.basicConfig(level=logging.DEBUG)
    args = parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
