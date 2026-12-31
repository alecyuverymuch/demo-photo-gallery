"""Jiufen from the foot of the Shuqi Road stairs, looking up."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *
H2 = math.pi / 2
scan('step', 'concrete_moss', 2.2, grime=.5, moss=.4, wet=.95, bevel=.02, tint=.6, gain=1.4, sat=.5); scan('flag', 'castle_brick_02_white', 2.4, grime=.5, moss=.5, wet=.95, bevel=.015, gain=.8); scan('rubble', 'rustic_stone_wall', 2.2, grime=.7, moss=.5, bevel=.02)
scan('render', 'concrete_wall_003', 3, tint=.45, grime=1.0, moss=.25, gain=1.3); scan('plaster', 'damaged_plaster', 2.6, tint=.5, grime=.8); scan('cedar', 'japanese_cedar_planks', 1.6, tint=.55, grime=.6, bevel=.006); scan('board', 'weathered_plank_siding', 1.8, tint=.85, grime=.6, bevel=.006)
scan('dark', 'dark_wooden_planks', 1.5, tint=.5, grime=.3, bevel=.006, gain=1.5); scan('tin', 'corrugated_iron_02', 2, tint=.7, grime=.6, bevel=0); scan('felt', 'bitumen', 2, grime=.4, bevel=.01, tint=.4); scan('tile', 'grey_roof_tiles', 2, tint=.75, grime=.5, bevel=.01, wet=.4)
plain('paint', .5); plain('gloss', .25, coat=.5); plain('steel', .35, .85); plain('rubber', .7); plain('leaf', .45, bevel=0, dirt=0, trans=.4); plain('bark', .8); plain('tassel', .8, bevel=0); plain('gold', .35, .8)
plain('lantern', .7, tex='ads/z_lantern.jpg', glow={'day': .06, 'dusk': 1.1, 'night': 1.9}, trans=.35, bevel=0, dirt=.2); plain('bulb', .3, glow={'day': .3, 'dusk': 10, 'night': 18}, bevel=0, dirt=0)
rooms('room', [f'win/w{i}.jpg' for i in (0, 1, 3)], .85, {'day': .22, 'dusk': .85, 'night': 1.1}, tint=(1, .62, .3)); rooms('home', [f'win/w{i}.jpg' for i in (6, 7, 9)], .6, {'day': .12, 'dusk': .85, 'night': 1.1}, tint=(1, .66, .34))
for n in ('tea', 'yellow', 'vert', 'vert2', 'white', 'small'): plain('z_' + n, .5, tex=f'ads/z_j_{n}.jpg', glow={'day': .04, 'dusk': .55, 'night': .8}, dirt=.35)
bodies()
GREEN, INK, RED, WOOD = (.07, .2, .165), (.06, .07, .075), (.4, .07, .05), (.42, .23, .11)
Z = lambda y: 0 if y < 5 else min((y - 5) * .43, 17)
cx = lambda y: .9 * math.sin(max(y - 5, 0) / 11)

# ---------- steps ----------
bx('flag', (-9, -4, -.3), (9, 5.02, 0)); y, i = 5.0, 0
while y < 46:
    n = .4 if i % 14 else 1.5; z = Z(y + n) if i else .16; k = -1.72
    while k < 1.7:
        w = min(R.uniform(.6, 1.15), 1.72 - k); bx('step', (cx(y) + k + .004, y + R.uniform(-.012, .012), z - .8), (cx(y) + k + w - .004, y + n + .12, z + R.uniform(-.012, .008)), np.array((.55, .53, .47)) * R.uniform(.75, 1.15)); k += w
    y += n; i += 1
for s in (-1, 1):
    p = [(cx(q) + s * 1.62, q, Z(q) + .98) for q in np.linspace(5, 45, 60)]; tube('steel', p, .026, 8, (.42, .43, .43)); tube('steel', [(a, b, c - .45) for a, b, c in p], .016, 6, (.42, .43, .43))
    for q in np.arange(5, 45, 1.7): tube('steel', [(cx(q) + s * 1.62, q, Z(q) - .1), (cx(q) + s * 1.62, q, Z(q) + .98)], .022, 8, (.42, .43, .43))
    for q in np.arange(5, 46, .5): bx('render', (cx(q) + s * 1.72, q, Z(q) - 1), (cx(q) + s * 2.05, q + .52, Z(q) + .28), (.5, .49, .44))

# ---------- lanterns ----------
def make(long):
    begin(); n = 15; pr = []
    for k in range(n * 2 + 1):
        t = k / (n * 2); a = math.pi * (.13 + .74 * t); r = math.sin(a) ** (.45 if long else .85) * (.98 + .035 * (k % 2)); pr.append((.2 * r * (.82 if long else 1), -.2 * math.cos(a) * (1.55 if long else 1.0)))
    lathe('lantern', (0, 0, 0), pr, 26); h = pr[-1][1]
    for z in (-h, h): lathe('gold', (0, 0, z), [(.0, -.025), (.085, -.025), (.09, 0), (.085, .025), (0, .025)], 18, (.5, .33, .08))
    for k in range(22): t = 6.283 * k / 22; tube('tassel', [(.06 * math.cos(t), .06 * math.sin(t), -h - .02), (.066 * math.cos(t), .066 * math.sin(t), -h - .1), (.06 * math.cos(t), .06 * math.sin(t), -h - .17 + R.uniform(-.02, .02))], .006, 4, (.8, .45, .06))
    tube('tassel', [(0, 0, -h), (0, 0, -h - .36)], .008, 5, (.6, .05, .03)); return flush('lan')
LAN = [make(False), make(True)]
def lantern(x, y, z, r=.2, long=None): long = R.random() < .3 if long is None else long; place(LAN[long], (x, y, z), r / .2, R.uniform(0, 6.28), R.normal(0, .05), R.normal(0, .05))
def string(a, b, n, sag, r=.2):
    a, b = np.array(a, float), np.array(b, float); P = [a + (b - a) * t - [0, 0, sag * 4 * t * (1 - t)] for t in np.linspace(0, 1, n * 2 + 1)]; tube('rubber', P, .008, 5, (.02, .02, .02))
    for k in range(1, n * 2, 2): p = P[k]; q = r * R.uniform(.88, 1.1); lantern(p[0], p[1], p[2] - q * 1.25, q, False)

# ---------- buildings ----------
def window(m, w, h, frame, col, grid=(3, 4), arch=False):
    """Timber window seen from -y; placed by its lower left corner."""
    begin(); quad(m, (0, .1, 0), (w, .1, 0), (w, .1, h), (0, .1, h)); f = .055
    for a, b, c, d in ((-.07, 0, -.07, h + .07), (w, w + .07, -.07, h + .07), (0, w, -.09, 0), (0, w, h, h + .08)): bx(frame, (a, -.05, c), (b, .12, d), col)
    for k in range(1, grid[0]): x = w * k / grid[0]; bx(frame, (x - f / 2, .02, 0), (x + f / 2, .09, h), col)
    for k in range(1, grid[1]): z = h * k / grid[1]; bx(frame, (0, .035, z - .016), (w, .085, z + .016), col)
    for k in range(grid[0]):                                          # small lattice bars in the upper third
        for j in (1, 2): x = w * (k + j / 3) / grid[0]; bx(frame, (x - .009, .05, h * .62), (x + .009, .08, h), col)
    return flush('window')
def eave(L, d=1.15, rise=.5):
    """Tiled canopy along +x, falling towards -y."""
    begin(); bx('dark', (0, 0, rise - .12), (L, .1, rise + .05), (.2, .13, .08)); add('dark', [(0, -d, 0), (L, -d, 0), (L, 0, rise), (0, 0, rise), (0, -d, -.05), (L, -d, -.05), (L, 0, rise - .05), (0, 0, rise - .05)], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1)], (.3, .2, .13)); th = math.atan2(rise, d); sl = math.hypot(rise, d)
    for k in np.arange(.1, L, .5): box('dark', (k, -d / 2, rise / 2 - .1), (.07, sl, .1), (.24, .15, .09), tilt=th)
    for k in np.arange(0, L, .24):
        for j in range(4): a, b = j / 4, (j + 1.12) / 4; q = lambda t, up: (k + .12, -d - .04 + (d + .04) * t, rise * t + up); tube('tile', [q(a, .075), q(min(b, 1), .045)], [.062, .052], 8, np.array((.2, .21, .23)) * R.uniform(.7, 1.3))
        tube('tile', [(k + .12, -d - .055, .072), (k + .12, -d - .035, .072)], .068, 10, (.16, .17, .18)); add('tile', [(k + .16, -d - .03, .035), (k + .32, -d - .03, .035), (k + .32, 0, rise + .035), (k + .16, 0, rise + .035)], [(0, 1, 2, 3)], (.13, .14, .15))
    return flush('eave')
def balcony(L, col, style):
    begin(); d = .85
    for k in np.arange(0, L, .16): bx('cedar', (k, -d, -.06), (k + .152, 0, -.02), (.4, .27, .17))
    for k in np.arange(.2, L, 1.1): bx('dark', (k, -d + .05, -.2), (k + .1, 0, -.06), (.25, .16, .1))
    bx('board', (0, -d - .02, -.2), (L, -d + .03, .0), col); post = np.arange(0, L + .01, L / max(1, round(L / 1.5)))
    for k in post: bx('board', (k - .045, -d - .03, -.2), (k + .045, -d + .06, 1.08), col); bx('board', (k - .06, -d - .045, 1.08), (k + .06, -d + .075, 1.13), col)
    for z in (.1, .72, .98): bx('board', (0, -d - .01, z), (L, -d + .035, z + .05), col)
    for a, b in zip(post[:-1], post[1:]):
        if style: [bx('board', (x - .013, -d, .12), (x + .013, -d + .025, .74), col) for x in np.arange(a + .1, b, .11)]
        else:
            for z in (.26, .42, .58): bx('board', (a, -d, z), (b, -d + .02, z + .025), col)
            for x in np.linspace(a, b, 6)[1:-1]: bx('board', (x - .013, -d, .1), (x + .013, -d + .025, .98), col)
    return flush('balcony')
def house(s, x, y0, L, floors, fh, wall, wcol, base, bcol, trim, tcol, z0=None, front=5.2, style=1, lit='room', bal=True):
    """A terrace house along the steps. Local +x runs with the wall, -y faces the alley."""
    z0 = Z(y0) if z0 is None else z0; rz = H2 if s < 0 else -H2; org = (x, y0 if s < 0 else y0 + L); P = lambda a, b, c: (org[0] + (-b if s < 0 else b), org[1] + (a if s < 0 else -a), z0 + c)
    def put(ms, a, b, c): place(ms, P(a, b, c), 1, rz)
    F = lambda a, c: (x + s * a if s > 0 else x - front + a, y0, z0 + c)                # the gable end that faces the viewer
    W_ = 1.05; g0 = .55 + .2 * style
    for f in range(floors):
        z = f * fh; m, c = (base, bcol) if f == 0 else (wall, wcol); a, b = sorted((x, x + s * front)); n = max(1, int((L - .5) // 1.65)); step = (L - .3) / n; o = [(i + .5) * step + .15 for i in range(n)]
        sill, top = (.7, 2.15) if f == 0 else (.62, 2.1); zz = z0 + z
        bx(m, (a, y0, zz - (3 if f == 0 else 0)), (b, y0 + L, zz + sill), c); bx(m, (a, y0, zz + top), (b, y0 + L, zz + fh), c); bx(m, (a + .25, y0 + .25, zz + sill), (b - .25, y0 + L, zz + top), c); e = [0] + [q for i in o for q in (i - W_ / 2, i + W_ / 2)] + [L]
        for i in range(0, len(e), 2): p, q = P(e[i], 0, 0), P(e[i + 1], .3, 0); bx(m, (p[0], p[1], zz + sill), (q[0], q[1], zz + top), c)
        win = window(lit if f else ('room' if R.random() < .7 else 'home'), W_, top - sill, trim, tcol, (2 if f == 0 else 3, 4))
        for i in o: put(win, i - W_ / 2, .14, z + sill)
        k = 2; ws = (front - .8) / k; ew = window(lit, ws - .45, top - sill, trim, tcol, (3, 4)); q0 = [.4 + ws * i for i in range(k)]
        for q in q0: place(ew, F(q + .2, z + sill)[:1] + (y0 + .04, zz + sill), 1, 0)
        if f and bal: put(balcony(L + .3, tcol if style else (.45, .42, .36), style), -.1, 0, z + .02)
        if f:
            put(eave(L + .5), -.25, .05, z + fh - .42); place(eave(front + .4, .8, .4), (min(a, b) - .2, y0 + .03, zz + fh - .38), 1, 0)
            for q in np.arange(.2, L, .78): p = P(q, -1.02, z + fh - .72); lantern(*p, .155, R.random() < .5)
            for q in np.arange(.3, front, 1.1): p = F(q, 0); lantern(p[0], y0 - .62, zz + fh - .66, .14, False)
            for q in np.arange(.5, L, 2.2): p = P(q, -.5, z + fh - .5); ball('bulb', p, .035, (1, .6, .28), 8, 5)
        for q in (0, L): p = P(q, -.02, 0); box('dark', (p[0], p[1], zz + fh / 2), (.16, .16, fh), (.22, .15, .1)) if f else None
    H = z0 + floors * fh; a, b = x - s * .9, x + s * front; m = (a + b) / 2
    for p, q in ((a, m), (b, m)): add('felt', [(p, y0 - .5, H), (p, y0 + L + .3, H), (q, y0 + L + .3, H + 1.5), (q, y0 - .5, H + 1.5), (p, y0 - .5, H - .1), (p, y0 + L + .3, H - .1), (q, y0 + L + .3, H + 1.4), (q, y0 - .5, H + 1.4)], [(0, 1, 2, 3)[::-1], (4, 5, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2), (0, 4, 5, 1)], (.12, .12, .13))
    add(wall, [(a + s * .9, y0 + .02, H - .05), (b, y0 + .02, H - .05), (m, y0 + .02, H + 1.4)], [(0, 1, 2)], wcol)
    for q in np.arange(y0, y0 + L, 1.3): add('dark', [(a, q, H + .03), (m, q, H + 1.53), (m, q + .06, H + 1.53), (a, q + .06, H + .03)], [(0, 1, 2, 3)], (.2, .17, .14))
    p = P(L - .12, -.07, 0); tube('steel', [(p[0], p[1], H - .2), (p[0], p[1], z0)], .04, 8, (.35, .37, .36))
house(-1, -3.35, 3.7, 6.0, 2, 2.75, 'tin', INK, 'render', (.62, .6, .55), 'board', (.13, .1, .08), style=0); house(-1, -2.4, 10.2, 8.8, 3, 2.7, 'board', GREEN, 'rubble', (1, 1, 1), 'cedar', WOOD); house(-1, -1.75, 19.6, 7.4, 2, 2.8, 'plaster', (.7, .62, .5), 'rubble', (1, 1, 1), 'board', RED); house(-1, -1.45, 27.6, 8.4, 3, 2.7, 'board', GREEN, 'render', (.6, .58, .52), 'cedar', WOOD)
house(1, 3.35, 4.6, 5.8, 2, 2.9, 'board', (.3, .06, .045), 'rubble', (1, 1, 1), 'board', (.33, .05, .04), style=1); house(1, 2.65, 11.2, 7.2, 2, 2.8, 'plaster', (.78, .74, .64), 'render', (.6, .58, .52), 'board', GREEN); house(1, 2.7, 19.2, 8.0, 2, 2.8, 'cedar', (.36, .17, .1), 'rubble', (1, 1, 1), 'cedar', WOOD); house(1, 2.65, 28.2, 9, 2, 2.8, 'render', (.5, .52, .5), 'rubble', (1, 1, 1), 'board', RED)
house(-1, -.9, 39, 8, 3, 2.7, 'board', GREEN, 'render', (.6, .58, .52), 'cedar', WOOD, bal=False); house(1, 2.8, 39.5, 8, 3, 2.7, 'plaster', (.7, .66, .56), 'render', (.6, .58, .52), 'board', RED, bal=False)

# ---------- signs, wires, clutter ----------
def sign(m, x, y, z, w, h, trim=(.09, .06, .04), lampy=True):
    bx('dark', (x - w / 2 - .04, y, z - h / 2 - .04), (x + w / 2 + .04, y + .09, z + h / 2 + .04), trim); quad(m, (x - w / 2, y - .006, z - h / 2), (x + w / 2, y - .006, z - h / 2), (x + w / 2, y - .006, z + h / 2), (x - w / 2, y - .006, z + h / 2))
    for k in (-.3, .3): tube('rubber', [(x + k * w, y + .04, z + h / 2), (x + k * w, y + .04, z + h / 2 + .3)], .012, 5, (.03, .03, .03))
    if lampy: tube('rubber', [(x, y, z + h / 2 + .05), (x, y - .3, z + h / 2 + .22), (x, y - .42, z + h / 2 + .14)], .014, 6, (.03, .03, .03)); lathe('rubber', (x, y - .43, z + h / 2 + .03), [(.1, 0), (.05, .08), (.02, .11)], 12, (.03, .05, .045)); ball('bulb', (x, y - .43, z + h / 2 + .04), .03, (1, .7, .4), 8, 5)
sign('z_yellow', 4.75, 4.42, 2.72, 2.3, .6); sign('z_tea', -2.72, 3.55, 3.25, .62, .8); sign('z_vert', 2.28, 11.0, 5.75, .5, 1.8); sign('z_vert2', -1.95, 10.0, 5.55, .5, 1.4); sign('z_white', 2.25, 18.9, 8.9, .46, 1.3); sign('z_small', -4.6, 3.5, 2.45, 1.7, .72); sign('z_vert', -1.4, 19.4, 9.6, .45, 1.6)
for y, y2, dz, n in ((5.2, 9.8, 3.6, 10), (9.8, 13.4, 3.6, 9), (14.2, 18.6, 3.7, 8), (20, 24.2, 3.6, 8), (27, 31, 3.6, 7), (33, 37, 3.6, 6)): string((-2.7 + min(y, 20) * .05, y, Z(y) + dz + .5), (2.75, y2, Z(y2) + dz - .4), n, .5, .2 if y < 12 else .175)
for k in range(9): a = R.normal(0, .3, 4); q = np.linspace(0, 1, 14); tube('rubber', [(-2.9 + a[0] + 5.0 * t + a[1], 2 + 34 * t, 8.4 + k * .12 + 11.5 * t - (.9 + a[2]) * 4 * t * (1 - t)) for t in q], R.uniform(.009, .022), 5, (.015, .015, .016))
for x, y, z0, h in ((-2.25, 9.95, Z(10), 8.6), (2.5, 19.0, Z(19), 7.6)):
    tube('render', [(x, y, z0 - 1), (x, y, z0 + h)], [.13, .1], 12, (.6, .58, .54)); [bx('dark', (x - .6, y - .05, z0 + h - q), (x + .6, y + .05, z0 + h - q + .09)) for q in (.3, .8)]; [lathe('gloss', (x + q, y, z0 + h - .2), [(.04, 0), (.05, .05), (.03, .1), (.04, .13), (0, .15)], 10, (.7, .68, .62)) for q in (-.5, -.2, .2, .5)]
AC = model('exterior_aircon_unit')
for x, y, z, r in ((-2.52, 15.6, Z(10) + 5.9, H2), (2.72, 14.4, Z(11) + 2.9, -H2), (2.8, 25.4, Z(19) + 5.9, -H2), (4.9, 4.35, 4.55, 0), (-1.86, 24, Z(20) + 2.9, H2)): place(AC, (x, y, z), 1, r)
for x, y, z, r in ((-3.3, 8.6, 1.4, H2), (2.6, 11.4, Z(11) + 1.4, -H2)): place(model('utility_box_01'), (x, y, z), .6, r); place(model('power_box_01'), (x, y + .7, z), .7, r)
POTS = [model(k) for k in ('potted_plant_01', 'potted_plant_02', 'potted_plant_04')]; SHR = [model(k) for k in ('shrub_02', 'shrub_04', 'fern_02', 'shrub_01')]
for x, y, dz, k, q in [(-2.2, 9.7, 0, 0, 1), (-2.55, 9.5, 0, 2, 1.2), (2.35, 10.9, .3, 1, 1.1), (3.1, 4.25, 0, 0, 1), (5.7, 4.2, 0, 1, 1.2), (-4.0, 3.35, 0, 1, 1.1), (-3.5, 3.45, 0, 2, 1.3), (2.15, 18.8, .3, 0, 1.2), (-1.65, 19.3, .3, 1, 1.3)]: place(POTS[k], (x, y, Z(y) + dz), q, R.uniform(0, 6))
for _ in range(26):                                                    # weeds rooted along the foot of the walls
    s = R.choice([-1, 1]); y = R.uniform(13, 44); place(SHR[R.choice([1, 3])], (cx(y) + s * R.uniform(1.95, 2.2), y, Z(y) + .05), R.uniform(.3, .6), R.uniform(0, 6))
place(model('wooden_stool_01'), (3.9, 3.7, 0), 1); place(model('wooden_stool_01'), (4.5, 3.5, 0), 1, 1); place(model('plastic_crate_01'), (5.2, 3.9, 0), 1, .3); place(model('wicker_basket_01'), (-4.6, 3.3, 0), 1); place(model('wooden_crate_01'), (-5.1, 3.2, 0), .9, .3)
# planted balconies, trailing vines, pipes and meters (own random stream, so the rest of the street stays put)
Q = np.random.default_rng(77)
VINE = [leafy(f'vine{k}', 90 + k, .075, ((.02, .06, .014), (.10, .17, .035)), levels=3, length=1.15, radius=.007, spread=.5, kids=(9, 4), gnarl=.16, up=.12, ratio=.32, trunk_clear=.04, leaf_level=0, leaves=16) for k in range(3)]
for x, y0, y1, z in ((-2.52, 3.9, 9.4, 3.8), (-1.58, 10.4, 18.6, Z(10.2) + 3.75), (2.52, 4.9, 10.1, 3.95), (1.82, 11.5, 18, Z(11.2) + 3.85), (1.86, 19.5, 26.8, Z(19.2) + 3.85)):
    y = y0
    while y < y1:
        if Q.random() < .62:
            bx('board', (x - .1, y, z - .16), (x + .1, y + .62, z + .05), np.array((.2, .11, .07)) * Q.uniform(.7, 1.4))
            for q in range(3): place(SHR[Q.choice([1, 2, 3])], (x, y + .1 + q * .2, z + .02), Q.uniform(.16, .3), Q.uniform(0, 6))
            for q in range(Q.integers(2, 5)): place(VINE[Q.integers(3)], (x - math.copysign(.11, x), y + Q.uniform(.02, .6), z + .04), Q.uniform(.45, .95), Q.uniform(0, 6), math.pi + Q.normal(0, .1), Q.normal(0, .1))
        y += Q.uniform(.75, 1.3)
for y in np.arange(6.2, 40, 1.15):
    for s in (-1, 1):
        if Q.random() < .5: place(POTS[Q.integers(3)], (cx(y) + s * 1.9, y, Z(y) + .27), Q.uniform(.45, .8), Q.uniform(0, 6))
        if Q.random() < .5: place(SHR[Q.choice([1, 2])], (cx(y) + s * 1.66, y + .3, Z(y) + .02), Q.uniform(.14, .26), Q.uniform(0, 6))
for x0, x1, zs in ((-8.4, -3.45, (2.5, 2.58)), (3.45, 8.4, (2.62, 2.69))):
    for z in zs: tube('steel', [(x0, 3.62 if x0 < 0 else 4.52, z), (x1, 3.62 if x0 < 0 else 4.52, z)], .018, 8, (.3, .31, .3))
for x, y, z1 in ((-3.72, 3.63, 2.5), (-5.75, 3.63, 2.58), (3.78, 4.53, 2.62), (6.35, 4.53, 2.69)):
    tube('steel', [(x, y, .05), (x, y, z1)], .022, 8, (.33, .34, .33)); box('paint', (x, y - .04, 1.32), (.2, .13, .3), (.42, .44, .41)); [box('steel', (x, y - .01, q), (.09, .05, .03), (.3, .3, .3)) for q in (.5, 2.1)]
for k in range(7):                                                     # slack cables looped between the two sides
    y = 7 + k * 4.6; q = np.linspace(0, 1, 10); d = Q.uniform(.15, .5); tube('rubber', [(cx(y) - 2.3 + 4.7 * t, y + Q.uniform(-.02, .02), Z(y) + 3.1 + .3 * t - d * 4 * t * (1 - t)) for t in q], .009, 5, (.015, .015, .016))
# hillside above the town
b = [leafy(f'sh{k}', 60 + k, .2, ((.015, .05, .012), (.07, .13, .025)), levels=4, length=1.6, radius=.06, spread=.9, kids=(7, 5, 4), trunk_clear=.1, leaf_level=2, leaves=9) for k in range(4)]
g = np.linspace(-1, 1, 90); X, Y = np.meshgrid(g * 150, np.linspace(50, 260, 60)); hz = 13 + (Y - 50) * .33 + 8 * np.sin(X * .045 + 1) + 4 * np.sin(X * .11 + Y * .05); add('leaf', np.c_[X.ravel(), Y.ravel(), hz.ravel()], [(j * 90 + i, j * 90 + i + 1, (j + 1) * 90 + i + 1, (j + 1) * 90 + i) for j in range(59) for i in range(89)], (.02, .045, .018), smooth=True)
for _ in range(700): y = 50 + 150 * R.random() ** 1.6; x = R.uniform(-.5, .5) * y * 1.2; place(b[R.integers(4)], (x, y, 12.6 + (y - 50) * .33 + 8 * math.sin(x * .045 + 1) + 4 * math.sin(x * .11 + y * .05)), R.uniform(1.2, 3), R.uniform(0, 6))
for k in range(16): x, y = R.uniform(-22, 22), R.uniform(52, 85); z = 13 + (y - 50) * .33 + 8 * math.sin(x * .045 + 1); bx('plaster', (x - 2.5, y, z - 3), (x + 2.5, y + 5, z + R.uniform(3, 6)), (.7, .67, .6)); [quad('home', (x - 2 + q * 1.5, y - .03, z + 1), (x - 1.1 + q * 1.5, y - .03, z + 1), (x - 1.1 + q * 1.5, y - .03, z + 2.3), (x - 2 + q * 1.5, y - .03, z + 2.3), (R.random() * .9, 0, 0)) for q in range(3)]

for _ in range(46): y = 8 + 34 * R.random(); up = R.random() < .6; person(cx(y) + R.uniform(-1.2, 1.2), y, Z(y) + .1, (math.pi if up else 0) + R.normal(0, .15), R.uniform(.4, 1.3), .43 if up else -.43)
for y in (6.0, 6.8, 7.4, 8.6, 9.6, 11, 11.6, 12.8, 14, 15.4, 16, 17.6, 19, 20.6, 22, 24, 24.8, 26, 28, 30, 33, 36): up = R.random() < .6; person(cx(y) + R.uniform(-1.15, 1.15), y, Z(y) + .1, (math.pi if up else 0) + R.normal(0, .15), R.uniform(.25, .9), .43 if up else -.43)
for y in (5, 8, 11, 14.5, 18, 22, 27, 32, 37):
    for s in (-1, 1): lamp((cx(y) + s * 1.7, y, Z(y) + 3.2), (1, .32, .1), 95, .35)
for y in (6.5, 9.5, 13, 17): lamp((cx(y) + (.7 if y in (9.5, 17) else -.7), y - 1.2, Z(y) + 2.5), (1, .42, .16), 55, .1)   # lanterns catching the wet stone
for x, y, z in ((4.4, 3.2, 2.4), (-4.2, 2.6, 2.5), (-2.2, 9.6, 5.5), (2.4, 10.6, 5.6)): lamp((x, y, z), (1, .6, .28), 60, .2)
HOURS = {
 'day': dict(hdri=('kloofendal_misty_morning_puresky', 200, 1.15, (.95, 1, 1.05)), sun=(1, .94, .84), sun_power=3, sun_at=(-160, 58), haze=.0031, haze_col=(.58, .65, .68), exp=.95),
 'dusk': dict(hdri=('belfast_sunset_puresky', 0, .6, (.8, .86, 1.15)), sun=(1, .55, .28), sun_power=.8, sun_at=(-115, 16), bloom=(.45, .7), haze=.0040, haze_col=(.24, .22, .3), exp=.55),
 'night': dict(hdri=('qwantani_night_puresky', 0, .45, (.5, .7, 1.4)), glow=(.02, .014, .022), sun=(.4, .5, 1), sun_power=.02, sun_at=(-120, 50), bloom=(.62, .8), haze=.0048, haze_col=(.05, .024, .026), exp=.55), 'depth': {}}
shoot('jiufen', (0, -1.2, 1.6), 13, HOURS)
