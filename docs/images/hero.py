from math import cos, exp, pi, radians, sin
from pathlib import Path

LOOP, FPS = 8.0, 60
WIDTH, HEIGHT, SKY = 1100, 890, 34
PANEL = (30, 100, 1040, 765, 46)
INK = "#1b2036"
DIGITS = {
    0: "M-0 51.4Q-10.2 51.4 -17.6 48.5Q-24.9 45.5 -29.7 40.3Q-34.5 35.1 -36.9 28.2Q-39.3 21.3 -39.7 13.5Q-39.9 9.6 -39.9 4.8Q-40 -0 -39.9 -4.9Q-39.9 -9.8 -39.7 -13.8Q-39.3 -21.6 -36.8 -28.5Q-34.3 -35.3 -29.5 -40.4Q-24.6 -45.6 -17.3 -48.5Q-10 -51.4 -0 -51.4Q10 -51.4 17.3 -48.5Q24.6 -45.6 29.5 -40.4Q34.3 -35.3 36.8 -28.5Q39.3 -21.6 39.7 -13.8Q39.9 -9.8 39.9 -4.9Q40 -0 39.9 4.8Q39.9 9.6 39.7 13.5Q39.3 21.3 36.9 28.2Q34.4 35.1 29.7 40.3Q24.9 45.5 17.6 48.5Q10.2 51.4 -0 51.4ZM-0 32.9Q8.3 32.9 12.2 27.4Q16.1 22 16.3 12.8Q16.5 8.6 16.5 4.2Q16.6 -0.2 16.5 -4.7Q16.5 -9.1 16.3 -13Q16.1 -21.9 12.2 -27.5Q8.4 -33 -0 -33.1Q-8.3 -33 -12.2 -27.5Q-16 -21.9 -16.3 -13Q-16.4 -9.1 -16.4 -4.7Q-16.5 -0.2 -16.4 4.2Q-16.4 8.6 -16.3 12.8Q-16 22 -12.1 27.4Q-8.2 32.9 -0 32.9Z",
    1: "M8.9 50Q7.4 50 6.4 49Q5.4 48 5.4 46.5V-24.6L-15.3 -8.7Q-16.6 -7.8 -17.9 -8Q-19.2 -8.3 -20.2 -9.6L-27.4 -18.9Q-28.2 -20.2 -28 -21.6Q-27.8 -23 -26.5 -23.9L6 -49Q6.8 -49.6 7.6 -49.8Q8.4 -50 9.4 -50H24.6Q26.1 -50 27.1 -49Q28.1 -48 28.1 -46.5V46.5Q28.1 48 27.1 49Q26.1 50 24.6 50Z",
    2: "M-35.4 50.9Q-36.9 50.9 -37.9 49.9Q-38.9 48.9 -38.9 47.4V38.7Q-38.9 37.6 -38.3 35.6Q-37.7 33.7 -35.3 31.8L-16.5 13.2Q-6.2 5.2 0.4 -0.4Q7 -6 10.1 -10.6Q13.2 -15.1 13.2 -19.4Q13.2 -25.1 10.1 -28.7Q7.1 -32.3 0.3 -32.3Q-4.3 -32.3 -7.5 -30.3Q-10.6 -28.4 -12.2 -25.2Q-13.9 -22.1 -14.6 -18.5Q-15 -16.6 -16.3 -15.9Q-17.7 -15.2 -19.1 -15.2H-34.3Q-35.6 -15.2 -36.5 -16.1Q-37.3 -16.9 -37.3 -18.1Q-37.2 -24.7 -34.6 -30.6Q-31.9 -36.4 -27.1 -41Q-22.2 -45.6 -15.4 -48.2Q-8.5 -50.9 0.2 -50.9Q12.1 -50.9 20.3 -46.9Q28.4 -42.9 32.6 -36.1Q36.8 -29.2 36.8 -20.3Q36.8 -13.4 34 -7.6Q31.1 -1.8 25.9 3.6Q20.7 9 13.4 14.7L-3.5 31.6H35.3Q36.9 31.6 37.9 32.6Q38.9 33.6 38.9 35.2V47.4Q38.9 48.9 37.9 49.9Q36.9 50.9 35.3 50.9Z",
    3: "M-0.1 50.7Q-10.6 50.7 -18.2 48.2Q-25.8 45.6 -30.6 41.6Q-35.5 37.5 -37.9 32.8Q-40.4 28.1 -40.5 23.6Q-40.5 22.3 -39.6 21.5Q-38.7 20.6 -37.4 20.6H-21.7Q-20.2 20.6 -19.2 21.3Q-18.2 21.9 -17.4 23.4Q-16.2 26.8 -13.6 28.8Q-11 30.8 -7.5 31.6Q-4 32.3 0 32.3Q7.9 32.3 12.5 28.6Q17.1 24.9 17.1 18.1Q17.1 11.3 12.8 8.3Q8.5 5.3 0.7 5.3H-14.6Q-16.1 5.3 -17.1 4.3Q-18.1 3.3 -18.1 1.8V-5.2Q-18.1 -6.8 -17.4 -8Q-16.8 -9.1 -16 -9.8L8.5 -32.3H-31.8Q-33.3 -32.3 -34.3 -33.3Q-35.3 -34.3 -35.3 -35.8V-47.1Q-35.3 -48.7 -34.3 -49.7Q-33.3 -50.7 -31.8 -50.7H31.7Q33.3 -50.7 34.3 -49.7Q35.3 -48.7 35.3 -47.1V-36.8Q35.3 -35.3 34.7 -34.3Q34 -33.2 33.3 -32.5L10 -9.6L11.4 -9.4Q19.9 -8.5 26.4 -5.3Q33 -2 36.8 4.1Q40.5 10.2 40.5 19.5Q40.5 29.1 35.2 36.1Q30 43.1 20.8 46.9Q11.7 50.7 -0.1 50.7Z",
}

