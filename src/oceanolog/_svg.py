"""Drawings of Oceanolog's results as SVG: roses and depth profiles.

Two kinds of picture, both functions of their data alone and of the lines a product
must carry (the providers' attribution, Nogat DEV-20.5), drawn under them:

* :func:`rose_svg`: one or more roses (a current's, a wave's) in a grid of panels: per
  direction sector a wedge whose length is the share of the hours in it, stacked by the
  classes of a magnitude (speed, height) from the centre outwards, the same radial
  scale in every panel, north up and clockwise, the convention of the directions
  (where the water flows to, where the waves come from) stated under the title;
* :func:`profile_svg`: depth profiles in panels side by side (temperature, salinity,
  density), depth on the vertical axis increasing downwards, one line per profile (a
  month), an optional band between two percentiles and dashed markers of named depths
  (a halocline).

The look is Nogat's kit (``design/tokens.css``, ``nogat-chart.css``): its font stack,
text and line colours, the accent of Oceanolog for the frame and the kit's information
blue for the classes. Everything is plain SVG made with the standard library, so the
text is the same on every machine: no timestamps, no random ids, coordinates rounded
to two decimals. Every text is escaped.

Examples
--------
>>> panel = RosePanel("record", (0.0, 90.0, 180.0, 270.0), 90.0, (0.0, 0.5),
...                   ((0.25, 0.25), (0.1, 0.0), (0.2, 0.1), (0.1, 0.0)), None, 100)
>>> svg = rose_svg((panel,), title="Waves", subtitle="FINO2", convention="from",
...                quantity="Hm0", unit="m")
>>> svg.startswith("<svg") and svg.count("<path") == 6
True
>>> line = ProfileLine("01", (0.0, 10.0, 20.0), (8.0, 9.5, 15.0))
>>> drawn = profile_svg((ProfilePanel("Salinity", "g/kg", (line,)),), title="Darss")
>>> drawn.count("<polyline")
1
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final, Literal, TypeGuard
from xml.sax.saxutils import escape, quoteattr

__all__ = [
    "ProfileLine",
    "ProfilePanel",
    "RosePanel",
    "class_colours",
    "profile_svg",
    "rose_svg",
]

FONT: Final = (
    'Lato, system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", '
    '"DejaVu Sans", sans-serif'
)
"""The kit's sans-serif stack (``--font-sans``)."""
INK: Final = "#2b2b2b"
"""Text (``--text``)."""
INK_2: Final = "#4e4e4e"
"""Secondary text (``--text-2``)."""
INK_3: Final = "#6b6565"
"""Ticks and labels (``--text-3``)."""
LINE: Final = "#e5e5e5"
"""Grid lines (``--line``)."""
LINE_2: Final = "#d4cfcf"
"""Axes (``--line-2``)."""
PAPER: Final = "#ffffff"
"""The background (``--surface``)."""
ACCENT: Final = "#1b744f"
"""Oceanolog's accent (``--tool-oceanolog``): the frame of the title."""
_RAMP: Final = ((0xDB, 0xEA, 0xFE), (0x1D, 0x4E, 0xD8), (0x17, 0x25, 0x54))
"""The stops of the classes' colours: the kit's ``--info-bg``, ``--info`` and a navy."""
_MONTH_COLOURS: Final = (
    "#1e40af",
    "#2563eb",
    "#0891b2",
    "#0d9488",
    "#16a34a",
    "#65a30d",
    "#d97706",
    "#dc2626",
    "#be185d",
    "#9333ea",
    "#7c3aed",
    "#4338ca",
)
"""One colour per calendar month, around the year: winter blue to summer red."""
_SERIES_COLOURS: Final = (
    "#1d4ed8",
    "#d97706",
    "#5f8a80",
    "#dc2626",
    "#1e40af",
    "#9333ea",
    "#0d9488",
    "#65a30d",
)
"""The colours of other lines, after the kit's series ``s1`` to ``s6``."""

