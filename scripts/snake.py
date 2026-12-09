import os
import json
import random
import urllib.request
from pathlib import Path

USERNAME = "Garv-00"
CELL = 17
DOT = 13
COLS = 54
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


def fetch_grid():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": USERNAME}}).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "Content-Type": "application/json",
            "User-Agent": "NEXUS-Snake"
        }
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {(x, day["weekday"]): day["contributionCount"]
            for x, week in enumerate(weeks[-53:]) for day in week["contributionDays"]}


def cycle_route():
    route = [(0, y) for y in range(ROWS)]
    for x in range(1, COLS):
        ys = range(ROWS - 1, 0, -1) if x % 2 else range(1, ROWS)
        route.extend((x, y) for y in ys)
    route.extend((x, 0) for x in range(COLS - 1, 0, -1))
    edges = {frozenset((p, q)) for p, q in zip(route, route[1:] + route[:1])}
    for _ in range(3500):
        x, y = random.randrange(COLS - 1), random.randrange(ROWS - 1)
        a, b, c, d = (x,y), (x+1,y), (x,y+1), (x+1,y+1)
        h = {frozenset((a,b)), frozenset((c,d))}
        v = {frozenset((a,c)), frozenset((b,d))}
        if h <= edges and not v & edges:
            candidate = (edges - h) | v
        elif v <= edges and not h & edges:
            candidate = (edges - v) | h
        else:
            continue
        adj = {}
        for p, q in candidate:
            adj.setdefault(p, []).append(q)
            adj.setdefault(q, []).append(p)
        trial = [route[0]]
        prev, cur = None, trial[0]
        while True:
            nxt = next(q for q in adj[cur] if q != prev)
            if nxt == trial[0]:
                break
            trial.append(nxt)
            prev, cur = cur, nxt
        if len(trial) == COLS * ROWS:
            edges, route = candidate, trial
    if random.random() < .5:
        route.reverse()
    shift = random.randrange(len(route))
    return route[shift:] + route[:shift]


def simulate(grid):
    route = cycle_route()
    food = {p for p, n in grid.items() if n > 0}
    body = list(reversed(route[-INITIAL_LENGTH:]))
    frames = [body[:]]
    eaten = {p: 0 for p in body if p in food}
    food.difference_update(eaten)
    for i, p in enumerate(route):
        grow = p in food and len(body) < len(route) - 1
        body = [p] + (body if grow else body[:-1])
        if p in food:
            food.remove(p)
            eaten[p] = len(frames)
        frames.append(body[:])
    loop = [body[:]]
    for p in route:
        body = [p] + body[:-1]
        loop.append(body[:])
    assert loop[0] == loop[-1]
    return frames, eaten, loop


def generate_svg(filename, grid, frames, eaten, loop, dark=True):
    colors = (["#161b22", "#143B42", "#22766E", "#36A99B", "#5AF5DA"] if dark else
              ["#ebedf0", "#b5e8df", "#79d4c7", "#32B8AC", "#147D73"])
    snake_color = "#5AF5DA" if dark else "#147D73"
    width = COLS * CELL + 16
    height = ROWS * CELL + 40
    duration = max(1, len(frames)-1) * STEP_DURATION
    max_length = max(map(len, frames))
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">', '<style>']
    for p, frame in eaten.items():
        x,y = p
        t = frame / max(1,len(frames)-1) * 100
        svg.append(f'@keyframes eat{x}_{y} {{0%,{max(0,t-.001):.5f}% {{fill:var(--original)}} {t:.5f}%,100% {{fill:{colors[0]}}}}}')
    for segment in range(max_length):
        svg.append(f'@keyframes segment{segment} {{')
        for i, body in enumerate(frames):
            x,y = body[min(segment,len(body)-1)]
            visible = int(segment < len(body))
            svg.append(f'{i/max(1,len(frames)-1)*100:.5f}% {{transform:translate({x*CELL+8}px,{y*CELL+8}px);opacity:{visible};}}')
        svg.append('}')
    loop_duration = (len(loop)-1) * STEP_DURATION
    for segment in range(max_length):
        svg.append(f'@keyframes roam{segment} {{')
        for i, body in enumerate(loop):
            x,y = body[segment]
            svg.append(f'{i/(len(loop)-1)*100:.5f}% {{transform:translate({x*CELL+8}px,{y*CELL+8}px);opacity:1;}}')
        svg.append('}')
    svg.append('</style>')
    for x in range(COLS):
        for y in range(ROWS):
            count = grid.get((x,y),0)
            level = 0 if count == 0 else 1 if count <= 2 else 2 if count <= 5 else 3 if count <= 9 else 4
            color = colors[level]
            animation = f'--original:{color};animation:eat{x}_{y} {duration}s steps(1,end) forwards;' if (x,y) in eaten else ''
            svg.append(f'<rect x="{x*CELL+8}" y="{y*CELL+8}" width="{DOT}" height="{DOT}" rx="3" fill="{color}" style="{animation}"/>')
    for segment in reversed(range(max_length)):
        size = max(MIN_TAIL_SIZE, HEAD_SIZE-segment*TAPER_RATE)
        offset = (DOT-size)/2
        opacity = max(.55,1-segment*.018)
        svg.append(f'<g style="opacity:0;animation:segment{segment} {duration}s linear forwards,roam{segment} {loop_duration}s linear {duration}s infinite;"><rect x="{offset:.2f}" y="{offset:.2f}" width="{size:.2f}" height="{size:.2f}" rx="{size*.3:.2f}" fill="{snake_color}" fill-opacity="{opacity:.3f}"/></g>')
    for i in range(4):
        w = (width-16)/4
        svg.append(f'<rect x="{8+i*w}" y="{ROWS*CELL+22}" width="{w}" height="8" fill="{colors[i+1]}"/>')
    svg.append('</svg>')
    Path(filename).parent.mkdir(parents=True,exist_ok=True)
    Path(filename).write_text('\n'.join(svg),encoding='utf-8')


if __name__ == '__main__':
    grid = fetch_grid()
    frames, eaten, loop = simulate(grid)
    generate_svg('dist/github-contribution-grid-snake-dark.svg',grid,frames,eaten,loop,True)
    generate_svg('dist/github-contribution-grid-snake.svg',grid,frames,eaten,loop,False)
