"""Draw card.svg, the wide profile card: games and projects on the left, contributions and streaks on the right.

Usage: GITHUB_TOKEN=... python3 tools/cards.py <login> <output dir>
"""
import json, os, sys, urllib.request
from datetime import date, timedelta

# Updated by hand: Twinova, Tiles Triolet, cub3D, so_long, battleship / public 42 projects (C++ modules count as one).
GAMES, PROJECTS_42 = 5, 10
BLUE, PURPLE, GREEN = "#70A5FD", "#BF91F3", "#38BDAE"
GAMEPAD = ("M-8-7H8A8 8 0 0 1 16 1L17 7A4 4 0 0 1 10 10L6 6H-6L-10 10A4 4 0 0 1-17 7L-16 1A8 8 0 0 1-8-7Z"
           "M-9-4V-1.5H-11.5V.5H-9V3H-7V.5H-4.5V-1.5H-7V-4ZM6-1A1.6 1.6 0 1 0 6 2.2 1.6 1.6 0 1 0 6-1ZM10-4A1.6 1.6 0 1 0 10-.8 1.6 1.6 0 1 0 10-4Z")
FLAME = ("M1.5.67C1.5.67 2.24 3.32 2.24 5.47 2.24 7.53.89 9.2-1.17 9.2-3.23 9.2-4.79 7.53-4.79 5.47L-4.76 5.11C-6.78 7.51-8 10.62-8 13.99"
         "-8 18.41-4.42 22 0 22 4.42 22 8 18.41 8 13.99 8 8.6 5.41 3.79 1.5.67ZM-.29 19C-2.07 19-3.51 17.6-3.51 15.86-3.51 14.24-2.46 13.1-.7 12.74"
         " 1.07 12.38 2.9 11.53 3.92 10.16 4.31 11.45 4.51 12.81 4.51 14.2 4.51 16.85 2.36 19-.29 19Z")


def query(q, **variables):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q, "variables": variables}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-cards"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        sys.exit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]


def fetch(login):
    """(public repositories, {day: contributions} since the account was created)."""
    user = query("query($l:String!){user(login:$l){createdAt repositories(ownerAffiliations:OWNER,privacy:PUBLIC){totalCount}}}", l=login)
    created, days = date.fromisoformat(user["createdAt"][:10]), {}
    for year in range(created.year, date.today().year + 1):
        weeks = query("query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t)"
                      "{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}",
                      l=login, f=f"{year}-01-01T00:00:00Z", t=f"{year}-12-31T23:59:59Z")["contributionsCollection"]["contributionCalendar"]["weeks"]
        for d in (d for w in weeks for d in w["contributionDays"]):
            days[date.fromisoformat(d["date"])] = d["contributionCount"]
    return user["repositories"]["totalCount"], {d: n for d, n in days.items() if created <= d <= date.today()}


def streaks(days):
    """(current, longest), each as (length, first day, last day). A quiet today does not break the streak."""
    longest = run = (0, None, None)
    last = max(days)
    for d, n in sorted(days.items()):
        if n:
            run = (run[0] + 1, run[1] or d, d)
            longest = max(longest, run, key=lambda r: r[0])
        elif d != last:
            run = (0, None, None)
    return run, longest


def span(first, last):
    day = lambda d: f"{d:%b} {d.day}, {d.year}"
    if first is None:
        return "No streak yet"
    return day(first) if first == last else f"{day(first)} - {day(last)}"


def text(x, y, s, size, color, weight, delay):
    return (f'<text x="{x}" y="{y}" text-anchor="middle" font-family="\'Segoe UI\', Ubuntu, sans-serif" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" style="opacity:0;animation:fadein .5s linear forwards {delay}s">{s}</text>')


def plain(x, n, label, sub):
    return text(x, 80, f"{n:,}", 28, BLUE, 700, .5) + text(x, 116, label, 14, BLUE, 400, .6) + text(x, 146, sub, 12, GREEN, 400, .7)


def ring(x, n, label, sub, icon, gap):
    return (f'<circle cx="{x}" cy="71" r="40" fill="none" stroke="{BLUE}" stroke-width="5"/><ellipse cx="{x}" cy="31" rx="{gap}" ry="16" fill="#1A1B27"/>{icon}'
            + text(x, 80, n, 28, PURPLE, 700, .4) + text(x, 140, label, 14, PURPLE, 700, .6) + text(x, 166, sub, 12, GREEN, 400, .7))


def card(repos, days):
    current, longest = streaks(days)
    total, since = sum(days.values()), min(days)
    icon = lambda x, y, d: f'<path transform="translate({x} {y})" d="{d}" fill="{BLUE}" fill-rule="evenodd"/>'
    items = [plain(82.5, GAMES, "Games", "2 mobile, 3 in C/C++"),
             ring(247.5, repos, "Projects", "Public repos", icon(247.5, 30, GAMEPAD), 21),
             plain(412.5, PROJECTS_42, "42 Projects", "C and C++"),
             plain(577.5, total, "Total Contributions", f"{since:%b} {since.day}, {since.year} - Present"),
             ring(742.5, current[0], "Current Streak", span(*current[1:]), icon(742.5, 19.5, FLAME), 13),
             plain(907.5, longest[0], "Longest Streak", span(*longest[1:]))]
    label = f"{GAMES} games, {repos} public repositories, {PROJECTS_42} projects at 42, {total} contributions, longest streak {longest[0]} days"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 990 195" width="990" height="195" role="img" aria-label="{label}">'
            '<style>@keyframes fadein{to{opacity:1}}</style>'
            f'<rect x=".5" y=".5" width="989" height="194" rx="6" fill="#1A1B27" stroke="#E4E2E2"/>'
            f'<path d="M165 28V170M330 28V170M495 28V170M660 28V170M825 28V170" stroke="#E4E2E2"/>{"".join(items)}</svg>\n')


def self_check():
    run = lambda ns: tuple(s[0] for s in streaks({date(2026, 1, 1) + timedelta(days=i): n for i, n in enumerate(ns)}))
    assert run([1, 1, 1, 0, 2, 0]) == (1, 3)  # a quiet today keeps yesterday's streak
    assert run([1, 1, 0, 0]) == (0, 2)
    assert run([0, 0]) == (0, 0)


if __name__ == "__main__":
    self_check()
    login, out = sys.argv[1:]
    svg = card(*fetch(login))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "card.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
