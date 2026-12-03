# ///////////////////////////////////////////////////////////////
# INFRASTRUCTURE/REPORTS/BACKTEST - Static HTML report of a `ttf backtest --json` output
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Static HTML report of a `ttf backtest --json` output.

The page is self-contained: inline CSS and SVG, no script and no network access,
so that it opens offline and stays identical for the same input.
"""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from collections.abc import Iterator, Mapping, Sequence
from decimal import Decimal
from html import escape
from typing import Any

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

# Keys a `ttf backtest --json` output always carries.
REQUIRED = ("strategy", "period", "strategy_metrics", "one_ounce_metrics")
# Chart geometry, in SVG units: the page scales the whole chart to its width.
WIDTH, HEIGHT = 960, 220
LEFT, RIGHT, TOP, BOTTOM = 72, 12, 12, 26
MARKERS = {
    "buy": "M0,-6 L6,5 L-6,5 Z",
    "sell": "M0,6 L6,-5 L-6,-5 Z",
    "refusal": "M-5,0 A5,5 0 1,0 5,0 A5,5 0 1,0 -5,0 Z",
    "liquidation": "M0,-6 L6,0 L0,6 L-6,0 Z",
}
STYLE = """
:root {
  color-scheme: light dark;
  --bg: #fafaf9; --panel: #ffffff; --text: #1c1917; --muted: #78716c;
  --rule: #e7e5e4; --grid: #f0efed; --line: #2563eb; --area: #dc262633;
  --band: #2563eb14; --pos: #15803d; --neg: #b91c1c; --refusal: #b45309;
  --liquidation: #a21caf;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0c0a09; --panel: #1c1917; --text: #f5f5f4; --muted: #a8a29e;
    --rule: #292524; --grid: #22201e; --line: #60a5fa; --area: #f8717140;
    --band: #60a5fa1f; --pos: #4ade80; --neg: #f87171; --refusal: #fbbf24;
    --liquidation: #e879f9;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--bg); color: var(--text);
  font: 15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif;
}
main { max-width: 1040px; margin: 0 auto; padding: 32px 16px 48px; }
h1 { font-size: 26px; margin: 0 0 4px; }
h2 { font-size: 17px; margin: 32px 0 12px; }
.sub, .note, footer { color: var(--muted); }
.mode { font-size: 12px; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
dl { display: grid; grid-template-columns: max-content 1fr; gap: 4px 20px; margin: 20px 0 0; }
dt { color: var(--muted); }
dd { margin: 0; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-top: 24px; }
.tile, .card { background: var(--panel); border: 1px solid var(--rule); border-radius: 10px; }
.tile { padding: 14px 16px; }
.tile .label { color: var(--muted); font-size: 13px; }
.tile .value { font-size: 24px; font-weight: 600; font-variant-numeric: tabular-nums; }
.tile .ref { color: var(--muted); font-size: 13px; }
.card { padding: 12px 16px; overflow-x: auto; }
.card + .card { margin-top: 12px; }
.card h3 { font-size: 14px; font-weight: 600; margin: 0 0 6px; }
table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
th, td { padding: 6px 10px; border-bottom: 1px solid var(--rule); text-align: left; white-space: nowrap; }
th { color: var(--muted); font-weight: 500; font-size: 13px; }
td.num, th.num { text-align: right; }
tr:last-child td { border-bottom: 0; }
.pos { color: var(--pos); }
.neg { color: var(--neg); }
.buy { color: var(--pos); fill: var(--pos); }
.sell { color: var(--neg); fill: var(--neg); }
.refusal { color: var(--refusal); fill: var(--refusal); }
.liquidation { color: var(--liquidation); fill: var(--liquidation); }
svg { display: block; width: 100%; height: auto; }
svg text { fill: var(--muted); font-size: 12px; font-variant-numeric: tabular-nums; }
svg .grid { stroke: var(--grid); }
svg .axis { stroke: var(--rule); }
svg .curve { fill: none; stroke: var(--line); stroke-width: 1.5; stroke-linejoin: round; }
svg .area { fill: var(--area); stroke: var(--neg); stroke-width: 1; }
svg .band { fill: var(--band); }
.legend { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: 13px; color: var(--muted); margin-top: 6px; }
footer { margin-top: 40px; font-size: 13px; }
code { font-size: 13px; }
"""


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def _decimal(value: Any) -> Decimal | None:
    return None if value is None else Decimal(str(value))


def _number(value: Any, unit: str = "") -> str:
    """Two decimals for a decimal value, thousands separators, '–' for none."""
    if value is None:
        return "–"
    number = Decimal(str(value))
    text = f"{number:,}" if isinstance(value, int) else f"{number:,.2f}"
    return f"{text} {unit}" if unit else text


def _sign(value: Any) -> str:
    number = _decimal(value)
    return "" if not number else ("pos" if number > 0 else "neg")


def _events(journal: list[dict[str, Any]]) -> Iterator[tuple[int, dict[str, Any]]]:
    """Index of the line and event of each order, refusal or liquidation."""
    for index, line in enumerate(journal):
        order = line["order"]
        if order["action"] != "hold":
            yield index, order
        liquidation = line.get("liquidation")
        if liquidation and liquidation["action"] != "hold":
            yield index, {**liquidation, "action": "liquidation"}


def _when(line: dict[str, Any]) -> str:
    return str(line.get("time", line["date"]))


def _ticks(low: float, high: float, count: int = 5) -> list[float]:
    return [low + (high - low) * k / (count - 1) for k in range(count)]


def _chart(
    title: str,
    values: list[float],
    labels: list[str],
    *,
    marks: Sequence[tuple[int, float, str, str]] = (),
    bands: Sequence[tuple[int, int]] = (),
    area: bool = False,
) -> str:
    """A line over the journal lines, evenly spaced, with optional markers and bands.

    `marks` holds (index, value, action, tooltip); `bands` holds (first, last)
    index ranges shaded behind the line; `area` fills the line up to zero.
    """
    plotted = [*values, *(value for _, value, _, _ in marks)] + ([0.0] if area else [])
    low, high = min(plotted), max(plotted)
    if high - low < 1e-9:
        pad = abs(high) * 0.01 or 1.0
        low, high = low - pad, high + pad
    span = high - low
    low, high = low - span * 0.04, high + span * 0.04
    inner_w, inner_h = WIDTH - LEFT - RIGHT, HEIGHT - TOP - BOTTOM
    step = inner_w / max(len(values) - 1, 1)

    def x(index: int) -> float:
        return LEFT + (step * index if len(values) > 1 else inner_w / 2)

    def y(value: float) -> float:
        return TOP + inner_h * (high - value) / (high - low)

    parts = [
        f'<svg viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{escape(title)}">'
    ]
    for first, last in bands:
        left, right = (
            max(x(first) - step / 2, LEFT),
            min(x(last) + step / 2, LEFT + inner_w),
        )
        parts.append(
            f'<rect class="band" x="{left:.1f}" y="{TOP}" '
            f'width="{right - left:.1f}" height="{inner_h}"/>'
        )
    for tick in _ticks(low, high):
        parts.append(
            f'<line class="grid" x1="{LEFT}" x2="{LEFT + inner_w}" '
            f'y1="{y(tick):.1f}" y2="{y(tick):.1f}"/>'
            f'<text x="{LEFT - 8}" y="{y(tick) + 4:.1f}" text-anchor="end">'
            f"{escape(_number(Decimal(f'{tick:.6f}')))}</text>"
        )
    count = min(len(labels), 6)
    shown = sorted(
        {round(k * (len(labels) - 1) / max(count - 1, 1)) for k in range(count)}
    )
    for index in shown:
        anchor = (
            "start" if index == 0 else "end" if index == len(labels) - 1 else "middle"
        )
        parts.append(
            f'<text x="{x(index):.1f}" y="{HEIGHT - 6}" text-anchor="{anchor}">'
            f"{escape(labels[index][:10])}</text>"
        )
    parts.append(
        f'<line class="axis" x1="{LEFT}" x2="{LEFT + inner_w}" '
        f'y1="{TOP + inner_h}" y2="{TOP + inner_h}"/>'
    )
    points = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(values))
    if area:
        base = f"{x(0):.1f},{y(0):.1f}"
        end = f"{x(len(values) - 1):.1f},{y(0):.1f}"
        parts.append(f'<polygon class="area" points="{base} {points} {end}"/>')
    else:
        parts.append(f'<polyline class="curve" points="{points}"/>')
    for index, value, action, tooltip in marks:
        path = MARKERS.get(action, MARKERS["refusal"])
        parts.append(
            f'<path class="{escape(action)}" d="{path}" '
            f'transform="translate({x(index):.1f},{y(value):.1f})">'
            f"<title>{escape(tooltip)}</title></path>"
        )
    parts.append("</svg>")
    return f'<div class="card"><h3>{escape(title)}</h3>{"".join(parts)}</div>'


def _bands(journal: list[dict[str, Any]]) -> list[tuple[int, int]]:
    """Index ranges of consecutive lines that end with an open position."""
    bands: list[tuple[int, int]] = []
    start = None
    for index, line in enumerate(journal):
        held = Decimal(str(line["position"])) != 0
        if held and start is None:
            start = index
        if not held and start is not None:
            bands.append((start, index - 1))
            start = None
    if start is not None:
        bands.append((start, len(journal) - 1))
    return bands


def _charts(journal: list[dict[str, Any]]) -> str:
    labels = [_when(line) for line in journal]
    closes = [float(line["close"]) for line in journal]
    values = [float(line["value"]) for line in journal]
    peak, drawdowns = values[0], []
    for value in values:
        peak = max(peak, value)
        drawdowns.append(-(peak - value) / peak * 100 if peak else 0.0)
    marks = []
    for index, event in _events(journal):
        price = float(event.get("price") or journal[index]["close"])
        reason = f" ({event['reason']})" if event.get("reason") else ""
        tooltip = f"{labels[index]} {event['action']} at {_number(price)}{reason}"
        marks.append((index, price, event["action"], tooltip))
    legend = "".join(
        f'<span><span class="{action}">{"▲▼●◆"[i]}</span> {action}</span>'
        for i, action in enumerate(MARKERS)
    )
    return (
        _chart("XAU/USD close, USD, positions shaded", closes, labels,
               marks=marks, bands=_bands(journal))
        + f'<div class="legend">{legend}</div>'
        + _chart("Account value, USD", values, labels)
        + _chart("Drawdown from the running peak, %, every line", drawdowns,
                 labels, area=True)
    )  # fmt: skip


def _decisions(journal: list[dict[str, Any]]) -> str:
    rows = []
    for index, event in _events(journal):
        line = journal[index]
        action = escape(event["action"])
        rows.append(
            "<tr>"
            f"<td>{escape(_when(line))}</td>"
            f'<td class="{action}">{action}</td>'
            f'<td class="num">{escape(str(line["target"]))}</td>'
            f'<td class="num">{_number(event.get("price"))}</td>'
            f"<td>{escape(str(event.get('reason', '')))}</td>"
            f'<td class="num">{escape(str(line["position"]))}</td>'
            f'<td class="num">{_number(line["value"])}</td>'
            "</tr>"
        )
    if not rows:
        return '<p class="note">No order, refusal or liquidation in the period.</p>'
    head = (
        "<tr><th>When</th><th>Action</th><th class='num'>Target</th>"
        "<th class='num'>Price</th><th>Reason</th>"
        "<th class='num'>Position</th><th class='num'>Value</th></tr>"
    )
    return f'<div class="card"><table>{head}{"".join(rows)}</table></div>'


def _settings(report: dict[str, Any]) -> str:
    period = report["period"]
    text = f"{period['from']} to {period['to']}, {period['sessions']:,} sessions"
    if "bars" in period:
        text += f", {period['bars']:,} four-hour bars"
    costs = report.get("costs", {})
    parts = [f"spread {costs.get('spread', '–')}"]
    if "slippage" in costs:
        parts.append(f"slippage {costs['slippage']} USD")
    if _decimal(costs.get("commission")):
        parts.append(f"commission {costs['commission']} USD")
    if "annual_financing" in costs:
        parts.append(f"financing {Decimal(str(costs['annual_financing'])):.2%}")
    limits = report.get("risk_limits") or {}
    risk = ", ".join(
        key.replace("_", " ")
        if value is True
        else f"{key.replace('_', ' ')} {Decimal(str(value)):.1%}"
        for key, value in limits.items()
    )
    rows = [
        ("Period", text),
        ("Horizon", {"d1": "daily bars", "h4": "four-hour bars"}.get(
            report.get("horizon", ""), str(report.get("horizon", "–")))),
        ("Costs", ", ".join(parts)),
        ("Capital", _number(report.get("capital"), "USD")),
        ("Risk limits", risk or "none"),
    ]  # fmt: skip
    return "<dl>" + "".join(
        f"<dt>{name}</dt><dd>{escape(value)}</dd>" for name, value in rows
    ) + "</dl>"  # fmt: skip


def _tiles(mine: dict[str, Any], other: dict[str, Any]) -> str:
    tiles = [
        ("Return", "return_pct", "%", True),
        ("Max drawdown", "max_drawdown_pct", "%", False),
        ("Sharpe", "sharpe", "", False),
        ("Trades", "trades", "", False),
    ]
    return '<div class="tiles">' + "".join(
        '<div class="tile">'
        f'<div class="label">{label}</div>'
        f'<div class="value {_sign(mine.get(key)) if signed else ""}">'
        f"{_number(mine.get(key), unit)}</div>"
        f'<div class="ref">one ounce: {_number(other.get(key), unit)}</div>'
        "</div>"
        for label, key, unit, signed in tiles
    ) + "</div>"  # fmt: skip


def _metrics(
    mine: dict[str, Any], other: dict[str, Any], labels: Mapping[str, tuple[str, str]]
) -> str:
    rows = []
    for key, (label, unit) in labels.items():
        if key not in mine:
            continue
        signed = key == "return_pct"
        cells = [
            f'<td class="num {_sign(side.get(key)) if signed else ""}">'
            f"{_number(side.get(key), unit)}</td>"
            for side in (mine, other)
        ]
        rows.append(f"<tr><td>{escape(label)}</td>{''.join(cells)}</tr>")
    head = (
        "<tr><th></th><th class='num'>Strategy</th><th class='num'>One ounce</th></tr>"
    )
    return f'<div class="card"><table>{head}{"".join(rows)}</table></div>'


def is_backtest(report: Any) -> bool:
    """Whether `report` has the shape of a `ttf backtest --json` output."""
    return isinstance(report, dict) and all(key in report for key in REQUIRED)


def backtest_report(
    report: dict[str, Any], labels: Mapping[str, tuple[str, str]]
) -> str:
    """The HTML page of a `ttf backtest --json` output.

    `labels` maps each metric key to its label and unit, in display order. The
    journal, present with `--journal`, adds the curves and the decisions.
    """
    strategy = escape(str(report["strategy"]))
    params = ", ".join(f"{k}={v}" for k, v in (report.get("parameters") or {}).items())
    mine, other = report["strategy_metrics"], report["one_ounce_metrics"]
    journal = report.get("journal") or []
    if journal:
        detail = (
            f"<h2>Curves</h2>{_charts(journal)}<h2>Decisions</h2>{_decisions(journal)}"
        )
    else:
        detail = (
            '<p class="note">No journal in this output: run '
            "<code>ttf backtest … --json --journal</code> to add the curves and "
            "the decisions.</p>"
        )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Backtest {strategy}</title>
<style>{STYLE}</style>
</head>
<body>
<main>
<div class="mode">BACKTEST mode · simulated fills</div>
<h1>{strategy}</h1>
<div class="sub">{escape(params) or "default parameters"}</div>
{_settings(report)}
{_tiles(mine, other)}
<h2>Metrics against buy-and-hold of one ounce</h2>
{_metrics(mine, other, labels)}
{detail}
<footer>Generated by <code>ttf report</code> from a <code>ttf backtest --json</code>
output. Simulated results, after the costs above; not a forecast.</footer>
</main>
</body>
</html>
"""


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["backtest_report", "is_backtest"]
