"""The lines that the data providers' terms require on every product (Nogat DEV §20).

Oceanolog computes with the sea's in situ observations that Obserwator serves, the
Copernicus Marine Service's Baltic product, whose licence binds every product derived
from them: a result carries the line CM verbatim (DEV-20.14), and an SVG file carries it
under its drawing. Oceanolog processes every input it computes with, so a product of a
provider that has a processed text carries it too.

:class:`Attribution` turns the lines found in an input into the product's lines in the
order of DEV-20.4: S and P of IMGW-PIB, C and CP of ČHMÚ, CM of Copernicus Marine (a
sea level or a temperature of those services may come with Obserwator's exports too).
It recognises the lines it knows (a final full stop and the surrounding blanks ignored;
a ČHMÚ processed line by its beginning, DEV-20.4) and carries any other line verbatim,
after the known ones, so no producer's line is ever dropped. The terms lines are kept
verbatim, each once, in the order first met.

The tool declares :meth:`Attribution.from_lines` as its ``attribution``
(:attr:`szkarpawa.Tool.attribution`): Szkarpawa collects the lines of a run with it,
the readers of input files and the operations :func:`szkarpawa.cite` the lines they
meet, and the envelope gets the fields ``attribution`` and ``terms_notice``. The module
is a leaf (standard library and Szkarpawa's protocol).

Examples
--------
>>> found = Attribution.from_lines([COPERNICUS_MARINE + "."])
>>> found.lines == (COPERNICUS_MARINE,)
True
>>> Attribution.from_lines([IMGW_SOURCE]).lines == (IMGW_SOURCE, IMGW_PROCESSED)
True
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Final

from szkarpawa import AttributionLike

__all__ = [
    "CHMU_PROCESSED",
    "CHMU_SOURCE",
    "COPERNICUS_MARINE",
    "IMGW_PROCESSED",
    "IMGW_SOURCE",
    "Attribution",
]

_IMGW: Final = "Instytut Meteorologii i Gospodarki Wodnej – Państwowy Instytut Badawczy"
_IMGW_GENITIVE: Final = (
    "Instytutu Meteorologii i Gospodarki Wodnej – Państwowego Instytutu Badawczego"
)

IMGW_SOURCE: Final = f"Źródłem pochodzenia danych jest {_IMGW}"
"""S: the source of IMGW-PIB's data (DEV §20, order 1)."""
IMGW_PROCESSED: Final = f"Dane {_IMGW_GENITIVE} zostały przetworzone"
"""P: IMGW-PIB's data were processed."""
CHMU_SOURCE: Final = (
    "Źródło danych: Český hydrometeorologický ústav (ČHMÚ), https://opendata.chmi.cz, "
    "licencja CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)"
)
"""C: the source of ČHMÚ's open data (DEV §20, order 4)."""
CHMU_PROCESSED: Final = "Dane ČHMÚ zostały przetworzone"
"""CP: ČHMÚ's data were processed."""
COPERNICUS_MARINE: Final = (
    "Generated using E.U. Copernicus Marine Service Information; "
    "https://doi.org/10.48670/moi-00032"
)
"""CM: the credit of the Copernicus Marine Service licence's 2.4(a) for a product
derived from the Baltic Sea's in situ observations (DEV-20.14, order 9); it says itself
that the data were processed."""

# The known lines in the order of DEV-20.4: (text, processed text or None).
_KNOWN: Final[tuple[tuple[str, str | None], ...]] = (
    (IMGW_SOURCE, IMGW_PROCESSED),
    (CHMU_SOURCE, CHMU_PROCESSED),
    (COPERNICUS_MARINE, None),
)


def _split(items: Iterable[object]) -> Iterator[str]:
    """Yield every non-empty line of ``items``; a string may hold several lines."""
    for item in items:
        if not isinstance(item, str):
            continue
        for line in item.splitlines():
            if line.strip():
                yield line.strip()


def _key(line: str) -> str:
    """Return a line as it is compared: blanks around it and a final full stop off."""
    return line.strip().removesuffix(".").strip()


def _known(line: str) -> tuple[int, bool] | None:
    """Return the index of a known line in :data:`_KNOWN` and if it is processed."""
    key = _key(line)
    for index, (text, processed) in enumerate(_KNOWN):
        if key == text:
            return index, False
        if processed is not None and (
            key == processed or (index == 1 and key.startswith(processed + " ("))
        ):
            return index, True
    return None


@dataclass(frozen=True)
class Attribution:
    """The provider lines of a product of Oceanolog, ordered by DEV-20.4.

    Attributes
    ----------
    lines : tuple of str
        The attribution lines: the known providers' texts in the order of the table
        of provider lines, each before its processed text, then any other line
        verbatim in the order first met.
    terms_notice : tuple of str
        The terms lines, verbatim, each once, in the order first met.
    """

    lines: tuple[str, ...] = ()
    terms_notice: tuple[str, ...] = ()

    @classmethod
    def from_lines(
        cls, lines: Iterable[object] = (), terms: Iterable[object] = ()
    ) -> Attribution:
        """Build the lines of a product from the lines an input carries.

        Parameters
        ----------
        lines : iterable
            Attribution lines; a string may hold several, one per text line; other
            items are skipped.
        terms : iterable
            Terms lines, in the same form.

        Returns
        -------
        Attribution
            A known provider's text and its processed text (Oceanolog processes every
            input) in the order of DEV-20.4, then the unknown lines verbatim.
        """
        found: set[int] = set()
        other: list[str] = []
        for line in _split(lines):
            known = _known(line)
            if known is None:
                other.append(line)
            else:
                found.add(known[0])
        ordered: list[str] = []
        for index, (text, processed) in enumerate(_KNOWN):
            if index in found:
                ordered.append(text)
                if processed is not None:
                    ordered.append(processed)
        merged = tuple(dict.fromkeys([*ordered, *other]))
        return cls(merged, tuple(dict.fromkeys(_split(terms))))

    def __or__(self, other: AttributionLike, /) -> Attribution:
        """Return the lines of both products, each once, ordered again."""
        return Attribution.from_lines(
            [*self.lines, *other.lines], [*self.terms_notice, *other.terms_notice]
        )

    def __bool__(self) -> bool:
        """Return ``True`` when there is any line."""
        return bool(self.lines or self.terms_notice)

    def footer(self) -> tuple[str, ...]:
        """Return the lines a drawing carries under it: attribution, then terms."""
        return (*self.lines, *self.terms_notice)
