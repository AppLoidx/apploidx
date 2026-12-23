import json
import os
import urllib.request
from pathlib import Path

LOGIN = "AppLoidx"
WIDTH, GROUND, PITCH, CELL, ROWS = 848, 316, 16, 13, 14
CRAB, STEP = 4, 0.1
THEMES = {
    "dark": {"ink": "#f0f6fc", "muted": "#9198a1", "empty": "#1c2129", "low": "#30363d", "high": "#a8372a", "crab": "#f0442c", "eye": "#0d1117"},
    "light": {"ink": "#1f2328", "muted": "#59636e", "empty": "#eff2f5", "low": "#d1d9e0", "high": "#f5a899", "crab": "#f0442c", "eye": "#ffffff"},
}
GLYPHS = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "r": ["0000", "0000", "1011", "1100", "1000", "1000", "1000"],
    "t": ["010", "010", "111", "010", "010", "010", "011"],
    "h": ["1000", "1000", "1110", "1001", "1001", "1001", "1001"],
    "u": ["0000", "0000", "1001", "1001", "1001", "1001", "0111"],
}
QUERY = "query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}"


def fetch():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request) as response:
        calendar = json.load(response)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [sum(day["contributionCount"] for day in week["contributionDays"]) for week in calendar["weeks"]]
    return calendar["totalContributions"], weeks[-53:]


def mix(start, end, amount):
    pairs = zip(bytes.fromhex(start[1:]), bytes.fromhex(end[1:]))
    return "#" + "".join(f"{round(a + (b - a) * amount):02x}" for a, b in pairs)


def wordmark(word, size):
    path, left = "", 0
    for letter in word:
        for y, row in enumerate(GLYPHS[letter]):
            for x, bit in enumerate(row):
                if bit == "1":
                    path += f"M{(left + x) * size} {y * size}h{size}v{size}h-{size}z"
        left += len(GLYPHS[letter][0]) + 1
    return path


def climb(heights, peak):
    def spot(column):
        x = min(max(column * PITCH + CELL / 2 - 5.5 * CRAB, 0), WIDTH - 11 * CRAB)
        feet = range(int((x + 2 * CRAB) // PITCH), int((x + 9 * CRAB - 1) // PITCH) + 1)
        top = max(heights[i] for i in feet if i < len(heights))
        return x, GROUND - top * PITCH + PITCH - CELL - 6 * CRAB

    spots = [spot(column) for column in range(peak + 1)]
    frames = [(0, *spots[0])]
    for index, ((x, y), (next_x, next_y)) in enumerate(zip(spots, spots[1:])):
        corner = (x, next_y) if next_y < y else (next_x, y)
        frames += [(index + 0.5, *corner), (index + 1, next_x, next_y)]
    keyframes = "".join(f"{100 * t / max(peak, 1):.2f}%{{transform:translate({x}px,{y}px)}}" for t, x, y in frames)
    return keyframes, spots[-1]


def render(theme, total, weeks):
    top = max(max(weeks), 1)
    heights = [max(1, round(count / top * ROWS)) for count in weeks]
    keyframes, (x, y) = climb(heights, weeks.index(max(weeks)))
    seconds = max(weeks.index(max(weeks)), 1) * STEP
    cells = "".join(
        f'<path fill="{theme["empty"] if not count else mix(theme["low"], theme["high"], row / ROWS)}" d="M{column * PITCH} {GROUND - (row + 1) * PITCH + PITCH - CELL}h{CELL}v{CELL}h-{CELL}z"/>'
        for column, (count, height) in enumerate(zip(weeks, heights))
        for row in range(height)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 20 {WIDTH} {GROUND}" width="{WIDTH}" height="{GROUND}" role="img" aria-label="Arthur builds AI agents at Swipelux. {total:,} contributions in the last year.">
<style>
text{{font:16px ui-monospace,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace}}
.crab{{transform:translate({x}px,{y}px)}}
.eyes{{transform-origin:0 {2.5 * CRAB}px}}
@media (prefers-reduced-motion:no-preference){{
.crab{{animation:climb {seconds:.1f}s linear .6s backwards}}
.a,.b{{animation:step .24s steps(1) .6s {round(seconds / 0.24)}}}
.b{{animation-delay:.72s}}
.eyes{{animation:blink 4.5s steps(1) {seconds + 1:.1f}s infinite}}
}}
@keyframes climb{{{keyframes}}}
@keyframes step{{0%{{transform:translateY(-{CRAB}px)}}50%{{transform:none}}}}
@keyframes blink{{0%{{transform:scaleY(.25)}}4%{{transform:none}}}}
</style>
<path transform="translate(0,28)" fill="{theme["ink"]}" d="{wordmark("Arthur", 11)}"/>
<text x="0" y="142" fill="{theme["ink"]}">I build AI agents at Swipelux</text>
<text x="0" y="168" fill="{theme["muted"]}">{total:,} contributions in the last year</text>
{cells}
<g class="crab" fill="{theme["crab"]}" shape-rendering="crispEdges">
<path class="a" d="M{2 * CRAB} {5 * CRAB}h{CRAB}v{CRAB}h-{CRAB}zM{6 * CRAB} {5 * CRAB}h{CRAB}v{CRAB}h-{CRAB}z"/>
<path class="b" d="M{4 * CRAB} {5 * CRAB}h{CRAB}v{CRAB}h-{CRAB}zM{8 * CRAB} {5 * CRAB}h{CRAB}v{CRAB}h-{CRAB}z"/>
<path transform="scale({CRAB})" d="M2 0h1v1h5v-1h1v1h1v2h1v1h-1v1h-9v-1h-1v-1h1v-2h1z"/>
<path class="eyes" fill="{theme["eye"]}" d="M{3 * CRAB} {2 * CRAB}h{CRAB}v{CRAB}h-{CRAB}zM{7 * CRAB} {2 * CRAB}h{CRAB}v{CRAB}h-{CRAB}z"/>
</g>
</svg>
"""


if __name__ == "__main__":
    total, weeks = fetch()
    assets = Path(__file__).resolve().parent.parent / "assets"
    for name, theme in THEMES.items():
        (assets / f"hero-{name}.svg").write_text(render(theme, total, weeks))
