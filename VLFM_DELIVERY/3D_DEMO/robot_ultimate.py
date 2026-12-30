import heapq
import os
import random
import subprocess
from math import atan2, degrees, radians, sin, cos
from ursina import *
from panda3d.core import ColorScaleAttrib, RenderState
from PIL import Image, ImageDraw

app = Ursina()
window.title = "VLFM Demo - Smart Home and Garden"
window.color = color.rgb32(18, 22, 32)
window.borderless = False

camera.position = (0, 72, -55)
camera.look_at(Vec3(0, 0, -5))
camera.fov = 52


def rgb(r, g, b):
    return color.rgb32(r, g, b)


wood, dark = rgb(125, 75, 42), rgb(65, 42, 30)
white, black = rgb(238, 236, 228), rgb(28, 30, 36)
blue, red = rgb(40, 105, 170), rgb(185, 55, 50)
wall_col, steel = rgb(205, 214, 222), rgb(150, 158, 170)

# ---------- shaded boxes (lighting painted on each face) ----------
FACES = [(1.00, [(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)]),
         (0.80, [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)]),
         (0.68, [(1, -1, 1), (-1, -1, 1), (-1, 1, 1), (1, 1, 1)]),
         (0.72, [(-1, -1, 1), (-1, -1, -1), (-1, 1, -1), (-1, 1, 1)]),
         (0.60, [(1, -1, -1), (1, -1, 1), (1, 1, 1), (1, 1, -1)])]


def shaded_cube():
    verts, tris, cols, uvs = [], [], [], []
    for shade, corners in FACES:
        n = len(verts)
        verts += [(x / 2, y / 2, z / 2) for x, y, z in corners]
        cols += [color.rgba(shade, shade, shade, 1)] * 4
        uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
        tris += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    return Mesh(vertices=verts, triangles=tris, colors=cols, uvs=uvs)


obstacles = []    # (xmin, xmax, zmin, zmax)
walls = []        # obstacles that also block the robot's view
items = []        # (entity, footprint): hidden until discovered


def box(x, y, z, sx, sy, sz, col, parent=scene, hide=True):
    e = Entity(parent=parent, model=shaded_cube(), position=(x, y, z),
               scale=(sx, sy, sz), color=col)
    e.setTwoSided(True)
    if hide and parent == scene:
        items.append((e, (x - sx / 2, x + sx / 2, z - sz / 2, z + sz / 2)))
    return e


def ball(x, y, z, size, col):
    e = Entity(model="sphere", position=(x, y, z), scale=size, color=col)
    items.append((e, (x - size / 2, x + size / 2, z - size / 2, z + size / 2)))


def solid(x, z, sx, sz, shadow=True):
    """Register an obstacle footprint (and a soft shadow). Returns its index."""
    obstacles.append((x - sx / 2, x + sx / 2, z - sz / 2, z + sz / 2))
    if shadow:
        box(x + 0.25, 0.05, z - 0.25, sx + 0.2, 0.01, sz + 0.2,
            color.rgba32(0, 0, 0, 70))
    return len(obstacles) - 1


