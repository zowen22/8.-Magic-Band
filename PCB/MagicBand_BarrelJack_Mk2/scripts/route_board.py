"""Routes the whole board: two-layer grid router with rip-up and reroute (PathFinder style), per-connection
widths with neck-down only at pads. GND pours on both layers ONLY left of POUR_X (the reader antenna lies under
the rest); right of it ground is a tree of tracks that enters the pour once, so it forms no loop round the antenna.
Run with KiCad's python; removes all existing tracks and copper pours first. Then refill zones with
`kicad-cli pcb drc --refill-zones --save-board` and check with check_power.py."""
import heapq
import math
import pathlib
import random
import sys
import pcbnew

BOARD = sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path(__file__).resolve().parent.parent / "MagicBand_BarrelJack.kicad_pcb")
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 6
POUR_X = 18.0       # board-local mm from the left edge: pour ends here
VIA_X = 17.0        # SMD ground pads left of this get a via into the pour, the rest are tracked
STEP, CLEAR, EDGE, VIA, DRILL = 0.125, 0.2, 0.5, 0.6, 0.3
NECK = 1.8          # radius round a pad inside which a wide track may narrow to fit it
m, MM = pcbnew.ToMM, pcbnew.FromMM
F, B = 0, 1

b = pcbnew.LoadBoard(BOARD)
zones = list(b.Zones())
for t in list(b.GetTracks()):
    b.Delete(t)
for z in zones:
    if not z.GetIsRuleArea():
        b.Delete(z)
keepouts = []
for z in b.Zones():
    r = z.GetBoundingBox()
    keepouts.append((m(r.GetLeft()) - 0.03, m(r.GetTop()) - 0.03, m(r.GetRight()) + 0.03, m(r.GetBottom()) + 0.03))
corners = [p for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts for p in (d.GetStart(), d.GetEnd())]
X0, Y0 = m(min(p.x for p in corners)), m(min(p.y for p in corners))
X1, Y1 = m(max(p.x for p in corners)), m(max(p.y for p in corners))
NX, NY = int(round((X1 - X0) / STEP)) + 1, int(round((Y1 - Y0) / STEP)) + 1
N = NX * NY

# ---- what to connect: net -> [(ref, pad, width, neck width)], first entry is the root ----
P = {}


def net_job(name, *terms):
    P[name] = [(r, p, w, n) for r, p, w, n in terms]


def sig(name, *pads, w=0.2):
    net_job(name, *[(x.split(".")[0], x.split(".")[1], w, w) for x in pads])


net_job("PWR_RAW", ("J8", "1", 1.8, 1.6), ("F1", "1", 1.8, 1.6))
net_job("PWR_FUSED", ("F1", "2", 1.8, 1.6), ("Q1", "3", 1.8, 0.7))
net_job("+5V", ("Q1", "2", 1.5, 0.7), ("C9", "1", 1.5, 1.2), ("J6", "1", 1.8, 1.0), ("D1", "1", 1.0, 1.0),
        ("D2", "2", 1.0, 0.8), ("C6", "1", 0.8, 0.8), ("C5", "1", 0.8, 0.8), ("U2", "3", 0.8, 0.6),
        ("C4", "1", 0.8, 0.8), ("U1", "18", 0.5, 0.4), ("C3", "1", 0.6, 0.6), ("U1", "4", 0.5, 0.4),
        ("U1", "6", 0.5, 0.4), ("R1", "1", 0.5, 0.5), ("J9", "2", 0.5, 0.5))
sig("+3V3", "U2.2", "C7.1", "J2.8", "J3.2", "R15.2", w=0.5)
sig("SPK_P", "U3.13", "J13.1", "J15.1", w=0.5)
sig("SPK_N", "U3.14", "J13.2", "J15.2", w=0.5)
net_job("SND_VCC", ("U3", "11", 0.8, 0.5), ("C11", "1", 0.8, 0.8), ("C10", "1", 0.8, 0.8), ("D2", "1", 0.8, 0.8),
        ("D3", "1", 0.8, 0.8))
