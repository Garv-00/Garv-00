import os
import json
import urllib.request
from pathlib import Path

USERNAME = "Garv-00"
TOKEN = os.environ["GH_TOKEN"]

CELL = 17
DOT = 13
COLS = 53
ROWS = 7
INITIAL_LENGTH = 4
STEP_DURATION = 0.09
HEAD_SIZE = 15
MIN_TAIL_SIZE = 5.5
TAPER_RATE = 0.85

query = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks {
          contributionDays {
            contributionCount
            weekday
          }
        }
      }
    }
  }
}
"""

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({
        "query": query,
        "variables": {"login": USERNAME}
    }).encode(),
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "NEXUS-Snake"
    }
)

with urllib.request.urlopen(request) as response:
    data = json.load(response)

if data.get("errors"):
    raise RuntimeError(data["errors"])

weeks = data["data"]["user"]["contributionsCollection"][
    "contributionCalendar"
]["weeks"]

grid = {}

for x, week in enumerate(weeks[-COLS:]):
    for day in week["contributionDays"]:
        grid[(x, day["weekday"])] = day["contributionCount"]

path = []

for x in range(COLS):
    rows = range(ROWS) if x % 2 == 0 else range(ROWS - 1, -1, -1)
    for y in rows:
        path.append((x, y))

padding = [
    (-i, 0)
    for i in range(INITIAL_LENGTH, 0, -1)
]

route = padding + path
frames = []
eaten = {}
length = INITIAL_LENGTH

for i, position in enumerate(route):
    if grid.get(position, 0) > 0 and position not in eaten:
        eaten[position] = i
        length += 1

    body = route[max(0, i - length + 1):i + 1]
    frames.append(list(reversed(body)))

duration = (len(frames) + 15) * STEP_DURATION
max_length = max(map(len, frames))

def generate_svg(filename, dark=True):
    colors = (
        ["#161b22", "#143B42", "#22766E", "#36A99B", "#5AF5DA"]
        if dark else
        ["#ebedf0", "#b5e8df", "#79d4c7", "#32B8AC", "#147D73"]
    )

    snake_color = "#5AF5DA" if dark else "#147D73"

    width = COLS * CELL + 16
    height = ROWS * CELL + 40

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}">',
        '<style>'
    ]

    for (x, y), frame in eaten.items():
        percent = frame * STEP_DURATION / duration * 100

        svg.append(
            f'@keyframes eat{x}_{y} {{'
            f'0%, {max(0, percent - 0.01):.4f}% '
            f'{{fill:var(--original)}}'
            f'{percent:.4f}%,100% {{fill:{colors[0]}}}'
            f'}}'
        )

    for segment in range(max_length):
        svg.append(f'@keyframes segment{segment} {{')

        previous = None

        for i, body in enumerate(frames):
            if segment < len(body):
                x, y = body[segment]
                visible = int(0 <= x < COLS and 0 <= y < ROWS)
            else:
                x, y = body[-1]
                visible = 0

            state = (x, y, visible)

            if state == previous:
                continue

            percent = i * STEP_DURATION / duration * 100

            svg.append(
                f'{percent:.4f}% {{'
                f'transform:translate({x * CELL + 8}px,'
                f'{y * CELL + 8}px);'
                f'opacity:{visible};'
                f'}}'
            )

            previous = state

        x, y, visible = previous
        final_percent = (len(frames) - 1) * STEP_DURATION / duration * 100

        svg.append(
            f'{final_percent:.4f}% {{'
            f'transform:translate({x * CELL + 8}px,'
            f'{y * CELL + 8}px);'
            f'opacity:{visible};'
            f'}}'
            f'100% {{'
            f'transform:translate({x * CELL + 8}px,'
            f'{y * CELL + 8}px);'
            f'opacity:0;'
            f'}}'
            f'}}'
        )

    svg.append('</style>')

    for x in range(COLS):
        for y in range(ROWS):
            count = grid.get((x, y), 0)

            level = (
                0 if count == 0 else
                1 if count <= 2 else
                2 if count <= 5 else
                3 if count <= 9 else 4
            )

            color = colors[level]
            animation = ""

            if (x, y) in eaten:
                animation = (
                    f'--original:{color};'
                    f'animation:eat{x}_{y} '
                    f'{duration}s steps(1,end) infinite;'
                )

            svg.append(
                f'<rect x="{x * CELL + 8}" '
                f'y="{y * CELL + 8}" '
                f'width="{DOT}" height="{DOT}" '
                f'rx="3" fill="{color}" '
                f'style="{animation}"/>'
            )

    for segment in reversed(range(max_length)):
        opacity = max(0.55, 1 - segment * 0.018)
        size = max(MIN_TAIL_SIZE, HEAD_SIZE - segment * TAPER_RATE)
        offset = (DOT - size) / 2
        radius = size * 0.30

        svg.append(
            f'<g style="opacity:0;'
            f'animation:segment{segment} '
            f'{duration}s linear infinite;">'
            f'<rect x="{offset:.2f}" y="{offset:.2f}" '
            f'width="{size:.2f}" height="{size:.2f}" '
            f'rx="{radius:.2f}" fill="{snake_color}" '
            f'fill-opacity="{opacity:.3f}"/>'
        )

        svg.append('</g>')

    bar_y = ROWS * CELL + 22
    bar_width = (width - 16) / 4

    for i in range(4):
        svg.append(
            f'<rect x="{8 + i * bar_width}" '
            f'y="{bar_y}" width="{bar_width}" '
            f'height="8" fill="{colors[i + 1]}"/>'
        )

    svg.append('</svg>')

    Path(filename).parent.mkdir(parents=True, exist_ok=True)
    Path(filename).write_text("\n".join(svg), encoding="utf-8")


generate_svg(
    "dist/github-contribution-grid-snake-dark.svg",
    dark=True
)

generate_svg(
    "dist/github-contribution-grid-snake.svg",
    dark=False
)

print("NEXUS growing snake generated successfully.")
print(f"Initial length: {INITIAL_LENGTH}")
print(f"Final length: {max_length}")
print(f"Contribution squares eaten: {len(eaten)}")