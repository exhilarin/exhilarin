"""Draw card.gif, the profile card: the last year's contribution calendar, where a Pac-Man hunts down
the nearest active day, above the numbers from cards.py.
A GIF, because browsers redraw an animated SVG all the time and it shakes while the page scrolls.

Usage: GITHUB_TOKEN=... python3 tools/pacman.py <login> <output dir>   (needs pillow, cairosvg and the Ubuntu font)
"""
import io, os, sys
from datetime import date
import cairosvg
from PIL import Image, ImageDraw
import cards
from cards import GREEN, PURPLE, query

EMPTY = "#24283B"
CLEAR = 255  # palette index of the transparent corners
LEVELS = {"NONE": EMPTY, "FIRST_QUARTILE": "#2C4470", "SECOND_QUARTILE": "#41639F", "THIRD_QUARTILE": "#5884CE", "FOURTH_QUARTILE": "#70A5FD"}
STEP, SIZE, LEFT, TOP = 18, 14, 20, 44  # pixels
WIDTH, HEIGHT, SCALE = 990, 364, 2
NUMBERS = 170  # where the numbers start, below the calendar
FRAMES, DELAY, REST = 6, 20, 1500  # frames per cell, milliseconds per frame (browsers slow down anything faster), pause before the refill
MOUTH = (5, 11, 18, 25, 32, 37, 40, 37, 32, 25, 18, 11)  # half opening in degrees, one per frame


def fetch_weeks(login):
    return query("query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{weeks{contributionDays{date weekday contributionLevel}}}}}}",
                 l=login)["contributionsCollection"]["contributionCalendar"]["weeks"]


def route(food, columns):
    """(corner points, {cell: step at which it is eaten}, total steps). Enters on the left, leaves on the right."""
    x, y, step, left, eaten = -3, 3, 0, set(food), {}
    points = [(0, x, y)]

    def walk(tx, ty):
        nonlocal x, y, step
        for dx, dy, n in ((1 if tx > x else -1, 0, abs(tx - x)), (0, 1 if ty > y else -1, abs(ty - y))):
            for _ in range(n):
                x, y, step = x + dx, y + dy, step + 1
                if (x, y) in left:
                    left.remove((x, y))
                    eaten[x, y] = step
            if n:
                points.append((step, x, y))

    while left:
        # The small pull to the left stops it from leaving single days behind.
        walk(*min(left, key=lambda c: (abs(c[0] - x) + abs(c[1] - y) + c[0] * .5, c)))
    walk(columns + 2, y)
    return points, eaten, step


def pacman(angle, mouth):
    """Smooth-edged Pac-Man, drawn four times larger and scaled down."""
    size = 20 * SCALE
    mask = Image.new("L", (size * 4, size * 4))
    ImageDraw.Draw(mask).pieslice((0, 0, size * 4 - 1, size * 4 - 1), angle + mouth, angle - mouth + 360, fill=255)
    return mask.resize((size, size), Image.LANCZOS)


def draw(weeks, repos, days):
    """(frames, durations in milliseconds)."""
    cells = {(x, d["weekday"]): d["contributionLevel"] for x, w in enumerate(weeks) for d in w["contributionDays"]}
    points, eaten, _ = route([c for c, level in cells.items() if level != "NONE"], len(weeks))
    box = lambda x, y, w, h: (x * SCALE, y * SCALE, (x + w) * SCALE - 1, (y + h) * SCALE - 1)

    months, month = "", None
    for x, w in enumerate(weeks):
        first = date.fromisoformat(w["contributionDays"][0]["date"])
        if first.month != month and first.day <= 7:
            months += cards.text(LEFT + x * STEP, TOP - 12, f"{first:%b}", 12, GREEN, anchor="start")
        month = first.month
    still = cairosvg.svg2png(cards.card(repos, days, HEIGHT, NUMBERS, months).encode(), scale=SCALE)
    board = Image.new("RGB", (WIDTH * SCALE, HEIGHT * SCALE), "#1A1B27")
    still = Image.open(io.BytesIO(still)).convert("RGBA")
    board.paste(still, mask=still)
    pen = ImageDraw.Draw(board)
    cell = lambda x, y, color: pen.rounded_rectangle(box(LEFT + x * STEP, TOP + y * STEP, SIZE, SIZE), 3 * SCALE, fill=color)
    for (x, y), level in cells.items():
        cell(x, y, LEVELS[level])

    corners = Image.new("L", board.size, 255)
    ImageDraw.Draw(corners).rounded_rectangle(box(0, 0, WIDTH, HEIGHT), 6 * SCALE, fill=0)
    # One palette for every frame, so the colours never flicker: the board plus a Pac-Man on each cell colour.
    sample = board.copy()
    for i, color in enumerate(LEVELS.values()):
        sample.paste(color, (0, i * 60, 400, i * 60 + 60))
        for k, mouth in enumerate(MOUTH):
            sample.paste(PURPLE, (k * 60, i * 60), pacman(0, mouth))
    palette = sample.quantize(200, dither=Image.Dither.NONE)

    frames = []

    def shoot(cx=None, cy=None, angle=0):
        image = board.copy()
        if cx is not None:
            image.paste(PURPLE, (round((cx - 10) * SCALE), round((cy - 10) * SCALE)), pacman(angle, MOUTH[len(frames) % len(MOUTH)]))
        image = image.quantize(palette=palette, dither=Image.Dither.NONE)
        image.paste(CLEAR, mask=corners)
        frames.append(image)

    meals = {step: c for c, step in eaten.items()}
    for (step, x, y), (end, nx, ny) in zip(points, points[1:]):
        dx, dy = (nx > x) - (nx < x), (ny > y) - (ny < y)
        angle = {(1, 0): 0, (0, 1): 90, (-1, 0): 180, (0, -1): 270}[dx, dy]
        for i in range((end - step) * FRAMES):
            if i % FRAMES == 0 and step + i // FRAMES in meals:
                cell(*meals[step + i // FRAMES], EMPTY)
            shoot(LEFT + (x + dx * i / FRAMES) * STEP + SIZE / 2, TOP + (y + dy * i / FRAMES) * STEP + SIZE / 2, angle)
    shoot()
    return frames, [DELAY] * (len(frames) - 1) + [REST]


def self_check():
    food = [(0, 0), (2, 3), (2, 5), (9, 1)]
    points, eaten, steps = route(food, 10)
    assert set(eaten) == set(food) and max(eaten.values()) < steps
    assert all(a[1] == b[1] or a[2] == b[2] for a, b in zip(points, points[1:]))  # never moves diagonally
    assert route([], 10)[1] == {}


if __name__ == "__main__":
    self_check()
    cards.self_check()
    login, out = sys.argv[1:]
    frames, durations = draw(fetch_weeks(login), *cards.fetch(login))
    os.makedirs(out, exist_ok=True)
    frames[0].save(os.path.join(out, "card.gif"), save_all=True, append_images=frames[1:], duration=durations, loop=0,
                   transparency=CLEAR, disposal=1, optimize=False)
