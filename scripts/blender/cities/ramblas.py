"""Las Ramblas from the middle of the walk, looking towards the Columbus column."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *
IRON = (.013, .018, .016); H2 = math.pi / 2
scan('plasterA', 'beige_wall_001', 3, tint=.85, grime=.4, gain=1.95); scan('plasterB', 'clay_plaster', 2.5, tint=.85, grime=.4, gain=2.0); scan('stone', 'large_sandstone_blocks_01', 3.2, grime=.45, tint=.35, gain=2.2)
scan('trim', 'concrete_wall_006', 3, tint=.85, grime=.35, bevel=.02, gain=1.4); scan('walk', 'concrete_floor_worn_001', 1.6, tint=.8, grime=.2, wet=.3, bevel=.004, bump=.6, rough=.75, gain=1.5, tiles=(.31, .2067, .28, 1.35)); scan('road', 'asphalt_02', 3, grime=.3, wet=.35, bevel=0); scan('stall', 'green_rough_planks', 1.3, tint=.75, grime=.45, bevel=.006, gain=1.3); scan('kerb', 'concrete_pavement', 2.4, grime=.4, wet=.3)
scan('shutter', 'wood_peeling_paint_weathered', 1.2, tint=.85, grime=.5, bevel=.004); scan('bark', 'bark_platanus', 1.4, grime=.2, bevel=0, bump=1.4, gain=2.0)
plain('iron', .42, .5); plain('paint', .5); plain('cloth_', .9, trans=.35, dirt=.25); plain('leaf', .5, bevel=0, dirt=0, trans=.45); plain('petal', .6, bevel=0, dirt=0, trans=.3); plain('steel', .3, .9)
plain('carpaint', .22, .2, coat=1); plain('carglass', .05); plain('rubber', .8); plain('chrome', .25, 1); plain('head', glow={'day': .4, 'dusk': 8, 'night': 16}); plain('tail', glow={'day': .2, 'dusk': 4, 'night': 9}); plain('taxi', glow={'day': .2, 'dusk': 1.5, 'night': 2.5}); plain('sign', .6); plain('bronze', .45, .7)
plain('globe', .3, glow={'day': .12, 'dusk': 6, 'night': 11}, bevel=0, dirt=0)
rooms('home', [f'win/w{i}.jpg' for i in (6, 7, 8, 9)], .42, {'day': .12, 'dusk': 1.6, 'night': 2.6}); rooms('shop', [f'win/w{i}.jpg' for i in (0, 1, 2, 3)], 2, {'day': .32, 'dusk': 1.3, 'night': 1.9}, tint=(1, .8, .55))
NAMES = ['cafe', 'llib', 'past', 'farm', 'flors']
for n in NAMES: plain('z_' + n, .5, tex=f'ads/z_s_{n}.jpg', glow={'day': .05, 'dusk': .7, 'night': 1.1})
plain('z_hotel', .5, tex='ads/z_s_hotel.jpg', glow={'day': .1, 'dusk': 1.2, 'night': 2}); bodies()

# ---------- street ----------
xs = np.linspace(-7, 7, 71); wv = .28 * np.sin(xs * 1.35)
for k in range(150):                                                  # wave paving in rows of small tiles
    y0 = -1 + k * .62
    for q in range(3):
        a, b = y0 + q * .207, y0 + (q + 1) * .207 - .006; c = np.array([(.50, .35, .24), (.15, .10, .075), (.80, .67, .52)][k % 3]) * R.uniform(.9, 1.08)
        add('walk', np.r_[np.c_[xs, a + wv, np.zeros(71)], np.c_[xs, b + wv, np.zeros(71)]], [(i, i + 1, 72 + i, 71 + i) for i in range(70)], c)
bx('walk', (-7.3, -5, -.2), (7.3, 300, -.003), (.12, .1, .085)); bx('walk', (-7, 91, -.1), (7, 300, .001), (.55, .44, .34))
bx('road', (-60, -5, -.5), (60, 300, -.14))
for s in (-1, 1):
    bx('kerb', (s * 13.2, -5, -.2), (s * 21, 300, .0)); bx('trim', (s * 7.3, -5, -.2), (s * 7.55, 300, .01), (.5, .48, .45)); bx('trim', (s * 13, -5, -.2), (s * 13.2, 300, .012), (.5, .48, .45))
    for k in range(60): bx('paint', (s * 10.2 - .05, k * 4, -.139), (s * 10.2 + .05, k * 4 + 1.8, -.137), (.55, .55, .52))

# ---------- facades: one bay, many times ----------
W, FH, GH = 2.9, 3.7, 4.9
def bay(wall, col, sh, balcony, plan):
    begin(); lo, hi = .82, W - .82; top = 2.72
    bx(wall, (0, 0, 0), (lo, .45, FH), col); bx(wall, (hi, 0, 0), (W, .45, FH), col); bx(wall, (lo, 0, top), (hi, .45, FH), col); bx('trim', (lo, .02, -.02), (hi, .45, .1), col)
    for a, b in ((lo - .13, lo), (hi, hi + .13)): bx('trim', (a, -.05, .0), (b, .04, top + .02), col * 1.15)
    molding('trim', (lo - .2, 0, top), (hi + .2, 0, top), [(a * .42, b * .5) for a, b in CORNICE], (0, -1, 0), col * 1.15)
    quad('home', (lo, .36, .1), (hi, .36, .1), (hi, .36, top), (lo, .36, top))
    for a, b in ((lo, lo + .07), ((lo + hi) / 2 - .045, (lo + hi) / 2 + .045), (hi - .07, hi)): bx('paint', (a, .27, .1), (b, .345, top), (.2, .16, .12))
    for z in (.1, .72, 2.05, top - .07): bx('paint', (lo, .285, z), (hi, .345, z + .06), (.2, .16, .12))
    for s, x0 in ((0, lo - .16 - .5), (1, hi + .16)):                  # louvred shutters
        for a, b, c, d in ((0, .055, 0, 1), (.445, .5, 0, 1), (.05, .45, 0, .03), (.05, .45, .49, .53), (.05, .45, .97, 1)): bx('shutter', (x0 + a, -.075, .1 + c * (top - .1)), (x0 + b, -.03, .1 + d * (top - .1)), sh)
        for z in np.arange(.2, top - .1, .078): box('shutter', (x0 + .25, -.052, z), (.4, .05, .012), sh, tilt=.7)
    if balcony:
        a, b, d = (.2, W - .2, .82) if balcony == 1 else (0, W, .7); molding('trim', (a, 0, -.36), (b, 0, -.36), [(0, 0)] + [(d * f, z) for f, z in ((.5, .05), (.72, .1), (.9, .17), (1, .24), (1, .36), (0, .36))], (0, -1, 0), col * 1.05)
        for x in (a + .3, b - .3): molding('trim', (x - .07, 0, -.8), (x + .07, 0, -.8), [(0, 0), (.1, .08), (.18, .22), (.42, .34), (.5, .45), (0, .45)], (0, -1, 0), col)
        for z, r in ((.06, .016), (.98, .024)): tube('iron', [(a + .03, 0, z), (a + .03, -d + .05, z), (b - .03, -d + .05, z), (b - .03, 0, z)], r, 6, IRON)
        for x in np.arange(a + .06, b - .02, .125): tube('iron', [(x, -d + .05, .05), (x, -d + .02, .28), (x, -d - .035, .42), (x, -d + .02, .62), (x, -d + .05, .97)], .0095, 5, IRON)
        for x in (a + .03, b - .03):
            for y in np.arange(-d + .15, 0, .13): tube('iron', [(x, y, .05), (x, y, .97)], .0095, 4, IRON)
        for x in np.arange(a + .12, b - .1, .25): tube('iron', [(x + .06 * math.cos(t), -d + .05, .86 + .06 * math.sin(t)) for t in np.linspace(0, 6.28, 9)], .006, 4, IRON)
        if plan == 0:                                                 # someone's plants
            bx('trim', (a + .3, -d + .1, .02), (b - .6, -d + .32, .24), (.5, .22, .12))
            for _ in range(130): x, y, z = R.uniform(a + .25, b - .55), -d + .2 + R.normal(0, .12), .26 + abs(R.normal(0, .15)) - .2 * (R.random() < .3); ball('leaf', (x, y, z), R.uniform(.02, .055, 3), (.04, .12, .02), 5, 3)
            for _ in range(40): ball('petal', (R.uniform(a + .25, b - .55), -d + .16 + R.normal(0, .1), .38 + R.normal(0, .08)), .025, (.7, .04, .05), 5, 3)
        if plan == 1: box('paint', (.62, -.22, .33), (.62, .3, .56), (.55, .55, .53)); tube('rubber', [(.62, -.375, .33 + .001), (.62, -.38, .33)], .2, 16, (.05, .05, .05))
    return flush('bay')
def shopfront(kind, col, aw):
    begin(); bx('stone', (0, 0, 0), (.3, .6, GH), col); bx('stone', (W - .3, 0, 0), (W, .6, GH), col); bx('stone', (0, 0, 4.15), (W, .6, GH), col); molding('trim', (0, 0, GH - .34), (W, 0, GH - .34), [(a * .55, b * .58) for a, b in CORNICE], (0, -1, 0), col)
    bx('paint', (.3, .3, 0), (W - .3, .55, .5), (.05, .06, .05)); quad('shop', (.3, .42, .5), (W - .3, .42, .5), (W - .3, .42, 3.4), (.3, .42, 3.4), (R.random() * .5, 0, 0))
    for x in (.3, 1.05, 1.8, W - .37): bx('paint', (x, .32, .1), (x + .07, .42, 3.4), IRON)
    bx('paint', (.3, .32, 2.6), (W - .3, .41, 2.67), IRON); bx('paint', (.26, -.02, 3.4), (W - .26, .4, 4.1), (.03, .03, .03)); quad('z_' + kind, (.32, -.04, 3.47), (W - .32, -.04, 3.47), (W - .32, -.04, 4.03), (.32, -.04, 4.03))
    if aw is not None:
        n = 14; P = lambda x, k: (x, -.05 - 1.7 * k, 3.5 - .75 * k - .1 * math.sin(k * math.pi)); X = np.linspace(.1, W - .1, n + 1)
        for i in range(n):
            c = aw if i % 2 or kind in ('cafe', 'llib') else (.62, .57, .47)
            for j in range(4): add('cloth_', [P(X[i], j / 4), P(X[i + 1], j / 4), P(X[i + 1], (j + 1) / 4), P(X[i], (j + 1) / 4)], [(0, 1, 2, 3)], c, smooth=True)
            e = P(X[i], 1); m = (X[i] + X[i + 1]) / 2; add('cloth_', [e, P(X[i + 1], 1), (X[i + 1], e[1] - .01, e[2] - .17), (m, e[1] - .015, e[2] - .24), (X[i], e[1] - .01, e[2] - .17)], [(0, 1, 2, 3, 4)], c)
        for x in (.12, W - .12): tube('iron', [(x, 0, 2.7), P(x, 1)], .015, 6, IRON)
    return flush('shop')
WALLS = [('plasterA', (.74, .55, .34)), ('plasterB', (.78, .66, .48)), ('plasterA', (.62, .40, .27)), ('stone', (.75, .7, .6)), ('plasterB', (.7, .62, .4)), ('plasterA', (.76, .48, .33)), ('plasterB', (.6, .56, .48))]
SH = [(.10, .19, .14), (.30, .2, .13), (.36, .36, .33)]
BAYS = {(i, b, p): bay(m, np.array(c), SH[i % 3], b, p) for i, (m, c) in enumerate(WALLS) for b in (1, 2) for p in range(3)}
AW = [(.33, .03, .035), (.03, .13, .085), None, (.45, .33, .17)]
SHOPS = [shopfront(NAMES[i % 5], np.array((.8, .75, .68)), AW[i % 4]) for i in range(10)]
for s in (-1, 1):
    y, i = -6.0, 0 if s < 0 else 3
    while y < 175:
        n = int(R.integers(4, 7)); fl = int(R.integers(4, 6)); m, c = WALLS[i % 7]; c = np.array(c); rz = H2 if s < 0 else -H2; X = s * 20 + s * R.uniform(0, .35); at = lambda k: (X, y + k * W if s < 0 else y + (k + 1) * W); H = GH + fl * FH
        for k in range(n):
            place(SHOPS[(i * 3 + k // 2) % 10], (*at(k), 0), rz=rz)
            for f in range(fl): place(BAYS[i % 7, 1 if (i + f) % 3 else 2, int(R.integers(0, 3)) if R.random() < .5 else 2], (*at(k), GH + f * FH), rz=rz)
        d = n * W; o = (-s, 0, 0); molding('trim', (X, y, H), (X, y + d, H), [(a * 1.5, b * 1.5) for a, b in CORNICE], o, c * 1.1)
        for k in np.arange(y + .3, y + d, .55): box('trim', (X - s * .3, k, H + .28), (.5, .18, .3), c * 1.05)
        bx(m, (X + s * .1, y, H + .8), (X + s * .4, y + d, H + 1.7), c); bx(m, (X + s * .4, y, 0), (X + s * 13, y + d, H + .8), c); bx('trim', (X - s * .06, y + d - .5, 0), (X + s * .1, y + d, H), c * 1.1)
        for _ in range(3): a = y + R.uniform(1, d - 1); bx(m, (X + s * 2, a, H), (X + s * 2.8, a + .8, H + R.uniform(2.2, 3.4)), c * .8)
        tube('iron', [(X - s * .1, y + d - .7, H), (X - s * .1, y + d - .7, .1)], .055, 8, (.12, .11, .1))
        for z in (4.95, 5.05): tube('rubber', [(X - s * .08, k, z + .05 * math.sin(k * 2.1)) for k in np.linspace(y, y + d, 12)], .012, 4, (.02, .02, .02))
        if i % 3 == 1: bx('paint', (X - s * 1.15, y + d - 1.0, 7), (X - s * .15, y + d - .85, 11.5), (.03, .03, .03)); a, b = sorted((X - s * 1.12, X - s * .18)); quad('z_hotel', (a, y + d - 1.02, 7.1), (b, y + d - 1.02, 7.1), (b, y + d - 1.02, 11.4), (a, y + d - 1.02, 11.4))
        y += d; i += 1

# ---------- trees, lamps ----------
PLANE = [(0, .02), (.12, .08), (.2, .3), (.3, .42), (.36, .27), (.5, .3), (.62, .34), (.7, .17), (.86, .12), (1, 0)]
T = [leafy(f'pl{k}', 30 + k, .21, ((.05, .1, .016), (.27, .24, .035)), PLANE, levels=5, length=8.2, radius=.34, spread=.6, kids=(7, 5, 4, 4), gnarl=.12, up=.12, ratio=.6, trunk_clear=.52, leaf_level=3, leaves=11, sides=16) for k in range(3)]
for s in (-1, 1):
    for k in range(18):
        y = 8.4 + k * 8.6 + (3.6 if s > 0 else 0); place(T[(k + (s > 0) * 2) % 3], (s * (6.35 + R.uniform(-.15, .15)), y, 0), R.uniform(.95, 1.12), R.uniform(0, 6)); bx('road', (s * 6.35 - .75, y - .75, -.05), (s * 6.35 + .75, y + .75, .008))
        for a in range(4): q = [(-.78, -.78, .78, -.72), (-.78, .72, .78, .78), (-.78, -.78, -.72, .78), (.72, -.78, .78, .78)][a]; bx('iron', (s * 6.35 + q[0], y + q[1], 0), (s * 6.35 + q[2], y + q[3], .02), (.05, .05, .05))
begin()
def lantern(z=0):
    lathe('globe', (0, 0, z), [(.1, 0), (.125, .1), (.19, .46), (.185, .47)], 6, (1, .8, .52)); lathe('iron', (0, 0, z), [(.0, -.1), (.05, -.08), (.03, -.04), (.115, 0), (.115, .02), (.0, .02)], 12, IRON); lathe('iron', (0, 0, z), [(.225, .46), (.235, .5), (.15, .6), (.1, .64), (.1, .7), (.055, .74), (.02, .78), (.035, .81), (.0, .88)], 12, IRON)
    for k in range(6): t = k * math.pi / 3; tube('iron', [(.104 * math.cos(t), .104 * math.sin(t), z), (.128 * math.cos(t), .128 * math.sin(t), z + .1), (.195 * math.cos(t), .195 * math.sin(t), z + .47)], .009, 5, IRON)
lathe('iron', (0, 0, 0), [(.5, 0), (.5, .12), (.44, .16), (.42, .3), (.33, .38), (.3, .75), (.36, .8), (.36, .86), (.26, .92), (.2, 1.15), (.24, 1.2), (.2, 1.26), (.12, 1.34), (.105, 2.3), (.14, 2.34), (.14, 2.4), (.095, 2.46), (.08, 3.4), (.15, 3.46), (.16, 3.6), (.07, 3.7), (.05, 4.35), (.1, 4.4), (.03, 4.5)], 20, IRON)
for k in range(8): t = k * math.pi / 4; tube('iron', [(.32 * math.cos(t), .32 * math.sin(t), .4), (.35 * math.cos(t), .35 * math.sin(t), .58), (.3 * math.cos(t), .3 * math.sin(t), .76)], .025, 6, IRON)
for k in range(4):
    t = k * H2 + .5; c, d = math.cos(t), math.sin(t); tube('iron', [(c * r, d * r, z) for r, z in ((.08, 3.5), (.24, 3.38), (.42, 3.42), (.58, 3.56), (.7, 3.6), (.78, 3.72), (.78, 3.84))], .026, 7, IRON); tube('iron', [(c * (.34 + .11 * math.cos(u) * (1 - u / 9)), d * (.34 + .11 * math.cos(u) * (1 - u / 9)), 3.6 + .11 * math.sin(u) * (1 - u / 9)) for u in np.linspace(0, 7, 16)], .013, 5, IRON)
POST = flush('post'); lantern(); LANT = flush('lantern')
def post(x, y):
    place(POST, (x, y, 0)); place(LANT, (x, y, 4.5), 1.15)
    for k in range(4): place(LANT, (x + .78 * math.cos(k * H2 + .5), y + .78 * math.sin(k * H2 + .5), 3.92))
    lamp((x, y, 4.35), (1, .62, .3), 520, .6)
for k in range(11): post(-4.75, 11 + k * 14); post(4.75, 18 + k * 14)

# ---------- flower stall, terrace, street things ----------
def bloom(c, n=9):
    for q in range(3):
        for k in range(n - q * 2):
            t = 6.283 * k / (n - q * 2) + q; r = .05 - q * .013; z = q * .014; a, b = t - .4, t + .4; add('petal', [(0, 0, z), (r * .7 * math.cos(a), r * .7 * math.sin(a), z + .012), (r * math.cos(t), r * math.sin(t), z + .02 + q * .008), (r * .7 * math.cos(b), r * .7 * math.sin(b), z + .012)], [(0, 1, 2, 3)], np.array(c) * R.uniform(.75, 1.1))
FL = [(.75, .02, .05), (.9, .4, .02), (.85, .2, .42), (.85, .82, .7), (.32, .04, .42), (.92, .66, .03), (.9, .5, .5)]; BLOOM = []
begin()
for c in FL:                                                          # one bucket of cut flowers each
    lathe('steel', (0, 0, 0), [(.1, 0), (.135, .3), (.142, .31), (.13, .3)], 16, (.42, .44, .45)); 
    for _ in range(16): t, r = R.uniform(0, 6.28), .13 * R.random() ** .5; tube('leaf', [(r * .5 * math.cos(t), r * .5 * math.sin(t), .2), (r * 1.3 * math.cos(t), r * 1.3 * math.sin(t), .46 + R.uniform(0, .1))], .004, 4, (.05, .14, .03))
    for _ in range(40): v = R.normal(0, .07, 2); z = .42 + R.uniform(-.06, .1); o = np.array([*v, z]); w = R.uniform(.03, .06); t = R.uniform(0, 6.28); add('leaf', o + np.array([(0, 0, 0), (w * math.cos(t), w * math.sin(t), .03), (2 * w * math.cos(t + .3), 2 * w * math.sin(t + .3), .0), (w * math.cos(t + .7), w * math.sin(t + .7), .02)]), [(0, 1, 2, 3)], (.04, .12, .025))
    hold = dict(BATCH); BATCH.clear(); bloom(c); pb = BATCH.pop('petal'); BATCH.update(hold); V, F = np.vstack(pb['v']), pb['f']; C = np.vstack(pb['c'])
    for _ in range(26): t, r = R.uniform(0, 6.28), .19 * R.random() ** .5; e = R.uniform(.8, 1.5); ti = r * 3; U = V * e; U = U @ np.array([[1, 0, 0], [0, math.cos(ti), math.sin(ti)], [0, -math.sin(ti), math.cos(ti)]]); a = t + H2; U[:, :2] = U[:, :2] @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); add('petal', U + [r * math.cos(t), r * math.sin(t), .53 - r * .35 + R.uniform(-.02, .03)], F, C)
    BLOOM.append(flush('bucket'))
def stall(x, y, l, col):
    for k in range(int(l / .18)): bx('stall', (x + 1.6, y + k * .18, 0), (x + 1.66, y + k * .18 + .172, 2.7), col)
    for a in (y, y + l): bx('stall', (x - .1, a - .04, 0), (x + 1.66, a + .04, 1.0), col); [tube('iron', [(b, a, 0), (b, a, 2.65)], .035, 8, IRON) for b in (x - .75, x + 1.6)]
    n = int(l / .22)
    for k in range(n): a, b = y - .3 + k * (l + .6) / n, y - .3 + (k + 1) * (l + .6) / n; c = col if k % 2 else (.6, .56, .47); add('cloth_', [(x + 1.7, a, 3.05), (x + 1.7, b, 3.05), (x - 1.15, b, 2.5), (x - 1.15, a, 2.5), (x - 1.17, b, 2.27), (x - 1.17, a, 2.27)], [(0, 1, 2, 3), (3, 2, 4, 5)], c)
    for r in range(4):
        z = .02 + r * .38; bx('shutter', (x - .55 + r * .5, y + .05, 0), (x - .05 + r * .5, y + l - .05, max(z - .01, .012)), (.25, .16, .09))
        for k in range(int(l / .33)): place(BLOOM[(k // 2 + r * 2) % 7], (x - .3 + r * .5 + R.normal(0, .02), y + .2 + k * .33, z), R.uniform(.92, 1.15), R.uniform(0, 6))
    tube('rubber', [(x - .6, y, 2.45), (x - .6, y + l / 2, 2.38), (x - .6, y + l, 2.45)], .01, 4, (.02, .02, .02))
    for k in range(int(l / .8)): p = (x - .6, y + .4 + k * .8, 2.3); ball('globe', p, .055, (1, .72, .4)); lamp((p[0], p[1], p[2] - .1), (1, .68, .38), 22, .06)
    bx('paint', (x + .2, y - .06, 2.28), (x + 1.6, y - .02, 2.52), (.02, .06, .045)); quad('z_flors', (x + .22, y - .07, 2.29), (x + 1.58, y - .07, 2.29), (x + 1.58, y - .07, 2.51), (x + .22, y - .07, 2.51))
stall(4.35, 9.4, 4.6, (.05, .15, .11)); stall(4.35, 23.5, 6, (.35, .07, .05)); stall(4.35, 41, 6, (.1, .12, .2))
SET = model('outdoor_table_chair_set_01')
for k in range(6):
    x, y = -4.6, 14 + k * 3.1; place(SET, (x, y, 0), 1, R.uniform(0, 6)); tube('steel', [(x, y, 0), (x, y, 2.9)], .024, 8, (.5, .5, .5)); n = 8
    for j in range(n):
        a, b = 6.283 * j / n, 6.283 * (j + 1) / n; c = (.62, .55, .42); f = lambda t, r, z: (x + 1.5 * r * math.cos(t), y + 1.5 * r * math.sin(t), z); add('cloth_', [f(a, 1, 2.34), f(b, 1, 2.34), f(b, .5, 2.62), f(a, .5, 2.62), f(a, .02, 2.84), f(b, .02, 2.84), f(a, 1.0, 2.18), f(b, 1.0, 2.18)], [(0, 1, 2, 3), (3, 2, 5, 4), (6, 7, 1, 0)], c); tube('steel', [f(a, .02, 2.82), f(a, 1, 2.33)], .008, 4, (.4, .4, .4))
for x, y in ((3.5, 16.4), (-3.7, 34)): place(model('metal_trash_can'), (x, y, 0), 1.1)
for k in range(420): t = R.uniform(0, 6.28); w = R.uniform(.05, .1); x, y = R.choice([-1, 1]) * (6.6 - abs(R.normal(0, 1.9))), 3 + 45 * R.random() ** 1.5; add('leaf', np.array([(0, 0, .01), (w * math.cos(t), w * math.sin(t), .02), (w * 1.7 * math.cos(t + .5), w * 1.7 * math.sin(t + .5), .012), (w * math.cos(t + 1), w * math.sin(t + 1), .03)]) + [x, y, 0], [(0, 1, 2, 3)], np.array((.33, .2, .05)) * R.uniform(.5, 1.2))
# the column
lathe('trim', (0, 215, 0), [(6, 0), (6, 2), (4.5, 2.4), (4.2, 7), (3, 8), (2.2, 9), (2.4, 12), (1.6, 13)], 8, (.55, .52, .46)); lathe('trim', (0, 215, 13), [(1.4, 0), (1.25, 30), (1.7, 31), (2.4, 33), (2.4, 33.6), (1.2, 34), (1.2, 36), (0, 37.2)], 20, (.28, .29, .26)); place(statue(), (0, 215, 50), 4.2, .4)

# ---------- people and traffic ----------
for _ in range(210): x, y = R.uniform(-3.3, 3.5), 9 + 85 * R.random() ** 1.45; person(x, y, 0, blur=R.uniform(.6, 1.7) if y < 20 else R.uniform(.2, .9))
for _ in range(90): person(R.choice([-1, 1]) * R.uniform(14.2, 18.2), R.uniform(12, 120))
for k in range(4): person(R.uniform(2.4, 3.4), 10 + k * 1.3, 0, -H2 + R.normal(0, .3), .06)
for k in range(9):
    for s in (-1, 1):
        if R.random() < .75: tx = R.random() < .45; car(s * R.choice([9, 11.4]), 15 + k * 13 + R.uniform(-2, 2), s, (.012, .012, .013) if tx else [(.35, .36, .37), (.05, .06, .08), (.5, .5, .5), (.25, .03, .03)][R.integers(4)], (.2, 1, .3) if tx else None, R.uniform(.3, 3.2))
HOURS = {
 'day': dict(hdri=('kloofendal_48d_partly_cloudy_puresky', 60, 1.0, (1, 1, 1)), sun=(1, .9, .74), sun_power=7.5, sun_at=(-112, 52), haze=.0009, haze_col=(.62, .72, .82), exp=.55),
 'dusk': dict(hdri=('belfast_sunset_puresky', 0, .62, (.86, .84, 1.0)), glow=(1, .40, .13), sun=(1, .5, .2), sun_power=5.5, sun_at=(7, 7), bloom=(.45, .7), haze=.0014, haze_col=(.52, .30, .20), exp=.4),
 'night': dict(hdri=('qwantani_night_puresky', 0, .38, (.5, .7, 1.4)), glow=(.032, .022, .03), sun=(.4, .5, 1), sun_power=.015, sun_at=(-120, 50), haze=.0011, haze_col=(.05, .034, .036), exp=.55), 'depth': {}}
shoot('ramblas', (0, 0, 1.65), 6, HOURS)
