#!/usr/bin/env python3
"""Render supplied reasoning-diagram prompts as local, accessible SVGs."""

import html
import math
import re
import textwrap


COLORS = ["#2563eb", "#f97316", "#16a34a", "#9333ea"]


def _escape(value):
    return html.escape(str(value), quote=True)


def _svg(prompt, title, body, height=720):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {height}" role="img" data-generator="practice-diagrams" aria-labelledby="diagram-title diagram-desc">
<title id="diagram-title">{_escape(title)}</title>
<desc id="diagram-desc">{_escape(prompt)}</desc>
<rect width="1200" height="{height}" rx="16" fill="#ffffff"/>
<text x="600" y="44" text-anchor="middle" fill="#172033" font-family="Arial,sans-serif" font-size="24" font-weight="700">{_escape(title)}</text>
{body}
</svg>'''


def _text(x, y, value, size=17, anchor="middle", weight="400", fill="#172033"):
    return (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{fill}" '
        f'font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}">'
        f'{_escape(value)}</text>'
    )


def _wrapped(x, y, value, width=28, size=13, max_lines=4):
    lines = textwrap.wrap(value, width=width)[:max_lines]
    return "".join(
        _text(x, y + index * (size + 3), line, size, anchor="start", fill="#475569")
        for index, line in enumerate(lines)
    )


def _line(x1, y1, x2, y2, stroke="#334155", width=3, dash=None):
    dashed = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{stroke}" stroke-width="{width}"{dashed}/>'
    )


def _rect(x, y, width, height, fill="#ffffff", stroke="#334155", radius=0, sw=2):
    return (
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
    )


def _circle(x, y, radius, fill="#ffffff", stroke="#334155", sw=2):
    return (
        f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"/>'
    )


def _polygon(points, fill="#ffffff", stroke="#334155", sw=2):
    pairs = " ".join(f"{x},{y}" for x, y in points)
    return (
        f'<polygon points="{pairs}" fill="{fill}" stroke="{stroke}" '
        f'stroke-width="{sw}" stroke-linejoin="round"/>'
    )


def _regular_polygon(cx, cy, radius, sides, fill="#ffffff", rotation=-math.pi / 2):
    points = [
        (round(cx + radius * math.cos(rotation + 2 * math.pi * index / sides), 2),
         round(cy + radius * math.sin(rotation + 2 * math.pi * index / sides), 2))
        for index in range(sides)
    ]
    return _polygon(points, fill=fill)


def _shape(sides, cx, cy, radius, fill="#ffffff"):
    if sides == "circle":
        return _circle(cx, cy, radius, fill)
    return _regular_polygon(cx, cy, radius, int(sides), fill)


def _shape_sides(name):
    names = {
        "triangle": 3,
        "square": 4,
        "pentagon": 5,
        "hexagon": 6,
        "heptagon": 7,
        "octagon": 8,
    }
    return names.get(name.casefold(), "circle")


def _extract_options(prompt):
    matches = re.findall(
        r"Option \(([A-D])\):\s*(.*?)(?=Option \([A-D]\):|Crisp |$)",
        prompt,
        re.IGNORECASE | re.DOTALL,
    )
    return {label.upper(): re.sub(r"\s+", " ", detail).strip() for label, detail in matches}


def _option_card(label, description, x, y, width=220, height=220, draw_icon=None):
    parts = [
        _rect(x, y, width, height, "#f8fafc", "#cbd5e1", radius=12),
        _text(x + width / 2, y + 28, f"({label})", 18, weight="700"),
    ]
    if draw_icon:
        parts.append(draw_icon(x + width / 2, y + 100, description))
    else:
        parts.append(_icon_from_text(description, x + width / 2, y + 100, 54))
    parts.append(_wrapped(x + 14, y + height - 58, description, width=27, size=12, max_lines=3))
    return "".join(parts)


def _icon_from_text(description, cx, cy, radius=48):
    text = description.casefold()
    if "hexagon" in text:
        return _shape(6, cx, cy, radius)
    if "pentagon" in text:
        return _shape(5, cx, cy, radius)
    if "heptagon" in text:
        return _shape(7, cx, cy, radius)
    if "octagon" in text:
        return _shape(8, cx, cy, radius)
    if "triangle" in text:
        return _shape(3, cx, cy, radius)
    if "circle" in text and "square" not in text:
        return _circle(cx, cy, radius)
    if "diamond" in text:
        return _polygon(
            [(cx, cy - radius), (cx + radius, cy), (cx, cy + radius), (cx - radius, cy)]
        )
    if "star" in text or "spokes" in text or "wheel" in text:
        parts = [_circle(cx, cy, radius * 0.75)]
        count = 8 if "wheel" in text else 6
        for index in range(count):
            angle = 2 * math.pi * index / count
            parts.append(_line(
                cx + math.cos(angle) * radius * 0.25,
                cy + math.sin(angle) * radius * 0.25,
                cx + math.cos(angle) * radius,
                cy + math.sin(angle) * radius,
            ))
        return "".join(parts)
    if "rectangle" in text or "square" in text or "grid" in text:
        parts = [_rect(cx - radius, cy - radius * 0.7, radius * 2, radius * 1.4)]
        if "diagonal" in text or "grid" in text:
            parts.extend([
                _line(cx - radius, cy - radius * 0.7, cx + radius, cy + radius * 0.7),
                _line(cx + radius, cy - radius * 0.7, cx - radius, cy + radius * 0.7),
            ])
        return "".join(parts)
    if "arrow" in text:
        return (
            _line(cx - radius, cy, cx + radius * 0.6, cy)
            + _polygon([
                (cx + radius * 0.6, cy - 14),
                (cx + radius, cy),
                (cx + radius * 0.6, cy + 14),
            ], fill="#334155")
        )
    return _circle(cx, cy, radius * 0.7)


def _face_value(value):
    value = value.strip().rstrip(".")
    quoted = re.match(r"""['"](.+?)['"]""", value)
    if quoted:
        return quoted.group(1), None
    dots = re.match(r"(\d+)\s+black dots?", value, re.IGNORECASE)
    if dots:
        return dots.group(1), int(dots.group(1))
    color = re.match(r"(Red|Blue|Green|Yellow|White|Black)", value, re.IGNORECASE)
    if color:
        return color.group(1), None
    return value, None


def _cube(cx, cy, top, left, right, scale=1):
    t = 70 * scale
    half = 62 * scale
    top_fill = "#f8fafc"
    left_fill = "#e2e8f0"
    right_fill = "#cbd5e1"
    for label, color in ((top, top_fill), (left, left_fill), (right, right_fill)):
        if label.casefold() in {"red", "blue", "green", "yellow"}:
            color = {
                "red": "#fee2e2",
                "blue": "#dbeafe",
                "green": "#dcfce7",
                "yellow": "#fef3c7",
            }[label.casefold()]
            if label == top:
                top_fill = color
            elif label == left:
                left_fill = color
            else:
                right_fill = color
    points_top = [(cx, cy - t), (cx + half, cy - t / 2), (cx, cy), (cx - half, cy - t / 2)]
    points_left = [points_top[3], points_top[2], (cx, cy + t), (cx - half, cy + t / 2)]
    points_right = [points_top[1], points_top[2], (cx, cy + t), (cx + half, cy + t / 2)]
    parts = [
        _polygon(points_left, left_fill, sw=3),
        _polygon(points_right, right_fill, sw=3),
        _polygon(points_top, top_fill, sw=3),
    ]
    for value, x, y in (
        (top, cx, cy - t * 0.5),
        (left, cx - half * 0.48, cy + t * 0.25),
        (right, cx + half * 0.48, cy + t * 0.25),
    ):
        label, dots = _face_value(value)
        if dots:
            parts.append(_text(x, y + 6, label, 23 * scale, weight="700"))
        else:
            parts.append(_text(x, y + 6, label, 22 * scale, weight="700"))
    return "".join(parts)


def _parse_cubes(prompt, prefix):
    expression = (
        rf"{prefix}\s+show(?:s|ing)\s+.*?top face\s*=\s*(.*?),\s*"
        r"front-left face\s*=\s*(.*?),\s*front-right face\s*=\s*(.*?)(?:\.|$)"
    )
    match = re.search(expression, prompt, re.IGNORECASE)
    return tuple(value.strip() for value in match.groups()) if match else None


def _positions(prompt):
    positions = []
    for name in ("I", "II", "III"):
        faces = _parse_cubes(prompt, rf"Position {name}")
        if faces:
            positions.append((f"Position {name}", faces))
    return positions


def _render_dice_positions(prompt):
    positions = _positions(prompt)
    if len(positions) < 2:
        raise ValueError("Dice diagram must describe at least two positions.")
    body = []
    count = len(positions)
    spacing = 1050 / count
    for index, (name, faces) in enumerate(positions):
        cx = 600 - spacing * (count - 1) / 2 + spacing * index
        body.extend([
            _text(cx, 145, name, 23, weight="700"),
            _cube(cx, 315, *faces, scale=1.25),
        ])
    return _svg(prompt, "Compare the dice positions", "".join(body), 560)


def _net_cells(prompt):
    lowered = prompt.casefold()
    if "vertical column of 4 squares" in lowered:
        cells = {"1": (1, 0), "2": (1, 1), "3": (1, 2), "4": (1, 3), "5": (0, 1), "6": (2, 2)}
    elif "t-shaped unfolded" in lowered:
        cells = {"A": (0, 0), "B": (1, 0), "C": (2, 0), "D": (1, 1), "E": (1, 2), "F": (1, 3)}
    elif "cross-shaped open cube net" in lowered:
        cells = {"1": (1, 0), "2": (1, 1), "3": (1, 2), "4": (0, 1), "5": (2, 1), "6": (1, 3)}
    elif "z-shaped unfolded open cube net" in lowered:
        cells = {"1": (0, 0), "2": (1, 0), "3": (1, 1), "4": (1, 2), "5": (2, 2), "6": (0, 1)}
    elif "l-shaped / stepped unfolded open cube net" in lowered:
        cells = {"P": (0, 0), "Q": (0, 1), "R": (1, 1), "S": (1, 2), "T": (2, 2), "U": (2, 3)}
    else:
        match = re.search(
            r"vertical column of 4 squares \(from top to bottom: '([^']+)', '([^']+)', "
            r"'([^']+)', '([^']+)'\)",
            prompt,
            re.IGNORECASE,
        )
        if not match:
            raise ValueError("Unrecognized cube-net layout.")
        cells = {label: (1, index) for index, label in enumerate(match.groups())}
    return cells


def _render_cube_net(prompt):
    cells = _net_cells(prompt)
    body = [_text(265, 112, "Unfolded net", 19, weight="700")]
    min_x = min(x for x, _ in cells.values())
    min_y = min(y for _, y in cells.values())
    max_x = max(x for x, _ in cells.values())
    max_y = max(y for _, y in cells.values())
    size = min(66, 270 / (max_x - min_x + 1), 300 / (max_y - min_y + 1))
    origin_x = 265 - (max_x - min_x + 1) * size / 2
    origin_y = 140
    for label, (x, y) in cells.items():
        left = origin_x + (x - min_x) * size
        top = origin_y + (y - min_y) * size
        body.extend([
            _rect(left, top, size, size, "#f8fafc", "#334155", sw=2),
            _text(left + size / 2, top + size / 2 + 8, label, 22, weight="700"),
        ])
    body.append(_line(500, 140, 500, 530, "#cbd5e1", 2))
    body.append(_text(845, 112, "Folded-cube options", 19, weight="700"))
    for index, label in enumerate("ABCD"):
        faces = _parse_cubes(prompt, rf"Option \({label}\):\s*A 3D isometric cube")
        if not faces:
            raise ValueError(f"Cube-net prompt is missing option {label}.")
        x = 660 + (index % 2) * 270
        y = 200 + (index // 2) * 230
        body.extend([
            _text(x + 60, y - 18, f"({label})", 17, weight="700"),
            _cube(x + 60, y + 55, *faces, scale=0.68),
        ])
    return _svg(prompt, "Fold the cube net", "".join(body), 690)


def _render_counting(prompt):
    body = [_text(600, 110, "Count the triangles", 20, weight="700")]
    x, y, size = 380, 150, 440
    body.extend([
        _rect(x, y, size, size),
        _line(x, y, x + size, y + size),
        _line(x + size, y, x, y + size),
        _line(x + size / 2, y, x + size / 2, y + size),
        _circle(x + size / 2, y + size / 2, 5, fill="#2563eb", stroke="#2563eb"),
    ])
    for label, px, py in (
        ("A", x, y), ("B", x + size, y), ("C", x + size, y + size),
        ("D", x, y + size), ("O", x + size / 2, y + size / 2),
    ):
        body.append(_text(px + (12 if label != "O" else 15), py - 8, label, 15, weight="700"))
    return _svg(prompt, "Counting figures", "".join(body), 640)


def _render_classification(prompt):
    body = []
    options = _extract_options(prompt)
    for index, label in enumerate("ABCD"):
        description = options.get(label, "")
        sides = None
        shape_match = re.search(r"\b(triangle|square|pentagon|hexagon)\b", description, re.IGNORECASE)
        if shape_match:
            sides = _shape_sides(shape_match.group(1))
        dots_match = re.search(r"(\d+)\s+small black dots?", description, re.IGNORECASE)
        dots = int(dots_match.group(1)) if dots_match else 0
        cx = 165 + index * 290
        cy = 280
        body.extend([
            _text(cx, 145, f"({label})", 20, weight="700"),
            _shape(sides or 4, cx, cy, 88),
            _text(cx, 430, f"{dots} dots", 16),
        ])
        for dot in range(dots):
            angle = -math.pi / 2 + 2 * math.pi * dot / max(dots, 1)
            body.append(_circle(cx + math.cos(angle) * 33, cy + math.sin(angle) * 33, 5,
                                fill="#111827", stroke="#111827"))
    return _svg(prompt, "Odd figure out", "".join(body), 500)


def _render_sequence(prompt):
    lowered = prompt.casefold()
    body = []
    if "divided by two diagonals" in lowered:
        rows = []
        pattern = re.compile(
            r"(Figure \d+|Option \([A-D]\)):\s*(Top|Right|Bottom|Left) triangle is shaded black, "
            r"and the small dot is in the (Right|Left|Top|Bottom) triangle",
            re.IGNORECASE,
        )
        for label, shaded, dot_position in pattern.findall(prompt):
            rows.append((label, shaded.casefold(), dot_position.casefold()))
        for index, (label, shaded, dot_position) in enumerate(rows):
            x = 110 + index * 185
            y = 235 if index < 4 else 505
            if index == 4:
                x = 280
            elif index > 4:
                x = 465 + (index - 5) * 185
            body.extend([_text(x, y - 92, label, 15, weight="700"), _rect(x - 58, y - 58, 116, 116)])
            body.extend([
                _line(x - 58, y - 58, x + 58, y + 58, width=2),
                _line(x + 58, y - 58, x - 58, y + 58, width=2),
            ])
            triangles = {
                "top": [(x - 58, y - 58), (x + 58, y - 58), (x, y)],
                "right": [(x + 58, y - 58), (x + 58, y + 58), (x, y)],
                "bottom": [(x - 58, y + 58), (x + 58, y + 58), (x, y)],
                "left": [(x - 58, y - 58), (x - 58, y + 58), (x, y)],
            }
            body.append(_polygon(triangles[shaded], "#111827", "#111827", sw=1))
            dot_locations = {
                "top": (x, y - 28), "right": (x + 28, y),
                "bottom": (x, y + 28), "left": (x - 28, y),
            }
            dx, dy = dot_locations[dot_position]
            body.append(_circle(dx, dy, 5, "#dc2626", "#dc2626"))
    elif "radial spikes" in lowered:
        expression = re.compile(r"(Figure \d+|Option \([A-D]\)):\s*Circle has (\d+) radial spikes", re.I)
        rows = [(label, int(count)) for label, count in expression.findall(prompt)]
        for index, (label, count) in enumerate(rows):
            x = 110 + index * 185
            y = 235 if index < 4 else 505
            if index == 4:
                x = 280
            elif index > 4:
                x = 465 + (index - 5) * 185
            body.append(_text(x, y - 92, label, 15, weight="700"))
            body.append(_circle(x, y, 44))
            for spike in range(count):
                angle = 2 * math.pi * spike / count - math.pi / 2
                body.append(_line(x + math.cos(angle) * 43, y + math.sin(angle) * 43,
                                  x + math.cos(angle) * 63, y + math.sin(angle) * 63))
    elif "polygon in the center" in lowered and "orbiting the corners" in lowered:
        pattern = re.compile(
            r"(Figure \d+|Option \([A-D]\)):\s*A[n]? (\w+) \((\d+) sides\) with a black dot at the ([\w-]+) corner",
            re.I,
        )
        rows = [(label, _shape_sides(name), corner) for label, name, _, corner in pattern.findall(prompt)]
        for index, (label, sides, corner) in enumerate(rows):
            x = 110 + index * 185
            y = 235 if index < 4 else 505
            if index == 4:
                x = 280
            elif index > 4:
                x = 465 + (index - 5) * 185
            body.append(_text(x, y - 92, label, 15, weight="700"))
            body.append(_shape(sides, x, y, 45))
            corners = {
                "top-left": (x - 60, y - 60), "top-right": (x + 60, y - 60),
                "bottom-left": (x - 60, y + 60), "bottom-right": (x + 60, y + 60),
            }
            px, py = corners.get(corner.casefold(), (x, y))
            body.append(_circle(px, py, 6, fill="#111827", stroke="#111827"))
    elif "central '+' cross" in lowered:
        pattern = re.compile(
            r"(Figure \d+|Option \([A-D]\)):\s*Shaded circle is (?:in|back in) "
            r"(Top-Left|Top-Right|Bottom-Right|Bottom-Left) quadrant; "
            r"arrow at (Top-Left|Top-Right|Bottom-Right|Bottom-Left) points "
            r"(North|East|South|West)",
            re.IGNORECASE,
        )
        rows = pattern.findall(prompt)
        for index, (label, circle_position, arrow_position, direction) in enumerate(rows):
            x = 110 + index * 185
            y = 235 if index < 4 else 505
            if index == 4:
                x = 280
            elif index > 4:
                x = 465 + (index - 5) * 185
            body.extend([
                _text(x, y - 92, label, 15, weight="700"),
                _rect(x - 58, y - 58, 116, 116),
                _line(x, y - 58, x, y + 58, width=2),
                _line(x - 58, y, x + 58, y, width=2),
            ])
            quadrants = {
                "top-left": (x - 28, y - 28), "top-right": (x + 28, y - 28),
                "bottom-right": (x + 28, y + 28), "bottom-left": (x - 28, y + 28),
            }
            cx, cy = quadrants[circle_position.casefold()]
            body.append(_circle(cx, cy, 9, "#111827", "#111827"))
            ax, ay = quadrants[arrow_position.casefold()]
            vector = {
                "north": (0, -21), "east": (21, 0), "south": (0, 21), "west": (-21, 0),
            }[direction.casefold()]
            body.append(_line(ax - vector[0] / 2, ay - vector[1] / 2,
                              ax + vector[0] / 2, ay + vector[1] / 2, "#dc2626", 3))
    elif "staircase" in lowered:
        rows = []
        option_details = _extract_options(prompt)
        for label, detail in option_details.items():
            match = re.search(r"staircase of (\d+) columns", detail, re.IGNORECASE)
            if match:
                rows.append((label, int(match.group(1)), True))
            elif "4x4 full square grid" in detail.casefold():
                rows.append((label, 4, True))
        figures = re.findall(r"Figure (\d+):.*?(?:staircase of (\d+) columns|column of (\d+) squares|1 shaded black square)", prompt, re.I)
        for number, columns, first_col in figures:
            size = int(columns or first_col or 1)
            rows.append((f"Figure {number}", size, False))
        rows.sort(key=lambda row: (
            0 if row[0].startswith("Figure") else 1,
            int(re.search(r"\d+", row[0]).group()) if row[0].startswith("Figure")
            else ord(row[0][-1]),
        ))
        for index, (label, steps, is_option) in enumerate(rows):
            x = 115 + index * 185
            y = 250 if index < 4 else 515
            if index == 4:
                x = 280
            elif index > 4:
                x = 465 + (index - 5) * 185
            cell = min(22, 104 / steps)
            body.append(_text(x, y - 105, label, 15, weight="700"))
            if label in option_details and "4x4 full square grid" in option_details[label].casefold():
                for col in range(4):
                    for row in range(4):
                        body.append(_rect(x - 2 * cell + col * cell,
                                          y - 2 * cell + row * cell,
                                          cell, cell, "#ffffff", "#334155", sw=1))
            else:
                for col in range(steps):
                    for row in range(steps - col):
                        fill = "#111827" if col == 0 and row == steps - 1 else "#ffffff"
                        body.append(_rect(x - steps * cell / 2 + col * cell,
                                          y + steps * cell / 2 - (row + 1) * cell,
                                          cell, cell, fill, "#334155", sw=1))
    else:
        descriptions = _extract_options(prompt)
        for label, detail in descriptions.items():
            body.append(_option_card(label, detail, 50 + (ord(label) - 65) * 285, 290, 255, 250))
        body.extend(_wrapped(50, 130, prompt, width=120, size=15, max_lines=4))
    return _svg(prompt, "Figure series", "".join(body), 650)


def _render_reflection(prompt):
    options = _extract_options(prompt)
    body = []
    lowered = prompt.casefold()
    body.append(_text(600, 95, "Question figure", 18, weight="700"))
    if "b4k7m2" in lowered:
        body.append(_rect(370, 125, 460, 110, "#ffffff", "#334155", radius=8))
        body.append(_text(600, 193, "B4K7M2", 38, weight="700"))
        body.append(_line(875, 115, 875, 245, "#64748b", 3, "7 7"))
    elif "square box divided into four quadrants" in lowered:
        body.extend([
            _rect(515, 105, 170, 170),
            _line(600, 105, 600, 275),
            _line(515, 190, 685, 190),
            _polygon([(515, 105), (600, 105), (600, 190)], "#111827", "#111827"),
            _text(642, 158, "R", 25, weight="700"),
            _circle(558, 232, 9),
            _line(625, 220, 665, 260, "#111827", 3),
            _polygon([(657, 256), (670, 265), (668, 249)], "#111827", "#111827"),
        ])
    elif "teach" in lowered:
        body.append(_rect(405, 130, 390, 105, "#ffffff", "#334155", radius=3))
        body.append(_text(600, 198, "TEACH", 34, weight="700"))
        body.append(_polygon([(592, 116), (578, 139), (606, 139)], "#111827", "#111827"))
        body.append(_circle(744, 242, 7))
        body.append(_line(365, 260, 835, 260, "#64748b", 3, "7 7"))
    elif "3 equal boxes" in lowered:
        body.append(_rect(375, 130, 450, 110, "#ffffff", "#334155"))
        body.extend([_line(525, 130, 525, 240), _line(675, 130, 675, 240)])
        body.extend([
            _text(450, 199, "5", 31),
            _line(600, 207, 600, 170, "#111827", 5),
            _polygon([(590, 178), (600, 163), (610, 178)], "#111827", "#111827"),
            _text(750, 199, "F", 31),
        ])
        body.append(_line(350, 260, 850, 260, "#64748b", 3, "7 7"))
    elif "large circle containing" in lowered:
        body.extend([
            _circle(600, 182, 75),
            _line(600, 107, 600, 257),
            _polygon([(600, 108), (525, 182), (600, 182)], "#111827", "#111827"),
            _text(635, 155, "G", 22, weight="700"),
            _text(635, 222, "*", 26, weight="700"),
        ])
    else:
        body.extend([
            _rect(515, 105, 170, 150, "#ffffff", "#334155"),
            _line(600, 105, 600, 255),
            _circle(600, 105, 8, "#111827", "#111827"),
            _polygon([(600, 143), (654, 168), (600, 193)], "#ffffff"),
            _text(545, 224, "E", 21, weight="700"),
        ])
    for index, label in enumerate("ABCD"):
        description = options.get(label, f"Option {label}")
        x = 65 + index * 285
        y = 330
        body.append(_option_card(label, description, x, y, 250, 255))
    return _svg(prompt, "Mirror and water images", "".join(body), 650)


def _target_shape(prompt):
    lowered = prompt.casefold()
    if "hourglass" in lowered or "bow-tie geometric shape" in lowered:
        return _polygon([(0, -55), (48, 0), (0, 55), (-48, 0)]) + _line(-48, -55, 48, -55) + _line(-48, 55, 48, 55)
    if "lightning bolt" in lowered or "z-step" in lowered or "'z'-shaped" in lowered:
        return _line(-42, -44, 42, -44) + _line(42, -44, -42, 0) + _line(-42, 0, 42, 0) + _line(42, 0, -42, 48) + _line(-35, 44, -35, 63)
    if "flag/kite" in lowered or "right-pointing triangle" in lowered:
        return _line(0, -58, 0, 50) + _polygon([(0, -55), (55, -34), (0, -14)]) + _line(0, 50, -42, 50)
    if "wine-glass" in lowered or "v-shaped fork" in lowered:
        return _line(-42, -48, 0, 0) + _line(42, -48, 0, 0) + _line(0, 0, 0, 46) + _line(-45, 46, 45, 46)
    return _line(-45, -40, 45, -40) + _line(45, -40, -45, 40) + _line(-45, 40, 45, 40) + _line(45, 40, 45, 60)


def _render_embedded(prompt):
    options = _extract_options(prompt)
    body = [
        _text(230, 120, "Question Figure (X)", 20, weight="700"),
        f'<g transform="translate(230 250)">{_target_shape(prompt)}</g>',
        _text(770, 120, "Find the matching figure inside an option", 19, weight="700"),
    ]
    for index, label in enumerate("ABCD"):
        description = options.get(label, f"Option {label}")
        x = 500 + (index % 2) * 325
        y = 160 + (index // 2) * 250
        icon = _icon_from_text(description, x + 110, y + 92, 54)
        if label == "A" and ("exact" in description.casefold() or "hidden" in description.casefold()):
            icon += f'<g transform="translate({x + 110} {y + 92})">{_target_shape(prompt)}</g>'
        body.append(_option_card(label, description, x, y, 285, 215))
        if label == "A" and ("exact" in description.casefold() or "hidden" in description.casefold()):
            body.append(icon)
    return _svg(prompt, "Embedded figure", "".join(body), 700)


def _relation_icon(description, cx, cy):
    text = description.casefold()
    outer = re.search(r"(?:outer|large|a large)\s+(?:unshaded|shaded black)?\s*(circle|triangle|square|pentagon|hexagon)", text)
    shape = _shape_sides(outer.group(1)) if outer else "circle"
    body = [_shape(shape, cx, cy, 58, "#111827" if "outer shaded black" in text else "#ffffff")]
    if "containing" in text and "smaller" in text:
        inner = re.search(r"smaller\s+(?:shaded black|unshaded)?\s*(circle|triangle|square|pentagon|hexagon)", text)
        inner_shape = _shape_sides(inner.group(1)) if inner else "circle"
        body.append(_shape(inner_shape, cx, cy, 24, "#111827" if "smaller shaded black" in text else "#ffffff"))
    dots = re.search(r"(\d+)\s+small black circles?", text)
    if dots:
        count = int(dots.group(1))
        for index in range(count):
            angle = -math.pi / 2 + 2 * math.pi * index / max(count, 1)
            body.append(_circle(cx + math.cos(angle) * 43, cy + math.sin(angle) * 43, 4, "#111827", "#111827"))
    else:
        dots = re.search(r"(\d+)\s+black dots?", text)
        if dots:
            count = min(int(dots.group(1)), 6)
            for index in range(count):
                angle = -math.pi / 2 + 2 * math.pi * index / max(count, 1)
                body.append(_circle(cx + math.cos(angle) * 30, cy + math.sin(angle) * 30, 4, "#111827", "#111827"))
    if "divided vertically" in text:
        body.append(_line(cx, cy - 58, cx, cy + 58))
    if "divided horizontally" in text:
        body.append(_line(cx - 58, cy, cx + 58, cy))
    return "".join(body)


def _render_analogy(prompt):
    body = [_text(600, 100, "Figure 1 : Figure 2 :: Figure 3 : ?", 24, weight="700")]
    parts = []
    for index, label in enumerate(("Figure 1", "Figure 2", "Figure 3")):
        match = re.search(rf"{re.escape(label)}:\s*(.*?)(?=Figure \d:|Option \([A-D]\):|Crisp )", prompt, re.I | re.S)
        detail = re.sub(r"\s+", " ", match.group(1)).strip() if match else ""
        x = 180 + index * 320
        parts.extend([_rect(x - 105, 140, 210, 180, "#f8fafc", "#cbd5e1", radius=10),
                      _text(x, 170, label, 17, weight="700"),
                      _relation_icon(detail, x, 245)])
    body.extend(parts)
    options = _extract_options(prompt)
    for index, label in enumerate("ABCD"):
        description = options.get(label, f"Option {label}")
        x = 70 + index * 285
        body.extend([
            _rect(x, 400, 250, 220, "#f8fafc", "#cbd5e1", radius=10),
            _text(x + 125, 430, f"({label})", 18, weight="700"),
            _relation_icon(description, x + 125, 515),
        ])
    return _svg(prompt, "Figure analogy", "".join(body), 670)


def _render_folding(prompt):
    options = _extract_options(prompt)
    circular = "circular piece" in prompt.casefold() or "circular sheet" in prompt.casefold()
    body = []
    for index, title in enumerate(("Step 1", "Step 2", "Step 3")):
        cx = 205 + index * 395
        body.append(_text(cx, 125, title, 19, weight="700"))
        if circular:
            body.append(_circle(cx, 220, 62))
        else:
            body.append(_rect(cx - 62, 158, 124, 124))
        if index < 2:
            body.append(_line(cx + 82, 220, cx + 245, 220, "#2563eb", 3))
            body.append(_polygon([(cx + 245, 212), (cx + 261, 220), (cx + 245, 228)], "#2563eb", "#2563eb"))
    for index, label in enumerate("ABCD"):
        description = options.get(label, f"Option {label}")
        x = 80 + index * 280
        body.extend([
            _rect(x, 350, 245, 245, "#f8fafc", "#cbd5e1", radius=10),
            _text(x + 122, 380, f"({label})", 18, weight="700"),
        ])
        if circular:
            body.append(_circle(x + 122, 475, 65))
        else:
            body.append(_rect(x + 57, 410, 130, 130))
        holes = re.search(r"showing\s+(\d+)\s+([a-z]+)\s+(?:punches|holes|cuts)", description, re.I)
        count = int(holes.group(1)) if holes else 4
        for hole in range(min(count, 8)):
            angle = 2 * math.pi * hole / max(count, 1)
            hx = x + 122 + math.cos(angle) * 35
            hy = 475 + math.sin(angle) * 35
            if "diamond" in description.casefold() or "triangular" in description.casefold():
                body.append(_polygon([(hx, hy - 6), (hx + 6, hy), (hx, hy + 6), (hx - 6, hy)], "#111827", "#111827"))
            else:
                body.append(_circle(hx, hy, 5, "#111827", "#111827"))
        body.append(_wrapped(x + 12, 565, description, width=31, size=11, max_lines=2))
    return _svg(prompt, "Paper folding and cutting", "".join(body), 650)


def _render_completion(prompt):
    options = _extract_options(prompt)
    body = [_text(250, 120, "Complete the pattern", 19, weight="700"),
            _rect(100, 150, 300, 300, "#ffffff", "#334155", sw=3),
            _circle(250, 300, 110), _circle(250, 300, 68),
            _line(100, 150, 400, 450), _line(400, 150, 100, 450),
            _rect(250, 300, 150, 150, "#ffffff", "#334155", sw=3),
            _text(325, 385, "?", 50, weight="700")]
    for index, label in enumerate("ABCD"):
        x = 490 + (index % 2) * 300
        y = 150 + (index // 2) * 255
        description = options.get(label, f"Option {label}")
        body.extend([
            _rect(x, y, 250, 220, "#f8fafc", "#cbd5e1", radius=10),
            _text(x + 125, y + 30, f"({label})", 18, weight="700"),
            _circle(x + 125, y + 120, 55),
            _circle(x + 125, y + 120, 34),
            _line(x + 70, y + 65, x + 180, y + 175),
            _wrapped(x + 15, y + 190, description, width=30, size=11, max_lines=2),
        ])
    return _svg(prompt, "Complete the figure", "".join(body), 680)


def render_reasoning_diagram(prompt):
    """Render a supported non-verbal reasoning prompt to a vector diagram."""
    lowered = prompt.casefold()
    if "different positions" in lowered and "position i" in lowered:
        return _render_dice_positions(prompt)
    if "unfolded" in lowered and "net" in lowered and "option (a)" in lowered:
        return _render_cube_net(prompt)
    if "mirror line" in lowered or "water line" in lowered or "mirror is placed" in lowered:
        return _render_reflection(prompt)
    if "question figure (x)" in lowered and "option figures" in lowered:
        return _render_embedded(prompt)
    if "figure analogy" in lowered:
        return _render_analogy(prompt)
    if "figure series" in lowered or "four problem boxes in a row" in lowered:
        return _render_sequence(prompt)
    if "paper is folded" in lowered or "paper folding" in lowered or "folding/cutting" in lowered:
        return _render_folding(prompt)
    if "counting triangles" in lowered or "large square abcd" in lowered:
        return _render_counting(prompt)
    if "odd figure out" in lowered or "three are alike" in lowered or "four square option boxes side by side" in lowered:
        return _render_classification(prompt)
    if "quadrant missing" in lowered or "missing quadrant" in lowered:
        return _render_completion(prompt)
    raise ValueError("No supported reasoning diagram type could be read from this prompt.")
