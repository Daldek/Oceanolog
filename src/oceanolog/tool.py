"""The declaration of Oceanolog as a tool on Szkarpawa (:data:`TOOL`).

Oceanolog declares its catalog (one module per command group), its notices, typical
ranges, formula modules, providers' lines and guide once; Szkarpawa makes from it the
Python functions of AGI-2.1, the command line (``oceanolog``), the MCP server
(``oceanolog mcp``), the REST server (``oceanolog server``) and the agent guides. Every
name it publishes carries the prefix ``oceanolog``: ``oceanolog-result/1``,
``oceanolog_<group>_<verb>``, ``OCEANOLOG_*`` and ``[oceanolog]`` of ``nogat.toml``.
"""

from __future__ import annotations

from typing import Final

from szkarpawa import CONFIG_GROUP, META_GROUP, Tool

from oceanolog import __version__
from oceanolog._attribution import Attribution
from oceanolog._formulas import FORMULA_MODULES
from oceanolog._polish import ERROR_TEXTS_PL
from oceanolog._ranges import TYPICAL_RANGES
from oceanolog.catalog.notices import NOTICES
from oceanolog.guide import GUIDE

__all__ = ["TOOL"]

TOOL: Final = Tool(
    name="oceanolog",
    title="Oceanolog",
    version=__version__,
    package="oceanolog",
    ref="oceanolog.tool:TOOL",
    summary=(
        "The sea from in situ observations: TEOS-10 seawater properties, monthly depth "
        "profiles, stratification, current and wave roses, current vectors, wave "
        "parameters, storms and return values, Major Baltic Inflows, sea level on one "
        "datum, storm surges, the tidal constituents of a tide gauge and marine "
        "heatwaves."
    ),
    summary_pl=(
        "Morze z obserwacji in situ: właściwości wody morskiej wg TEOS-10, miesięczne "
        "profile głębokości, stratyfikacja, róże prądów i fal, wektory prądów, "
        "parametry falowania, sztormy i wartości powrotne, duże wlewy wód słonych, "
        "poziom morza na jednym poziomie odniesienia, spiętrzenia sztormowe, "
        "składowe pływowe mareografu i morskie fale upałów."
    ),
    groups=(
        "oceanolog.catalog.seawater",
        "oceanolog.catalog.profile",
        "oceanolog.catalog.current",
        "oceanolog.catalog.wave",
        "oceanolog.catalog.inflow",
        "oceanolog.catalog.sealevel",
        "oceanolog.catalog.tide",
        "oceanolog.catalog.heatwave",
        CONFIG_GROUP,
        META_GROUP,
    ),
    notices=NOTICES,
    ranges=TYPICAL_RANGES,
    formula_modules=FORMULA_MODULES,
    attribution=Attribution.from_lines,
    port=8073,
    # the options renamed under Nogat AGI §3 keep their old names for one minor
    removed_in="0.5.0",
    error_texts_pl=ERROR_TEXTS_PL,
    guide=GUIDE,
    mcp_instructions=(
        "Oceanolog computes offline on numbers or local files exported by Obserwator: "
        "a profile platform's records (obserwator-profile/1 of `obserwator profiles "
        "read`) or an hourly series (`obserwator series export`), e.g. Copernicus "
        "Marine's Baltic platforms. Times are UTC; depths are metres, positive down; "
        "current directions are where the water flows to, wave directions where the "
        "waves come from."
    ),
)
"""Oceanolog."""
