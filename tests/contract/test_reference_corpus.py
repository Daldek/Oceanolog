"""The reference corpus guards each command's computation_version (Nogat CMP-2.9).

``tests/reference/<group>/<verb>.json`` holds the recorded cases of every command:
its catalog examples and cases of its branches (periods, depths, conventions, inputs
of files and inline, errors); ``tests/reference/<group>/<verb>/`` holds the files they
read. A case whose code path runs an iterative optimizer carries ``iterative`` with
the optimizer's name (Szkarpawa 0.3.0). A result that changes under an unchanged
``computation_version`` fails here and names the command; record again only after
raising the version, or in the bounded case of a dependency update::

    python -m szkarpawa.testing.corpus record --tool oceanolog.tool:TOOL \\
        --directory tests/reference [--command "<group> <verb>"]
"""

from pathlib import Path

from szkarpawa.testing import corpus

from oceanolog.tool import TOOL

REFERENCE = Path(__file__).resolve().parents[1] / "reference"


def test_the_reference_corpus_holds():
    corpus.assert_corpus(TOOL, REFERENCE)
