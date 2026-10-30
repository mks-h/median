#!/usr/bin/env python3
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field, fields, replace as dc_replace
from itertools import combinations, permutations, product
from os.path import splitext
from pathlib import Path
from typing import TypeVar, override
import unittest
from median import MovieDataFromFilename, MovieQuality, MovieScanType

TITLES = ["Fake Movie Title", "Title"]
YEARS = [1870, 1990, 2020]
QUALITIES: list[MovieQuality] = ["BDRemux", "BDRip", "DVDRip", "WEBRip"]
RESOLUTIONS = ["720", "1080", "2160"]
RESOLUTION_SCANS = list(MovieScanType)
EXTENTIONS = [".mkv", ".avi"]
RANDOM_WORDS = ["DTS-HD MA 5.1", "RANDOM"]
TAGS = ["Director's Cut", "Extended"]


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
    return permutations(options)


def every_number_of(options: Iterable[Iterable[NT]]) -> Iterable[Iterable[NT]]:
    options = list(options)
    return [
        values for count in range(1,
                                  len(options) + 1)
        for groups in combinations(options, count)
        for values in product(*groups)
    ]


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


@dataclass
class MovieDataFromFilenameTest(MovieDataFromFilename):
    filename: str = field(init=False, hash=False)
    basename: str = field(init=False, hash=False)
    test_words: list[str] = field(default_factory=list)

    @override
    def __hash__(self):
        return hash(
            tuple(
                tuple(value)  # pyright: ignore[reportUnknownArgumentType]
                if isinstance(value, list) else value for field in fields(self)
                if field.hash is not False
                for value  # pyright: ignore[reportAny]
                in [getattr(self, field.name)]))


def base_test_data(titles: list[str], years: list[int], words: list[str],
                   tags: list[str], qualities: list[MovieQuality],
                   resolutions: list[str],
                   resolution_scans: list[MovieScanType],
                   exts: list[str]) -> list[MovieDataFromFilenameTest]:

    d_titles = [
        MovieDataFromFilenameTest(extension=ext, title=title)
        for title in titles for ext in exts
    ]

    d_years = [dc_replace(v, year=year) for v in d_titles for year in years]

    d_qualities = [
        dc_replace(v, quality=q) for v in d_titles for q in qualities
    ]
    d_qualities_years = [
        dc_replace(v, quality=q) for v in d_years for q in qualities
    ]

    resolution_opts = [(resolution, scan) for resolution in resolutions
                       for scan in [None, *resolution_scans]]
    d_resolutions_years = [
        dc_replace(v, resolution=resolution, scan_type=scan) for v in d_years
        for resolution, scan in resolution_opts
    ]
    d_qualities_years_resolutions = [
        dc_replace(v, resolution=resolution, scan_type=scan)
        for v in d_qualities_years for resolution, scan in resolution_opts
    ]

    resolution_opts = [(resolution, scan) for resolution in resolutions
                       for scan in [None, *resolution_scans]]

    tag_opts = every_number_of([tags])

    d_tags = [
        dc_replace(data, tags=list(tags)) for data in d_titles
        for tags in tag_opts
    ]
    d_tags_years = [
        dc_replace(data, tags=list(tags)) for data in d_years
        for tags in tag_opts
    ]
    d_tags_years_resolutions = [
        dc_replace(data, resolution=resolution, scan_type=scan)
        for data in d_tags_years for resolution, scan in resolution_opts
    ]
    d_tags_qualities = [
        dc_replace(data, tags=list(tags)) for data in d_qualities
        for tags in tag_opts
    ]
    d_tags_years_qualities = [
        dc_replace(data, tags=list(tags)) for data in d_qualities_years
        for tags in tag_opts
    ]
    d_tags_years_qualities_resolutions = [
        dc_replace(data, resolution=resolution, scan_type=scan)
        for data in d_tags_years_qualities
        for resolution, scan in resolution_opts
    ]

    word_opts = every_number_of([words])

    d_words_years = [
        dc_replace(data, test_words=list(words)) for data in d_years
        for words in word_opts
    ]
    d_words_years_resolutions = [
        dc_replace(data, resolution=resolution, scan_type=scan)
        for data in d_words_years for resolution, scan in resolution_opts
    ]
    d_words_years_qualities = [
        dc_replace(data, test_words=list(words)) for data in d_qualities_years
        for words in word_opts
    ]
    d_words_years_qualities_resolutions = [
        dc_replace(data, resolution=resolution, scan_type=scan)
        for data in d_words_years_qualities
        for resolution, scan in resolution_opts
    ]
    d_words_tags_years = [
        dc_replace(data, test_words=list(words)) for data in d_tags_years
        for words in word_opts
    ]
    d_words_tags_years_resolutions = [
        dc_replace(data, resolution=resolution, scan_type=scan)
        for data in d_words_tags_years for resolution, scan in resolution_opts
    ]
    d_words_tags_years_qualities = [
        dc_replace(data, test_words=list(words))
        for data in d_tags_years_qualities for words in word_opts
    ]
    d_words_tags_years_qualities_resolutions = [
        dc_replace(data, resolution=resolution, scan_type=scan)
        for data in d_words_tags_years_qualities
        for resolution, scan in resolution_opts
    ]

    res: list[MovieDataFromFilenameTest] = []
    res.extend(d_titles)
    res.extend(d_years)
    res.extend(d_qualities)
    res.extend(d_qualities_years)
    res.extend(d_resolutions_years)
    res.extend(d_qualities_years_resolutions)
    res.extend(d_tags)
    res.extend(d_tags_qualities)
    res.extend(d_tags_years)
    res.extend(d_tags_years_resolutions)
    res.extend(d_tags_years_qualities)
    res.extend(d_tags_years_qualities_resolutions)
    res.extend(d_words_years)
    res.extend(d_words_years_resolutions)
    res.extend(d_words_years_qualities)
    res.extend(d_words_years_qualities_resolutions)
    res.extend(d_words_tags_years)
    res.extend(d_words_tags_years_resolutions)
    res.extend(d_words_tags_years_qualities)
    res.extend(d_words_tags_years_qualities_resolutions)
    return res


