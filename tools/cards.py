"""Draw stats.svg, the twin of the streak card (same size, layout and tokyonight colors).

Usage: GITHUB_TOKEN=... python3 tools/cards.py <login> <output dir>
"""
import json, os, sys, urllib.request

# Updated by hand: Twinova, Tiles Triolet, cub3D, so_long, battleship / public 42 projects (C++ modules count as one).
GAMES, PROJECTS_42 = 5, 10
BLUE, PURPLE, GREEN = "#70A5FD", "#BF91F3", "#38BDAE"
GAMEPAD = ("M-8-7H8A8 8 0 0 1 16 1L17 7A4 4 0 0 1 10 10L6 6H-6L-10 10A4 4 0 0 1-17 7L-16 1A8 8 0 0 1-8-7Z"
           "M-9-4V-1.5H-11.5V.5H-9V3H-7V.5H-4.5V-1.5H-7V-4ZM6-1A1.6 1.6 0 1 0 6 2.2 1.6 1.6 0 1 0 6-1ZM10-4A1.6 1.6 0 1 0 10-.8 1.6 1.6 0 1 0 10-4Z")


def api(path):
    req = urllib.request.Request("https://api.github.com/" + path, headers={
        "Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-cards"})
    return json.load(urllib.request.urlopen(req, timeout=30))


def text(x, y, s, size, color, weight, delay):
    return (f'<text x="{x}" y="{y}" text-anchor="middle" font-family="\'Segoe UI\', Ubuntu, sans-serif" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" style="opacity:0;animation:fadein .5s linear forwards {delay}s">{s}</text>')


def card(repos):
    side = lambda x, n, label, sub, t: (text(x, 80, f"{n:,}", 28, BLUE, 700, t) + text(x, 116, label, 14, BLUE, 400, t + .1)
                                        + text(x, 146, sub, 12, GREEN, 400, t + .2))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 495 195" width="495" height="195" role="img" aria-label="{GAMES} games, {repos} public repositories, {PROJECTS_42} projects at 42">
<style>@keyframes fadein{{to{{opacity:1}}}}</style>
<rect x=".5" y=".5" width="494" height="194" rx="4.5" fill="#1A1B27" stroke="#E4E2E2"/>
<path d="M165 28V170M330 28V170" stroke="#E4E2E2"/>
<circle cx="247.5" cy="71" r="40" fill="none" stroke="{BLUE}" stroke-width="5"/>
<ellipse cx="247.5" cy="31" rx="21" ry="14" fill="#1A1B27"/>
<path transform="translate(247.5 30)" d="{GAMEPAD}" fill="{BLUE}" fill-rule="evenodd"/>
{side(82.5, GAMES, "Games", "2 mobile, 3 in C/C++", .6)}
{text(247.5, 80, repos, 28, PURPLE, 700, .4)}{text(247.5, 140, "Projects", 14, PURPLE, 700, .9)}{text(247.5, 166, "Public repos", 12, GREEN, 400, .9)}
{side(412.5, PROJECTS_42, "42 Projects", "C and C++", 1.2)}
</svg>
'''


if __name__ == "__main__":
    login, out = sys.argv[1:]
    svg = card(api(f"users/{login}")["public_repos"])
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "stats.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
