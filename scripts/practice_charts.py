#!/usr/bin/env python3
"""Render supported data-interpretation image prompts as compact SVG charts."""

import html
import math
import re


PAIR_PATTERN = re.compile(r"\((\d{4}),\s*([\d,]+(?:\.\d+)?)\s*%?\)")
GROUP_PATTERN = re.compile(
    r"\b((?:College|Company|School)\s+[A-E]|\d{4})\s*\(([^()]*)\)"
)
PIE_VALUE_PATTERN = re.compile(
    r"([A-Za-z][A-Za-z0-9 .&/-]*?)\s*=\s*([\d.]+)\s*(%|°)"
)
SERIES_PATTERN = re.compile(
    r"([A-Za-z][A-Za-z ]*?)\s*\[((?:\(\d{4},\s*[\d,]+(?:\.\d+)?\),?\s*)+)\]"
)
NAMED_POINTS_PATTERN = re.compile(
    r"([A-Z][A-Za-z ]+):\s*((?:\(\d{4},\s*[\d,]+(?:\.\d+)?\s*%?\),?\s*){3,})"
)
COLORS = [
    "#2563eb", "#f97316", "#16a34a", "#9333ea",
    "#0d9488", "#e11d48", "#ca8a04", "#4f46e5",
]


def _number(value):
    return float(value.replace(",", ""))


def _title(prompt):
    match = re.search(r"(?:showing|titled)\s+'([^']+)'", prompt, re.IGNORECASE)
    if not match:
        raise ValueError("Chart prompt must include a quoted title.")
    return match.group(1)


def _axis_label(prompt, axis):
    match = re.search(
        rf"{axis}-axis labeled '([^']+)'", prompt, re.IGNORECASE
    )
    return match.group(1) if match else ""


def _axis_maximum(prompt, values):
    match = re.search(r"ranging from 0 to ([\d,]+)", prompt, re.IGNORECASE)
    if match:
        return _number(match.group(1))
    return max(values, default=1) * 1.15 or 1


def _groups(prompt):
    categories = []
    series_names = []
    values_by_series = []
    for category, content in GROUP_PATTERN.findall(prompt):
        pairs = re.findall(r"([A-Za-z][A-Za-z ]*):\s*([\d,]+(?:\.\d+)?)", content)
        if not pairs:
            continue
        if not series_names:
            series_names = [name.strip() for name, _ in pairs]
            values_by_series = [[] for _ in series_names]
        if len(pairs) != len(series_names):
            raise ValueError("Each chart category must have the same data series.")
        categories.append(category)
        for index, (_, value) in enumerate(pairs):
            values_by_series[index].append(_number(value))
    return categories, series_names, values_by_series


def _series(prompt):
    parsed = []
    matches = SERIES_PATTERN.findall(prompt) or NAMED_POINTS_PATTERN.findall(prompt)
    for name, coordinates in matches:
        points = PAIR_PATTERN.findall(coordinates)
        if points:
            parsed.append((name.strip(), [(year, _number(value)) for year, value in points]))
    return parsed


def _text(value):
    return html.escape(str(value), quote=True)


def _wrapped_title(title):
    words = title.split()
    lines = []
    line = ""
    for word in words:
        if line and len(line) + len(word) + 1 > 66:
            lines.append(line)
            line = ""
        line = f"{line} {word}".strip()
    if line:
        lines.append(line)
    return "".join(
        f'<tspan x="500" dy="{0 if index == 0 else 24}">{_text(value)}</tspan>'
        for index, value in enumerate(lines[:2])
    )