APPLE = [(0, -86), (22, -112, 76, -116, 104, -82), (136, -44, 128, 26, 98, 74), (76, 108, 42, 122, 20, 114), (12, 111, 6, 108, 0, 108)]
PEAR = [(0, -136), (30, -137, 48, -118, 53, -88), (60, -46, 116, -22, 116, 42), (116, 94, 72, 116, 26, 113), (14, 112, 8, 108, 0, 108)]
QUINCE = [(0, -92), (30, -112, 92, -100, 112, -52), (132, -4, 118, 70, 72, 100), (46, 116, 16, 112, 0, 106)]
POMES = [
    dict(name="right", profile=PEAR, skin="#8fcf3c", shade="#5da32b", dark="#3f7d22", screen="#eef9dc", ground=(880, 742), size=0.78,
         hang=(880, 330), exits=1, close=1.26, bud=2.5, snap=4.78, taps=[6.62, 6.98]),
    dict(name="left", profile=QUINCE, skin="#ffc233", shade="#ee9417", dark="#b96a0c", screen="#fff3d2", ground=(238, 762), size=0.78,
         hang=(238, 336), exits=-1, close=1.4, bud=2.35, snap=4.5, taps=[6.4]),
    dict(name="center", profile=APPLE, skin="#ff5a4d", shade="#d92f3a", dark="#a51d30", screen="#ffe9e4", ground=(552, 822), size=1.06,
         hang=(552, 330), exits=1, close=1.54, bud=2.2, snap=4.62, taps=[6.25, 6.6, 6.95]),
]
STEM = 34
FALL = 0.42
LANDED = 4.42


def clamp(v, low=0.0, high=1.0):
    return max(low, min(high, v))


def ramp(t, start, length):
    return clamp((t - start) / length)


def smooth(v):
    return v * v * (3 - 2 * v)


def spring(t, start, speed=11.0, damping=7.0):
    x = t - start
    return 0.0 if x <= 0 else 1 - exp(-damping * x) * (cos(speed * x) + damping / speed * sin(speed * x))


def ring(t, start, height, speed, damping):
    x = t - start
    return 0.0 if x <= 0 else height * exp(-damping * x) * sin(speed * x)


def number(v, digits=2):
    return f"{v:.{digits}f}".rstrip("0").rstrip(".").replace("-0", "0") if abs(v) < 0.5 * 10 ** -digits else f"{v:.{digits}f}".rstrip("0").rstrip(".")


def curve(points, mirror=1, first=True):
    head = f"M{number(points[0][0] * mirror)} {number(points[0][1])}" if first else ""
    return head + "".join("C" + " ".join(number(v * (mirror if i % 2 == 0 else 1)) for i, v in enumerate(c)) for c in points[1:])


def full(points):
    flat = [points[0]] + [tuple(c[i:i + 2]) for c in points[1:] for i in (0, 2, 4)]
    flat = flat[::-1]
    back = [flat[0]] + [flat[i] + flat[i + 1] + flat[i + 2] for i in range(1, len(flat), 3)]
    return curve(points) + curve(back, -1, first=False) + "Z"


