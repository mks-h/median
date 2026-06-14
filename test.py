#!/usr/bin/env python3
from dataclasses import dataclass
from itertools import permutations, product
from pathlib import Path
import unittest
from median import MovieDataFromFilename, MovieQuality

titles = ["Fake Movie Title", "Title"]
years = [1870, 1990, 2020]
qualities: list[MovieQuality] = ["BDRemux", "BDRip", "DVDRip", "WEBRip"]
resolutions = ["720", "1080", "2160"]
resolution_scans = ["p", "i"]
extensions = [".mkv", ".avi", ".mp4"]
random_words = ["DTS-HD MA 5.1", "[TAG]", "[WEIRD TAGS]"]


@dataclass
class QualityOpt():
    content: MovieQuality


@dataclass
class ResolutionOpt():
    content: str


@dataclass
class RandomWordsOpt():
    content: str


def generate_tests() -> list[tuple[str, MovieDataFromFilename]]:
    random_opts = [                                                            \
        RandomWordsOpt(" ".join(v))
        for i in range(0, len(random_words))
        for v in permutations(random_words, i + 1)
    ]

    resolution_opts: list[ResolutionOpt] = [ \
        ResolutionOpt(v + s)
        for v in resolutions
        for s in resolution_scans
    ]
    resolution_opts.extend([ResolutionOpt(v) for v in resolutions])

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

    def map_to_moviedata(
        filename: str, title: str, year: int,
        opts: tuple[QualityOpt | ResolutionOpt | RandomWordsOpt, ...]
    ) -> MovieDataFromFilename:
        quality = None
        resolution = None

        for opt in opts:
            match opt:
                case QualityOpt(content=v):
                    quality = v
                case ResolutionOpt(content=v):
                    resolution = v
                case RandomWordsOpt():
                    pass

        return MovieDataFromFilename(filename,
                                     basename=Path(filename).stem,
                                     extension=Path(filename).suffix,
                                     title=title,
                                     year=year,
                                     quality=quality,
                                     resolution=resolution)

    optionals = [map(QualityOpt, qualities), resolution_opts, random_opts]
    test_cases: list[tuple[str, MovieDataFromFilename]] = [                    \
        (filename :=
            f"{title} {year} " + " ".join([opt.content for opt in opts]) + ext,
            map_to_moviedata(filename, title=title, year=_year, opts=opts))
        for title in titles
        for _year, years in year_opts
        for year in years
        for ext in extensions
        for i in range(0, len(optionals))
        for p in permutations(optionals, i + 1)
        for opts in product(*p)
    ]

    test_cases.extend(cases_title)
    test_cases.extend(cases_title_year)

    return test_cases


class TestFilenameParsing(unittest.TestCase):
    maxDiff: int | None = None

    def test_generated_tests(self):
        i = 0
        for filename, expected in generate_tests():
            i += 1
            with self.subTest(filename=filename, expected=expected):
                actual = MovieDataFromFilename.from_filename(filename)
                self.assertEqual(actual, expected)

        print("TOTAL", i)


if __name__ == "__main__":
    _ = unittest.main()
