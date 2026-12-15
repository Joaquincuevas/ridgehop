"""Terrain profile chart of a link as a standalone SVG: plain text, no plotting libraries."""

import hashlib
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

from ridgehop import link, terrain, viewer

WIDTH, HEIGHT = 800, 360
LEFT, RIGHT, TOP, BOTTOM = 64, 20, 44, 48  # plot margins (px)


def _nice_step(span: float, target: int = 6) -> float:
    """Round tick spacing (1, 2 or 5 x 10^n) giving about `target` ticks over `span`."""
    raw = max(span, 1e-9) / target
    mag = 10 ** math.floor(math.log10(raw))
    return next(m * mag for m in (1, 2, 5, 10) if m * mag >= raw)


def _ticks(lo: float, hi: float) -> list[float]:
    step = _nice_step(hi - lo)
    first = math.ceil(lo / step - 1e-9) * step
    return [first + i * step for i in range(int((hi - first) / step + 1e-9) + 1)]


def _fmt(v: float) -> str:
    return f"{v:.10g}"


def _pts(xs, ys) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys, strict=True))


def render_svg(data: dict, title: str) -> str:
    """SVG chart for the series of viewer.build_profile_data: terrain with Earth bulge, the A→B line, 60 % of the
    first Fresnel zone and, when given, the main obstruction."""
    d, z, bulge = data["d_km"], data["terrain_m"], data["bulge_m"]
    line, r1 = data["line_m"], data["fresnel_m"]
    ground = [t + b for t, b in zip(z, bulge, strict=True)]
    upper = [h + link.FRESNEL_OK * r for h, r in zip(line, r1, strict=True)]
    lower = [h - link.FRESNEL_OK * r for h, r in zip(line, r1, strict=True)]
    lo, hi = min(ground + lower), max(ground + upper)
    pad = max((hi - lo) * 0.08, 5.0)
    lo, hi = lo - pad, hi + pad
    total = d[-1] or 1.0
    pw, ph = WIDTH - LEFT - RIGHT, HEIGHT - TOP - BOTTOM

    def x(v: float) -> float:
        return LEFT + v / total * pw

    def y(v: float) -> float:
        return TOP + (hi - v) / (hi - lo) * ph

    xs = [x(v) for v in d]
    base = TOP + ph
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" '
        'font-family="sans-serif" font-size="11">',
        f"<title>{escape(title)}</title>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#fff"/>',
        f'<text x="{LEFT}" y="18" font-size="13" font-weight="bold">{escape(title)}</text>',
    ]
    # Axes with tick labels.
    out.append(f'<g id="x-axis" stroke="#333"><line x1="{LEFT}" y1="{base}" x2="{LEFT + pw}" y2="{base}"/>')
    for t in _ticks(0.0, total):
        out.append(
            f'<line x1="{x(t):.1f}" y1="{base}" x2="{x(t):.1f}" y2="{base + 4}"/>'
            f'<text x="{x(t):.1f}" y="{base + 16}" text-anchor="middle" stroke="none">{_fmt(t)}</text>'
        )
    out.append(
        f'<text x="{LEFT + pw / 2}" y="{HEIGHT - 8}" text-anchor="middle" stroke="none">Distance from A (km)</text></g>'
    )
    out.append(f'<g id="y-axis" stroke="#333"><line x1="{LEFT}" y1="{TOP}" x2="{LEFT}" y2="{base}"/>')
    for t in _ticks(lo, hi):
        out.append(
            f'<line x1="{LEFT - 4}" y1="{y(t):.1f}" x2="{LEFT}" y2="{y(t):.1f}"/>'
            f'<line x1="{LEFT}" y1="{y(t):.1f}" x2="{LEFT + pw}" y2="{y(t):.1f}" stroke="#eee"/>'
            f'<text x="{LEFT - 7}" y="{y(t) + 4:.1f}" text-anchor="end" stroke="none">{_fmt(t)}</text>'
        )
    out.append(
        f'<text transform="translate(14 {TOP + ph / 2}) rotate(-90)" text-anchor="middle" stroke="none">'
        "Elevation (m)</text></g>"
    )
    # Terrain (with the k=4/3 Earth bulge), the 60 % Fresnel zone and the line of sight.
    terrain_pts = _pts([xs[0], *xs, xs[-1]], [base, *(y(v) for v in ground), base])
    out.append(f'<polygon id="terrain" points="{terrain_pts}" fill="#c8b48a" stroke="#7a6332"/>')
    fresnel_pts = _pts(xs + xs[::-1], [y(v) for v in upper] + [y(v) for v in lower[::-1]])
    out.append(
        f'<polygon id="fresnel60" points="{fresnel_pts}" fill="#3b82f6" fill-opacity="0.18" stroke="#3b82f6" '
        'stroke-dasharray="4 3"/>'
    )
    out.append(f'<polyline id="los" points="{_pts(xs, [y(v) for v in line])}" fill="none" stroke="#1d4ed8"/>')
    # Antenna masts and endpoint labels.
    for i, name, anchor in ((0, "A", "start"), (-1, "B", "end")):
        out.append(
            f'<line x1="{xs[i]:.1f}" y1="{y(ground[i]):.1f}" x2="{xs[i]:.1f}" y2="{y(line[i]):.1f}" stroke="#111" '
            f'stroke-width="2"/><text x="{xs[i] + (4 if i == 0 else -4):.1f}" y="{y(line[i]) - 6:.1f}" '
            f'text-anchor="{anchor}" font-weight="bold">{name}</text>'
        )
    obs = data.get("obstruction")
    if obs is not None:
        i = min(range(len(d)), key=lambda k: abs(d[k] - obs["distance_km"]))
        h = obs["above_line_m"]
        label = f"main obstruction: {abs(h):.0f} m {'above' if h > 0 else 'below'} the line"
        anchor = "start" if xs[i] < LEFT + pw / 2 else "end"
        out.append(
            f'<circle id="obstruction" cx="{xs[i]:.1f}" cy="{y(ground[i]):.1f}" r="4" fill="#dc2626"/>'
            f'<text x="{xs[i] + (8 if anchor == "start" else -8):.1f}" y="{y(ground[i]) - 8:.1f}" '
            f'text-anchor="{anchor}" fill="#dc2626">{escape(label)}</text>'
        )
    # Legend.
    out.append('<g id="legend" font-size="10">')
    lx = LEFT
    for swatch, text in (
        (
            '<rect x="{x}" y="26" width="12" height="8" fill="#c8b48a" stroke="#7a6332"/>',
            "terrain + Earth bulge (k=4/3)",
        ),
        ('<line x1="{x}" y1="30" x2="{x2}" y2="30" stroke="#1d4ed8"/>', "line of sight A→B"),
        (
            '<rect x="{x}" y="26" width="12" height="8" fill="#3b82f6" fill-opacity="0.18" stroke="#3b82f6"/>',
            "60 % of the first Fresnel zone",
        ),
    ):
        out.append(swatch.format(x=lx, x2=lx + 12) + f'<text x="{lx + 16}" y="34">{escape(text)}</text>')
        lx += 16 + 6 * len(text) + 18
    out.append("</g>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


def write_link_svg(a, b, prof: dict, result: dict) -> Path:
    """Write the profile chart of a link_check result next to the coverage outputs and return its path."""
    h, r = result["assumptions"]["heights_m"], result["radio"]
    obs = result["main_obstruction"] if not result["fresnel_clear"] else None
    data, _ = viewer.build_profile_data(prof, r, h["a"], h["b"], obs)
    title = f"ridgehop link check: {result['verdict']} ({result['margin_db']:+.1f} dB), {result['distance_km']:.2f} km"
    # Named by a hash of everything that changes the chart, like viewer.default_html_path: presets of one region
    # share a frequency, and TX power, gains, sensitivity or clutter change the verdict in the title.
    key = json.dumps(
        {
            "a": a,
            "b": b,
            "radio": r,
            "heights_m": h,
            "profile_points": result["assumptions"]["profile_points"],
            "clutter": result.get("clutter", {}).get("total_loss_db"),
        },
        sort_keys=True,
    )
    folder = terrain.cache_dir() / "coverage"
    folder.mkdir(exist_ok=True)
    path = folder / f"link_{hashlib.sha256(key.encode('utf-8')).hexdigest()[:12]}.svg"
    path.write_text(render_svg(data, title), encoding="utf-8")
    return path