_TITLE_SIZE: Final = 17.0
_SUBTITLE_SIZE: Final = 12.0
_LABEL_SIZE: Final = 11.0
_TICK_SIZE: Final = 10.0
_FOOTER_SIZE: Final = 10.0
_MARGIN: Final = 24.0
_ROSE_RADIUS: Final = 105.0
_ROSE_GAP: Final = 0.12
"""The share of a sector's angle left empty between two wedges."""
_MAX_COLUMNS: Final = 4
_NBSP: Final = "\u00a0"


def _number(value: float) -> str:
    """Format a coordinate: two decimals at most, no trailing zeros."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def _width(text: str, size: float) -> float:
    """Return the width of a text in pixels, a little more than it is.

    There are no font metrics here, so the width is estimated from the kinds of the
    characters of a typical sans-serif face.
    """
    total = 0.0
    for char in text:
        if char in " \u00a0.,:;'|!il":
            total += 0.32
        elif char in "mwMW":
            total += 0.9
        elif char.isupper() or char in "/%@#&_":
            total += 0.7
        else:
            total += 0.6
    return total * size


def _rows(text: str, width: float, size: float) -> list[str]:
    """Break a text into rows at most ``width`` wide, between words."""
    rows: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}" if current else word
        if current and _width(candidate, size) > width:
            rows.append(current)
            current = word
        else:
            current = candidate
    return [*rows, current] if current else rows


def _text(
    x: float,
    y: float,
    content: str,
    *,
    size: float = _LABEL_SIZE,
    fill: str = INK,
    anchor: str = "start",
    bold: bool = False,
) -> str:
    """Return a ``<text>`` element, its content escaped."""
    weight = ' font-weight="bold"' if bold else ""
    middle = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (
        f'<text x="{_number(x)}" y="{_number(y)}" font-size="{_number(size)}" '
        f'fill="{fill}"{middle}{weight}>{escape(content)}</text>'
    )


def _hex(rgb: Sequence[float]) -> str:
    """Return ``#rrggbb`` of a colour's channels (0-255, rounded)."""
    return "#" + "".join(f"{round(channel):02x}" for channel in rgb)


def class_colours(count: int) -> tuple[str, ...]:
    """Return the colours of ``count`` ordered classes, light to dark.

    Parameters
    ----------
    count : int
        Number of classes (at least 1).

    Returns
    -------
    tuple of str
        ``#rrggbb`` colours along the ramp from the kit's ``--info-bg`` through its
        ``--info`` blue to a navy; one class takes the blue.

    Examples
    --------
    >>> class_colours(1)
    ('#1d4ed8',)
    >>> class_colours(3)
    ('#dbeafe', '#1d4ed8', '#172554')
    """
    if count == 1:
        return (_hex(_RAMP[1]),)
    colours: list[str] = []
    for index in range(count):
        position = 2.0 * index / (count - 1)
        stop = min(int(position), 1)
        fraction = position - stop
        start, end = _RAMP[stop], _RAMP[stop + 1]
        colours.append(
            _hex([a + (b - a) * fraction for a, b in zip(start, end, strict=True)])
        )
    return tuple(colours)


def _footer(lines: Sequence[str], width: float, top: float) -> tuple[list[str], float]:
    """Return the elements of the footer lines and the bottom they reach."""
    elements: list[str] = []
    step = _FOOTER_SIZE * 1.35
    y = top
    for line in lines:
        for row in _rows(line, width - 2 * _MARGIN, _FOOTER_SIZE):
            y += step
            elements.append(_text(_MARGIN, y, row, size=_FOOTER_SIZE, fill=INK_2))
    return elements, y


def _header(title: str, subtitle: str, width: float) -> tuple[list[str], float]:
    """Return the elements of a title and its subtitle rows and the y below them."""
    elements = [
        f'<rect x="0" y="0" width="{_number(width)}" height="4" fill="{ACCENT}"/>',
        _text(_MARGIN, _MARGIN + _TITLE_SIZE, title, size=_TITLE_SIZE, bold=True),
    ]
    y = _MARGIN + _TITLE_SIZE
    for row in _rows(subtitle, width - 2 * _MARGIN, _SUBTITLE_SIZE):
        y += _SUBTITLE_SIZE * 1.4
        elements.append(_text(_MARGIN, y, row, size=_SUBTITLE_SIZE, fill=INK_2))
    return elements, y + 10.0