sig("SND_3V3", "U3.10", "C12.1", "C13.1", "U4.8", "U4.7", "U4.3", w=0.4)
net_job("VBUS", ("J14", "A4", 0.5, 0.3), ("J14", "A9", 0.5, 0.3), ("J14", "B4", 0.5, 0.3), ("J14", "B9", 0.5, 0.3), ("U5", "5", 0.5, 0.4), ("R21", "1", 0.5, 0.5))
sig("VBUS_F", "R21.2", "D3.2", w=0.5)
sig("USB_DM", "J14.A7", "J14.B7", "U5.1", "U5.6", "U3.4")
sig("USB_DP", "J14.A6", "J14.B6", "U5.3", "U5.4", "U3.5")

# every other net with two or more pads is a 0.2 mm signal
pads_by_net = {}
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() and not p.GetNetname().startswith("unconnected"):
            pads_by_net.setdefault(p.GetNetname(), []).append((f.GetReference(), p.GetNumber()))
for name, pads in sorted(pads_by_net.items()):
    if name != "GND" and name not in P and len(set(pads)) > 1:
        sig(name, *[f"{r}.{p}" for r, p in sorted(set(pads))])
for name, terms in P.items():
    # compare positions: the USB-C socket stacks two pad numbers on some positions
    def where(refpad):
        return tuple(sorted(round(v, 2) for f in b.GetFootprints() if f.GetReference() == refpad[0]
                            for p in f.Pads() if p.GetNumber() == refpad[1] for v in (m(p.GetPosition().x), m(p.GetPosition().y))))

    if name == "GND":
        continue
    listed = {where((r, p)) for r, p, _, _ in terms}
    assert listed == {where(x) for x in pads_by_net[name]}, (name, pads_by_net[name])

# Ground: pads well inside the pour area get their own via; every other ground pad is on one tree of tracks.
def local_x(p):
    return m(p.GetPosition().x) - X0


pads_of = {}           # (ref, key) -> pad; same-numbered pads (USB shell legs) get separate keys
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() == "GND":
            key, i = p.GetNumber(), 0
            while (f.GetReference(), key) in pads_of:
                i += 1
                key = f"{p.GetNumber()}#{i}"
            pads_of[f.GetReference(), key] = p
TREE_W = {"J8": (1.8, 1.6), "J6": (1.8, 1.0), "C9": (1.5, 1.0), "D1": (1.0, 0.8), "U2": (0.8, 0.6),
          "J3": (0.8, 0.8), "J9": (0.5, 0.5), "J14": (0.4, 0.4), "U1": (0.8, 0.4), "U5": (0.5, 0.4)}
tree = [k for k, p in pads_of.items() if local_x(p) >= VIA_X]
first = [("J8", "2"), ("J6", "4"), ("C9", "2"), ("D1", "2")]
rest = sorted((k for k in tree if k not in first), key=lambda k: math.dist(
    (m(pads_of[k].GetPosition().x), m(pads_of[k].GetPosition().y)),
    (m(pads_of["J8", "2"].GetPosition().x), m(pads_of["J8", "2"].GetPosition().y))))
terms = [(r, n, *TREE_W.get(r, (0.5, 0.4))) for r, n in first + rest]
net_job("GND", *terms, ("J2", "6", 1.0, 1.0))    # last: the one place the tree meets the pour

BIG = {("U2", "1"): 2, ("C6", "2"): 2, ("U1", "21"): 2}
GNDJOBS = []
for (ref, num), p in pads_of.items():
    if not p.HasHole() and local_x(p) < VIA_X:
        w, n = (0.4, 0.4) if ref == "U1" else (1.0, 0.6) if (ref, num) in BIG else (0.5, 0.4)
        GNDJOBS.append((ref, num, w, n, BIG.get((ref, num), 1)))

PAIRED = {"GND", "+5V", "PWR_RAW", "PWR_FUSED"}  # their wide layer changes use two vias
PAIR_FROM = 0.8                                     # track width from which that applies

WIDTHS = sorted({x for t in P.values() for j in t for x in j[2:4]} | {x for j in GNDJOBS for x in j[2:4]} | {VIA})


# ---- geometry ----
def xy(k):
    return X0 + (k % NX) * STEP, Y0 + (k // NX) * STEP


def cells(x0, y0, x1, y1):
    for j in range(max(0, math.ceil((y0 - Y0) / STEP - 1e-6)), min(NY - 1, math.floor((y1 - Y0) / STEP + 1e-6)) + 1):
        for i in range(max(0, math.ceil((x0 - X0) / STEP - 1e-6)), min(NX - 1, math.floor((x1 - X0) / STEP + 1e-6)) + 1):
            yield j * NX + i


def rect_dist(r, x, y):
    return math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3]))


