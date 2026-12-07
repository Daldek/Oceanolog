"""Operation layer: one public function per catalog command.

Every command of the catalog (:data:`oceanolog.tool.TOOL`) calls exactly one function
of this package: ``Command.function`` is
``"oceanolog.operations.<group>.<group>_<verb>"``
(``oceanolog.operations.wave.wave_rose`` for ``wave rose``). The functions are the
Python surface for Retman's handlers, so each one is

* public and documented (NumPy docstring, English),
* fully type-hinted, keyword-only, with ``Literal`` for choices,
* taking JSON-friendly inputs (numbers, strings, lists, paths as ``str``) whose names
  equal the catalog options,
* returning a :class:`~szkarpawa.OperationOutput` with its notices.

Operations compose the domain modules (:mod:`oceanolog.seawater` and the others) and
Statystyk's general statistics; they contain no new formula. Inputs are loaded with
:mod:`oceanolog.catalog.inputs`, shared helpers are in
:mod:`oceanolog.operations._common`. Layout: one module per command group, named like
its group module of :mod:`oceanolog.catalog`.
"""
