"""Build the two GitHub profile city images using only Python's standard library."""

import json
import math
import os
import random
from datetime import date, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

MONTHS = [
    "Янв",
    "Фев",
    "Мар",
    "Апр",
    "Май",
    "Июн",
    "Июл",
    "Авг",
    "Сен",
    "Окт",
    "Ноя",
    "Дек",
]
LEVELS = [
    "NONE",
    "FIRST_QUARTILE",
    "SECOND_QUARTILE",
    "THIRD_QUARTILE",
    "FOURTH_QUARTILE",
]
INK = "#11273e"
QUERY = """
query Profile($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionLevel } }
      }
    }
  }
}
"""


def calendar():
    payload = {
        "query": QUERY,
        "variables": {"login": os.environ["GITHUB_REPOSITORY_OWNER"]},
    }
    req = Request(
        "https://api.github.com/graphql",
        json.dumps(payload).encode(),
        {
            "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
            "Content-Type": "application/json",
        },
    )
    with urlopen(req, timeout=40) as response:
        result = json.load(response)
    if result.get("errors"):
        raise ValueError(result["errors"])
    weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"][
        "weeks"
    ]
    return {
        date.fromisoformat(day["date"]): LEVELS.index(day["contributionLevel"])
        for week in weeks
        for day in week["contributionDays"]
    }