def _document(
    width: float, height: float, title: str, description: str, body: list[str]
) -> str:
    """Return the SVG document of a drawing."""
    w, h = _number(width), _number(height)
    head = (
        '<svg xmlns="http://www.w3.org/2000/svg" role="img" '
        f'aria-labelledby="title desc" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" font-family={quoteattr(FONT)}>'
    )
    parts = [
        head,
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(description)}</desc>',
        f'<rect width="{w}" height="{h}" fill="{PAPER}"/>',
        *body,
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


# --- roses ----------------------------------------------------------------------------


@dataclass(frozen=True)
class RosePanel:
    """One rose: the shares of its sectors by class.

    Attributes
    ----------
    title : str
        The panel's name (``"5 m, 2019-01"``).
    sector_centres : sequence of float
        The centre of each sector [degrees clockwise from north].
    sector_width : float
        The width of a sector [degrees].
    class_bounds : sequence of float
        The lower bound of each class; the last class is open.
    shares : sequence of sequence of float
        Per sector, per class, the share of the panel's hours (0-1); the calms are
        not in a sector.
    calm_share : float or None
        The share of calms, ``None`` when the rose has no calms.
    total : int
        The hours of the panel.
    """

    title: str
    sector_centres: Sequence[float]
    sector_width: float
    class_bounds: Sequence[float]
    shares: Sequence[Sequence[float]]
    calm_share: float | None
    total: int


def _nice_step(maximum: float) -> float:
    """Return a ring step (a share) giving three to five rings up to ``maximum``."""
    for step in (0.01, 0.02, 0.025, 0.05, 0.1, 0.2, 0.25):
        if maximum / step <= 5:
            return step
    return 0.5


def _point(cx: float, cy: float, radius: float, degrees: float) -> tuple[float, float]:
    """Return the point at a compass angle (clockwise from north) and a radius."""
    angle = math.radians(degrees)
    return cx + radius * math.sin(angle), cy - radius * math.cos(angle)


def _wedge(
    cx: float, cy: float, inner: float, outer: float, start: float, end: float
) -> str:
    """Return the path data of an annular sector between two compass angles."""
    x1, y1 = _point(cx, cy, outer, start)
    x2, y2 = _point(cx, cy, outer, end)
    large = 1 if end - start > 180.0 else 0
    if inner <= 0.0:
        return (
            f"M{_number(cx)},{_number(cy)} L{_number(x1)},{_number(y1)} "
            f"A{_number(outer)},{_number(outer)} 0 {large} 1 "
            f"{_number(x2)},{_number(y2)} Z"
        )
    x3, y3 = _point(cx, cy, inner, end)
    x4, y4 = _point(cx, cy, inner, start)
    return (
        f"M{_number(x1)},{_number(y1)} "
        f"A{_number(outer)},{_number(outer)} 0 {large} 1 {_number(x2)},{_number(y2)} "
        f"L{_number(x3)},{_number(y3)} "
        f"A{_number(inner)},{_number(inner)} 0 {large} 0 {_number(x4)},{_number(y4)} Z"
    )


def _percent(share: float) -> str:
    """Format a share as a percentage for a label: ``5 %``, ``2.5 %``."""
    text = f"{share * 100:.1f}".rstrip("0").rstrip(".")
    return f"{text}{_NBSP}%"


def _class_label(bounds: Sequence[float], index: int, unit: str) -> str:
    """Return the label of a class: ``0.1–0.2 m/s`` or ``≥ 0.8 m/s``."""
    low = f"{bounds[index]:g}"
    if index + 1 < len(bounds):
        return f"{low}–{bounds[index + 1]:g}{_NBSP}{unit}"
    return f"≥{_NBSP}{low}{_NBSP}{unit}"


def _columns(count: int) -> int:
    """Return the columns of a grid of ``count`` panels."""
    if count in (5, 6, 9):
        return 3
    return min(count, _MAX_COLUMNS)