def seg_dist(a, c, x, y):
    dx, dy = c[0] - a[0], c[1] - a[1]
    d = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / d)) if d else 0.0
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def seg_cells(a, c, r):
    """Cells closer than r to the segment."""
    length = math.dist(a, c)
    n = max(1, int(length / 1.0) + 1)
    out = set()
    for s in range(n):
        p = (a[0] + (c[0] - a[0]) * s / n, a[1] + (c[1] - a[1]) * s / n)
        q = (a[0] + (c[0] - a[0]) * (s + 1) / n, a[1] + (c[1] - a[1]) * (s + 1) / n)
        for k in cells(min(p[0], q[0]) - r, min(p[1], q[1]) - r, max(p[0], q[0]) + r, max(p[1], q[1]) + r):
            if k not in out and seg_dist(p, q, *xy(k)) < r - 0.001:
                out.add(k)
    return out


NETS = ["GND"] + [n for n in P if n != "GND"]
CODE = {n: i + 1 for i, n in enumerate(NETS)}
padinfo = {}           # (ref, num) -> [(rect, centre, layers)]
obst = []              # (rect, net code or -1, layers, extra clearance)
holes = []             # (x, y, radius)
smd = []
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        r = (m(bb.GetLeft()), m(bb.GetTop()), m(bb.GetRight()), m(bb.GetBottom()))
        th = p.HasHole()
        npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
        lay = (F, B) if th else (F,)
        margin = 0.012 if min(r[2] - r[0], r[3] - r[1]) > 0.75 else 0.0  # diagonals pass corners closer than their ends
        obst.append((r, -1 if npth else CODE.get(p.GetNetname(), -1), lay, 0.53 if npth else CLEAR + margin))
        c = (m(p.GetPosition().x), m(p.GetPosition().y))
        if th:
            d = p.GetDrillSize()
            holes.append((*c, max(m(d.x), m(d.y)) / 2))
        else:
            smd.append(r)
        if not npth:
            padinfo.setdefault((f.GetReference(), p.GetNumber()), []).append((r, c, lay))
for k, p in pads_of.items():
    bb = p.GetBoundingBox()
    padinfo[k] = [((m(bb.GetLeft()), m(bb.GetTop()), m(bb.GetRight()), m(bb.GetBottom())),
                   (m(p.GetPosition().x), m(p.GetPosition().y)), (F, B) if p.HasHole() else (F,))]

own = {}               # width -> [layer][cell]: 0 free, net code: only that net, -1 nobody
for w in WIDTHS:
    h = w / 2
    g = [[0] * N, [0] * N]

    def mark(k, lay, code):
        cur = g[lay][k]
        g[lay][k] = code if cur in (0, code) else -1

    for k in range(N):
        x, y = xy(k)
        if x < X0 + EDGE + h - 0.001 or x > X1 - EDGE - h + 0.001 or y < Y0 + EDGE + h - 0.001 or y > Y1 - EDGE - h + 0.001:
            g[F][k] = g[B][k] = -1
    for r, code, lay, clear in obst:
        need = h + clear
        for k in cells(r[0] - need, r[1] - need, r[2] + need, r[3] + need):
            if rect_dist(r, *xy(k)) < need - 0.002:
                for l in lay:
                    mark(k, l, code)
    for r in keepouts:
        for k in cells(r[0] - h, r[1] - h, r[2] + h, r[3] + h):
            if rect_dist(r, *xy(k)) < h - 0.002:
                mark(k, F, -1)
                mark(k, B, -1)
    own[w] = g

no_via = bytearray(N)  # never drill into or beside a pad or another hole
for r in smd:
    for k in cells(r[0] - 0.45, r[1] - 0.45, r[2] + 0.45, r[3] + 0.45):
        if rect_dist(r, *xy(k)) < VIA / 2 + 0.1:
            no_via[k] = 1
for hx, hy, hr in holes:
    need = hr + DRILL / 2 + 0.3
    for k in cells(hx - need, hy - need, hx + need, hy + need):
        if math.dist(xy(k), (hx, hy)) < need:
            no_via[k] = 1

cnt = {w: [[0] * N, [0] * N] for w in WIDTHS}   # routed copper of other nets, per track width
vcnt = [0] * N                                  # routed via holes
gv = [0] * N                                    # ground's share of vcnt (merged when written)
gcnt = {w: [[0] * N, [0] * N] for w in WIDTHS}  # the ground part of cnt: ground may overlap ground
GCODE = CODE["GND"]
hist = [[0.0] * N, [0.0] * N]


