"""Presentation helpers for the offline Streamlit explorer."""
from base64 import b64encode
from collections import Counter
from html import escape
from math import cos, sin, tau

import altair as alt
import streamlit as st

TEAL, VIOLET, GOLD = "#087969", "#7464BA", "#D98920"


def svg_image(svg, alt_text):
    """Streamlit strips inline SVG, so embed the local drawing as an image."""
    data = b64encode(svg.encode("utf-8")).decode("ascii")
    return (f'<img src="data:image/svg+xml;base64,{data}" alt="{escape(alt_text)}" '
            'style="display:block;width:100%;height:auto">')


def heading(title, subtitle):
    st.html(f'<div class="heading"><h1>{escape(title)}</h1>{escape(subtitle)}</div>')


def metrics(items):
    """Compact responsive summary row. Each item has a label, value and note."""
    cells = "".join(f'<div><span>{escape(label)}</span><strong>{escape(str(value))}</strong>'
                    f'<small>{escape(note)}</small></div>' for label, value, note in items)
    st.html(f'<div class="metrics">{cells}</div>')


def network_example(g, left, right):
    """Draw the demo pair's observed references. Each dot represents one reference."""
    shared = g.compare(left, right).shared
    bridge, = shared
    lines, dots = [], []
    for root, x, sign, color, label in [(left, 118, 1, TEAL, "Latent diffusion"),
                                       (right, 382, -1, VIOLET, "SuperGlue")]:
        for i, pid in enumerate(sorted(g.references(root) - shared)):
            radius = 45 + 62 * ((i * 17) % 49 / 49) ** .5
            angle = tau * (i * .618034)
            dx, dy = radius * cos(angle), radius * sin(angle) * .84
            if dx > 0 and abs(dy) < 17:
                dy += 20 if dy >= 0 else -20
            cx, cy = x + sign * dx, 108 + dy
            lines.append(f'<path d="M{x},108 L{cx:.1f},{cy:.1f}" stroke="{color}" opacity=".25"/>')
            r = 2.6 + min(4, len(g.citing(pid)) ** .5 / 2)
            dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{color}" '
                        f'opacity=".78"><title>{escape(g.title(pid))}</title></circle>')
        lines.append(f'<path d="M{x},108 H{250-sign*13}" stroke="{color}" stroke-width="2.6"/>')
        dots.append(f'<circle cx="{x}" cy="108" r="24" fill="{color}" opacity=".12"/>'
                    f'<circle cx="{x}" cy="108" r="15" fill="{color}" stroke="white" stroke-width="3"/>'
                    f'<text x="{x}" y="225" fill="{color}">{label}</text>')
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 241"
        style="font:600 15px sans-serif;text-anchor:middle">
        {''.join(lines)}{''.join(dots)}
        <circle cx="250" cy="108" r="21" fill="{GOLD}" opacity=".16"/>
        <circle cx="250" cy="108" r="11" fill="{GOLD}" stroke="white" stroke-width="3"/>
        <path d="M250 86V53" stroke="{GOLD}" stroke-dasharray="3 3"/>
        <text x="250" y="26" fill="#86500a">Attention Is</text>
        <text x="250" y="43" fill="#86500a">All You Need</text>
        </svg>"""
    st.html(svg_image(svg, f"Both papers cite {g.title(bridge)}. Each outer dot is another reference."))


def overlap(g, a, b, result):
    """Show exclusive and shared parts of the observed union, including zeroes."""
    common = len(result.shared)
    parts = [(TEAL, "First only", len(g.references(a))-common),
             (GOLD, "Shared", common),
             (VIOLET, "Second only", len(g.references(b))-common)]
    bars = "".join(f'<i style="background:{color};flex:{count}"></i>' for color, _, count in parts)
    labels = "".join(f'<span><b style="color:{color}">●</b> {label} · {count}</span>'
                     for color, label, count in parts)
    st.html(f'<div class="overlap">{bars}</div><div class="legend">{labels}</div>')


def trail(g, path):
    """Arrows always point from citing work to cited work, even on a reverse step."""
    rows = []
    for i, pid in enumerate(path):
        if i:
            relation = g.hop_label(path[i-1], pid)
            arrow = {"cites": "↓", "is cited by": "↑", "cites and is cited by": "↕"}[relation]
            rows.append(f'<div class="edge"><b>{arrow}</b>{relation}</div>')
        p = g.papers.get(pid)
        year = (p.year or "Unknown year") if p else "ID only"
        rows.append(f'<div class="node"><b>{i+1}</b><div>{escape(g.title(pid))}'
                    f'<small>{year} &nbsp;·&nbsp; {escape(pid)}</small></div></div>')
    st.html('<div class="trail">' + "".join(rows) + '</div>')


def citation_distribution(degrees):
    """Keep citation bands in numeric order, even when some have zero records."""
    bands = [(0, "0"), (4, "1–4"), (9, "5–9"), (19, "10–19"),
             (49, "20–49"), (99, "50–99"), (float("inf"), "100+")]
    values = (next(name for limit, name in bands if degree <= limit) for degree in degrees)
    histogram(values, "Citers", VIOLET, order=[name for _, name in bands])


def histogram(values, label, color=TEAL, order=None):
    counts = Counter(values)
    rows = [{label: x, "Papers": counts[x]} for x in (order or sorted(counts))]
    chart = alt.Chart(alt.Data(values=rows)).mark_bar(color=color, cornerRadiusTopLeft=3,
                                                       cornerRadiusTopRight=3).encode(
        x=alt.X(f"{label}:O", sort=None, axis=alt.Axis(title=None, labelAngle=-45, labelOverlap=True)),
        y=alt.Y("Papers:Q", title=None, axis=alt.Axis(tickMinStep=1, tickCount=4)),
        tooltip=[f"{label}:O", "Papers:Q"],
    ).properties(height=190)
    st.altair_chart(chart, width="stretch")


def timings(rows):
    points = [{"Papers": r["records"], "Method": method, "ms": r[key]}
              for r in rows for method, key in (("Indexed BFS", "indexed_ms"), ("Flat scan", "flat_ms"))]
    chart = alt.Chart(alt.Data(values=points)).mark_line(point=True, strokeWidth=3).encode(
        x=alt.X("Papers:O", title="Metadata records", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("ms:Q", title="Median milliseconds (log scale)", scale=alt.Scale(type="log"),
                axis=alt.Axis(values=[.001, .01, .1, 1, 10, 100, 1000, 10000, 100000])),
        color=alt.Color("Method:N", scale=alt.Scale(domain=["Indexed BFS", "Flat scan"],
                                                   range=[TEAL, VIOLET]), legend=alt.Legend(orient="top")),
        tooltip=["Papers:O", "Method:N", alt.Tooltip("ms:Q", format=",.3f")],
    ).properties(height=230)
    st.altair_chart(chart, width="stretch", theme=None)