def _header(title, description):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 640" role="img" aria-labelledby="chart-title chart-desc">
<title id="chart-title">{_text(title)}</title>
<desc id="chart-desc">{_text(description)}</desc>
<rect width="1000" height="640" rx="18" fill="#ffffff"/>
<text x="500" y="43" text-anchor="middle" fill="#172033" font-family="Arial,sans-serif" font-size="21" font-weight="700">{_wrapped_title(title)}</text>'''


def _legend(series, x=790, y=152):
    parts = ['<g font-family="Arial,sans-serif" font-size="14" fill="#334155">']
    for series_index, (name, _) in enumerate(series):
        row_y = y + series_index * 31
        color = COLORS[series_index % len(COLORS)]
        parts.append(
            f'<rect x="{x}" y="{row_y - 12}" width="15" height="15" rx="3" fill="{color}"/>'
            f'<text x="{x + 24}" y="{row_y}" font-weight="600">{_text(name)}</text>'
        )
    parts.append("</g>")
    return "".join(parts)


def _cartesian(title, description, categories, series_names, series_values,
               chart_type, y_label, maximum, stacked=False):
    left, top, width, height = 88, 132, 650, 355
    bottom = top + height
    max_value = maximum if maximum > 0 else 1
    step = max_value / 5
    parts = [_header(title, description)]
    parts.append(f'<g font-family="Arial,sans-serif" fill="#475569">')
    for tick in range(6):
        value = step * tick
        y = bottom - height * tick / 5
        label = f"{value:,.0f}" if value.is_integer() else f"{value:,.1f}"
        parts.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{left + width}" y2="{y:.1f}" '
            f'stroke="#e2e8f0" stroke-width="1"/>'
            f'<text x="{left - 12}" y="{y + 5:.1f}" text-anchor="end" font-size="13">{label}</text>'
        )
    parts.append(
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom}" stroke="#64748b"/>'
        f'<line x1="{left}" y1="{bottom}" x2="{left + width}" y2="{bottom}" stroke="#64748b"/>'
    )

    count = max(1, len(categories))
    group_width = width / count
    if chart_type == "line":
        for series_index, values in enumerate(series_values):
            color = COLORS[series_index % len(COLORS)]
            coordinates = []
            for index, value in enumerate(values):
                x = left + group_width * (index + 0.5)
                y = bottom - value / max_value * height
                coordinates.append((x, y, value))
            point_list = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in coordinates)
            parts.append(
                f'<polyline points="{point_list}" fill="none" stroke="{color}" '
                f'stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
            )
            for x, y, value in coordinates:
                parts.append(
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{color}" stroke="#fff" stroke-width="2"/>'
                    f'<text x="{x:.1f}" y="{y - 12:.1f}" text-anchor="middle" '
                    f'font-family="Arial,sans-serif" font-size="13" font-weight="700" fill="#172033">'
                    f'{value:,.0f}</text>'
                )
    else:
        series_count = max(1, len(series_values))
        bar_width = min(48, group_width * 0.68 / series_count)
        for category_index in range(count):
            center = left + group_width * (category_index + 0.5)
            if stacked:
                accumulated = 0
                for series_index, values in enumerate(series_values):
                    value = values[category_index]
                    segment_height = value / max_value * height
                    y = bottom - (accumulated + value) / max_value * height
                    x = center - bar_width / 2
                    color = COLORS[series_index % len(COLORS)]
                    parts.append(
                        f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" '
                        f'height="{segment_height:.1f}" fill="{color}"/>'
                    )
                    if segment_height > 19:
                        parts.append(
                            f'<text x="{center:.1f}" y="{y + segment_height / 2 + 5:.1f}" '
                            f'text-anchor="middle" font-family="Arial,sans-serif" font-size="12" '
                            f'font-weight="700" fill="#fff">{value:,.0f}</text>'
                        )
                    accumulated += value
            else:
                for series_index, values in enumerate(series_values):
                    value = values[category_index]
                    x = center + (series_index - (series_count - 1) / 2) * bar_width - bar_width / 2
                    y = bottom - value / max_value * height
                    bar_height = bottom - y
                    color = COLORS[series_index % len(COLORS)]
                    parts.append(
                        f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" '
                        f'height="{bar_height:.1f}" rx="3" fill="{color}"/>'
                        f'<text x="{x + bar_width / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" '
                        f'font-family="Arial,sans-serif" font-size="12" font-weight="700" '
                        f'fill="#172033">{value:,.0f}</text>'
                    )
    for index, category in enumerate(categories):
        x = left + group_width * (index + 0.5)
        parts.append(
            f'<text x="{x:.1f}" y="{bottom + 25}" text-anchor="middle" '
            f'font-family="Arial,sans-serif" font-size="13" fill="#334155">{_text(category)}</text>'
        )
    if y_label:
        parts.append(
            f'<text x="24" y="{top + height / 2}" transform="rotate(-90 24 {top + height / 2})" '
            f'text-anchor="middle" font-family="Arial,sans-serif" font-size="13" fill="#475569">'
            f'{_text(y_label)}</text>'
        )
    if len(series_names) > 1:
        parts.append(_legend(list(zip(series_names, series_values))))
    elif series_names:
        parts.append(_legend([(series_names[0], series_values[0])]))
    parts.append("</g></svg>")
    return "".join(parts)


def _pie_chart(prompt, title):
    values = [
        (label.strip(), _number(value), unit)
        for label, value, unit in PIE_VALUE_PATTERN.findall(prompt)
    ]
    if len(values) < 3:
        raise ValueError("Pie chart prompt must include at least three labeled values.")
    total = sum(value for _, value, _ in values)
    center_x, center_y, radius = 350, 360, 190
    cursor = -math.pi / 2
    parts = [_header(title, "; ".join(f"{name}: {value:g}{unit}" for name, value, unit in values))]
    for index, (name, value, unit) in enumerate(values):
        angle = value / total * 2 * math.pi
        end = cursor + angle
        x1 = center_x + radius * math.cos(cursor)
        y1 = center_y + radius * math.sin(cursor)
        x2 = center_x + radius * math.cos(end)
        y2 = center_y + radius * math.sin(end)
        large_arc = 1 if angle > math.pi else 0
        color = COLORS[index % len(COLORS)]
        parts.append(
            f'<path d="M {center_x} {center_y} L {x1:.2f} {y1:.2f} '
            f'A {radius} {radius} 0 {large_arc} 1 {x2:.2f} {y2:.2f} Z" '
            f'fill="{color}" stroke="#fff" stroke-width="3"/>'
        )
        cursor = end
    parts.append('<g font-family="Arial,sans-serif" font-size="15" fill="#334155">')
    for index, (name, value, unit) in enumerate(values):
        y = 206 + index * 52
        display_value = f"{value:g}{unit}"
        parts.append(
            f'<rect x="625" y="{y - 15}" width="19" height="19" rx="4" fill="{COLORS[index % len(COLORS)]}"/>'
            f'<text x="658" y="{y}" font-weight="600">{_text(name)}</text>'
            f'<text x="940" y="{y}" text-anchor="end" fill="#172033" font-weight="700">{_text(display_value)}</text>'
        )
    parts.append("</g></svg>")
    return "".join(parts)


def render_chart(prompt):
    """Convert a supported chart prompt to an accessible, data-labeled SVG."""
    title = _title(prompt)
    lowered = prompt.casefold()
    if "pie chart" in lowered:
        return _pie_chart(prompt, title)

    y_label = _axis_label(prompt, "Y")
    if "dual-line" in lowered or "dual line" in lowered:
        series = _series(prompt)
        if len(series) < 2:
            raise ValueError("Dual-line chart prompt must define two named data series.")
        categories = [year for year, _ in series[0][1]]
        if any([year for year, _ in points] != categories for _, points in series[1:]):
            raise ValueError("Dual-line chart series must use the same years.")
        names = [name for name, _ in series]
        values = [[value for _, value in points] for _, points in series]
        maximum = _axis_maximum(prompt, [value for row in values for value in row])
        return _cartesian(
            title, "; ".join(f"{name}: {row}" for name, row in zip(names, values)),
            categories, names, values, "line", y_label, maximum,
        )

    if "line graph" in lowered or "line chart" in lowered:
        points = [(year, _number(value)) for year, value in PAIR_PATTERN.findall(prompt)]
        if not points:
            points = [
                (year, _number(value))
                for year, value in re.findall(
                    r"\b(19\d{2}|20\d{2})\s*:\s*([\d,]+(?:\.\d+)?)\s*%?",
                    prompt,
                )
            ]
        if len(points) < 3:
            raise ValueError("Line chart prompt must include at least three (year, value) points.")
        categories = [year for year, _ in points]
        values = [[value for _, value in points]]
        maximum = _axis_maximum(prompt, values[0])
        return _cartesian(
            title, "; ".join(f"{year}: {value:g}" for year, value in points),
            categories, ["Values"], values, "line", y_label, maximum,
        )

    categories, series_names, values = _groups(prompt)
    if categories:
        stacked = "stacked bar" in lowered
        maximum = _axis_maximum(
            prompt,
            [
                sum(row[index] for row in values) if stacked else row[index]
                for index in range(len(categories))
                for row in values
            ],
        )
        return _cartesian(
            title, "; ".join(
                f"{category}: " + ", ".join(
                    f"{name} {values[series_index][index]:g}"
                    for series_index, name in enumerate(series_names)
                )
                for index, category in enumerate(categories)
            ),
            categories, series_names, values,
            "bar", y_label, maximum, stacked=stacked,
        )

    bars = re.findall(r"\bStore\s+([A-Z])\s*=\s*([\d,]+(?:\.\d+)?)", prompt)
    if len(bars) >= 3:
        categories = [f"Store {name}" for name, _ in bars]
        values = [[_number(value) for _, value in bars]]
        maximum = _axis_maximum(prompt, values[0])
        return _cartesian(
            title, "; ".join(f"{name}: {value:g}" for name, value in zip(categories, values[0])),
            categories, ["Books Sold"], values, "bar", y_label, maximum,
        )

    raise ValueError("No supported chart data could be read from this image prompt.")