class Route:
    def __init__(self, ground=False):
        self.segs, self.vias, self.marks, self.paths = [], [], [], []
        self.ground = ground


def commit(rt, sign):
    if sign > 0:
        acc = {}
        for a, c, w, lay in rt.segs:
            for o in WIDTHS:
                acc.setdefault((o, lay), set()).update(seg_cells(a, c, w / 2 + o / 2 + CLEAR))
        for v in rt.vias:
            for o in WIDTHS:
                s = seg_cells(v, v, VIA / 2 + o / 2 + CLEAR)
                for lay in (F, B):
                    acc.setdefault((o, lay), set()).update(s)
        rt.marks = list(acc.items())
        rt.holes = [seg_cells(v, v, DRILL + 0.3) for v in rt.vias]
    for (o, lay), s in rt.marks:
        arr = cnt[o][lay]
        for k in s:
            arr[k] += sign
        if rt.ground:
            arr = gcnt[o][lay]
            for k in s:
                arr[k] += sign
    for s in rt.holes:
        for k in s:
            vcnt[k] += sign
    if rt.ground:
        for s in rt.holes:
            for k in s:
                gv[k] += sign


OFFSETS = [(6, 0), (-6, 0), (0, 6), (0, -6), (5, 5), (-5, -5), (5, -5), (-5, 5)]  # cells: 0.75 to 0.88 mm