# ---------- floors ----------
def texture(base, kind, w, h):
    rnd = random.Random(w * 7 + h)
    W, H = int(w * 24), int(h * 24)
    img = Image.new("RGBA", (W, H), base + (255,))
    d = ImageDraw.Draw(img)

    def shade(k):
        return tuple(max(0, min(255, c + k)) for c in base) + (255,)

    if kind == "wood":
        for row in range(0, H, 20):
            x = -rnd.randint(0, 80)
            while x < W:
                n = rnd.randint(70, 140)
                d.rectangle([x, row, x + n, row + 19],
                            fill=shade(rnd.randint(-18, 18)), outline=shade(-45))
                x += n
    elif kind == "tile":
        for x in range(0, W, 36):
            for y in range(0, H, 36):
                d.rectangle([x, y, x + 35, y + 35],
                            fill=shade(rnd.randint(-8, 8)), outline=shade(-45))
    else:     # carpet or grass
        for _ in range(W * H // 14):
            x, y = rnd.randrange(W), rnd.randrange(H)
            d.rectangle([x, y, x + 2, y + 2], fill=shade(rnd.randint(-24, 24)))
    return Texture(img)


def floor(x1, x2, z1, z2, base, kind, y=0.0):
    e = box((x1 + x2) / 2, y - 0.2, (z1 + z2) / 2, x2 - x1, 0.4, z2 - z1,
            color.white, hide=False)
    e.texture = texture(base, kind, x2 - x1, z2 - z1)


floor(-34, 34, -22, 22, (78, 135, 70), "grass", -0.02)
floor(-24, -12, 0, 12, (140, 100, 68), "wood")      # study
floor(-12, 0, 0, 12, (176, 128, 84), "wood")        # bedroom
floor(0, 12, 0, 12, (120, 150, 185), "carpet")      # kids room
floor(12, 24, 0, 12, (185, 215, 220), "tile")       # bathroom
floor(-24, -8, -12, 0, (105, 130, 120), "carpet")   # living room
floor(-8, 8, -12, 0, (165, 110, 110), "carpet")     # drawing room
floor(8, 24, -12, 0, (205, 202, 192), "tile")       # kitchen
floor(-2, 2, -22, -12, (170, 165, 155), "tile", 0.01)   # front path
floor(-8, -4, 12, 22, (170, 165, 155), "tile", 0.01)    # back path


# ---------- walls with doorways ----------
def wall(axis, fixed, start, end, gaps, height):
    cuts = [start] + [p for g in gaps for p in (g - 1.8, g + 1.8)] + [end]
    for a, b in zip(cuts[::2], cuts[1::2]):
        mid, size = (a + b) / 2, b - a
        x, z, sx, sz = ((mid, fixed, size, 0.3) if axis == "x"
                        else (fixed, mid, 0.3, size))
        box(x, height / 2, z, sx, height, sz, wall_col)
        walls.append(obstacles[solid(x, z, sx, sz, shadow=False)])


wall("x", -12, -24, 24, [0], 0.7)                 # front wall, front door
wall("x", 12, -24, 24, [-6], 2)                   # back wall, back door
wall("z", -24, -12, 12, [], 1.8)
wall("z", 24, -12, 12, [], 1.8)
wall("x", 0, -24, 24, [-18, -5, 5, 18], 1.3)
for wx in [-12, 0, 12]:
    wall("z", wx, 0, 12, [6], 1.3)
for wx in [-8, 8]:
    wall("z", wx, -12, 0, [-6], 1.3)
for dx, dz in [(0, -12), (-6, 12)]:               # door frames
    for side in [-1.9, 1.9]:
        box(dx + side, 1.1, dz, 0.35, 2.2, 0.45, dark)

# Garden fence
for x, z, sx, sz in [(0, 21.8, 68, 0.2), (0, -21.8, 68, 0.2),
                     (-33.8, 0, 0.2, 44), (33.8, 0, 0.2, 44)]:
    box(x, 0.45, z, sx, 0.9, sz, rgb(180, 140, 95), hide=False)

# ---------- furniture ----------
TARGETS = {}      # name -> obstacle index


def target(name, x, z, sx, sz):
    TARGETS[name] = solid(x, z, sx, sz)


# Study
target("DESK", -20, 10, 4, 2)
box(-20, 1.3, 10, 4, 0.2, 2, wood)
for x in [-21.7, -18.3]:
    box(x, 0.65, 10, 0.25, 1.3, 1.7, dark)
box(-20, 1.95, 10.4, 1.7, 1, 0.15, black)
target("BOOKSHELF", -14.5, 11, 3.6, 1.2)
box(-14.5, 1.4, 11, 3.6, 2.8, 1.2, dark)
for i, c in enumerate([color.red, color.orange, color.green, color.azure]):
    box(-15.7 + i * 0.8, 3, 11, 0.5, 0.45, 0.6, c)

# Bedroom
target("BED", -2.8, 9, 4, 4.6)
box(-2.8, 0.45, 9, 4, 0.7, 4.6, dark)
box(-2.8, 0.95, 9, 3.8, 0.35, 4.4, white)
box(-2.8, 1.16, 8.2, 3.85, 0.12, 2.4, blue)
box(-2.8, 1.4, 11.4, 4, 1.8, 0.25, wood)
for x in [-3.8, -1.8]:
    box(x, 1.25, 10.4, 1.3, 0.25, 0.8, color.white)
solid(-10.3, 10.5, 2.4, 1.4)
box(-10.3, 1.4, 10.5, 2.4, 2.8, 1.4, wood)        # wardrobe

# Kids room
target("TOY BOX", 9.5, 10, 2.4, 1.6)
box(9.5, 0.6, 10, 2.4, 1.2, 1.6, rgb(230, 170, 40))
for x, c in [(8.9, red), (9.6, blue), (10.2, color.lime)]:
    ball(x, 1.5, 10, 0.65, c)
solid(2.5, 9.5, 2.6, 4)
box(2.5, 0.5, 9.5, 2.6, 0.8, 4, rgb(235, 130, 165))
box(2.5, 1.0, 10.9, 1.8, 0.25, 0.9, white)
solid(9, 2.6, 1.6, 1.6)
box(9, 0.5, 2.6, 1.6, 1, 1.6, rgb(90, 170, 110))

# Bathroom
target("BATHTUB", 20.5, 9.8, 5, 2.6)
box(20.5, 0.55, 9.8, 5, 1.1, 2.6, white)
box(20.5, 1.12, 9.8, 4.4, 0.04, 2, rgb(90, 175, 225))
solid(14, 10.7, 2, 1.2)
box(14, 0.7, 10.7, 2, 1.4, 1.2, white)
box(14, 2.1, 11.6, 1.6, 1.2, 0.08, rgb(160, 205, 230))
solid(22.4, 2.4, 1.4, 1.6)
box(22.4, 0.45, 2.4, 1.4, 0.9, 1.6, white)

# Living room
target("SOFA", -17, -10, 6, 2)
sofa = rgb(170, 70, 65)
box(-17, 0.55, -10, 6, 0.8, 2, sofa)
box(-17, 1.4, -10.8, 6, 1.1, 0.4, sofa)
for x in [-19.8, -14.2]:
    box(x, 1.15, -10, 0.4, 0.6, 2, sofa)
box(-17, 0.02, -7, 8, 0.02, 4.6, rgb(215, 195, 160))
solid(-17, -6.6, 2.6, 1.4)
box(-17, 0.7, -6.6, 2.6, 0.25, 1.4, wood)
target("TV", -22.7, -5, 1, 3.6)
box(-22.7, 0.5, -5, 1, 1, 3.6, dark)
box(-22.7, 1.9, -5, 0.2, 1.8, 3.2, black)

# Drawing room
target("PIANO", 4.8, -10, 3.4, 1.8)
box(4.8, 0.9, -10, 3.4, 1.8, 1.8, black)
box(4.8, 1.0, -8.95, 3, 0.15, 0.4, white)
box(-1, 0.02, -4, 7, 0.02, 4.5, rgb(120, 60, 80))
for x in [-4.8, 3.5]:
    solid(x, -4, 1.8, 2.6)
    box(x, 0.55, -4, 1.8, 0.8, 2.6, rgb(75, 110, 140))
    box(x + (-0.75 if x < 0 else 0.75), 1.4, -4, 0.3, 1.1, 2.6,
        rgb(75, 110, 140))
solid(-0.8, -4, 2, 1.4)
box(-0.8, 0.7, -4, 2, 0.2, 1.4, wood)

# Kitchen
target("FRIDGE", 22.5, -2.8, 1.8, 1.8)
box(22.5, 1.6, -2.8, 1.8, 3.2, 1.8, white)
box(21.56, 1.8, -3.2, 0.1, 1.2, 0.15, black)
solid(17, -11, 9, 1.4)
box(17, 0.75, -11, 9, 1.5, 1.4, rgb(80, 90, 105))
box(15, 1.55, -11, 1.8, 0.1, 1, black)
target("DINING TABLE", 15, -5.5, 3.6, 2.4)
box(15, 1.2, -5.5, 3.6, 0.2, 2.4, wood)
for x in [13.5, 16.5]:
    for z in [-6.4, -4.6]:
        box(x, 0.55, z, 0.2, 1.1, 0.2, dark)
for x in [11.9, 18.1]:
    solid(x, -5.5, 1.1, 1.1)
    box(x, 0.5, -5.5, 1.1, 1, 1.1, blue)


# Lamps, paintings, plants
for x, z in [(-22.8, -11), (-6.8, -11), (-11, 1.2)]:
    box(x, 0.8, z, 0.1, 1.6, 0.1, black)
    ball(x, 1.75, z, 0.8, rgb(255, 225, 150))
for x, c in [(-9.5, red), (6, blue), (18, rgb(70, 150, 120))]:
    box(x, 1.3, 11.8, 2, 1, 0.08, dark)
    box(x, 1.3, 11.74, 1.7, 0.75, 0.05, c)
for x, z in [(-28, -14), (-28, -4), (-29, 6), (28, 13), (29, 3), (28, -9),
             (8, 17), (20, 18), (-10, -18), (-22, -17), (27, -17), (0, 17)]:
    solid(x, z, 1.6, 1.6)
    box(x, 1, z, 0.6, 2, 0.6, dark)
    ball(x, 2.7, z, 2.8, rgb(45, 120 + int(abs(x)) % 40, 55))
for x in range(-20, 24, 4):
    if abs(x) > 3 and abs(x + 6) > 3:
        ball(x, 0.4, -13.3, 0.9, rgb(60, 140, 60))
        ball(x, 0.85, -13.3, 0.4, [color.pink, color.yellow, color.red][x % 3])

# ---------- things that change place on every reset ----------
movable = {}      # name -> (group, width, depth, obstacle index, items index)


def movable_thing(name, sx, sz, parts):
    group = Entity()
    box(0.2, 0.05, -0.2, sx + 0.2, 0.01, sz + 0.2, color.rgba32(0, 0, 0, 70),
        parent=group)
    for x, y, z, w, h, d, col in parts:
        box(x, y, z, w, h, d, col, parent=group)
    TARGETS[name] = len(obstacles)
    obstacles.append((0, 0, 0, 0))
    movable[name] = (group, sx, sz, TARGETS[name], len(items))
    items.append((group, (0, 0, 0, 0)))


def put(name, x, z):
    group, sx, sz, n, k = movable[name]
    group.position = (x, 0, z)
    obstacles[n] = (x - sx / 2, x + sx / 2, z - sz / 2, z + sz / 2)
    items[k] = (group, obstacles[n])


def car_parts(col):
    parts = [(0, 0.85, 0, 6, 0.9, 2.8, col), (-0.4, 1.75, 0, 3.2, 0.9, 2.6, col),
             (-0.4, 1.8, 0, 2.8, 0.6, 2.65, rgb(150, 200, 235))]
    parts += [(dx, 0.5, dz, 1.1, 1, 0.4, black)
              for dx in [-2, 2] for dz in [-1.45, 1.45]]
    parts += [(3, 0.95, dz, 0.1, 0.35, 0.5, rgb(255, 240, 160))
              for dz in [-0.8, 0.8]]
    return parts


gold = rgb(255, 205, 40)
movable_thing("RED CAR", 6, 3, car_parts(red))
movable_thing("BLUE CAR", 6, 3, car_parts(rgb(35, 90, 200)))
movable_thing("KEYS", 1, 1, [(-0.25, 0.3, 0, 0.5, 0.2, 0.5, gold),
                             (0.25, 0.3, 0, 0.6, 0.15, 0.15, gold)])
movable_thing("BALL", 1, 1, [(0, 0.45, 0, 0.8, 0.8, 0.8, color.orange)])
movable_thing("BAG", 1, 1, [(0, 0.5, 0, 0.9, 0.9, 0.6, rgb(150, 70, 190)),
                            (0, 1.1, 0, 0.45, 0.25, 0.1, black)])
movable_thing("PHONE", 1, 1, [(0, 0.2, 0, 0.6, 0.12, 1, black),
                              (0, 0.27, 0, 0.5, 0.02, 0.85, color.cyan)])
CAR_SPOTS = [(16, -18), (-22, -18), (-20, 17.5), (15, 17.5), (-28.5, 12)]
ROOMS = [(-24, -12, 0, 12), (-12, 0, 0, 12), (0, 12, 0, 12), (12, 24, 0, 12),
         (-24, -8, -12, 0), (-8, 8, -12, 0), (8, 24, -12, 0)]


def shuffle_things():
    for name in movable:
        put(name, 100, 100)                      # move all out of the way
    for name, spot in zip(["RED CAR", "BLUE CAR"],
                          random.sample(CAR_SPOTS, 2)):
        put(name, *spot)
    for name in ["KEYS", "BALL", "BAG", "PHONE"]:
        while True:
            x1, x2, z1, z2 = random.choice(ROOMS)
            x = random.uniform(x1 + 1.8, x2 - 1.8)
            z = random.uniform(z1 + 1.8, z2 - 1.8)
            near_thing = any(a - 2 < x < b + 2 and c - 2 < z < d + 2
                             for a, b, c, d in obstacles)
            near_walk = any(min(p.a.x, p.b.x) - 2 < x < max(p.a.x, p.b.x) + 2
                            and min(p.a.z, p.b.z) - 2 < z < max(p.a.z, p.b.z) + 2
                            for p in people)
            if not near_thing and not near_walk and abs(x + 10.5) + abs(z + 9) > 4:
                put(name, x, z)
                break


# ---------- robot and people ----------
START = Vec3(-10.5, 0, -9)       # also the charging station
box(-10.5, 0.04, -9, 1.8, 0.03, 1.8, color.lime, hide=False)
box(-10.5, 0.07, -9, 0.5, 0.03, 1.2, color.yellow, hide=False)
robot = Entity(position=START)
box(0, 0.5, 0, 1, 0.55, 1.15, rgb(30, 120, 210), parent=robot)
box(0, 0.95, 0, 0.7, 0.35, 0.7, rgb(75, 175, 235), parent=robot)
box(0, 1.3, 0.25, 0.5, 0.35, 0.3, black, parent=robot)
box(0, 1.3, 0.43, 0.2, 0.2, 0.08, color.cyan, parent=robot)
for x in [-0.6, 0.6]:
    box(x, 0.3, 0, 0.22, 0.55, 0.65, black, parent=robot)


class Person:
    def __init__(self, a, b, shirt):
        self.a, self.b, self.t, self.way = Vec3(*a), Vec3(*b), 0.0, 1
        self.body = Entity(position=self.a)
        box(0, 0.75, 0, 0.7, 1.5, 0.45, shirt, parent=self.body)
        box(0, 1.8, 0, 0.55, 0.55, 0.55, rgb(225, 180, 145), parent=self.body)

    def walk(self):
        length = (self.b - self.a).length()
        t = self.t + self.way * 1.4 * time.dt / length
        pos = self.a + (self.b - self.a) * min(max(t, 0), 1)
        near = gap(self.body, robot.x, robot.z)
        closer = ((pos.x - robot.x) ** 2 + (pos.z - robot.z) ** 2) ** 0.5 < near
        if t < 0 or t > 1 or (near < 1.7 and closer):
            self.way = -self.way
            return
        self.t, self.body.position = t, pos


def gap(body, x, z):
    return ((x - body.x) ** 2 + (z - body.z) ** 2) ** 0.5


people = [Person((-21, 0, 3.5), (-14, 0, 3.5), color.magenta),
          Person((-12, 0, -2.5), (-12, 0, -10), color.orange),
          Person((10.5, 0, -2), (10.5, 0, -10), color.violet),
          Person((-12, 0, -16), (6, 0, -16), color.red)]

# ---------- robot's knowledge ----------
STEP, RADIUS, SENSOR, PERSON_R = 0.75, 0.7, 9.0, 1.3
fog = {(i, j): Entity(model="cube", position=(i * 2 + 1, 0.08, j * 2 + 1),
                      scale=(1.97, 0.05, 1.97), color=rgb(38, 42, 56))
       for i in range(-17, 17) for j in range(-11, 11)}
seen, known, blocked = set(), set(), set()
path = []
mission, found, typing, typed = None, False, False, ""
speed_index, distance, seconds, retry = 1, 0.0, 0.0, 0.0
SPEEDS = [0.5, 1, 2, 4]


def overlaps(rect, c):
    return (rect[0] < c[0] * 2 + 2 and rect[1] > c[0] * 2
            and rect[2] < c[1] * 2 + 2 and rect[3] > c[1] * 2)


def clear_line(x1, z1, x2, z2, stop_short=0.0):
    dx, dz = x2 - x1, z2 - z1
    d = (dx * dx + dz * dz) ** 0.5
    for k in range(1, int((d - stop_short) / 0.3) + 1):
        x, z = x1 + dx * k * 0.3 / d, z1 + dz * k * 0.3 / d
        if any(a < x < b and c < z < e for a, b, c, e in walls):
            return False
    return True


def visible(x, z):
    d = ((x - robot.x) ** 2 + (z - robot.z) ** 2) ** 0.5
    return d < 2.1 or (d < SENSOR and clear_line(robot.x, robot.z, x, z, 1.3))


def learn(n):
    known.add(n)
    x1, x2, z1, z2 = obstacles[n]
    for i in range(int((x1 - RADIUS) / STEP) - 1, int((x2 + RADIUS) / STEP) + 2):
        for j in range(int((z1 - RADIUS) / STEP) - 1,
                       int((z2 + RADIUS) / STEP) + 2):
            if (x1 - RADIUS < i * STEP < x2 + RADIUS
                    and z1 - RADIUS < j * STEP < z2 + RADIUS):
                blocked.add((i, j))


def sense():
    """Reveal nearby cells. Returns True if a new obstacle was found."""
    ci, cj, before = int(robot.x // 2), int(robot.z // 2), len(known)
    for i in range(ci - 5, ci + 6):
        for j in range(cj - 5, cj + 6):
            c = (i, j)
            if c in fog and c not in seen and visible(i * 2 + 1, j * 2 + 1):
                seen.add(c)
                fog[c].enabled = False
                for e, rect in items:
                    if overlaps(rect, c):
                        e.enabled = True
                for n, rect in enumerate(obstacles):
                    if n not in known and overlaps(rect, c):
                        learn(n)
    return len(known) > before


def cell(x, z):
    return (int(x // 2), int(z // 2))


def beside_target(x, z):
    x1, x2, z1, z2 = obstacles[TARGETS[mission]]
    dx, dz = max(x1 - x, 0, x - x2), max(z1 - z, 0, z - z2)
    if dx * dx + dz * dz > 1.7 ** 2:
        return False
    # stop before the object itself, so only walls in between matter
    return clear_line(x, z, min(max(x, x1), x2), min(max(z, z1), z2), 0.3)


def inside(x, z):
    """The robot may never leave the garden rectangle."""
    return abs(x) <= 32.6 and abs(z) <= 20.6


def too_close(x, z):
    for p in people:
        d = gap(p.body, x, z)
        if d < PERSON_R and d < gap(p.body, robot.x, robot.z):
            return True
    return False


def search():
    """A shortest path: to the target if known, otherwise to unexplored area."""
    start = (round(robot.x / STEP), round(robot.z / STEP))
    queue, best, came = [(0, start)], {start: 0}, {}
    close = [p.body for p in people if gap(p.body, robot.x, robot.z) < 8]
    while queue:
        cost, node = heapq.heappop(queue)
        x, z = node[0] * STEP, node[1] * STEP
        if mission == "CHARGER":
            done = abs(x - START.x) < 0.4 and abs(z - START.z) < 0.4
        elif found:
            done = beside_target(x, z)
        else:
            done = cell(x, z) in fog and cell(x, z) not in seen
        if done:
            route = []
            while node != start:
                route.append(Vec3(node[0] * STEP, 0, node[1] * STEP))
                node = came[node]
            return route[::-1], True
        for dx, dz in [(1, 0), (-1, 0), (0, 1), (0, -1),
                       (1, 1), (1, -1), (-1, 1), (-1, -1)]:
            nxt = (node[0] + dx, node[1] + dz)
            nx, nz = nxt[0] * STEP, nxt[1] * STEP
            if nxt in blocked or not inside(nx, nz):
                continue
            if close and any(gap(p, nx, nz) < PERSON_R
                             and gap(p, nx, nz) < gap(p, robot.x, robot.z)
                             for p in close):
                continue
            new = cost + (1.414 if dx and dz else 1)
            if new < best.get(nxt, float("inf")):
                best[nxt], came[nxt] = new, node
                heapq.heappush(queue, (new, nxt))
    return [], False


# ---------- screen text, buttons, robot camera ----------
for part in (window.fps_counter, window.entity_counter,
             window.collider_counter, window.exit_button):
    part.enabled = False
half = window.aspect_ratio / 2
Text("VLFM DEMO | SMART HOME + GARDEN", position=(-half + 0.02, 0.48),
     color=color.azure)
status = Text("", position=(-half + 0.02, 0.44))
stats = Text("", position=(-half + 0.02, 0.40), scale=0.8)

view = application.base.makeCamera(application.base.win, sort=10,
                                   displayRegion=(0.865, 0.995, 0.875, 0.995))
view.reparentTo(robot)
view.setPos(0, 1.35, 0.6)
view.node().getLens().setFov(75, 50)
region = view.node().getDisplayRegion(0)
region.setClearColorActive(True)
region.setClearColor(window.color)
region.setClearDepthActive(True)
SIDE = window.aspect_ratio * 0.4          # middle of the right column
alert = Text("", position=(SIDE, 0.34), origin=(0, 0), scale=0.75,
             color=color.lime)

main_region = application.base.cam.node().getDisplayRegion(0)
main_region.setDimensions(0, 0.8, 0.2, 0.86)


def keep_aspect():
    camera.perspective_lens.setAspectRatio(window.aspect_ratio * 0.8 / 0.66)


# mini map: an image of what the robot has seen
MAP_W, MAP_H = 272, 176
map_image = Image.new("RGBA", (MAP_W, MAP_H))
map_texture = Texture(map_image.copy())
Entity(parent=camera.ui, model="quad", texture=map_texture,
       position=(SIDE, 0.17), scale=(0.33, 0.33 * MAP_H / MAP_W))
Text("MINI MAP (seen by robot)", position=(SIDE, 0.297), origin=(0, 0),
     scale=0.7)
Text("green: charger   white: robot", position=(SIDE, 0.04), origin=(0, 0),
     scale=0.65)
map_timer = 0.0


def px(x, z):
    return ((x + 34) * 4, (22 - z) * 4)


def draw_map():
    d = ImageDraw.Draw(map_image)
    d.rectangle([0, 0, MAP_W, MAP_H], fill=(38, 42, 56, 255))
    for i, j in seen:
        x, z = i * 2 + 1, j * 2 + 1
        inside_house = abs(x) < 24 and abs(z) < 12
        d.rectangle([px(i * 2, j * 2 + 2), px(i * 2 + 2, j * 2)],
                    fill=(150, 140, 125, 255) if inside_house
                    else (70, 120, 65, 255))
    for n in known:
        x1, x2, z1, z2 = obstacles[n]
        d.rectangle([px(x1, z2), px(x2, z1)], fill=(220, 225, 235, 255))
    for (x, z), col, r in [((START.x, START.z), (60, 255, 60), 4),
                           ((robot.x, robot.z), (255, 255, 255), 5)]:
        cx, cy = px(x, z)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,))
    flipped = map_image.transpose(Image.FLIP_TOP_BOTTOM)
    map_texture._texture.setRamImageAs(flipped.tobytes(), "RGBA")


# follow camera, day and night, sound
TOP_POS, TOP_ROT = Vec3(camera.position), Vec3(camera.rotation)
follow, night, sound_on, queue_on = False, False, True, False
queue, wait, battery, charging = [], 0.0, 100.0, False
glows = []
for lx, lz in [(-22.8, -11), (-6.8, -11), (-11, 1.2), (0, -13), (-6, 13)]:
    g = Entity(model="circle", position=(lx, 0.12, lz), rotation_x=90,
               scale=6, color=color.rgba32(255, 225, 90, 120), enabled=False)
    g.setDepthWrite(False)
    glows.append(g)


def toggle_follow():
    global follow
    follow = not follow
    if not follow:
        camera.position, camera.rotation = TOP_POS, TOP_ROT


def toggle_night():
    global night
    night = not night
    tint = (0.42, 0.46, 0.72, 1) if night else (1, 1, 1, 1)
    state = RenderState.make(ColorScaleAttrib.make(tint))
    application.base.cam.node().setInitialState(state)
    view.node().setInitialState(state)
    for g in glows:
        g.enabled = night


def toggle_sound():
    global sound_on
    sound_on = not sound_on
    show("SOUND ON" if sound_on else "SOUND OFF", color.white)


def toggle_queue():
    global queue_on
    queue_on = not queue_on
    queue_button.text = "QUEUE: ON" if queue_on else "QUEUE: OFF"


def low_battery():
    global battery
    battery = 25.0


def announce(words):
    """Beep and speak (Windows only)."""
    if sound_on and os.name == "nt":
        script = ("[console]::beep(900,200); Add-Type -AssemblyName System.Speech; "
                  "(New-Object System.Speech.Synthesis.SpeechSynthesizer)"
                  f".Speak('{words}')")
        try:
            subprocess.Popen(["powershell", "-NoProfile", "-Command", script],
                             creationflags=0x08000000)
        except OSError:
            pass


def show(text, col):
    status.text, status.color = text, col


def plan():
    global mission, found, charging, wait
    home = mission == "CHARGER"
    n = None if home else TARGETS[mission]
    found = home or n in known
    route, ok = search()
    path[:] = route
    if not ok:
        show("WAITING FOR A CLEAR PATH...", color.orange)
    elif found and not route:
        if home:
            mission, charging = None, True
            show("CHARGING...", color.yellow)
            return
        x1, x2, z1, z2 = obstacles[n]
        robot.rotation_y = degrees(atan2((x1 + x2) / 2 - robot.x,
                                         (z1 + z2) / 2 - robot.z))
        show(f"SUCCESS: REACHED THE {mission}!", color.lime)
        alert.text = f"{mission} DETECTED"
        announce(f"{mission} found")
        mission, wait = None, 1.5
    elif home:
        show("LOW BATTERY: GOING TO CHARGER...", color.red)
    elif found:
        show(f"{mission} FOUND! GOING THERE...", color.orange)
    else:
        show(f"EXPLORING: LOOKING FOR {mission}...", color.azure)


def begin(name):
    global mission
    mission = name
    path.clear()
    alert.text = ""
    plan()


def start_search(name):
    global distance, seconds, charging
    if queue_on and (mission or charging):
        queue.append(name)
        return
    queue.clear()
    distance, seconds, charging = 0.0, 0.0, False
    begin(name)


def cancel():
    global mission, charging
    queue.clear()
    if mission or charging:
        mission, charging = None, False
        path.clear()
        show("CANCELLED: ROBOT STOPPED", color.orange)


def reset():
    global mission, battery, charging, wait
    mission, charging, wait, battery = None, False, 0.0, 100.0
    queue.clear()
    path.clear()
    seen.clear()
    known.clear()
    blocked.clear()
    shuffle_things()
    for tile in fog.values():
        tile.enabled = True
    for e, _ in items:
        e.enabled = False
    robot.position = START
    robot.rotation_y = 0
    for n, rect in enumerate(obstacles):     # outer walls are known
        if rect in walls[:6]:
            learn(n)
    sense()
    alert.text = ""
    show("MISSION: CHOOSE SOMETHING TO FIND", color.white)


def change_speed(step):
    global speed_index
    speed_index = min(max(speed_index + step, 0), len(SPEEDS) - 1)


def button(label, x, y, width, col, action):
    b = Button(text=label, position=(x, y), scale=(width, 0.042), color=col,
               text_size=0.7)
    b.on_click = action
    return b


names = list(TARGETS)
for k, name in enumerate(names):
    button(name, -0.735 + (k % 8) * 0.21, -0.405 - (k // 8) * 0.05, 0.2,
           rgb(40, 70, 110), Func(start_search, name))
controls = [("CANCEL (C)", rgb(170, 95, 30), Func(cancel)),
            ("RESET (R)", rgb(130, 45, 45), Func(reset)),
            ("SLOWER (-)", rgb(60, 60, 75), Func(change_speed, -1)),
            ("FASTER (+)", rgb(60, 60, 75), Func(change_speed, 1)),
            ("FOLLOW (V)", rgb(60, 60, 75), Func(toggle_follow)),
            ("NIGHT (N)", rgb(60, 60, 75), Func(toggle_night)),
            ("QUEUE: OFF", rgb(40, 110, 80), Func(toggle_queue)),
            ("LOW BATTERY", rgb(60, 60, 75), Func(low_battery)),
            ("MUTE (M)", rgb(60, 60, 75), Func(toggle_sound))]
for k, (label, col, action) in enumerate(controls):
    made = button(label, -0.76 + k * 0.19, -0.345, 0.18, col, action)
    if label.startswith("QUEUE"):
        queue_button = made
command = Text("ENTER: type a command (bed then fridge)",
               position=(-half + 0.02, 0.36), scale=0.75)


def input(key):
    global typing, typed
    if key == "enter":
        if not typing:
            typing, typed, command.text = True, "", "COMMAND: _"
            return
        typing = False
        parts = typed.replace("find", "").replace(",", " then ").split(" then ")
        wanted = [p.strip().upper() for p in parts if p.strip()]
        if wanted and all(w in TARGETS for w in wanted):
            command.text = f"COMMAND: {typed}"
            cancel()
            start_search(wanted[0])
            queue.extend(wanted[1:])
        else:
            command.text = "UNKNOWN. Example: bed then fridge then red car"
    elif typing:
        if key == "backspace":
            typed = typed[:-1]
        elif key == "space":
            typed += " "
        elif key == "," or (len(key) == 1 and key.isalpha()):
            typed += key
        command.text = f"COMMAND: {typed}_"
    elif key == "c":
        cancel()
    elif key == "r":
        reset()
    elif key in ("+", "="):
        change_speed(1)
    elif key == "-":
        change_speed(-1)
    elif key == "v":
        toggle_follow()
    elif key == "n":
        toggle_night()
    elif key == "q":
        toggle_queue()
    elif key == "m":
        toggle_sound()


def update():
    global distance, seconds, retry, map_timer, battery, charging, wait, mission
    keep_aspect()
    if follow:
        back = Vec3(sin(radians(robot.rotation_y)), 0,
                    cos(radians(robot.rotation_y)))
        goal = robot.position - back * 10 + Vec3(0, 9, 0)
        camera.position = lerp(camera.position, goal, min(time.dt * 4, 1))
        camera.look_at(robot.position + Vec3(0, 1, 0))
    map_timer -= time.dt
    if map_timer <= 0:
        map_timer = 0.2
        draw_map()
    stats.text = (f"BATTERY {battery:.0f}%   SPEED {SPEEDS[speed_index]}x   "
                  f"TIME {seconds:.1f}s   DISTANCE {distance:.1f}"
                  + (f"   NEXT: {', '.join(queue)}" if queue else ""))
    if charging:
        battery = min(100.0, battery + 35 * time.dt)
        if battery >= 100:
            charging = False
            show("BATTERY FULL", color.lime)
    elif mission and mission != "CHARGER" and battery < 30:
        queue.insert(0, mission)
        begin("CHARGER")
    if not mission and not charging and queue:
        wait -= time.dt
        if wait <= 0:
            begin(queue.pop(0))
    for p in people:
        p.walk()
    pace = 5 * SPEEDS[speed_index]
    budget = pace * min(time.dt, 0.05)
    if not mission:
        move = Vec3(held_keys["d"] - held_keys["a"], 0,
                    held_keys["w"] - held_keys["s"])
        if not typing and move.length() > 0:
            new = robot.position + move.normalized() * budget
            if (inside(new.x, new.z)
                    and (round(new.x / STEP), round(new.z / STEP)) not in blocked):
                robot.position = new
                battery = max(0.0, battery - budget * 0.3)
                sense()
        return
    seconds += time.dt
    if not path:
        retry -= time.dt
        if retry <= 0:
            retry = 0.3
            plan()
        return
    while path and budget > 0:
        if too_close(path[0].x, path[0].z):
            path.clear()
            return
        direction = path[0] - robot.position
        length = direction.length()
        if length > 0.01:
            robot.rotation_y = degrees(atan2(direction.x, direction.z))
        if length > budget:
            robot.position += direction.normalized() * budget
            distance += budget
            battery = max(0.0, battery - budget * 0.3)
            break
        budget -= length
        distance += length
        battery = max(0.0, battery - length * 0.3)
        robot.position = path.pop(0)
        new_obstacle = sense()
        if not path:
            plan()
            break
        explored = not found and cell(path[-1].x, path[-1].z) in seen
        hit = new_obstacle and any(
            (round(p.x / STEP), round(p.z / STEP)) in blocked for p in path)
        if explored or hit or (not found and TARGETS.get(mission) in known):
            plan()


reset()
app.run()