def samples(points):
    result, here = [], points[0]
    for c in points[1:]:
        for i in range(12):
            u = i / 12
            a, b, d, e = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
            result.append((a * here[0] + b * c[0] + d * c[2] + e * c[4], a * here[1] + b * c[1] + d * c[3] + e * c[5]))
        here = c[4:]
    return result + [here]


def turn(x, y, degrees):
    a = radians(degrees)
    return x * cos(a) - y * sin(a), x * sin(a) + y * cos(a)


def lowest(points, degrees):
    return max(turn(x, y, degrees)[1] for x, y in points)


class Motion:
    def __init__(self):
        self.rules, self.count = [], 0

    def add(self, sample, breaks=(), kind="transform", tolerance=(0.35, 0.35, 0.2, 0.0025, 0.0025)):
        times = sorted({round(i / FPS, 5) for i in range(round(LOOP * FPS) + 1)} | {b + d for b in breaks for d in (-0.0004, 0.0004)})
        values = [sample(t % LOOP if t < LOOP else LOOP - 1e-6) for t in times]
        if max(abs(a - b) for a, b in zip(values[0], values[-1])) > 0.6:
            raise SystemExit(f"loop does not close: {values[0]} {values[-1]}")
        values[-1] = values[0]
        keep = {0, len(times) - 1}
        stack = [(0, len(times) - 1)]
        while stack:
            a, b = stack.pop()
            worst, at = 1.0, None
            for i in range(a + 1, b):
                u = (times[i] - times[a]) / (times[b] - times[a])
                miss = max(abs(values[a][k] + (values[b][k] - values[a][k]) * u - values[i][k]) / tolerance[k] for k in range(len(values[i])))
                if miss > worst:
                    worst, at = miss, i
            if at is not None:
                keep.add(at)
                stack += [(a, at), (at, b)]
        name = f"m{self.count}"
        self.count += 1
        frames = {}
        for i in sorted(keep):
            v = values[i]
            if kind == "opacity":
                body = f"opacity:{number(v[0])}"
            else:
                x, y, r, sx, sy = v
                body = f"transform:translate({number(x)}px,{number(y)}px) rotate({number(r)}deg) scale({number(sx, 3)},{number(sy, 3)})"
            frames.setdefault(body, []).append(f"{number(times[i] / LOOP * 100, 3)}%")
        self.rules.append(f"@keyframes {name}{{" + "".join(f"{','.join(k)}{{{b}}}" for b, k in frames.items()) + f"}}.{name}{{animation-name:{name}}}")
        return f'class="m {name}"'


motion = Motion()


def growth(p, t):
    return clamp(spring(t, p["bud"], 5.2, 4.6), 0.0, 1.2) if p["bud"] < t < p["snap"] else 0.0


def limb_angle(t):
    load = sum(0.42 * min(growth(p, t), 1) * p["hang"][0] / 700 for p in POMES)
    crouch = 0.7 * smooth(ramp(t, 3.5, 0.28)) * (1 - ramp(t, 3.8, 0.08))
    kick = ring(t, 3.86, -1.3, 13, 5)
    release = sum(ring(t, p["snap"], -0.55, 15, 5) for p in POMES)
    return load + crouch + kick + ring(t, LANDED, 4.6, 12.5, 3.6) * (1 - smooth(ramp(t, 6.4, 1.4))) + release * (1 - smooth(ramp(t, 6.4, 1.4))) + 0.35 * sin(2 * pi * t / 4)


ROOT = (30, 262)


def on_limb(t, x, y):
    dx, dy = turn(x - ROOT[0], y - ROOT[1], limb_angle(t))
    return ROOT[0] + dx, ROOT[1] + dy


def landing(p):
    return p["snap"] + FALL


def opening(p):
    return landing(p) + 0.34


def opened(p, t):
    if t < p["close"] + 0.4:
        return 1 - smooth(ramp(t, p["close"], 0.34))
    return spring(t, opening(p), 13, 7.5) if t > opening(p) else 0.0


def pome_top(p):
    return p["profile"][0][1] - STEM


