#!/usr/bin/env python3
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, replace as dc_replace
from itertools import permutations, product
from pathlib import Path
from typing import TypeVar, override
import unittest
from median import MovieDataFromFilename, MovieQuality, MovieScanType

titles = ["Fake Movie Title", "Title"]
years = [1870, 1990, 2020]
qualities: list[MovieQuality] = ["BDRemux", "BDRip", "DVDRip", "WEBRip"]
resolutions = ["720", "1080", "2160"]
resolution_scans = list(MovieScanType)
extensions = [".mkv", ".avi"]
random_words = ["DTS-HD MA 5.1", "RANDOM"]
tags = ["Director's Cut", "Extended"]


@dataclass
class QualityOpt():
    content: MovieQuality


@dataclass
class ResolutionOpt():
    content: str
    resolution: str
    scan: MovieScanType | None


@dataclass
class RandomWordsOpt():
    content: str


@dataclass
class TagsOpt():
    content: str
    tags: list[str]


def map_to_moviedata(
    filename: str, title: str, year: int,
    opts: Iterable[QualityOpt | ResolutionOpt | RandomWordsOpt | TagsOpt]
) -> MovieDataFromFilename:
    quality = None
    resolution = None
    scan = None
    tags = None

    for opt in opts:
        match opt:
            case QualityOpt(content=v):
                quality = v
            case ResolutionOpt(_, res, scan):
                resolution = res
                scan = scan
            case RandomWordsOpt():
                pass
            case TagsOpt(_, v):
                tags = v

    return MovieDataFromFilename(filename,
                                 basename=Path(filename).stem,
                                 extension=Path(filename).suffix,
                                 title=title,
                                 year=year,
                                 quality=quality,
                                 resolution=resolution,
                                 scan_type=scan,
                                 tags=tags)


CT = TypeVar("CT")
NT = TypeVar("NT")


def every_combination_of(options: list[CT]) -> Iterable[Iterable[CT]]:
    return [                                                                   \
        v
        for i in range(0, len(options))
        for v in permutations(options, i + 1)
    ]


def every_number_of(options: Iterable[Iterable[NT]]) -> Iterable[Iterable[NT]]:
    return list(product(*options))


def replace_filename_separator(
        filename: str, moviedata: MovieDataFromFilename,
        separator: str) -> tuple[str, MovieDataFromFilename]:
    new = filename.replace(" ", separator)
    tags = [v.replace(" ", separator)
            for v in moviedata.tags] if moviedata.tags else None

    return new, dc_replace(moviedata,
                           filename=new,
                           basename=Path(new).stem,
                           tags=tags)


def generate_tests() -> list[tuple[str, MovieDataFromFilename]]:
    random_opts = [
        RandomWordsOpt(" ".join(v)) for v in every_combination_of(random_words)
    ]
    tag_opts = [
        TagsOpt(" ".join("[%s]" % tag for tag in v), list(v))
        for v in every_combination_of(tags)
    ]

    resolution_opts: list[ResolutionOpt] = [ \
        ResolutionOpt(v + s.value, v, s)
        for v in resolutions
        for s in resolution_scans
    ]
    resolution_opts.extend([ResolutionOpt(v, v, None) for v in resolutions])

    year_opts = [ \
        (v, [str(v), "(%s)" % v])
        for v in years
    ]

    cases_title: list[tuple[str, MovieDataFromFilename]] = [                   \
        (filename := f"{title}" + ext,
         MovieDataFromFilename(filename,
                               basename=Path(filename).stem,
                               extension=Path(filename).suffix,
                               title=title))
        for title in titles
        for ext in extensions
    ]

    cases_title_year: list[tuple[str, MovieDataFromFilename]] = [              \
        (filename := f"{title} {year}" + ext,
         MovieDataFromFilename(filename,
                               basename=Path(filename).stem,
                               extension=Path(filename).suffix,
                               title=title,
                               year=_year))
        for title in titles
        for _year, years in year_opts
        for year in years
        for ext in extensions
    ]

    optionals = [
        map(QualityOpt, qualities), resolution_opts, random_opts, tag_opts
    ]
    test_cases: list[tuple[str, MovieDataFromFilename]] = [                    \
        (filename :=
            f"{title} {year} " + " ".join([opt.content for opt in opts]) + ext,
            map_to_moviedata(filename, title=title, year=_year, opts=opts))
        for title in titles
        for _year, years in year_opts
        for year in years
        for ext in extensions
        for p in every_combination_of(optionals)
        for opts in every_number_of(p)
    ]

    test_cases.extend(cases_title_year)

    test_cases.extend([                                                        \
        replace_filename_separator(filename, moviedata, s)
        for filename, moviedata in test_cases
        for s in [".", "_"]
    ])

    test_cases.extend(cases_title)

    return test_cases


class TestFilenameGeneration(unittest.TestCase):

    def test_generates_only_unique_filenames(self):
        tests = generate_tests()
        actual = len(tests)
        expected = len(set(map(lambda v: v[0], tests)))
        counts = Counter(map(lambda v: v[0], tests))
        duplicates = [v for v, count in counts.items() if count > 1]
        for duplicate in duplicates:
            print(duplicate)

        self.assertEqual(actual, expected)


class TestFilenameParsing(unittest.TestCase):
    maxDiff: int | None = None

    def test_generated_tests(self):
        for filename, expected in generate_tests():
            with self.subTest(filename=filename, expected=expected):
                actual = MovieDataFromFilename.from_filename(filename)
                self.assertEqual(actual.__dict__, expected.__dict__)


class NumbersTestResult(unittest.TextTestResult):
    testsRun: int

    @override
    def addSubTest(self, test: unittest.TestCase, subtest: unittest.TestCase,
                   err):  # pyright: ignore[reportMissingParameterType]
        super(NumbersTestResult, self).addSubTest(test, subtest, err)
        self.testsRun += 1


if __name__ == "__main__":
    _ = unittest.main(testRunner=unittest.TextTestRunner(
        resultclass=NumbersTestResult))  # pyright: ignore[reportArgumentType]