def test_cases_of(data: MovieDataFromFilenameTest) -> list[str]:
    base = data.title
    cases: list[str] = []
    year_bases: list[str] = []

    if data.year:
        year_bases = [
            f"{data.title} {data.year}", f"{data.title} ({data.year})"
        ]

    tags = list(map(lambda v: "[" + v + "]", data.tags)) if data.tags else []
    qualities: list[str] = []
    if data.quality:
        qualities.append(data.quality)
        qualities.append(data.quality.lower())
        qualities.append(data.quality.upper())
    resolutions: list[str] = []
    if data.resolution:
        if data.scan_type:
            resolutions.append(data.resolution + data.scan_type.value)
        else:
            resolutions.append(data.resolution)
    options = [*data.test_words, *tags, *qualities, *resolutions]
    salad = list(every_combination_of(options)) if options else []

    if len(salad) > 0:
        if len(year_bases) > 0:
            cases.extend([
                v + " " + " ".join(words) for v in year_bases for words in salad
            ])
        else:
            cases.extend([base + " " + " ".join(words) for words in salad])
    elif len(year_bases) > 0:
        cases.extend(year_bases)
    else:
        cases.append(base)

    cases = [case + data.extension for case in cases]
    res: list[str] = [*cases]
    res.extend(
        [v.replace(" ", p) for v in cases if " " in v for p in [".", "_"]])

    return res


def test_data():
    return base_test_data(titles=TITLES,
                          years=YEARS,
                          words=RANDOM_WORDS,
                          tags=TAGS,
                          qualities=QUALITIES,
                          resolutions=RESOLUTIONS,
                          resolution_scans=RESOLUTION_SCANS,
                          exts=EXTENTIONS)


def new_tests() -> list[tuple[MovieDataFromFilenameTest, list[str]]]:
    return [(v, test_cases_of(v)) for v in test_data()]