def pome(p):
    points = samples(p["profile"])
    both = points + [(-x, y) for x, y in points]
    gx, gy = p["ground"]
    size = p["size"]
    left_at = p["close"] + 0.36

    def swing(t):
        return -1.0 * limb_angle(t) + 2.2 * sin(2 * pi * t / 4 + gx / 200) + ring(t, LANDED, 7, 14, 3) * (1 if gx < 600 else -1)

    def hung(t):
        g = growth(p, t)
        x, y = on_limb(t, *p["hang"])
        dx, dy = turn(0, -pome_top(p) * size * g, swing(t))
        return x + dx, y + dy, swing(t), size * g, size * g

    def sample(t):
        rest = gy - lowest(both, 0) * size
        if t < left_at + 1.15:
            travel = p["exits"] * 560 * ramp(t, left_at, 1.15) ** 2 * (1.35 if p["name"] == "center" else 0.85)
            angle = travel / (105 * size) * 180 / pi
            return gx + travel, gy - lowest(both, angle) * size, angle, size, size
        if t < p["snap"]:
            return hung(t)
        x, y, angle, sx, _ = hung(p["snap"] - 1e-6)
        if t < landing(p):
            u = ramp(t, p["snap"], FALL)
            stretch = 0.07 * u
            return x + (gx - x) * u, y + (rest - y) * u ** 2, angle * (1 - u), size * (1 - stretch), size * (1 + stretch)
        u = t - landing(p)
        hop = 34 * size * 4 * ramp(u, 0.05, 0.27) * (1 - ramp(u, 0.05, 0.27))
        squash = 0.2 * exp(-15 * u) * cos(16 * u) + 0.12 * exp(-13 * max(0, u - 0.32)) * (u > 0.32) * cos(18 * (u - 0.32))
        sy = 1 - squash
        return gx, gy - lowest(both, 0) * size * sy - hop, 0, size * (1 + squash * 0.8), size * sy

    group = motion.add(sample, breaks=(left_at + 1.15, p["snap"], landing(p)))
    halves = []
    for side in (-1, 1):
        half = [(x * side, y) for x, y in points] + [(-x * side * 0.55, y) for x, y in points]
        foot = lowest(half, 0)

        def lean(t, side=side, half=half, foot=foot):
            o = opened(p, t)
            angle = 15 * side * o
            return 112 * side * o, foot - lowest(half, angle), angle, 1, 1

        cut = motion.add(lambda t: (0, 0, 0, max(0.001, sin(radians(36 * opened(p, t)))), 1))
        seen = motion.add(lambda t: (1 if opened(p, t) > 0.004 else 0,), breaks=(p["close"] + 0.335, opening(p) + 0.004), kind="opacity", tolerance=(0.01,))
        key = f"{p['name']}{'l' if side < 0 else 'r'}"
        outer = curve(p["profile"], side)
        bottom = p["profile"][-1][-1]
        seeds = "".join(f'<path d="M{sx} -14C{sx + 11} 2 {sx + 10} 20 {sx} 22C{sx - 10} 20 {sx - 11} 2 {sx} -14Z" fill="#6b3a22"/>' for sx in (-24, 24))
        stem = f'<path d="M{number(0)} {p["profile"][0][1] + 14}C-2 {p["profile"][0][1] - 10} 2 {p["profile"][0][1] - 20} 0 {p["profile"][0][1] - STEM}" fill="none" stroke="{INK}" stroke-width="16" stroke-linecap="round"/><path d="M0 {p["profile"][0][1] + 14}C-2 {p["profile"][0][1] - 10} 2 {p["profile"][0][1] - 20} 0 {p["profile"][0][1] - STEM}" fill="none" stroke="#8a5432" stroke-width="7" stroke-linecap="round"/>' if side < 0 else ""
        away = "M-150 -150H150V150H-150ZM-126 -10A104 112 0 1 0 82 -10A104 112 0 1 0 -126 -10Z"
        shine = '<ellipse cx="-66" cy="-46" rx="13" ry="27" transform="rotate(24 -66 -46)" fill="#fff" opacity=".85"/>' if p["profile"] is not PEAR else '<ellipse cx="-72" cy="26" rx="12" ry="25" transform="rotate(20 -72 26)" fill="#fff" opacity=".85"/><ellipse cx="-27" cy="-92" rx="7" ry="14" transform="rotate(16 -27 -92)" fill="#fff" opacity=".7"/>'
        halves.append(f'<g {motion.add(lean)}><clipPath id="{key}"><path d="{outer}L{-2 * side} {bottom}V{p["profile"][0][1]}Z"/></clipPath>'
                      f'<g clip-path="url(#{key})"><rect x="-150" y="-150" width="300" height="300" fill="{p["skin"]}"/><path d="{away}" fill="{p["shade"]}" fill-rule="evenodd"/>{shine if side < 0 else ""}</g>'
                      f'<path d="{outer}" fill="none" stroke="{INK}" stroke-width="9" stroke-linejoin="round"/>{stem}'
                      f'<g {seen}><g {cut}><path d="{full(p["profile"])}" fill="{p["dark"]}" stroke="{INK}" stroke-width="9" stroke-linejoin="round"/><g transform="scale(.9 .94)"><path d="{full(p["profile"])}" fill="#fff6dc"/>'
                      f'<path d="M0 -58C46 -62 62 -22 50 14C40 44 14 58 0 62C-14 58 -40 44 -50 14C-62 -22 -46 -62 0 -58Z" fill="#f3dfae"/>{seeds}</g></g></g></g>')
    return f'<g {group}>{halves[1]}{halves[0]}</g>'