def box(x, y, w, h, color, attrs=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" {attrs}/>'


def moving(body, name, duration, delay=0, easing="linear"):
    return (
        f'<g style="animation:{name} {duration}s {easing} {delay}s infinite">{body}</g>'
    )


def tree(x, season, rng):
    leaf, shadow, tip = [
        ("#408074", "#265566", "#e7fcff"),
        ("#ed9aa0", "#ac6176", "#ffe4da"),
        ("#89cf78", "#277756", "#b3ff5c"),
        ("#ee8b3c", "#9d4541", "#ffcb5b"),
    ][season]
    y = rng.randrange(142, 167)
    parts = [box(x - 2, y, 5, 194 - y, "#523d41")]
    for j in range(3):
        w = (6 + 4 * j) if season == 0 else [9, 15, 11][j]
        parts += [
            box(x - w, y + j * 8, w * 2, 11, shadow),
            box(x - w, y + j * 8, w * 2 - 5, 7, leaf),
            box(x - w + 3, y + j * 8 - 3, w, 5, tip),
        ]
    return "".join(parts)


CYCLE = 52
START_X = -30
END_X = 1100
PHASE = -9


def season_css(start, weeks):
    """Match the midpoint of each season transition to the first day of its month."""
    frames = [(0, None)]
    previous = start.month % 12 // 3
    for i in range(weeks * 7):
        current = (start + timedelta(days=i)).month % 12 // 3
        if current == previous:
            continue
        x = 49 + 17 * i / 7 - 24  # The nose leads the carriage centre.
        pct = 100 * (x - START_X) / (END_X - START_X)
        frames.extend([(pct - 1.4, previous), (pct + 1.4, current)])
        previous = current
    frames[0] = (0, start.month % 12 // 3)
    # The train is off-screen during the return to the first month.
    frames.extend([(96, previous), (100, frames[0][1])])
    css = []
    for season in range(4):
        keys = "".join(
            f"{pct:.3f}%{{opacity:{int(value == season)}}}" for pct, value in frames
        )
        css.append(f"@keyframes season{season}{{{keys}}}")
        css.append(
            f".s{season}{{animation:season{season} {CYCLE}s linear {PHASE}s infinite}}"
        )
    return "".join(css)


def seasonal(index, current, body):
    return f'<g class="s{index}" opacity="{int(index == current)}">{body}</g>'


def train_route(dark):
    """Move each car along the same gentle curves, leaving the grid intact."""
    train = Path(__file__).with_name("train.svg").read_text(encoding="utf-8")
    if not dark:
        train = train.replace("#ffd585", "#649ec2").replace("#ccd8cd", "#fff7de")
    pieces = [
        '<defs><g id="express">'
        + train
        + '</g><clipPath id="track"><rect x="48" y="255" width="926" height="122"/></clipPath></defs>',
        '<g clip-path="url(#track)">',
    ]
    css = []
    for car in range(3):
        frames = []
        for step in range(101):
            x = START_X + (END_X - START_X) * step / 100 - car * 52
            angle = (x - 57) * math.pi / 272
            y = 316 + 32 * math.sin(angle)
            tilt = math.degrees(math.atan(32 * math.pi / 272 * math.cos(angle)))
            frames.append(
                f"{step}%{{transform:translate({x:.1f}px,{y:.1f}px) rotate({tilt:.1f}deg)}}"
            )
        css.append(f"@keyframes car{car}{{{''.join(frames)}}}")
        # The source sprite contains three cars, with the cab at the right.
        sprite = f'<svg x="-27" y="-15" width="54" height="28" preserveAspectRatio="none" viewBox="{(2 - car) * 75} -6 75 26" overflow="hidden"><use href="#express"/></svg>'
        if car == 0:
            sprite += box(24, 4, 3, 2, "#fff9a6")
        if car < 2:
            sprite = box(-31, 4, 9, 3, "#142435") + sprite
        pieces.append(
            f'<g class="car" style="transform:translate({218 - 52 * car}px,316px);animation:car{car} {CYCLE}s linear {PHASE}s infinite">{sprite}</g>'
        )
    return "<style>" + "".join(css) + "</style>" + "".join(pieces) + "</g>"


def landscape(index, dark):
    rng = random.Random(26)
    parts = [
        tree(x, index, rng)
        for x in [5, 40, 141, 174, 314, 381, 499, 538, 637, 773, 881, 957, 996]
    ]
    ground = ["#e1f9ff", "#efb0b8", "#89cf78", "#f0ac48"][index]
    parts.append(box(0, 184, 1000, 10, ground))
    for x in range(0, 1000, 7):
        parts.append(box(x, 180 + x % 5, 5, 6, ground))
    colors = ["#fff", "#ffcfde", "#b3ff5c" if dark else "#fff4a8", "#ff9c31"]
    for i in range([108, 52, 27, 46][index]):
        x, y = rng.randrange(-65, 1000), rng.randrange(220)
        if index == 2:
            parts.append(
                moving(box(x, 147 + y % 45, 3, 3, colors[index]), "flash", 4, -i)
            )
        else:
            particle = box(x, y, 3 if index == 0 else 6, 3, colors[index])
            if index == 3:
                particle += box(x + 3, y - 2, 3, 3, "#ffd163")
            parts.append(
                moving(particle, "fall", rng.randrange(9, 18), -rng.randrange(17))
            )
    if index == 3:
        for i in range(66):
            drop = box(
                rng.randrange(-50, 1000),
                rng.randrange(215),
                1,
                10,
                "#a4dcec",
                'opacity=".65"',
            )
            parts.append(moving(drop, "fall", 1.9, -rng.random() * 2))
    return "".join(parts)


def render(days, dark, today):
    first, last = min(days), max(days)
    if len(days) < 360 or (last - first).days + 1 != len(days):
        raise ValueError("Incomplete contribution calendar")
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    weeks = (last - start).days // 7 + 1
    season = today.month % 12 // 3
    rng = random.Random(211)
    sky = (
        ("#122847", "#406990", "#497a80") if dark else ("#78b6db", "#c5e7ee", "#fff1c8")
    )
    horizon = (
        ["#849bb9", "#97638f", "#397e83", "#cb7659"]
        if dark
        else ["#e6f4ff", "#ffcbcc", "#fff1c8", "#ffb052"]
    )

    bg, fg = (INK, "#c8e8ed") if dark else ("#f0f7fa", "#193951")
    css = """
    @keyframes cloud { 50%{transform:translateX(47px)} }
    @keyframes flash { 45%,85%{opacity:.13} }
    @keyframes puff { 0%{opacity:0} 35%{opacity:.8} 100%{opacity:0;transform:translate(24px,-42px)} }
    @keyframes fall { from{transform:translate(0,-230px)} to{transform:translate(65px,225px)} }
    @keyframes red { 0%,35%,76%,100%{opacity:0} 36%,75%{opacity:1} }
    @media(max-width:540px){text{font-size:23px} text.month{font-size:21px}}
    @media(prefers-reduced-motion:reduce){*{animation:none!important}}
    """
    s = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="418" viewBox="0 0 1000 418">',
        "<title>Город активности GitHub</title>",
        f"<style>{css}{season_css(start, weeks)}</style>",
        '<defs><linearGradient id="sky" x2="0" y2="1">',
        *(
            f'<stop offset="{i / 2}" stop-color="{color}"/>'
            for i, color in enumerate(sky)
        ),
        '</linearGradient><clipPath id="view"><rect width="1000" height="418" rx="14"/></clipPath>',
        '<clipPath id="street"><rect width="1000" height="218"/></clipPath></defs>',
        '<g clip-path="url(#view)">',
        box(0, 0, 1000, 418, bg),
        '<g clip-path="url(#street)" shape-rendering="crispEdges">',
        box(0, 0, 1000, 203, "url(#sky)"),
    ]
    for index in range(4):
        tint = horizon[index]
        sky_layer = f'<defs><linearGradient id="tint{index}" x2="0" y2="1"><stop stop-color="{sky[0]}"/><stop offset="1" stop-color="{tint}"/></linearGradient></defs>'
        s.append(
            seasonal(
                index, season, sky_layer + box(0, 0, 1000, 196, f"url(#tint{index})")
            )
        )
    if dark:
        for i in range(72):
            s.append(box(rng.randrange(1000), rng.randrange(115), 2, 2, "#e5f7fb"))
    s.append(
        f'<circle cx="835" cy="54" r="32" fill="{"#fff2c0" if dark else "#ffd469"}"/>'
    )
    for x, y in [(32, 52), (293, 28), (612, 71), (870, 39)]:
        c = "#557da1" if dark else "#fffced"
        cloud = (
            box(x, y, 108, 7, c)
            + box(x + 18, y - 8, 63, 8, c)
            + box(x + 30, y - 16, 26, 8, c)
        )
        s.append(moving(cloud, "cloud", rng.randrange(25, 41), -x))
    # A distant ridge repeats the silhouette of the railway banner.
    for index, ridge in enumerate(["#6e98b9", "#7c92a5", "#52899a", "#ac7665"]):
        s.append(
            seasonal(
                index,
                season,
                f'<path d="M0 125L91 79L123 94L208 41L308 107L364 83L450 128L539 63L665 124L768 85L831 120L927 74L1000 113V190H0Z" fill="{ridge}" opacity=".57"/>',
            )
        )
    ridge_snow = [
        '<path d="M147 79L208 41L268 81L221 64L230 80L198 61L176 80L182 66Z M500 92L539 63L595 90L549 78L550 87L528 77Z" fill="#dcf6ff"/>'
    ]
    s.append(seasonal(0, season, ridge_snow[0]))
    snow = []
    for x in range(0, 1000, 26):
        y = rng.randrange(91, 154)
        s.append(box(x, y, 25, 196 - y, "#375d7b" if dark else "#79acbe"))
    # Align one building with each calendar column. Empty weeks get a low roof.
    for i in range(weeks):
        totals = sum(days.get(start + timedelta(days=i * 7 + j), 0) for j in range(7))
        x = 50 + 17 * i
        y = 177 - round(141 * (totals / 28) ** 0.62)
        tint = (
            ["#214c76", "#316b9e", "#356588"]
            if i < weeks // 2
            else ["#28604f", "#317858", "#3e9e4f"]
        )
        s += [
            box(x, y, 16, 195 - y, rng.choice(tint)),
            box(x + 12, y, 4, 195 - y, "#1b4352"),
            box(x, y, 16, 3, "#93c3c4"),
        ]
        snow.append(box(x, y - 2, 16, 5, "#def7ff"))
        if totals and i % 3 == 0:
            s.append(box(x + 3, y - 8, 8, 8, INK))
        if totals and i % 5 == 0:
            s.append(box(x + 7, y - 18, 2, 18, INK))
            s.append(moving(box(x + 6, y - 19, 4, 4, "#ff7957"), "flash", 3, -i))
        for row in range(y + 6, 178, 9):
            for col in [x + 2, x + 8]:
                lit = rng.random() < 0.54
                pane = box(
                    col,
                    row,
                    3,
                    5,
                    ("#ffdf91" if dark else "#cdf6f5") if lit else "#193952",
                )
                if lit and rng.random() < 0.19:
                    pane = moving(pane, "flash", rng.randrange(6, 14), -i, "steps(1)")
                s.append(pane)
    for x in [20, 427, 975]:
        s += [
            box(x, 103, 10, 90, INK),
            box(x, 105, 6, 78, "#ba6648"),
            box(x - 1, 102, 12, 5, "#f1ce99"),
        ]
        for j in range(4):
            s.append(moving(box(x + 2, 94, 8, 8, "#dae3e4"), "puff", 5, -1.25 * j))
    s.append(seasonal(0, season, "".join(snow)))
    s += [box(0, 194, 1000, 24, INK), box(0, 193, 1000, 4, "#91b3c3")]
    for x in range(0, 1000, 14):
        s.append(box(x, 198, 8, 4, "#6e8295"))
    for index in range(4):
        s.append(seasonal(index, season, landscape(index, dark)))
    s += [
        box(89, 148, 5, 64, INK),
        box(83, 137, 17, 31, INK),
        box(87, 154, 9, 9, "#b3ff5c"),
        moving(
            box(87, 154, 9, 9, "#275240") + box(87, 141, 9, 9, "#fd6241"),
            "red",
            17,
            -7,
            "steps(1)",
        ),
    ]
    s += [
        "</g>",
        '<g font-family="monospace" font-size="15" font-weight="bold" fill="'
        + fg
        + '">',
    ]
    for j, name in [(1, "Пн"), (3, "Ср"), (5, "Пт")]:
        s.append(f'<text x="9" y="{270 + j * 17}">{name}</text>')
    blue = (
        ["#223d54", "#275982", "#316b9e", "#7db1c7", "#a4f5e9"]
        if dark
        else ["#dce9f0", "#a7d6e7", "#68aecb", "#316b9e", "#1a406d"]
    )
    green = (
        ["#223d54", "#215840", "#3e9e4f", "#89cf78", "#b3ff5c"]
        if dark
        else ["#dce9f0", "#b1df93", "#74c570", "#3e9e4f", "#1b663e"]
    )
    for day, level in sorted(days.items()):
        col, row = divmod((day - start).days, 7)
        x, y = 50 + 17 * col, 258 + 17 * row
        if day.day == 1 and x < 955:
            s.append(
                f'<text class="month" x="{x}" y="246">{MONTHS[day.month - 1]}</text>'
            )
        color = (blue if col < weeks // 2 else green)[level]
        s.append(box(x, y, 14, 14, color, f'rx="2" data-date="{day}"'))
    s += ['<text x="312" y="404">Меньше</text>', '<text x="590" y="404">Больше</text>']
    for i in range(5):
        s += [
            box(423 + i * 32, 389, 14, 14, blue[i]),
            box(437 + i * 32, 389, 14, 14, green[i]),
        ]
    s.append(train_route(dark))
    return "\n".join(s + ["</g></g></svg>"])


if __name__ == "__main__":
    data = calendar()
    out = Path("dist")
    out.mkdir(exist_ok=True)
    for night in (True, False):
        name = "city-dark.svg" if night else "city-light.svg"
        (out / name).write_text(render(data, night, date.today()), encoding="utf-8")