def _rose_panel(
    panel: RosePanel,
    cx: float,
    cy: float,
    scale: float,
    step: float,
    colours: Sequence[str],
) -> list[str]:
    """Return the elements of one rose centred at (cx, cy)."""
    radius = _ROSE_RADIUS
    elements: list[str] = []
    rings = max(1, math.floor(scale / step + 1e-9))
    for ring in range(1, rings + 1):
        r = radius * ring * step / scale
        elements.append(
            f'<circle cx="{_number(cx)}" cy="{_number(cy)}" r="{_number(r)}" '
            f'fill="none" stroke="{LINE}" stroke-width="1"/>'
        )
    for angle in range(0, 360, 45):
        x, y = _point(cx, cy, radius, float(angle))
        elements.append(
            f'<line x1="{_number(cx)}" y1="{_number(cy)}" x2="{_number(x)}" '
            f'y2="{_number(y)}" stroke="{LINE}" stroke-width="1"/>'
        )
    half = panel.sector_width * (1.0 - _ROSE_GAP) / 2.0
    for centre, shares in zip(panel.sector_centres, panel.shares, strict=True):
        cumulative = 0.0
        for index, share in enumerate(shares):
            if share <= 0.0:
                continue
            inner = radius * cumulative / scale
            cumulative += share
            outer = radius * cumulative / scale
            path = _wedge(cx, cy, inner, outer, centre - half, centre + half)
            elements.append(
                f'<path d="{path}" fill="{colours[index]}" stroke="{PAPER}" '
                'stroke-width="0.5"/>'
            )
    for ring in range(1, rings + 1):
        x, y = _point(cx, cy, radius * ring * step / scale, 22.5)
        elements.append(
            _text(x + 2, y, _percent(ring * step), size=_TICK_SIZE, fill=INK_3)
        )
    for label, compass in (("N", 0.0), ("E", 90.0), ("S", 180.0), ("W", 270.0)):
        x, y = _point(cx, cy, radius + 12.0, compass)
        elements.append(
            _text(x, y + 4, label, size=_LABEL_SIZE, fill=INK_2, anchor="middle")
        )
    return elements


