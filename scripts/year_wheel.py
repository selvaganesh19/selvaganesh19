"""Draw the last year of GitHub contributions as a 3D wheel: weeks go clockwise from the top,
weekdays are rings (Sunday inside), busier days are taller. Standard library only.

Usage: GITHUB_TOKEN=... python scripts/year_wheel.py <github-user>
"""
import json, os, sys, urllib.request
from datetime import date
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GLYPHS = json.loads((ROOT / 'scripts/glyphs.json').read_text(encoding='utf-8'))
W, H, CX, CY = 640, 500, 320, 256
TILT, CAMERA = radians(42), 1500
INNER, RING, BAR = 146, 18, 78
# ramp: none, then four steps from quiet to busy
THEMES = {
    'light': dict(ink='#1f2328', muted='#59636e', best='#1a7f5a', ramp=['#ebe4da', '#ecc3a0', '#d98f5c', '#b8602a', '#8a3d10']),
    'dark': dict(ink='#f0ebe3', muted='#a8a29a', best='#5fc9a0', ramp=['#21262d', '#6b3a1e', '#a4582b', '#dc7d43', '#ffb48a']),
}


def fetch(user, token):
    query = ('query($u:String!){user(login:$u){contributionsCollection{contributionCalendar'
             '{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}')
    request = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': query, 'variables': {'u': user}}).encode(),
                                     {'Authorization': f'Bearer {token}', 'User-Agent': 'year-wheel'})
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    if reply.get('errors') or not (reply.get('data') or {}).get('user'):
        raise SystemExit(f'GitHub returned no calendar: {reply.get("errors")}')
    calendar = reply['data']['user']['contributionsCollection']['contributionCalendar']
    return calendar['totalContributions'], [[(d['date'], d['weekday'], d['contributionCount']) for d in w['contributionDays']]
                                            for w in calendar['weeks']]


def project(x, y, z=0):
    k = CAMERA / (CAMERA - y * cos(TILT) - z * sin(TILT))
    return CX + x * k, CY + (y * sin(TILT) - z * cos(TILT)) * k


def shade(color, k):
    return '#' + ''.join(f'{round(int(color[i:i + 2], 16) * k):02x}' for i in (1, 3, 5))


def polygon(points, color):
    return f'<path fill="{color}" d="M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in points) + 'z"/>'


def text(s, x, y, size, color):
    """Outlined text centred on x, so the runner needs no fonts."""
    k = size / GLYPHS['upem']
    x -= sum(GLYPHS['glyphs'][c][0] for c in s) * k / 2
    out = ''
    for c in s:
        advance, d = GLYPHS['glyphs'][c]
        if d:
            out += f'<path fill="{color}" transform="translate({x:.1f} {y:.1f}) scale({k:.4f} {-k:.4f})" d="{d}"/>'
        x += advance * k
    return out


def height(count, peak):
    return 3 + (BAR * sqrt(count / peak) if count > 0 else 0)


def level(count, peak):
    """0 for an empty day, else 1 to 4. Square root, so one huge day does not flatten the rest."""
    return 0 if count <= 0 else min(4, 1 + int(sqrt(count / peak) * 4))


def render(total, weeks, theme):
    t = THEMES[theme]
    peak = max((d[2] for w in weeks for d in w), default=0)
    best_drawn = False
    step = 2 * pi / (len(weeks) + 1)  # one empty slot at the top separates today from a year ago
    bars, labels, last_label = [], '', -9
    for i, week in enumerate(weeks):
        a = -pi / 2 + step * (i + .5)
        b, mid = a + step * .84, a + step * .42
        first = next((date.fromisoformat(d[0]) for d in week if d[0].endswith('-01')), None)
        if first and i - last_label > 2:
            # behind the wheel, lift the label over the tallest bar near it
            near = max(d[2] for w in weeks[max(0, i - 1):i + 3] for d in w)
            lift = height(near, peak) if sin(mid) < 0 else 0
            x, y = project((INNER + 7 * RING + 20) * cos(mid), (INNER + 7 * RING + 20) * sin(mid), lift)
            labels += text(first.strftime('%b'), x, y + 5, 16, t['muted'])
            last_label = i
        for _, weekday, count in week:
            r0 = INNER + weekday * RING
            r1 = r0 + RING * .84
            lv = level(count, peak)
            z = height(count, peak)
            color = t['ramp'][lv]
            if count == peak and lv and not best_drawn:
                color, best_drawn = t['best'], True
            corners = [(r * cos(v), r * sin(v)) for r, v in ((r0, a), (r1, a), (r1, b), (r0, b))]
            # y component of each side's outward normal; positive means it faces the viewer
            normals = [-cos(a), sin(mid), cos(b), -sin(mid)]
            shape = ''
            for n, normal in enumerate(normals):
                if normal > 0:
                    p, q = corners[n], corners[(n + 1) % 4]
                    shape += polygon([project(*p), project(*q), project(*q, z), project(*p, z)], shade(color, .62 + .2 * normal))
            shape += polygon([project(*c, z) for c in corners], color)
            bars.append(((r0 + r1) / 2 * sin(mid), shape))
    bars.sort(key=lambda bar: bar[0])  # far to near
    middle = text(f'{total:,}', CX, CY + 6, 58, t['ink']) + text('contributions in the last year', CX, CY + 30, 17, t['muted'])
    if peak:
        middle += text(f'best day {peak}', CX, CY + 52, 17, t['best'])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            + labels + ''.join(shape for _, shape in bars) + middle + '</svg>\n')


if __name__ == '__main__':
    total, weeks = fetch(sys.argv[1], os.environ['GITHUB_TOKEN'])
    for theme in THEMES:
        (ROOT / f'profile/year-{theme}.svg').write_text(render(total, weeks, theme), encoding='utf-8', newline='\n')