def phone(p):
    gx, gy = p["ground"]
    size = p["size"]
    w, h = 176, 374
    start = opening(p) + 0.02

    def rise(t):
        if t < p["close"] + 0.5:
            u = smooth(ramp(t, p["close"] - 0.1, 0.32))
            o = 1 - u
        else:
            o = spring(t, start, 9.5, 6.5)
        s = size * (0.46 + 0.54 * o)
        lift = 14 * size * (1 - clamp(o))
        return gx, gy - lift - 4, 0, s, s

    visible = motion.add(lambda t: (1 if t < p["close"] + 0.33 or t > start - 0.03 else 0,), breaks=(p["close"] + 0.33, start - 0.03), kind="opacity", tolerance=(0.01,))
    tilt = motion.add(lambda t: (0, 0, (ring(t, start, 7, 11, 4.5) if t > start else 0) * (1 if gx < 600 else -1) * (1 - smooth(ramp(t, 7, 1))), 1, 1))
    body = f'x="{-w / 2}" y="{-h}" width="{w}" height="{h}" rx="42"'
    layers = []
    last = len(p["taps"])
    for value in range(last + 1):
        begin = p["taps"][value - 1] + 0.05 if value else 4.0
        end = p["taps"][value] + 0.05 if value < last else None

        def alive(t, begin=begin, end=end):
            if end is None:
                return (1 if t >= begin or t < 4.0 else 0,)
            return (1 if begin <= t < end else 0,)

        def pop(t, begin=begin, value=value):
            s = 1 if not value or t < 4 or t < begin else 0.55 + 0.45 * spring(t, begin, 17, 11)
            return 0, -232, 0, s, s

        edges = [b for b in (begin, end, 4.0) if b]
        layers.append(f'<g {motion.add(alive, breaks=set(edges), kind="opacity", tolerance=(0.01,))}><g {motion.add(pop, breaks=(begin,))}><path d="{DIGITS[value]}" fill="{INK}"/></g></g>')

    def press(t):
        s = 1 - sum(0.2 * exp(-((t - x) / 0.055) ** 2) for x in p["taps"])
        return 0, -100, 0, s, s

    return (f'<g {motion.add(rise)}><g {visible}><g {tilt}>'
            f'<g transform="translate(13 -4)"><rect {body} fill="#6d7690" stroke="{INK}" stroke-width="9"/></g><rect {body} fill="{INK}" stroke="{INK}" stroke-width="9"/>'
            f'<rect x="{-w / 2 + 3}" y="{-h + 3}" width="{w - 6}" height="{h - 6}" rx="39" fill="none" stroke="#aeb7cc" stroke-width="3.5"/>'
            f'<rect x="{-w / 2 + 11}" y="{-h + 11}" width="{w - 22}" height="{h - 22}" rx="32" fill="{p["screen"]}"/><rect x="-27" y="{-h + 22}" width="54" height="17" rx="8.5" fill="{INK}"/>'
            f'{"".join(layers)}<g {motion.add(press)}><rect x="-50" y="-26" width="100" height="58" rx="29" fill="{p["dark"]}"/><rect x="-50" y="-31" width="100" height="58" rx="29" fill="{p["skin"]}"/>'
            f'<path d="M-13 -2H13M0 -15V11" stroke="{INK}" stroke-width="8" stroke-linecap="round"/></g>'
            f'<rect x="-28" y="-28" width="56" height="6" rx="3" fill="{INK}" opacity=".8"/></g></g></g>')