def rose_svg(
    panels: Sequence[RosePanel],
    *,
    title: str,
    subtitle: str = "",
    convention: Literal["from", "to"],
    quantity: str,
    unit: str,
    footer: Sequence[str] = (),
) -> str:
    """Draw roses as SVG: one panel per rose, the same scale and classes in each.

    Parameters
    ----------
    panels : sequence of RosePanel
        The roses, in reading order (rows of up to four).
    title : str
        The drawing's title (a station, a quantity).
    subtitle : str, optional
        A line under the title (the period, the record); the convention of the
        directions is added under it.
    convention : {"from", "to"}
        Whether a direction is where the quantity comes from (waves, wind) or where
        it goes to (currents).
    quantity : str
        The name of the magnitude of the classes (``"speed"``, ``"Hm0"``).
    unit : str
        Its unit (``"m/s"``, ``"m"``).
    footer : sequence of str, optional
        Lines drawn under the legend, each broken between words to the width: the
        attribution and terms lines of the data (DEV-20.5).

    Returns
    -------
    str
        An SVG document (UTF-8 text, Unix line ends, a final newline).

    Raises
    ------
    ValueError
        If there is no panel, or the panels' classes differ.
    """
    if not panels:
        raise ValueError("a rose drawing needs at least one panel")
    bounds = tuple(panels[0].class_bounds)
    if any(tuple(panel.class_bounds) != bounds for panel in panels):
        raise ValueError("every panel of a rose drawing must have the same classes")
    colours = class_colours(len(bounds))
    columns = _columns(len(panels))
    rows = math.ceil(len(panels) / columns)
    cell_width = 2 * _ROSE_RADIUS + 70.0
    cell_height = 2 * _ROSE_RADIUS + 92.0
    width = max(2 * _MARGIN + columns * cell_width, 560.0)
    direction = (
        "Directions: where it flows to (oceanographic convention)"
        if convention == "to"
        else "Directions: where it comes from (meteorological convention)"
    )
    header, top = _header(
        title, f"{subtitle}. {direction}." if subtitle else f"{direction}.", width
    )
    maximum = max(
        (sum(shares) for panel in panels for shares in panel.shares), default=0.0
    )
    step = _nice_step(max(maximum, 1e-9))
    scale = max(step * math.ceil(maximum / step - 1e-9), step)
    body = list(header)
    for index, panel in enumerate(panels):
        row, column = divmod(index, columns)
        left = _MARGIN + column * cell_width
        cell_top = top + row * cell_height
        cx = left + cell_width / 2.0
        cy = cell_top + 50.0 + _ROSE_RADIUS
        body.append(
            _text(
                cx,
                cell_top + 14,
                panel.title,
                size=_LABEL_SIZE + 1,
                bold=True,
                anchor="middle",
            )
        )
        note = f"n{_NBSP}={_NBSP}{panel.total}{_NBSP}h"
        if panel.calm_share is not None:
            note += f", calm {_percent(panel.calm_share)}"
        body.append(
            _text(cx, cell_top + 28, note, size=_TICK_SIZE, fill=INK_3, anchor="middle")
        )
        body.extend(_rose_panel(panel, cx, cy, scale, step, colours))
    legend_top = top + rows * cell_height + 6.0
    body.append(
        _text(
            _MARGIN,
            legend_top + _LABEL_SIZE,
            f"{quantity} [{unit}]",
            size=_LABEL_SIZE,
            fill=INK_2,
            bold=True,
        )
    )
    x = _MARGIN
    y = legend_top + _LABEL_SIZE + 10.0
    for index, colour in enumerate(colours):
        label = _class_label(bounds, index, unit)
        item = 16.0 + _width(label, _TICK_SIZE) + 14.0
        if x + item > width - _MARGIN:
            x = _MARGIN
            y += 18.0
        body.append(
            f'<rect x="{_number(x)}" y="{_number(y)}" width="12" height="12" '
            f'fill="{colour}" stroke="{LINE_2}" stroke-width="0.5"/>'
        )
        body.append(_text(x + 16, y + 10, label, size=_TICK_SIZE, fill=INK_2))
        x += item
    rows_of_footer, bottom = _footer(footer, width, y + 18.0)
    body.extend(rows_of_footer)
    height = bottom + _MARGIN
    description = (
        f"{len(panels)} rose(s) of {quantity} [{unit}], {len(bounds)} classes, "
        f"directions {convention}"
    )
    return _document(width, height, title, description, body)


# --- profiles -------------------------------------------------------------------------


@dataclass(frozen=True)
class ProfileLine:
    """One profile: values at depths, with an optional band.

    Attributes
    ----------
    label : str
        Its name in the legend (``"01"`` for January, ``"2014-12"``).
    depths : sequence of float
        The depths [m, positive down], ascending.
    values : sequence of float or None
        The value at each depth; ``None`` (or NaN) where there is none.
    low, high : sequence of float or None, optional
        The band's bounds at each depth (two percentiles); drawn when both are given.
    """

    label: str
    depths: Sequence[float]
    values: Sequence[float | None]
    low: Sequence[float | None] | None = None
    high: Sequence[float | None] | None = None


@dataclass(frozen=True)
class ProfilePanel:
    """One quantity's profiles.

    Attributes
    ----------
    title : str
        The quantity (``"Absolute salinity"``).
    unit : str
        Its unit (``"g/kg"``).
    lines : sequence of ProfileLine
        Its profiles.
    markers : sequence of (str, float), optional
        Named depths drawn as dashed lines across the panel (``("halocline", 12.5)``).
    """

    title: str
    unit: str
    lines: Sequence[ProfileLine]
    markers: Sequence[tuple[str, float]] = ()


def _finite(value: float | None) -> TypeGuard[float]:
    """Whether a value is a number that can be drawn."""
    return value is not None and math.isfinite(value)