def partner(k, code, ownholes):
    """Where the second via beside cell k goes: (other cells in use there, cell, half-way cell) or None."""
    best = None
    i, j = k % NX, k // NX
    for di, dj in OFFSETS:
        if not (0 <= i + di < NX and 0 <= j + dj < NY):
            continue
        q, mid = k + dj * NX + di, k + (dj // 2) * NX + di // 2
        if no_via[q] or q in ownholes or any(own[VIA][l][c] not in (0, code) for l in (F, B) for c in (q, mid)):
            continue
        used = vcnt[q] + sum(cnt[VIA][l][c] for l in (F, B) for c in (q, mid))
        if code == GCODE:
            used -= gv[q] + sum(gcnt[VIA][l][c] for l in (F, B) for c in (q, mid))
        if best is None or used < best[0]:
            best = (used, q, mid)
            if not used:
                break
    return best


class Fail(Exception):
    pass


def search(code, sources, goals, width, necks, to_via, pres, ownholes, paired=False):
    """A* from source states to goal states. necks: {cell: width allowed there}. Returns [(layer, cell)]."""
    goal_xy = [(k % NX, k // NX) for _, k in goals]
    if not to_via:
        gx0, gx1 = min(p[0] for p in goal_xy), max(p[0] for p in goal_xy)
        gy0, gy1 = min(p[1] for p in goal_xy), max(p[1] for p in goal_xy)

    def h(k):
        if to_via:
            return 0.0
        i, j = k % NX, k // NX
        dx = gx0 - i if i < gx0 else (i - gx1 if i > gx1 else 0)
        dy = gy0 - j if j < gy0 else (j - gy1 if j > gy1 else 0)
        return 1.05 * (dx + dy - 0.586 * (dx if dx < dy else dy))

    best = {s: 0.0 for s in sources}
    prev = {}

    def recent_via(node):
        """Another layer change within drilling distance just before this node."""
        here = node[1]
        for _ in range(8):
            before = prev.get(node)
            if before is None:
                return False
            if before[0] != node[0] and before[1] != here and math.dist(xy(before[1]), xy(here)) < DRILL + 0.3:
                return True
            node = before
        return False

    q = [(h(k), 0.0, l, k) for l, k in sources]
    heapq.heapify(q)
    vown, vg = own[VIA], cnt[VIA]
    moves = ((1, 1.0), (-1, 1.0), (NX, 1.0), (-NX, 1.0), (NX + 1, 1.414), (NX - 1, 1.414), (-NX + 1, 1.414), (-NX - 1, 1.414))
    while q:
        _, cost, lay, k = heapq.heappop(q)
        if cost > best[(lay, k)]:
            continue
        via_ok = (not no_via[k] and vown[0][k] in (0, code) and vown[1][k] in (0, code))
        if lay >= 2:  # a via spot that other copper is using, taken at a price
            lay -= 2
            path = [(lay, k)]
            node = prev.get((lay + 2, k))
            while node is not None:
                path.append(node)
                node = prev.get(node)
            return path[::-1]
        if to_via and via_ok and k not in ownholes:
            used = vcnt[k] + vg[0][k] + vg[1][k]
            if code == GCODE:
                used -= gcnt[VIA][0][k] + gcnt[VIA][1][k] + gv[k]
            price = cost + used * pres * 4 + hist[0][k] + hist[1][k]
            if price < best.get((lay + 2, k), 1e18):
                best[(lay + 2, k)] = price
                prev[(lay + 2, k)] = prev.get((lay, k))
                heapq.heappush(q, (price, price, lay + 2, k))
        if (lay, k) in goals:
            path = [(lay, k)]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return path[::-1]
        nxt = []
        for d, c in moves:
            n = k + d
            w = necks.get(n, width)
            o = own[w][lay][n]
            if o != 0 and o != code:
                continue
            over = cnt[w][lay][n] - (gcnt[w][lay][n] if code == GCODE else 0)
            step = c * (1.25 if lay == B else 1.0)
            if over or hist[lay][n]:
                step += c * (hist[lay][n] + over * pres) if over else c * hist[lay][n] * 0.3
            nxt.append((lay, n, step))
        if via_ok and not to_via and k not in ownholes and not recent_via((lay, k)):
            over = vg[0][k] + vg[1][k] + vcnt[k]
            if code == GCODE:
                over -= gcnt[VIA][0][k] + gcnt[VIA][1][k] + gv[k]
            price = 10.0 + over * pres * 4 + hist[0][k] + hist[1][k]
            if paired:
                second = partner(k, code, ownholes)
                if second is None:
                    price = None
                else:
                    price += second[0] * pres * 4 + hist[0][second[1]] + hist[1][second[1]]
            if price is not None:
                nxt.append((1 - lay, k, price))
        for l, n, step in nxt:
            nc = cost + step
            if nc < best.get((l, n), 1e18):
                best[(l, n)] = nc
                prev[(l, n)] = (lay, k)
                heapq.heappush(q, (nc + h(n), nc, l, n))
    raise Fail


def pad_states(ref, num):
    out = set()
    for r, c, lay in padinfo[ref, num]:
        hw, hh = max(0.001, (r[2] - r[0]) / 2 - 0.15), max(0.001, (r[3] - r[1]) / 2 - 0.15)
        ks = list(cells(c[0] - hw, c[1] - hh, c[0] + hw, c[1] + hh))
        if len(lay) == 2:  # round or oval through-hole pad: stay off the corners of its box
            q = min(hw, hh)
            ks = [k for k in ks if rect_dist((c[0] - hw + q, c[1] - hh + q, c[0] + hw - q, c[1] + hh - q), *xy(k)) <= q]
        if not ks:
            ks = [round((c[1] - Y0) / STEP) * NX + round((c[0] - X0) / STEP)]
        out |= {(l, k) for l in lay for k in ks}
    return out


def neck_map(terms, width):
    necks = {}
    for ref, num, neck in terms:
        if neck >= width:
            continue
        for r, c, lay in padinfo[ref, num]:
            for k in cells(r[0] - NECK, r[1] - NECK, r[2] + NECK, r[3] + NECK):
                if rect_dist(r, *xy(k)) < NECK:
                    necks[k] = min(neck, necks.get(k, width))
    return necks


def emit(rt, path, width, necks):
    """Turn a cell path into segments and vias."""
    start = 0
    for k in range(1, len(path)):
        a, c = path[k - 1], path[k]
        if a[0] != c[0]:
            rt.vias.append(xy(a[1]))
            start = k
            continue
        end = k == len(path) - 1
        wc = necks.get(c[1], width)
        turn = not end and (path[k + 1][0] != c[0] or path[k + 1][1] - c[1] != c[1] - a[1]
                            or necks.get(path[k + 1][1], width) != wc)
        if end or turn:
            rt.segs.append((xy(path[start][1]), xy(c[1]), min(wc, necks.get(path[start + 1][1], width)), c[0]))
            start = k


def route_net(name, pres):
    rt = Route(name == "GND")
    code = CODE[name]
    terms = P[name]
    ref, num, w, nk = terms[0]
    tree = {s: w for s in pad_states(ref, num)}       # state -> width of copper there
    done = [(ref, num, nk)]
    ownholes = set()
    for ref, num, w, nk in terms[1:]:
        sources = pad_states(ref, num)
        goals = {s for s, gw in tree.items() if gw >= w - 1e-9} or set(tree)
        # ground has many terminals: letting it neck at all of them would thin the whole tree
        necks = neck_map(([] if name == "GND" else done) + [(ref, num, nk)], w)
        paired = name in PAIRED and w >= PAIR_FROM
        path = search(code, sources, goals, w, necks, False, pres, ownholes, paired)
        nv = len(rt.vias)
        if len(path) > 1:
            emit(rt, path, w, necks)
        if paired:
            for v in rt.vias[nv:]:
                k = round((v[1] - Y0) / STEP) * NX + round((v[0] - X0) / STEP)
                second = partner(k, code, ownholes)
                if second:
                    q = xy(second[1])
                    rt.vias.append(q)
                    rt.segs += [(v, q, VIA, F), (v, q, VIA, B)]
                    rt.paths += [(l, c, VIA) for l in (F, B) for c in (second[1], second[2])]
                    ownholes |= seg_cells(q, q, DRILL + 0.3)
        for v in rt.vias[nv:]:
            ownholes |= seg_cells(v, v, DRILL + 0.3)
        for l, k in path:
            tree[(l, k)] = max(w, tree.get((l, k), 0))
        for s in sources:
            tree[s] = max(w, tree.get(s, 0))
        rt.paths += [(l, k, necks.get(k, w)) for l, k in path]
        done.append((ref, num, nk))
    return rt


gnd_th = {(f.GetReference(), p.GetNumber()) for f in b.GetFootprints() for p in f.Pads()
          if p.GetNetname() == "GND" and p.HasHole()}


def route_gnd(job, pres):
    ref, num, w, nk, nvias = job
    rt = Route(True)
    code = CODE["GND"]
    necks = neck_map([(ref, num, nk)], w)
    ownholes = set()
    for _ in range(nvias):
        # a neighbouring through-hole ground pad is as good as a via
        direct = {s for key, ps in padinfo.items() for _, c, lay in ps if len(lay) == 2 and key in gnd_th
                  and math.dist(c, padinfo[ref, num][0][1]) < 2.5 for s in pad_states(*key)}
        path = search(code, pad_states(ref, num), direct, w, necks, True, pres, ownholes)
        if len(path) > 1:
            emit(rt, path, w, necks)
        if path[-1] in direct:
            rt.paths += [(l, k, necks.get(k, w)) for l, k in path]
            break
        v = xy(path[-1][1])
        rt.vias.append(v)
        ownholes |= seg_cells(v, v, VIA + 0.15)
        rt.paths += [(l, k, necks.get(k, w)) for l, k in path]
        rt.paths += [(1 - path[-1][0], path[-1][1], VIA)]
    return rt


def conflicts(rt):
    def over(w, l, k):
        return cnt[w][l][k] - (gcnt[w][l][k] if rt.ground else 0)

    bad = [(l, k) for l, k, w in rt.paths if over(w, l, k)]
    for v in rt.vias:
        k = round((v[1] - Y0) / STEP) * NX + round((v[0] - X0) / STEP)
        bad += [(l, k) for l in (F, B) if over(VIA, l, k)]
        if vcnt[k] - (gv[k] if rt.ground else 0):
            bad.append((F, k))
    return bad


jobs = {("gnd",) + j[:2]: j for j in GNDJOBS}
jobs.update({("net", n): n for n in P})


def span(key):
    if key[0] == "gnd":
        return 0
    pts = [padinfo[r, p][0][1] for r, p, _, _ in P[key[1]]]
    return max(x for x, _ in pts) - min(x for x, _ in pts) + max(y for _, y in pts) - min(y for _, y in pts)


def fineness(key):
    """Fixed order for the first pass: fine-pitch and short things first."""
    if key[0] == "net" and key[1].startswith("USB"):
        return (0, 0)
    return (1, span(key))


random.seed(SEED)
order = sorted(jobs, key=fineness)
routes = {}
pres = 0.6
todo = order
for it in range(250):
    for key in todo:
        if key in routes:
            commit(routes.pop(key), -1)
        try:
            rt = route_gnd(jobs[key], pres) if key[0] == "gnd" else route_net(jobs[key], pres)
        except Fail:
            raise SystemExit(f"no path at all for {key} (blocked by pads/edges/keepouts)")
        commit(rt, 1)
        routes[key] = rt
    bad = []
    for key in order:
        commit(routes[key], -1)
        c = conflicts(routes[key])
        commit(routes[key], 1)
        if c:
            bad.append(key)
            if it % 20 == 19:
                print("   ", key[1:], "at", sorted({(l, round(xy(k)[0]), round(xy(k)[1])) for l, k in c})[:8])
            for l, k in c:
                hist[l][k] += 0.5
    print("iteration", it, "conflicting:", len(bad), [" ".join(k[1:]) for k in bad][:10], flush=True)
    if not bad:
        break
    pres = min(pres * 1.35, 60)
    todo = bad[:]
    random.shuffle(todo)
else:
    raise SystemExit("did not converge")


# ---- write the board ----
def V(p):
    return pcbnew.VECTOR2I(MM(round(p[0], 4)), MM(round(p[1], 4)))


gnd = b.FindNet("GND")
vias_done = []


def add_track(a, c, w, lay, net):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(V(a))
    t.SetEnd(V(c))
    t.SetWidth(MM(w))
    t.SetLayer(pcbnew.F_Cu if lay == F else pcbnew.B_Cu)
    t.SetNet(net)
    b.Add(t)


def fatten(a, c, w, lay, code):
    """[(start, end, width)]: the same ground segment, widened up to 1.0 mm wherever nothing is in the way."""
    n = max(1, int(math.dist(a, c) / STEP))
    at = [(a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n) for i in range(n + 1)]

    def clear(p, x):
        # all four grid points round p, so that a point between them is safe too
        fx, fy = (p[0] - X0) / STEP, (p[1] - Y0) / STEP
        return all(own[x][lay][j * NX + i] in (0, code) and not cnt[x][lay][j * NX + i] - gcnt[x][lay][j * NX + i]
                   for i in {math.floor(fx + 1e-6), math.ceil(fx - 1e-6)} for j in {math.floor(fy + 1e-6), math.ceil(fy - 1e-6)})

    best = [next((x for x in sorted(WIDTHS, reverse=True) if w < x <= 1.0 and clear(p, x)), w) for p in at]
    out, start = [], 0
    for i in range(1, n + 1):
        here = min(best[i - 1], best[i])
        if i == n or min(best[i], best[i + 1]) != here:
            out.append((at[start], at[i], here))
            start = i
    return out


def cell(p):
    return round((p[1] - Y0) / STEP) * NX + round((p[0] - X0) / STEP)


def fit(a, c, w, lay, code, floor=0.2):
    """[(start, end, width)]: a segment legal against pads, narrowed only where its full width is not."""
    length = math.dist(a, c)
    n = max(1, int(length / STEP * 2))
    at = [(a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n) for i in range(n + 1)]
    widths = sorted((x for x in WIDTHS if floor <= x <= w), reverse=True)
    best = [next((x for x in widths if own[x][lay][cell(p)] in (0, code)), widths[-1]) for p in at]
    out, start = [], 0
    for i in range(1, n + 1):
        here = min(best[i - 1], best[i])
        if i == n or min(best[i], best[i + 1]) != here:
            out.append((at[start], at[i], here))
            start = i
    return out


def link_free(p, q, code, w=0.4):
    """May a straight track of width w run from p to q on both layers?"""
    n = int(math.dist(p, q) / 0.06) + 1
    for i in range(n + 1):
        k = cell((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n))
        for l in (F, B):
            if own[w][l][k] not in (0, code) or cnt[w][l][k] - (gcnt[w][l][k] if code == GCODE else 0):
                return False
    return True


def add_via(p, net):
    for q in vias_done:
        d = math.dist(p, q)
        if d < 0.01:
            return
        if net.GetNetname() == "GND" and d < DRILL + 0.3 and link_free(p, q, GCODE):  # share that via
            add_track(p, q, 0.4, F, net)
            add_track(p, q, 0.4, B, net)
            return
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(p))
    v.SetWidth(MM(VIA))
    v.SetDrill(MM(DRILL))
    v.SetNet(net)
    b.Add(v)
    vias_done.append(p)


for key, rt in routes.items():
    net = b.FindNet("GND" if key[0] == "gnd" else key[1])
    for a, c, w, lay in rt.segs:
        name = "GND" if key[0] == "gnd" else key[1]
        for a2, c2, w2 in fit(a, c, w, lay, CODE[name], 0.4 if name in ("GND", "+5V") else 0.2):
            for a3, c3, w3 in fatten(a2, c2, w2, lay, GCODE) if name == "GND" else [(a2, c2, w2)]:
                add_track(a3, c3, w3, lay, net)
    for v in rt.vias:
        add_via(v, net)

# a ground via standing alone gets a neighbour wherever one fits
for v in [v for r_ in routes.values() if r_.ground for v in r_.vias]:
    if any(t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"
           and 0.01 < math.dist(v, (m(t.GetPosition().x), m(t.GetPosition().y))) <= 1.5 for t in b.GetTracks()):
        continue
    for k in sorted(cells(v[0] - 1.3, v[1] - 1.3, v[0] + 1.3, v[1] + 1.3), key=lambda k: math.dist(xy(k), v)):
        q = xy(k)
        if (0.6 <= math.dist(q, v) <= 1.3 and not no_via[k] and all(math.dist(q, o) >= 0.6 for o in vias_done)
                and all(own[VIA][l][k] in (0, GCODE) and not cnt[VIA][l][k] - gcnt[VIA][l][k] for l in (F, B))
                and link_free(v, q, GCODE)):
            add_track(v, q, 0.4, F, gnd)
            add_track(v, q, 0.4, B, gnd)
            add_via(q, gnd)
            break
    else:
        print("lone ground via kept at", v)

# stitching vias between the two pours
code = CODE["GND"]
first_stitch = len(vias_done)
stitched = 0
y = Y0 + 1.0
while y < Y1 - 0.9:
    x = X0 + 1.0
    while x < X0 + POUR_X - 0.5:
        k = round((y - Y0) / STEP) * NX + round((x - X0) / STEP)
        p = xy(k)
        if (not no_via[k] and own[1.0][F][k] in (0, code) and own[1.0][B][k] in (0, code) and not cnt[VIA][F][k]
                and not cnt[VIA][B][k] and not vcnt[k] and all(math.dist(p, q) > 1.2 for q in vias_done)):
            add_via(p, gnd)
            stitched += 1
        x += 1.5
    y += 1.5

for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(gnd)
    ol = z.Outline()
    ol.NewOutline()
    for p in ((X0, Y0), (X0 + POUR_X, Y0), (X0 + POUR_X, Y1), (X0, Y1)):
        ol.Append(MM(p[0]), MM(p[1]))
    z.SetLocalClearance(MM(0.2))
    z.SetMinThickness(MM(0.25))
    z.SetThermalReliefGap(MM(0.25))
    z.SetThermalReliefSpokeWidth(MM(0.6))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)
# drop stitching vias that landed where a pour cannot reach, or in a pour fragment that nothing grounds
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pieces = []
for z in b.Zones():
    if not z.GetIsRuleArea():
        ps = z.GetFilledPolysList(z.GetLayer())
        for i in range(ps.OutlineCount()):
            one = pcbnew.SHAPE_POLY_SET()
            one.AddOutline(ps.Outline(i))
            pieces.append((z.GetLayer(), one))
stitch_pos = {(round(x, 3), round(y, 3)) for x, y in vias_done[first_stitch:]}
vias = [(t, (round(m(t.GetPosition().x), 3), round(m(t.GetPosition().y), 3))) for t in b.GetTracks()
        if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
parent = list(range(len(pieces)))


def top(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


def under(pos):
    return [i for i, (_, one) in enumerate(pieces) if one.Collide(pos)]


grounded = set()
for t, xy_ in vias:
    hit = under(t.GetPosition())
    for i in hit[1:]:
        parent[top(i)] = top(hit[0])
for t, xy_ in vias:
    if xy_ not in stitch_pos:
        grounded |= {top(i) for i in under(t.GetPosition())}
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() == "GND":
            grounded |= {top(i) for i, (l, one) in enumerate(pieces) if p.IsOnLayer(l) and one.Collide(p.GetPosition(), MM(0.6))}
for t, xy_ in vias:
    if xy_ in stitch_pos:
        hit = under(t.GetPosition())
        if len({pieces[i][0] for i in hit}) < 2 or not any(top(i) in grounded for i in hit):
            b.Delete(t)
            stitched -= 1
pcbnew.SaveBoard(BOARD, b)
print("saved;", sum(len(r.segs) for r in routes.values()), "segments,", len(vias_done), "vias,", stitched, "stitching")