def shadow(p):
    gx, gy = p["ground"]
    size = p["size"]
    left_at = p["close"] + 0.36

    def sample(t):
        if t < left_at + 1.15:
            travel = p["exits"] * 560 * ramp(t, left_at, 1.15) ** 2 * (1.35 if p["name"] == "center" else 0.85)
            s = 1 + 0.75 * opened(p, t)
            return gx + travel + 16, gy, 0, s * size, size
        if t < p["snap"]:
            return gx + 16, gy, 0, 0.001, 0.001
        if t < landing(p):
            u = ramp(t, p["snap"], FALL) ** 2
            return gx + 16, gy, 0, u * size + 0.001, u * size + 0.001
        return gx + 16, gy, 0, size * (1 + 0.75 * opened(p, t)), size

    return f'<g {motion.add(sample, breaks=(left_at + 1.15,))}><ellipse rx="122" ry="21" fill="#2d6a57" opacity=".55"/></g>'


LEAF = "M0 0C14 -30 52 -40 84 -18C66 14 26 22 0 0Z"


def leaf(x, y, angle, size=1.0, light="#5cc46a", dark="#35995a", phase=0.0, reach=5.0, beat=1):
    sway = motion.add(lambda t: (0, 0, reach * sin(2 * pi * beat * t / 4 + phase) + ring(t, LANDED, reach * 3.2, 15, 3.2) * (1 - smooth(ramp(t, 6.4, 1.4))), 1, 1), tolerance=(0.35, 0.35, 0.45, 0.01, 0.01))
    return (f'<g transform="translate({x} {y}) rotate({angle}) scale({size})"><g {sway}><path d="{LEAF}" fill="{light}"/><path d="M0 0C28 2 58 -6 84 -18C66 14 26 22 0 0Z" fill="{dark}"/>'
            f'<path d="{LEAF}" fill="none" stroke="{INK}" stroke-width="{number(8 / size)}" stroke-linejoin="round"/><path d="M4 -1C28 0 48 -6 62 -11" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round"/></g></g>')