def _ticks(low: float, high: float, count: int = 5) -> list[float]:
    """Return round tick values covering ``low`` to ``high``."""
    span = high - low
    if span <= 0:
        return [low]
    raw = span / count
    magnitude = 10 ** math.floor(math.log10(raw))
    step = next(m * magnitude for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw)
    first = math.floor(low / step) * step
    ticks = []
    value = first
    while value <= high + step * 1e-9:
        ticks.append(round(value, 10))
        value += step
    return ticks


def _line_colours(labels: Sequence[str]) -> dict[str, str]:
    """Return a colour per label: a month's own for ``"01"``-``"12"``, else cycled."""
    months = [f"{month:02d}" for month in range(1, 13)]
    if all(label in months for label in labels):
        return {label: _MONTH_COLOURS[months.index(label)] for label in labels}
    return {
        label: _SERIES_COLOURS[index % len(_SERIES_COLOURS)]
        for index, label in enumerate(labels)
    }


def profile_svg(
    panels: Sequence[ProfilePanel],
    *,
    title: str,
    subtitle: str = "",
    footer: Sequence[str] = (),
) -> str:
    """Draw depth profiles as SVG: panels side by side, depth down the vertical axis.

    Parameters
    ----------
    panels : sequence of ProfilePanel
        The quantities, left to right; every panel shares the depth axis.
    title : str
        The drawing's title (a station).
    subtitle : str, optional
        A line under the title (the period, the record).
    footer : sequence of str, optional
        Lines drawn under the legend: the attribution and terms lines of the data.

    Returns
    -------
    str
        An SVG document (UTF-8 text, Unix line ends, a final newline).

    Raises
    ------
    ValueError
        If there is no panel or no value to draw.
    """
    if not panels:
        raise ValueError("a profile drawing needs at least one panel")
    depths = [
        depth for panel in panels for line in panel.lines for depth in line.depths
    ]
    depths += [depth for panel in panels for _, depth in panel.markers]
    if not depths:
        raise ValueError("a profile drawing needs at least one depth")
    plot_width, plot_height = 200.0, 340.0
    gap = 62.0
    left_axis = 46.0
    width = max(
        2 * _MARGIN + left_axis + len(panels) * plot_width + (len(panels) - 1) * gap,
        560.0,
    )
    header, top = _header(title, subtitle, width)
    plot_top = top + 34.0
    depth_ticks = _ticks(0.0, max(max(depths), 1.0), 6)
    depth_bottom = max(depth_ticks[-1], max(depths))

    def y_of(depth: float) -> float:
        return plot_top + plot_height * depth / depth_bottom

    body = list(header)
    labels = list(dict.fromkeys(line.label for panel in panels for line in panel.lines))
    colours = _line_colours(labels)
    for index, panel in enumerate(panels):
        x0 = _MARGIN + left_axis + index * (plot_width + gap)
        values = [
            float(value)
            for line in panel.lines
            for value in (*line.values, *(line.low or ()), *(line.high or ()))
            if value is not None and _finite(value)
        ]
        if not values:
            raise ValueError(f"the panel {panel.title!r} has no value to draw")
        ticks = _ticks(min(values), max(values), 4)
        low, high = ticks[0], max(ticks[-1], max(values))
        if high <= low:
            low, high = low - 0.5, high + 0.5

        def x_of(
            value: float, x0: float = x0, low: float = low, high: float = high
        ) -> float:
            return x0 + plot_width * (value - low) / (high - low)

        body.append(
            _text(
                x0 + plot_width / 2,
                plot_top - 18,
                f"{panel.title} [{panel.unit}]",
                size=_LABEL_SIZE + 1,
                bold=True,
                anchor="middle",
            )
        )
        for tick in ticks:
            if tick < low - 1e-12 or tick > high + 1e-12:
                continue
            x = x_of(tick)
            body.append(
                f'<line x1="{_number(x)}" y1="{_number(plot_top)}" x2="{_number(x)}" '
                f'y2="{_number(plot_top + plot_height)}" stroke="{LINE}" '
                'stroke-width="1" stroke-dasharray="2 4"/>'
            )
            body.append(
                _text(
                    x,
                    plot_top - 4,
                    f"{tick:g}",
                    size=_TICK_SIZE,
                    fill=INK_3,
                    anchor="middle",
                )
            )
        for tick in depth_ticks:
            y = y_of(tick)
            body.append(
                f'<line x1="{_number(x0)}" y1="{_number(y)}" '
                f'x2="{_number(x0 + plot_width)}" y2="{_number(y)}" stroke="{LINE}" '
                'stroke-width="1"/>'
            )
            if index == 0:
                body.append(
                    _text(
                        x0 - 6,
                        y + 3.5,
                        f"{tick:g}",
                        size=_TICK_SIZE,
                        fill=INK_3,
                        anchor="end",
                    )
                )
        body.append(
            f'<rect x="{_number(x0)}" y="{_number(plot_top)}" '
            f'width="{_number(plot_width)}" height="{_number(plot_height)}" '
            f'fill="none" stroke="{LINE_2}" stroke-width="1"/>'
        )
        for line in panel.lines:
            colour = colours[line.label]
            if line.low is not None and line.high is not None:
                edge = [
                    (x_of(lo), y_of(depth), x_of(hi))
                    for depth, lo, hi in zip(
                        line.depths, line.low, line.high, strict=True
                    )
                    if _finite(lo) and _finite(hi)
                ]
                if len(edge) >= 2:
                    points = [f"{_number(a)},{_number(y)}" for a, y, _ in edge]
                    points += [
                        f"{_number(b)},{_number(y)}" for _, y, b in reversed(edge)
                    ]
                    body.append(
                        f'<polygon points="{" ".join(points)}" fill="{colour}" '
                        'fill-opacity="0.12" stroke="none"/>'
                    )
            drawn = [
                (x_of(value), y_of(depth))
                for depth, value in zip(line.depths, line.values, strict=True)
                if _finite(value)
            ]
            if len(drawn) >= 2:
                polyline = " ".join(f"{_number(x)},{_number(y)}" for x, y in drawn)
                body.append(
                    f'<polyline points="{polyline}" fill="none" stroke="{colour}" '
                    'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
                )
            for x, y in drawn:
                body.append(
                    f'<circle cx="{_number(x)}" cy="{_number(y)}" r="2.2" '
                    f'fill="{colour}"/>'
                )
        for name, depth in panel.markers:
            y = y_of(depth)
            body.append(
                f'<line x1="{_number(x0)}" y1="{_number(y)}" '
                f'x2="{_number(x0 + plot_width)}" y2="{_number(y)}" stroke="{INK_2}" '
                'stroke-width="1" stroke-dasharray="6 3"/>'
            )
            body.append(
                _text(
                    x0 + plot_width - 2,
                    y - 3,
                    f"{name} {depth:g}{_NBSP}m",
                    size=_TICK_SIZE,
                    fill=INK_2,
                    anchor="end",
                )
            )
    middle = plot_top + plot_height / 2
    body.append(
        f'<text transform="rotate(-90 {_number(_MARGIN)} {_number(middle)})" '
        f'x="{_number(_MARGIN)}" y="{_number(middle)}" font-size='
        f'"{_number(_TICK_SIZE)}" fill="{INK_3}" text-anchor="middle">depth [m]</text>'
    )
    x = _MARGIN
    y = plot_top + plot_height + 18.0
    for label, colour in colours.items():
        item = 26.0 + _width(label, _TICK_SIZE) + 12.0
        if x + item > width - _MARGIN:
            x = _MARGIN
            y += 18.0
        body.append(
            f'<line x1="{_number(x)}" y1="{_number(y + 6)}" x2="{_number(x + 20)}" '
            f'y2="{_number(y + 6)}" stroke="{colour}" stroke-width="2.6"/>'
        )
        body.append(_text(x + 24, y + 10, label, size=_TICK_SIZE, fill=INK_2))
        x += item
    rows_of_footer, bottom = _footer(footer, width, y + 18.0)
    body.extend(rows_of_footer)
    height = bottom + _MARGIN
    description = (
        f"{len(panels)} panel(s) of depth profiles, {len(labels)} line(s) each, "
        f"depth to {depth_bottom:g} m"
    )
    return _document(width, height, title, description, body)
