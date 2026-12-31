"""Times Square from the ticket-booth steps, looking south to the screen tower."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *
H2 = math.pi / 2
scan('road', 'asphalt_02', 4, grime=.35, wet={'day': .45, 'dusk': .85, 'night': 1}, bevel=0, gain=.8); scan('pave', 'concrete_pavers_02', 3, grime=.35, wet={'day': .3, 'dusk': .85, 'night': 1}, bevel=0, tint=.4, gain=1.1); scan('walk', 'concrete_pavement', 3, grime=.45, wet={'day': .3, 'dusk': .8, 'night': .95}, bevel=.01)
scan('brick', 'large_red_bricks', 2.4, tint=.5, grime=.35, gain=1.4); scan('brown', 'brown_brick_02', 2.4, tint=.4, grime=.35, gain=1.4); scan('stone', 'large_sandstone_blocks_01', 4, tint=.6, grime=.35, gain=1.5); scan('conc', 'concrete_wall_006', 5, tint=.7, grime=.35, gain=1.5); scan('panel', 'concrete_tile_facade', 4, tint=.6, grime=.5)
plain('alu', .32, .85); plain('dark', .45, .4); plain('paint', .5); plain('redm', .45, .3); plain('steel', .3, .9); plain('rubber', .75); plain('bronze', .45, .7); plain('cloth_', .9, trans=.4); plain('leaf', .5, bevel=0)
plain('carpaint', .2, .15, coat=1); plain('carglass', .05); plain('chrome', .22, 1); plain('head', glow={'day': .4, 'dusk': 8, 'night': 16}); plain('tail', glow={'day': .3, 'dusk': 5, 'night': 11}); plain('taxi', glow={'day': .3, 'dusk': 2, 'night': 3.5}); plain('sign', .6)
plain('bulb', .3, glow={'day': .8, 'dusk': 7, 'night': 12}, bevel=0, dirt=0); plain('line', .6, dirt=.8, bevel=0); plain('steam', 1, bevel=0)
rooms('office', [f'win/w{i}.jpg' for i in (0, 2, 7, 9)], .34, {'day': .05, 'dusk': .8, 'night': 1.15}, dark=.02, tint=(1, .84, .62)); rooms('shop', [f'win/w{i}.jpg' for i in (0, 1, 2, 3, 5)], 2, {'day': .3, 'dusk': 1.2, 'night': 1.6}, tint=(1, .9, .74))
AD = {}
for f in sorted(os.listdir(os.path.join(A, 'ads'))):
    if f[0] in 'abc' and f[1] == '_':
        k = f[:-4]; p = k in ('a_watch', 'a_crois', 'a_chair', 'a_uke', 'a_pocket', 'b_fog', 'b_ravine', 'b_moat', 'b_path', 'c_type2'); AD[k] = p; br = k in ('c_type4', 'a_specs', 'a_tea', 'b_fog', 'a_crois')
        plain(k, .28, tex='ads/' + f, glow={'day': .42, 'dusk': .6 if br else .95, 'night': .72 if br else 1.35}, bevel=0, dirt=.12)
for n in ('deli', 'gifts', 'thea'): plain('z_' + n, .4, tex=f'ads/z_n_{n}.jpg', glow={'day': .3, 'dusk': 1.2, 'night': 1.7}, bevel=0)
bodies(); used = []
def pick(portrait):
    c = [k for k, p in AD.items() if p == portrait and k not in used[-7:]]; k = c[R.integers(len(c))]; used.append(k); return k
def cover(m, w, h):                                                   # crop the artwork to the board
    a = (3 / 4 if AD[m] else 16 / 9); r = (w / h) / a; u, v = (1, 1 / r) if r > 1 else (r, 1); return [(.5 - u / 2, .5 - v / 2), (.5 + u / 2, .5 - v / 2), (.5 + u / 2, .5 + v / 2), (.5 - u / 2, .5 + v / 2)]
def board(p, q, z0, z1, out, m=None, lights=False, legs=False):
    """A billboard between plan points p and q, seen with p on the left."""
    p, q, o = np.array([*p, 0.]), np.array([*q, 0.]), np.array([*out, 0.]); w = np.linalg.norm(q - p); d = (q - p) / w; up = np.array([0, 0, 1.]); m = m or pick(w < (z1 - z0) * 1.1); D = .9
    C = lambda a, b, c: p + d * a + o * b + up * c; f = .16
    def slab(mt, a0, a1, b0, b1, c0, c1, col): add(mt, [C(a, b, c) for c in (c0, c1) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))], BOX, col)
    slab('dark', -f, w + f, 0, D, z0 - f, z1 + f, (.05, .05, .055)); add(m, [C(0, D + .02, z0), C(w, D + .02, z0), C(w, D + .02, z1), C(0, D + .02, z1)], [(0, 1, 2, 3)], (1, 1, 1), cover(m, w, z1 - z0))
    for a0, a1, c0, c1 in ((-f, 0, z0 - f, z1 + f), (w, w + f, z0 - f, z1 + f), (-f, w + f, z0 - f, z0), (-f, w + f, z1, z1 + f)): slab('alu', a0, a1, D, D + .1, c0, c1, (.4, .41, .42))
    for a in np.arange(1.5, w, 1.6): slab('dark', a - .01, a + .01, D + .021, D + .026, z0, z1, (.02, .02, .02)) if m[0] == 'c' else None
    if lights:
        slab('alu', -.2, w + .2, D, D + .9, z0 - .55, z0 - .48, (.3, .3, .31))
        for a in np.arange(.5, w, 1.5): tube('dark', [C(a, D, z0 - .5), C(a, D + .85, z0 - .5), C(a, D + 1.0, z0 - .3)], .03, 6, (.1, .1, .1)); ball('bulb', C(a, D + .95, z0 - .25), (.09, .09, .05), (1, .93, .82), 8, 5)
        for a in np.arange(0, w + .1, 1.2): tube('dark', [C(a, D + .88, z0 - .5), C(a, D + .88, z0 + .45)], .015, 5, (.12, .12, .12))
    if legs:
        for a in np.arange(.4, w, 2.2): tube('dark', [C(a, D * .4, z0 - 4), C(a, D * .4, z0)], .09, 6, (.1, .1, .11)); tube('dark', [C(a, -1.6, z0 - 4), C(a, D * .4, z0 - .3)], .06, 6, (.1, .1, .11))

# ---------- ground ----------
bx('road', (-60, -5, -.4), (60, 330, 0)); bx('pave', (-9, 6, -.1), (9, 78, .14), (.5, .47, .44)); bx('walk', (-9.25, 5.8, -.1), (9.25, 78.2, .13))
for s in (-1, 1): bx('walk', (s * 21, 0, -.1), (s * 46, 330, .15)); bx('walk', (s * 20.7, 0, -.1), (s * 21, 330, .16))
for y0 in (81, 104, 150): [bx('line', (-20 + k * 1.5, y0, 0), (-19.2 + k * 1.5, y0 + 4, .012), (.55, .55, .52)) for k in range(27)]
for s in (-1, 1):
    for x in (13.4, 17.2): [bx('line', (s * x - .07, y, 0), (s * x + .07, y + 3, .01), (.55, .55, .52)) for y in range(18, 200, 8)]
    bx('line', (s * 9.8 - .06, 5, 0), (s * 9.8 + .06, 78, .01), (.6, .42, .05))
for x, y in ((-12, 27), (14.5, 36), (-15.8, 48), (11.5, 58)): place(model('water_manhole_cover'), (x, y, .01), 1.3)

# ---------- façade modules, 4 m bays ----------
BW, FH = 3.6, 3.9
def bay(kind, wall, col):
    begin(); col = np.array(col); room = lambda x0, x1, z0, z1, y=.32: quad('office', (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))
    if kind == 'sash':
        for x0, x1 in ((.5, 1.55), (2.05, 3.1)):
            room(x0, x1, .9, 3.0); bx('stone', (x0 - .12, -.1, .74), (x1 + .12, .3, .9), col * 1.3); bx('stone', (x0 - .1, -.05, 3.0), (x1 + .1, .3, 3.28), col * 1.3)
            for a, b, c, d in ((x0, x0 + .07, .9, 3), (x1 - .07, x1, .9, 3), (x0, x1, 1.9, 1.99), (x0, x1, .9, .98), (x0, x1, 2.93, 3)): bx('paint', (a, .2, c), (b, .31, d), (.08, .09, .085))
        for a, b in ((0, .5), (1.55, 2.05), (3.1, BW)): bx(wall, (a, 0, 0), (b, .4, FH), col)
        bx(wall, (0, 0, 0), (BW, .4, .74), col); bx(wall, (0, 0, 3.28), (BW, .4, FH), col); bx(wall, (.5, 0, .7), (3.1, .02, .74), col)
        if R.random() < .45: place_ac.append(1); bx('alu', (.62, -.42, .92), (1.42, .2, 1.4), (.5, .5, .48)); [bx('dark', (.66, -.425, z), (1.38, -.41, z + .025), (.1, .1, .1)) for z in np.arange(.97, 1.36, .05)]
    elif kind == 'curtain':
        room(0, BW, .85, FH, .1); bx('dark', (0, .05, 0), (BW, .2, .85), col)
        for x in (0, 1.2, 2.4): bx('alu', (x - .035, -.09, 0), (x + .035, .12, FH), (.34, .36, .38))
        for z in (.0, .85, 3.0): bx('alu', (0, -.05, z - .03), (BW, .12, z + .03), (.34, .36, .38))
    elif kind == 'pier':
        room(.7, 2.9, .5, 3.4, .5); bx(wall, (0, -.28, 0), (.7, .6, FH), col); bx(wall, (2.9, -.28, 0), (BW, .6, FH), col); bx(wall, (.7, .1, 0), (2.9, .6, .5), col * .85); bx(wall, (.7, .1, 3.4), (2.9, .6, FH), col * .85)
        for x in (.7, 1.43, 2.13, 2.84): bx('dark', (x, .36, .5), (x + .06, .48, 3.4), (.09, .09, .09)); 
        bx('dark', (.7, .36, 2.5), (2.9, .48, 2.56), (.09, .09, .09))
    return flush('bay')
place_ac = []
KIND = [[bay(*k) for _ in range(3)] for k in (('sash', 'brick', (.5, .33, .25)), ('curtain', 'dark', (.05, .07, .08)), ('pier', 'stone', (.62, .56, .47)), ('sash', 'brown', (.45, .36, .28)), ('pier', 'conc', (.4, .4, .4)), ('curtain', 'dark', (.1, .13, .14)), ('sash', 'stone', (.6, .55, .48)))]
CORE = [('brick', (.5, .33, .25)), ('dark', (.05, .06, .07)), ('stone', (.62, .56, .47)), ('brown', (.45, .36, .28)), ('conc', (.4, .4, .4)), ('dark', (.08, .1, .1)), ('stone', (.6, .55, .48))]
def tower(i, s, x, y0, d, h, w=30, z0=0, detail=True):
    """Street wall plus the return that faces the viewer."""
    k = i % 7; m, c = CORE[k]; n = max(1, round(d / BW)); sx = d / (n * BW); fl = max(1, round((h - z0) / FH)); a, b = sorted((x + s * .3, x + s * w)); H = z0 + fl * FH; bx(m, (a, y0 + .3, z0), (b, y0 + d, H), c); rz = H2 if s < 0 else -H2; nf = round(w / BW) if not detail else min(9, round(w / BW))
    for f in range(fl):
        for q in range(n): place(KIND[k][R.integers(3)], (x, y0 + q * BW * sx if s < 0 else y0 + (q + 1) * BW * sx, z0 + f * FH), (sx, 1, 1), rz)
        for q in range(nf): place(KIND[k][R.integers(3)], ((x - (q + 1) * BW) if s < 0 else x + q * BW, y0, z0 + f * FH), 1, 0)
    if m != 'dark':
        molding('stone', (x, y0, H), (x, y0 + d, H), [(p * 2, q * 2) for p, q in CORNICE], (-s, 0, 0), np.array(c) * 1.2); molding('stone', (a, y0, H), (b, y0, H), [(p * 2, q * 2) for p, q in CORNICE], (0, -1, 0), np.array(c) * 1.2)
        if k in (0, 3): tx = x + s * 5; tube('dark', [(tx, y0 + 6, H + 2.5), (tx, y0 + 6, H + 6.5)], 1.7, 18, (.16, .1, .06)); lathe('dark', (tx, y0 + 6, H + 6.5), [(1.8, 0), (.0, 1.3)], 18, (.1, .1, .1)); [tube('dark', [(tx + p, y0 + 6 + q, H), (tx + p, y0 + 6 + q, H + 2.6)], .1, 5, (.08, .08, .08)) for p in (-1.2, 1.2) for q in (-1.2, 1.2)]
    else: bx('dark', (a + 2, y0 + 3, H), (b - 4, y0 + d - 3, H + 4), (.08, .08, .09)); tube('steel', [(x + s * 6, y0 + 6, H), (x + s * 6, y0 + 6, H + 14)], .12, 6, (.4, .1, .08))
    return H

# ---------- both sides ----------
def shops(s, x, y0, d, i):
    n = max(2, round(d / 4.2)); w = d / n; X = lambda q: x - s * q
    for k in range(n):
        a, b = y0 + k * w, y0 + (k + 1) * w; p, q = ((a, b) if s < 0 else (b, a)); u = R.random() * .4
        quad('shop', (X(-.2), p + .0, .6), (X(-.2), q, .6), (X(-.2), q, 3.9), (X(-.2), p, 3.9), (u, 0, 0)); bx('dark', (X(0), a, .15), (X(-.3), b, .6), (.05, .05, .055)); bx('alu', (X(.05), a - .06, .15), (X(-.25), a + .06, 4), (.3, .3, .31)); bx('alu', (X(.0), a, 2.75), (X(-.2), b, 2.82), (.3, .3, .31)); bx('alu', (X(0), (a + b) / 2 - .03, .6), (X(-.2), (a + b) / 2 + .03, 3.9), (.3, .3, .31))
    bx('dark', (X(.35), y0, 3.9), (X(-.3), y0 + d, 5.0), (.03, .03, .035)); nm = ['z_deli', 'z_gifts'][i % 2]
    for k in range(max(1, int(d // 9))): a, b = y0 + .6 + k * 9, y0 + 8.2 + k * 9; p, q = (a, b) if s < 0 else (b, a); quad(nm, (X(.37), p, 3.95), (X(.37), q, 3.95), (X(.37), q, 4.95), (X(.37), p, 4.95))
def marquee(s, x, y0, w):
    X = x - s * 4.2; a, b = sorted((x, X)); bx('dark', (a, y0, 4.6), (b, y0 + w, 6.4), (.04, .03, .03)); quad('z_thea', (a + .1, y0 - .02, 5.0), (b - .1, y0 - .02, 5.0), (b - .1, y0 - .02, 6.1), (a + .1, y0 - .02, 6.1)); p, q = (y0 + .1, y0 + w - .1) if s < 0 else (y0 + w - .1, y0 + .1); quad('z_thea', (X - s * .02, p, 5), (X - s * .02, q, 5), (X - s * .02, q, 6.1), (X - s * .02, p, 6.1))
    for k in np.arange(a, b, .22): ball('bulb', (k, y0 - .03, 4.72), .05, (1, .78, .45), 6, 4); ball('bulb', (k, y0 - .03, 6.28), .05, (1, .78, .45), 6, 4)
    for k in np.arange(y0, y0 + w, .22): ball('bulb', (X - s * .03, k, 4.72), .05, (1, .78, .45), 6, 4); ball('bulb', (X - s * .03, k, 6.28), .05, (1, .78, .45), 6, 4)
    for k in np.arange(a + .4, b, .7):
        for j in np.arange(y0 + .4, y0 + w, .7): ball('bulb', (k, j, 4.57), .06, (1, .8, .5), 6, 4)
    lamp(((a + b) / 2, y0 + w / 2, 4.0), (1, .8, .5), 260, .8, 3)
for s in (-1, 1):
    y, i = 15.0, 0 if s < 0 else 3
    while y < 290:
        d = R.uniform(16, 25); tall = i % 3 == 0; x = s * (24.8 + R.uniform(0, 3) - min(y, 200) * .022); h = 31 if y < 38 else R.uniform(75, 135) if tall else R.uniform(30, 58); top = tower(i, s, x, y, d - 1, h)
        if y < 200 and h > 40: tower(i + 2, s, x + s * 9, y + 3, d - 7, top + R.uniform(12, 30), 18, top)
        shops(s, x, y, d - 1, i)
        if not (s > 0 and 50 < y < 82):                                 # stacked boards along the street
            n = 2 if d > 19 and y < 120 else 1; w = (d - 1.8) / n
            for c in range(n):
                z = 5.9; a, b = y + .5 + c * w, y + .1 + (c + 1) * w
                for r in range(3 if y < 130 else 2):
                    q = w / (16 / 9) * R.uniform(.85, 1.15) if R.random() < .5 else w * R.uniform(1.0, 1.3)
                    if z + q > 31: break
                    p0, p1 = (a, b) if s < 0 else (b, a); board((x, p0), (x, p1), z, z + q, (-s, 0), lights=r == 0 and y < 90); z += q + .9
            z = R.uniform(9, 14); w2 = 3.4; p0 = x if s < 0 else x - w2; board((p0, y - .2), (p0 + w2, y - .2), z, z + 11, (0, -1), pick(True))      # blade facing north
            if i % 2 and y < 130: board((x + s * 1.5 if s < 0 else x + 1.5, y + 2), (x + s * 13 if False else x + (s * 13 if s > 0 else -1.5), y + 2), top + 4, top + 11, (0, -1), legs=True) if s > 0 else board((x - 13, y + 2), (x - 1.5, y + 2), top + 4, top + 11, (0, -1), legs=True)
        if i % 4 == 1 and y < 140: marquee(s, x, y + 5, 7)
        y += d; i += 1
# curved corner: two wrap-around screens
for lo, hi, m in ((6, 14.5, 'b_lake'), (15.5, 29, 'a_boom')):
    r = 13.6; n = 40; p = lambda a, z, q=0: (33 + (r + q) * math.cos(a), 69 + (r + q) * math.sin(a), z); an = [math.radians(176 + 82 * k / n) for k in range(n + 1)]; L = r * math.radians(82); uv = cover(m, L, hi - lo)
    for k in range(n): u0, u1 = [uv[0][0] + (uv[1][0] - uv[0][0]) * t / n for t in (k, k + 1)]; add(m, [p(an[k], lo, .5), p(an[k + 1], lo, .5), p(an[k + 1], hi, .5), p(an[k], hi, .5)], [(0, 1, 2, 3)], (1, 1, 1), [(u0, uv[0][1]), (u1, uv[0][1]), (u1, uv[2][1]), (u0, uv[2][1])], True)
    for z in (lo - .2, hi + .2): tube('alu', [p(a, z, .5) for a in an], .22, 8, (.4, .41, .42))
tube('panel', [(33, 69, 0), (33, 69, 48)], 13.2, 48, (.3, .3, .31))
for f in range(5, 12):
    for k in range(26): a = math.radians(170 + 5 * k); place(KIND[5][k % 3], (33 + 13.35 * math.cos(a), 69 + 13.35 * math.sin(a), 30.5 + (f - 5) * 2.6), (.33, 1, .66), a - 1.5 * math.pi + math.pi)
# the screen tower
bx('panel', (-8, 214, 0), (8, 250, 88), (.36, .35, .36)); bx('panel', (-6, 216, 88), (6, 244, 96), (.36, .35, .36)); z = 7
for q, m in ((9, 'c_type3'), (17, 'a_uke'), (8.5, 'a_cam'), (17, 'b_ravine'), (8.5, 'c_type1'), (16, 'c_type2')): board((-6.9, 214), (6.9, 214), z, z + q, (0, -1), m); z += q + 1.1
tube('steel', [(0, 226, 96), (0, 226, 118)], [.6, .2], 10, (.6, .6, .6)); ball('bulb', (0, 226, 108), 2.2, (.7, .85, 1), 18, 12)
for i, x0, x1, y0, h in ((1, -22, -4, 300, 150), (0, 10, 30, 292, 120), (2, -44, -24, 310, 105)): n = round((x1 - x0) / BW); [place(KIND[i][R.integers(3)], (x0 + q * BW, y0, f * FH), 1, 0) for q in range(n) for f in range(int(h / FH))]; bx(CORE[i][0], (x0, y0 + .3, 0), (x0 + n * BW, y0 + 20, int(h / FH) * FH), CORE[i][1])

# ---------- the square ----------
for k in range(7):
    for s, c in ((-1, [(1, .62, .36), (.7, .85, 1)][k % 2]), (1, [(1, .55, .42), (.6, .8, 1)][k % 2])): lamp((s * 17, 14 + k * 11, 11), c, 2600, 3)
lathe('stone', (5, 26.5, .14), [(1.9, 0), (1.9, .3), (1.5, .32), (1.5, 1.1), (1.3, 1.2)], 4, (.25, .24, .25))
bx('conc', (4.6, 26.3, 1.3), (5.4, 26.8, 5.6), (.34, .33, .32)); bx('conc', (4.0, 26.27, 4.1), (6.0, 26.83, 4.8), (.34, .33, .32)); place(statue(), (5, 26.0, 1.3), 1.5, 0)
for x in (-8.6, 9.0): lathe('bronze', (x, 30, .14), [(.35, 0), (.3, .3), (.16, .5), (.12, 1)], 16, (.2, .15, .07)); tube('alu', [(x, 30, 1), (x, 30, 17.4)], [.11, .06], 10, (.6, .6, .6)); ball('bronze', (x, 30, 17.5), .16, (.8, .55, .15))
def flag(x, y, z):
    n = 14
    for r in range(13):
        c = (.45, .02, .03) if r % 2 == 0 else (.6, .58, .55); q = lambda u, v: (x + .1 + 2.7 * u, y + .22 * math.sin(u * 7 + v * 1.5) * u, z - 1.5 * v - .5 * u * u)
        for k in range(n):
            u0, u1 = k / n, (k + 1) / n; cc = (.02, .035, .16) if u1 <= .43 and r < 7 else c; add('cloth_', [q(u0, (r + 1) / 13), q(u1, (r + 1) / 13), q(u1, r / 13), q(u0, r / 13)], [(0, 1, 2, 3)], cc, smooth=True)
flag(-8.6, 30, 17); flag(9.0, 30, 17)
begin()
for a in range(4): t = a * H2 + .78; tube('redm', [(.3 * math.cos(t), .3 * math.sin(t), 0), (.04 * math.cos(t), .04 * math.sin(t), .7)], .014, 6, (.4, .02, .02))
lathe('redm', (0, 0, .7), [(0, 0), (.36, 0), (.37, .015), (.36, .03), (0, .03)], 24, (.42, .02, .02)); TBL = flush('table')
for x, y in ((-.2, -.2), (.2, -.2), (-.2, .2), (.2, .2)): tube('redm', [(x, y, 0), (x * .95, y * .9, .44)] + ([(x * .95, .24, .86)] if y > 0 else []), .012, 6, (.4, .02, .02))
for k in range(6): bx('redm', (-.2, -.2 + k * .068, .44), (.2, -.148 + k * .068, .455), (.42, .02, .02))
for k in range(3): bx('redm', (-.2, .225, .6 + k * .09), (.2, .24, .66 + k * .09), (.42, .02, .02))
CHR = flush('chair')
for _ in range(30):
    x, y = R.uniform(-7.6, 7.6), 17.5 + R.random() * 52; place(TBL, (x, y, .14)); [place(CHR, (x + .62 * math.sin(t), y - .62 * math.cos(t), .14), 1, t + math.pi + R.normal(0, .3)) for t in R.uniform(0, 6.28, 2)]
def signal(x, y, s):                                                     # mast-arm lights with street names
    tube('dark', [(x, y, 0), (x, y, 6.6)], [.12, .08], 10, (.09, .1, .09)); tube('dark', [(x, y, 5.9), (x - s * 2.5, y, 6.4), (x - s * 5.5, y, 6.5)], .06, 8, (.09, .1, .09)); bx('dark', (x - s * 3 - .15, y - .15, 5.3), (x - s * 3 + .15, y + .15, 6.3), (.35, .25, .02))
    for k, c in enumerate(((.02, .9, .35), (.2, .12, .0), (.2, .01, .0))): ball('bulb' if k == 0 else 'dark', (x - s * 3, y - .16, 5.48 + k * .31), (.1, .04, .1), c, 10, 6)
    bx('paint', (x - .75, y - .03, 5.1), (x + .75, y, 5.4), (.01, .16, .07)); text('W 46 ST', (x, y - .045, 5.25), .22, 'line')
signal(-19.6, 33, -1); signal(20, 40, 1); signal(-19.6, 80, -1); signal(20, 100, 1)
for s in (-1, 1):
    for k in range(9): x, y = s * 21.6, 24 + k * 17; tube('dark', [(x, y, .15), (x, y, 8.2), (x - s * .7, y, 9), (x - s * 2.0, y, 9.2)], [.1, .07, .06, .05], 8, (.1, .11, .11)); box('dark', (x - s * 2.3, y, 9.2), (.8, .28, .14), (.1, .1, .1)); box('bulb', (x - s * 2.3, y, 9.12), (.6, .2, .03), (1, .8, .55)); lamp((x - s * 2.3, y, 8.9), (1, .76, .48), 160, .2)
for x, y in ((-20.9 - .6, 21), (21.6, 27), (-21.6, 55)): place(model('fire_hydrant'), (x, y, .15), 1.1)
for x, y in ((-8.4, 19), (8.3, 22.5), (-21.8, 28), (21.9, 33)): place(model('metal_trash_can'), (x, y, .15), 1.15)
for x, y in ((21.9, 34.4), (22.3, 34.9), (-22, 29.4), (-22.5, 29.9)): place(model('trashbag'), (x, y, .15), 1.1, R.uniform(0, 6))
for k in range(9): place(model('planter_box_01'), (-8.7, 22 + k * 6, .14), 1.1, H2)
# food cart
begin(); bx('steel', (-1.1, -.55, .5), (1.1, .55, 1.15), (.6, .6, .6)); bx('steel', (-1.1, .1, 1.15), (1.1, .55, 1.6), (.6, .6, .6)); quad('z_deli', (-1.05, -.56, .6), (1.05, -.56, .6), (1.05, -.56, 1.05), (-1.05, -.56, 1.05)); [tube('rubber', [(k, -.62, .3), (k, -.55, .3)], .3, 18, (.02, .02, .02)) for k in (-.6, .6)]; tube('steel', [(0, 0, 1.1), (0, 0, 2.6)], .025, 8)
for k in range(8): a, b = k * .7854, (k + 1) * .7854; c = (.55, .4, .02) if k % 2 else (.03, .08, .3); add('cloth_', [(1.4 * math.cos(a), 1.4 * math.sin(a), 2.2), (1.4 * math.cos(b), 1.4 * math.sin(b), 2.2), (0, 0, 2.65), (1.4 * math.cos(a), 1.4 * math.sin(a), 2.05), (1.4 * math.cos(b), 1.4 * math.sin(b), 2.05)], [(0, 1, 2), (3, 4, 1, 0)], c)
CART = flush('cart'); place(CART, (-6.6, 21.5, .14), 1, .5); place(CART, (19.5 + 2.4, 45, .15), 1, -1.2)

for _ in range(380): y = 15.5 + R.random() ** 1.25 * 62; person(R.uniform(-8.5, 8.5), y, .14, R.uniform(0, 6.28), R.uniform(.5, 1.8) if R.random() < .7 else .45)
for _ in range(200): person(R.choice([-1, 1]) * R.uniform(21.6, 24), R.uniform(22, 170), .15, None, R.uniform(.4, 1.5))
for _ in range(60): person(R.uniform(-19, 19), R.choice([83, 106]) + R.uniform(-1.5, 1.5), 0, R.choice([-1, 1]) * H2, R.uniform(.5, 1.6))
for k in range(16):
    for s in (-1, 1):
        for x in (11.5, 15.3, 19):
            if R.random() < .55: t = R.random() < .55; car(s * x, 22 + k * 10 + R.uniform(-2.5, 2.5), -1 if s < 0 else 1, (.78, .4, .01) if t else [(.02, .02, .022), (.4, .41, .42), (.6, .6, .6), (.05, .07, .12)][R.integers(4)], (1, .85, .5) if t else None, R.uniform(.4, 4.5))
for x, y, h, w in ((-12, 27.2, 3.6, .8), (14.5, 36.2, 4.6, 1.0), (-15.8, 48, 4.6, 1.1), (12.5, 62, 5.5, 1.2)): steam(x, y, .03, h, w)
HOURS = {
 'day': dict(hdri=('kloofendal_48d_partly_cloudy_puresky', 150, 1.0, (1, 1, 1)), sun=(1, .92, .8), sun_power=7.5, sun_at=(-152, 56), haze=.0006, haze_col=(.5, .62, .78), exp=.35),
 'dusk': dict(hdri=('belfast_sunset_puresky', 180, .42, (.82, .8, 1.05)), glow=(.9, .34, .14), sun=(1, .5, .2), sun_power=1.2, sun_at=(62, 9), haze=.0009, haze_col=(.34, .22, .24), exp=.3),
 'night': dict(hdri=('qwantani_night_puresky', 0, .32, (.55, .7, 1.4)), glow=(.05, .035, .05), sun=(.4, .5, 1), sun_power=.015, sun_at=(-120, 50), bloom=(.5, .7), haze=.0014, haze_col=(.075, .05, .08), exp=.2), 'depth': {}}
def swap():
    """Second set of adverts: every board shows another picture of the same shape."""
    for kind in (True, False):
        ks = [k for k, p in AD.items() if p == kind]; im = [next(n for n in MATS[k].node_tree.nodes if n.type == 'TEX_IMAGE') for k in ks]; src = [n.image for n in im]
        for j, n in enumerate(im): n.image = src[(j + len(ks) // 2) % len(ks)]
HOURS['altnight'] = {**HOURS['night'], 'swap': swap}; HOURS['altday'] = HOURS['day']
shoot('times', (0, 0, 4.6), 5.5, HOURS)