def limb():
    x0, y0 = ROOT
    bark = "M-40 226C120 238 250 214 420 220C600 226 760 196 1010 186C1034 185 1036 204 1012 208C800 226 640 270 430 276C260 280 140 300 -40 306Z"
    under = "M-40 276C140 272 300 254 430 250C640 246 800 214 1022 194C1036 200 1026 206 1012 208C800 226 640 270 430 276C260 280 140 300 -40 306Z"
    twigs = [(238, 336, "M180 260C218 266 238 290 238 336", 20), (552, 330, "M492 250C532 262 552 288 552 330", 20), (880, 330, "M800 216C854 226 880 262 880 330", 17)]
    parts = [leaf(120, 246, -118, 1.0, phase=0.4), leaf(700, 222, -64, 0.95, phase=1.7), leaf(1000, 196, -52, 1.15, phase=2.6, reach=7), leaf(1008, 196, 28, 0.95, phase=0.9, reach=7)]
    parts += [f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{w + 9}" stroke-linecap="round"/>' for _, _, d, w in twigs]
    parts.append(f'<path d="{bark}" fill="#a9683f"/><path d="{under}" fill="#7d4529"/><path d="{bark}" fill="none" stroke="{INK}" stroke-width="9" stroke-linejoin="round"/>')
    parts += [f'<path d="{d}" fill="none" stroke="#8f5533" stroke-width="{w - 9}" stroke-linecap="round"/>' for _, _, d, w in twigs]
    parts.append(f'<g fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"><path d="M250 242C280 238 300 238 322 240M604 240C640 236 660 232 690 230M80 262C100 260 120 262 134 260"/></g>')
    parts += [leaf(x - 2, y - 26, a, s, phase=ph) for x, y, a, s, ph in ((238, 336, 158, 0.78, 0.2), (552, 330, -8, 0.95, 1.2), (880, 330, 164, 0.78, 2.2))]
    parts += [leaf(300, 240, -150, 0.8, "#8fd86a", "#53ab4d", 2.0), leaf(610, 234, -22, 0.85, "#8fd86a", "#53ab4d", 0.8)]
    sway = motion.add(lambda t: (x0, y0, limb_angle(t), 1, 1), tolerance=(0.35, 0.35, 0.04, 1, 1))
    return f'<g {sway}><g transform="translate({-x0} {-y0})">{"".join(parts)}</g></g>'


def penguin():
    at = 400
    jump, air = 3.84, LANDED - 3.84

    def height(t):
        u = ramp(t, jump, air)
        second = ramp(t, 6.95, 0.36)
        return 78 * 4 * u * (1 - u) + 20 * 4 * second * (1 - second)

    def squash(t):
        crouch = 0.2 * smooth(ramp(t, 3.5, 0.26)) * (1 - ramp(t, 3.78, 0.08))
        stretch = -0.1 * smooth(ramp(t, 3.8, 0.1)) * (1 - ramp(t, 4.05, 0.25))
        land = 0.27 * exp(-9 * (t - LANDED)) * cos(15 * (t - LANDED)) if t > LANDED else 0
        again = 0.1 * exp(-12 * (t - 7.31)) * cos(16 * (t - 7.31)) if t > 7.31 else 0
        breath = 0.012 * sin(2 * pi * t / 2)
        return crouch + stretch + land + again + breath

    def sample(t):
        x, y = on_limb(t, at, 226)
        s = squash(t)
        return x, y - height(t), limb_angle(t) * 0.8, 1 + 0.7 * s, 1 - s

    def wing(side):
        def flap(t):
            u = ramp(t, jump - 0.04, air)
            up = sin(pi * clamp(u)) ** 0.7 if 0 < u < 1 else 0
            cheer = sin(pi * ramp(t, 6.86, 0.62))
            return 47 * side, -104, side * (-118 * up - 84 * cheer - 4 - 3 * sin(2 * pi * t / 2)), 1, 1
        d = "M-6 -8C14 -6 24 16 23 40C22 56 16 64 8 60C-4 50 -10 20 -6 -8Z"
        return f'<g {motion.add(flap)}><g transform="scale({side} 1)"><path d="{d}" fill="{"#3d4f7c" if side < 0 else "#29365a"}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/></g></g>'

    def look(t):
        down = smooth(ramp(t, 4.45, 0.2)) * (1 - smooth(ramp(t, 7.55, 0.4)))
        away = smooth(ramp(t, 1.7, 0.3)) * (1 - smooth(ramp(t, 2.6, 0.4)))
        up = sin(pi * ramp(t, jump, air))
        return 5 * down + 8 * away, 7 * down + 3 * away - 5 * up, 0, 1, 1

    def blink(t):
        s = 1 - 0.92 * sum(exp(-((t - b) / 0.05) ** 2) for b in (0.7, 3.1, 5.9))
        return 0, 0, 0, 1, s

    eyes = "".join(f'<g transform="translate({x} -130)"><g {motion.add(blink)}><ellipse rx="7" ry="9.5" fill="{INK}"/><circle cx="-2.2" cy="-3.5" r="2.6" fill="#fff"/></g></g>' for x in (-17, 17))
    shell = "M0 -176C38 -176 52 -148 52 -120C54 -98 64 -78 64 -50C64 -16 38 -4 0 -4C-38 -4 -64 -16 -64 -50C-64 -78 -54 -98 -52 -120C-52 -148 -38 -176 0 -176Z"
    feet = "".join(f'<path d="M{x - 24} 2C{x - 26} -14 {x - 8} -18 {x} -18C{x + 8} -18 {x + 26} -14 {x + 24} 2C{x + 14} 7 {x - 14} 7 {x - 24} 2Z" fill="#ff9d2e" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>' for x in (-28, 28))
    return (f'<g {motion.add(sample, breaks=(LANDED,))}>{wing(1)}<clipPath id="shell"><path d="{shell}"/></clipPath>'
            f'<g clip-path="url(#shell)"><rect x="-80" y="-190" width="160" height="200" fill="#29365a"/><ellipse cx="-22" cy="-96" rx="66" ry="104" fill="#3d4f7c"/>'
            f'<ellipse cx="3" cy="-42" rx="45" ry="56" fill="#cfd8ea"/><ellipse cx="-3" cy="-44" rx="42" ry="55" fill="#fff"/>'
            f'<g {motion.add(look)}><ellipse cx="-19" cy="-126" rx="23" ry="27" fill="#fff"/><ellipse cx="19" cy="-126" rx="23" ry="27" fill="#fff"/>{eyes}'
            f'<path d="M-15 -114C-8 -123 8 -123 15 -114C10 -101 -10 -101 -15 -114Z" fill="#ff9d2e" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/></g></g>'
            f'<path d="{shell}" fill="none" stroke="{INK}" stroke-width="9"/>{feet}{wing(-1)}</g>')


def drifting(x, y, size, phase, fall, color, dark):
    def sample(t):
        u = (t / LOOP + phase) % 1
        return x + 60 * sin(4 * pi * u) + 90 * u, y + fall * u, 70 * sin(4 * pi * u + 0.8), size, size * (0.8 + 0.2 * cos(6 * pi * u))
    seen = motion.add(lambda t: (smooth(ramp((t / LOOP + phase) % 1, 0, 0.08)) * (1 - smooth(ramp((t / LOOP + phase) % 1, 0.9, 0.1))),), kind="opacity", tolerance=(0.02,))
    wrap = (1 - phase) * LOOP % LOOP
    move = motion.add(sample, breaks=(wrap,) if wrap else (), tolerance=(0.8, 0.8, 0.8, 0.02, 0.02))
    return f'<g {seen}><g {move}><g transform="translate(-42 10)"><path d="{LEAF}" fill="{color}" stroke="{INK}" stroke-width="10" stroke-linejoin="round"/><path d="M0 0C28 2 58 -6 84 -18" fill="none" stroke="{dark}" stroke-width="6"/></g></g></g>'


def cloud(x, y, size, phase):
    move = motion.add(lambda t: (x + 16 * sin(2 * pi * t / LOOP + phase), y, 0, size, size), tolerance=(0.3, 1, 1, 1, 1))
    return f'<g {move}><path d="M-86 26C-118 24 -116 -16 -80 -14C-72 -50 -22 -56 -4 -28C16 -48 58 -36 56 -8C92 -14 100 24 70 26Z" fill="#fff" opacity=".9"/></g>'


def tuft(x, y, size=1.0):
    return f'<path transform="translate({x} {y}) scale({size})" d="M-20 0C-20 -14 -25 -22 -31 -28C-18 -26 -11 -16 -8 -4C-8 -20 -4 -32 3 -40C6 -26 6 -14 5 -3C10 -14 17 -20 27 -22C21 -14 19 -8 19 0Z" fill="#3fa36b"/>'


def draw():
    x, y, w, h, r = PANEL
    panel = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"'
    ordered = {p["name"]: p for p in POMES}
    behind = "".join(cloud(*c) for c in ((250, 470, 0.95, 0.0), (742, 440, 1.2, 2.0), (930, 560, 0.7, 4.0)))
    leaves = drifting(300, 330, 0.5, 0.55, 420, "#8fd86a", "#53ab4d") + drifting(700, 300, 0.56, 0.12, 440, "#5cc46a", "#35995a")
    scene = (f'<clipPath id="panel">{panel}/></clipPath><clipPath id="sides"><rect x="{x}" y="0" width="{w}" height="{HEIGHT}"/></clipPath><clipPath id="trunk"><rect x="{x}" y="-60" width="{WIDTH}" height="{HEIGHT}"/></clipPath>'
             f'<g clip-path="url(#panel)">{panel} fill="#8ed6f7"/><circle cx="868" cy="330" r="250" fill="#a9e2fa"/><circle cx="868" cy="330" r="170" fill="#c6eefc"/>{behind}'
             f'<path d="M0 690C140 610 300 610 440 646C560 676 640 618 780 610C900 604 1010 622 1100 650V900H0Z" fill="#7ed3a0"/><path d="M0 716C220 660 420 690 600 690C800 690 930 660 1100 700V900H0Z" fill="#5fc18a"/>'
             f'{tuft(376, 742, .8)}{tuft(724, 734, .75)}{tuft(98, 822)}{tuft(1010, 818, 1.1)}{tuft(300, 846, .8)}</g>'
             f'<g clip-path="url(#sides)">{"".join(shadow(p) for p in POMES)}</g>'
             f'<g clip-path="url(#trunk)">{limb()}</g>{penguin()}'
             f'<g clip-path="url(#sides)">{leaves}{"".join(phone(ordered[n]) + pome(ordered[n]) for n in ("right", "left", "center"))}</g>')
    style = f".m{{animation:{number(LOOP)}s linear infinite}}" + "".join(motion.rules)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {-SKY} {WIDTH} {HEIGHT + SKY - 15}" width="{WIDTH}" height="{HEIGHT + SKY - 15}"><style>{style}</style>{scene}</svg>\n'


if __name__ == "__main__":
    target = Path(__file__).with_name("hero.svg")
    target.write_text(draw())
    print(f"{target} {target.stat().st_size} bytes")
