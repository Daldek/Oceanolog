"""The command catalog of Oceanolog: its groups, inputs, shared options and notices.

Each group module (:mod:`oceanolog.catalog.seawater` and the others that
:data:`oceanolog.tool.TOOL` lists) declares its commands (``COMMANDS``); Szkarpawa adds
its own ``config`` and ``commands``. :mod:`oceanolog.catalog.inputs` reads Obserwator's
profiles and hourly series, :mod:`oceanolog.catalog._options` holds the options the
groups share and :mod:`oceanolog.catalog.notices` every notice code they emit.
"""
