"""The command line of Oceanolog: the console script ``oceanolog``.

Szkarpawa makes it from the catalog (:data:`oceanolog.tool.TOOL`):
``oceanolog <group> <verb> --option value``, ``--json``, ``--schema``, ``--lang``,
``oceanolog mcp`` and ``oceanolog server``.
"""

from __future__ import annotations

import sys

__all__ = ["main"]


def main(argv: list[str] | None = None) -> int:
    """Run the command line of Oceanolog.

    Parameters
    ----------
    argv : list of str, optional
        The arguments without the program name; ``sys.argv[1:]`` by default.

    Returns
    -------
    int
        The exit code.
    """
    from szkarpawa.cli import main as run

    from oceanolog.tool import TOOL

    return run(TOOL, sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