def generate_tests() -> list[tuple[str, MovieDataFromFilename]]:
    random_opts = [
        RandomWordsOpt(" ".join(order))
        for selected in every_number_of([[word] for word in RANDOM_WORDS])
        for order in every_combination_of(list(selected))
    ]
    tag_opts = [
        TagsOpt(" ".join("[%s]" % tag for tag in order), list(order))
        for selected in every_number_of([[tag] for tag in TAGS])
        for order in every_combination_of(list(selected))
    ]

    resolution_opts: list[ResolutionOpt] = [ \
        ResolutionOpt(v + s.value, v, s)
        for v in RESOLUTIONS
        for s in RESOLUTION_SCANS
    ]
    resolution_opts.extend([ResolutionOpt(v, v, None) for v in RESOLUTIONS])

    year_opts = [ \
        (v, [str(v), "(%s)" % v])
        for v in YEARS
    ]

    cases_title: list[tuple[str, MovieDataFromFilename]] = [                   \
        (filename := f"{title}" + ext,
         MovieDataFromFilename(filename,
                               basename=Path(filename).stem,
                               extension=Path(filename).suffix,
                               title=title))
        for title in TITLES
        for ext in EXTENTIONS
    ]

    cases_title_year: list[tuple[str, MovieDataFromFilename]] = [              \
        (filename := f"{title} {year}" + ext,
         MovieDataFromFilename(filename,
                               basename=Path(filename).stem,
                               extension=Path(filename).suffix,
                               title=title,
                               year=_year))
        for title in TITLES
        for _year, years in year_opts
        for year in years
        for ext in EXTENTIONS
    ]

    optionals = [
        map(QualityOpt, QUALITIES), resolution_opts, random_opts, tag_opts
    ]
    test_cases: list[tuple[str, MovieDataFromFilename]] = [                    \
        (filename :=
            f"{title} {year} " + " ".join([opt.content for opt in opts]) + ext,
            map_to_moviedata(filename, title=title, year=_year, opts=opts))
        for title in TITLES
        for _year, years in year_opts
        for year in years
        for ext in EXTENTIONS
        for selected in every_number_of(optionals)
        for opts in every_combination_of(list(selected))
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

    def test_hash_hack_denies(self):
        one = hash(
            MovieDataFromFilenameTest(title="Title",
                                      extension="ext",
                                      codec=None,
                                      quality=None,
                                      resolution=None,
                                      scan_type=None,
                                      tags=["test", "yep"]))

        two = hash(
            MovieDataFromFilenameTest(title="Title",
                                      extension="ext",
                                      codec=None,
                                      quality=None,
                                      resolution=None,
                                      scan_type=None,
                                      tags=["test", "nope"]))

        self.assertNotEqual(one, two)

    def test_hash_hack_agrees(self):
        one = hash(
            MovieDataFromFilenameTest(title="Title",
                                      extension="ext",
                                      codec=None,
                                      quality=None,
                                      resolution=None,
                                      scan_type=None,
                                      tags=["test", "yep"]))

        two = hash(
            MovieDataFromFilenameTest(title="Title",
                                      extension="ext",
                                      codec=None,
                                      quality=None,
                                      resolution=None,
                                      scan_type=None,
                                      tags=["test", "yep"]))

        self.assertEqual(one, two)

    def test_generates_only_unique_data(self):
        tests = test_data()
        actual = len(tests)
        expected = len(set(tests))
        counts = Counter(tests)
        duplicates = [v for v, count in counts.items() if count > 1]

        for duplicate in duplicates:
            print(duplicate)

        self.assertEqual(actual, expected)

    def test_new_generates_only_unique_filenames(self):
        tests = new_tests()
        strings = [s for _, strings in tests for s in strings]
        actual = len(strings)
        expected = len(set(strings))
        counts = Counter(strings)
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

    def test_new_generated_tests(self):
        for data, filenames in new_tests():
            for filename in filenames:
                with self.subTest(filename=filename, expected=data):
                    basename, _ = splitext(filename)
                    actual = MovieDataFromFilename.from_filename(filename)

                    data.__dict__.pop("test_words")
                    expected = MovieDataFromFilename(
                        filename=filename, basename=basename,
                        **data.__dict__)  # pyright: ignore[reportAny]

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
