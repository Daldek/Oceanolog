"""Generate the documents of the formulas from their specs (Nogat CMP-2.6).

Every Tier A formula of Oceanolog is declared once by its ``FormulaSpec`` in the
``SPECS`` of a module of ``oceanolog._formulas.FORMULA_MODULES``, every Tier B formula
in its ``TIER_B``; the tool reads them (``TOOL.formula_specs()``, ``TOOL.tier_b()``),
and from them this script writes

* ``docs/FORMULAS.md``: the catalogue of the formulas (``formulas_markdown``), with the
  computations delegated to libraries (``oceanolog._formulas.DELEGATED``) and the
  simulated coverage of the intervals of the last nightly run under their formulas
  (Nogat CMP-6.11; ``tests/fixtures/formulas/interval-coverage.json``);
* ``formulas/<name>.toml``: the card of each Tier A formula (``card``), which follows
  Nogat's ``card-1`` (``szkarpawa.schemas.load("card-1")``).

``tests/contract/test_formulas.py`` compares the files with this output (DEV-10.4).

Usage::

    uv run scripts/generate_formulas.py            # write the files
    uv run scripts/generate_formulas.py --check    # fail when one is stale
"""

import argparse
import json
import sys
from pathlib import Path

from szkarpawa.nogat_formulas import Coverage, card, formulas_markdown, to_toml

from oceanolog._formulas import DELEGATED
from oceanolog.tool import TOOL

ROOT = Path(__file__).resolve().parent.parent
DOCUMENT = ROOT / "docs" / "FORMULAS.md"
CARDS = ROOT / "formulas"
COVERAGE = ROOT / "tests" / "fixtures" / "formulas" / "interval-coverage.json"
TITLE = "Formulas of Oceanolog"


def coverage() -> list[Coverage]:
    """Return the coverage of the intervals of the last nightly run (CMP-6.11)."""
    if not COVERAGE.exists():
        return []
    return [Coverage(**item) for item in json.loads(COVERAGE.read_text("utf-8"))]


def document() -> str:
    """Return the text of ``docs/FORMULAS.md``."""
    return formulas_markdown(
        TOOL.formula_specs(),
        TOOL.tier_b(),
        delegated=DELEGATED,
        title=TITLE,
        coverage=coverage(),
    )


def cards() -> dict[str, str]:
    """Return the text of each card by its file name."""
    return {f"{spec.name}.toml": to_toml(card(spec)) for spec in TOOL.formula_specs()}


def _stale() -> list[str]:
    """Return the generated files that differ from their committed text."""
    wanted = {DOCUMENT: document()}
    wanted |= {CARDS / name: text for name, text in cards().items()}
    found = [
        path
        for path, text in wanted.items()
        if not path.is_file() or path.read_text(encoding="utf-8") != text
    ]
    found += [path for path in sorted(CARDS.glob("*.toml")) if path not in wanted]
    return [str(path.relative_to(ROOT)) for path in found]


def main(argv: list[str] | None = None) -> int:
    """Write the files, or with ``--check`` fail when one is stale."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="do not write")
    args = parser.parse_args(argv)
    if args.check:
        stale = _stale()
        for path in stale:
            print(f"{path} is stale: run scripts/generate_formulas.py")
        return 1 if stale else 0
    DOCUMENT.parent.mkdir(exist_ok=True)
    DOCUMENT.write_text(document(), encoding="utf-8", newline="\n")
    CARDS.mkdir(exist_ok=True)
    texts = cards()
    for old in CARDS.glob("*.toml"):
        if old.name not in texts:
            old.unlink()
    for name, text in texts.items():
        (CARDS / name).write_text(text, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
