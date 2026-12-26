"""Copper width check that DRC does not do. Run with KiCad's python on the saved, zone-filled board.

Rasterises each net's copper (tracks, vias, pads, filled pours) and finds, for each pair below, the path whose
narrowest point is widest. Within END mm of either pad the copper only has to exist (pads are what they are).
A layer change counts only at a through-hole pad or where a second via of the net is within PAIR mm.
Also: no pour fragment without a connection, no via in or touching an SMD pad. Exit code 1 on any failure."""
import heapq
import math
import pathlib
import sys
import pcbnew

BOARD = sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path(__file__).resolve().parent.parent / "MagicBand_BarrelJack.kicad_pcb")
R, END, PAIR = 0.05, 2.0, 1.5
CHECKS = [  # net, from, to, required width mm
    *[("GND", "J8.2", t, w) for t, w in (("J6.4", 1.0), ("C9.2", 1.0), ("D1.2", 0.8), ("U2.1", 0.6), ("J3.3", 0.8),
                                        ("J2.6", 0.8), ("U1.3", 0.4), ("U1.5", 0.4), ("U1.21", 0.4))],
    ("PWR_RAW", "J8.1", "F1.1", 1.5),
    ("PWR_FUSED", "F1.2", "Q1.3", 1.5),
    ("+5V", "Q1.2", "C9.1", 1.0),
    # short necks at the SOT-23 and XH pads are narrower than the trunk
    ("+5V", "Q1.2", "J6.1", 1.0), ("+5V", "Q1.2", "D1.1", 0.75),
]
m = pcbnew.ToMM
L = [pcbnew.F_Cu, pcbnew.B_Cu]
b = pcbnew.LoadBoard(BOARD)
box = b.GetBoardEdgesBoundingBox()
X0, Y0 = m(box.GetLeft()), m(box.GetTop())
W, H = int(m(box.GetWidth()) / R) + 1, int(m(box.GetHeight()) / R) + 1


def pt(v):
    return m(v.x), m(v.y)


def outlines(ps):
    for i in range(ps.OutlineCount()):
        rings = [ps.Outline(i)] + [ps.Hole(i, h) for h in range(ps.HoleCount(i))]
        yield [[pt(r.CPoint(k)) for k in range(r.PointCount())] for r in rings]


def fill(g, rings):
    ys = [p[1] for p in rings[0]]
    for j in range(max(0, int((min(ys) - Y0) / R) - 1), min(H, int((max(ys) - Y0) / R) + 2)):
        y = Y0 + (j + .5) * R
        xs = sorted(a[0] + (y - a[1]) * (c[0] - a[0]) / (c[1] - a[1])
                    for r in rings for a, c in zip(r, r[1:] + r[:1]) if (a[1] > y) != (c[1] > y))
        for s, e in zip(xs[::2], xs[1::2]):
            i0, i1 = max(0, math.ceil((s - X0) / R - .5)), min(W - 1, int((e - X0) / R - .5))
            if i1 >= i0:
                g[j * W + i0:j * W + i1 + 1] = b"\x01" * (i1 - i0 + 1)


def seg(g, a, c, w):
    r = w / 2
    dx, dy = c[0] - a[0], c[1] - a[1]
    d = dx * dx + dy * dy
    for j in range(max(0, int((min(a[1], c[1]) - r - Y0) / R) - 1), min(H, int((max(a[1], c[1]) + r - Y0) / R) + 2)):
        for i in range(max(0, int((min(a[0], c[0]) - r - X0) / R) - 1), min(W, int((max(a[0], c[0]) + r - X0) / R) + 2)):
            x, y = X0 + (i + .5) * R, Y0 + (j + .5) * R
            t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / d)) if d else 0
            if math.hypot(x - a[0] - t * dx, y - a[1] - t * dy) <= r:
                g[j * W + i] = 1


def distances(g):
    """Chamfer distance (mm) from each copper cell to the nearest non-copper cell."""
    D = [1e9 if v else 0.0 for v in g]
    r2 = R * math.sqrt(2)
    for order, nb in ((range(W * H), ((-1, R), (-W, R), (-W - 1, r2), (-W + 1, r2))),
                      (range(W * H - 1, -1, -1), ((1, R), (W, R), (W + 1, r2), (W - 1, r2)))):
        for i in order:
            v = D[i]
            if v:
                for o, c in nb:
                    j = i + o
                    if 0 <= j < W * H and D[j] + c < v:
                        v = D[j] + c
                D[i] = v
    return D


pads = {}
for f in b.GetFootprints():
    for p in f.Pads():
        pads.setdefault(f"{f.GetReference()}.{p.GetNumber()}", []).append(p)

cache = {}


def build(net):
    if net in cache:
        return cache[net]
    G = [bytearray(W * H), bytearray(W * H)]
    for z in b.Zones():
        if z.GetNetname() == net and not z.GetIsRuleArea():
            for k, l in enumerate(L):
                if z.IsOnLayer(l):
                    for s in outlines(z.GetFilledPolysList(l)):
                        fill(G[k], s)
    vias, links = [], {}
    for t in b.GetTracks():
        if t.GetNetname() != net:
            continue
        if t.GetClass() == "PCB_VIA":
            p = pt(t.GetPosition())
            vias.append(p)
            for k in (0, 1):
                seg(G[k], p, p, m(t.GetWidth(pcbnew.F_Cu)))
        else:
            seg(G[L.index(t.GetLayer())], pt(t.GetStart()), pt(t.GetEnd()), m(t.GetWidth()))
    for ps in pads.values():
        for d in ps:
            if d.GetNetname() != net:
                continue
            for k, l in enumerate(L):
                if d.IsOnLayer(l):
                    poly = pcbnew.SHAPE_POLY_SET()
                    d.TransformShapeToPolygon(poly, l, 0, 5000, pcbnew.ERROR_INSIDE)
                    for s in outlines(poly):
                        fill(G[k], s)

    def cell(p):
        return int((p[1] - Y0) / R) * W + int((p[0] - X0) / R)

    for p in vias:
        if any(q != p and math.dist(p, q) <= PAIR for q in vias):
            links[cell(p)] = True
    for ps in pads.values():
        for d in ps:
            if d.GetNetname() == net and d.HasHole():
                c = pt(d.GetPosition())
                rr = m(d.GetDrillSize().x) / 2 + 0.2  # the plated barrel and annulus
                for a in range(8):
                    links[cell((c[0] + rr * math.cos(a * math.pi / 4), c[1] + rr * math.sin(a * math.pi / 4)))] = True
    cache[net] = G, [distances(g) for g in G], links, cell
    return cache[net]


def widest(net, a, z):
    G, D, links, cell = build(net)
    ends = [pt(pads[a][0].GetPosition()), pt(pads[z][0].GetPosition())]

    def width(k, i):
        x, y = X0 + (i % W + .5) * R, Y0 + (i // W + .5) * R
        if any((x - e[0]) ** 2 + (y - e[1]) ** 2 < END * END for e in ends):
            return 99.0
        return 2 * D[k][i]

    start = [(k, cell(ends[0])) for k, l in enumerate(L) if pads[a][0].IsOnLayer(l)]
    goal = {(k, cell(ends[1])) for k, l in enumerate(L) if pads[z][0].IsOnLayer(l)}
    best = {s: 99.0 for s in start}
    q = [(-99.0, s) for s in start]
    while q:
        w, n = heapq.heappop(q)
        w = -w
        if n in goal:
            return w
        if w < best[n]:
            continue
        k, i = n
        nbs = [(k, i + o) for o in (1, -1, W, -W, W + 1, W - 1, -W + 1, -W - 1) if 0 <= i + o < W * H and G[k][i + o]]
        if i in links and G[1 - k][i]:
            nbs.append((1 - k, i))
        for nb in nbs:
            v = min(w, width(*nb))
            if v > best.get(nb, -1):
                best[nb] = v
                heapq.heappush(q, (-v, nb))
    return 0.0


bad = 0
for net, a, z, need in CHECKS:
    w = widest(net, a, z)
    ok = w >= need - 2 * R
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {net:10s} {a:5s} -> {z:5s} narrowest {'>= pad only' if w > 90 else f'{w:.2f} mm'} (need {need})")

# pour fragments: each must touch a via or through-hole pad of its net
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    anchors = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == z.GetNetname()]
    anchors += [p.GetPosition() for ps in pads.values() for p in ps if p.GetNetname() == z.GetNetname() and p.HasHole()]
    for l in L:
        if not z.IsOnLayer(l):
            continue
        ps = z.GetFilledPolysList(l)
        floating = 0
        for i in range(ps.OutlineCount()):
            one = pcbnew.SHAPE_POLY_SET()
            one.AddOutline(ps.Outline(i))
            floating += not any(one.Collide(p, pcbnew.FromMM(0.4)) for p in anchors)
        ok = floating == 0 and ps.OutlineCount() > 0
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} pour {z.GetNetname()} {b.GetLayerName(l)}: {ps.OutlineCount()} piece(s), {floating} unconnected")

near = []
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        v = pt(t.GetPosition())
        for name, ps in pads.items():
            for p in ps:
                if not p.HasHole():
                    r = p.GetBoundingBox()
                    d = math.hypot(max(m(r.GetLeft()) - v[0], 0, v[0] - m(r.GetRight())),
                                   max(m(r.GetTop()) - v[1], 0, v[1] - m(r.GetBottom())))
                    if d < 0.3:
                        near.append((name, v))
bad += bool(near)
print(f"{'FAIL' if near else 'ok  '} vias touching SMD pads: {near[:8] if near else 0}")
thin = [(t.GetNetname(), pt(t.GetStart())) for t in b.GetTracks()
        if t.GetClass() != "PCB_VIA" and t.GetNetname() in ("GND", "+5V") and m(t.GetWidth()) < 0.399]
bad += bool(thin)
print(f"{'FAIL' if thin else 'ok  '} GND/+5V segments under 0.4 mm: {len(thin)}")

# The reader antenna lies right of x = 18 mm (board-local). Report ground copper (both layers projected, so this
# errs on the large side) that closes a ring round board area there.
G = [bytearray(W * H) for _ in (0, 1)]
g0, g1 = build("GND")[0]
both = bytearray(x | y for x, y in zip(g0, g1))
seen = bytearray(W * H)
rings = []
for start in range(W * H):
    if both[start] or seen[start]:
        continue
    stack, cells_, open_ = [start], [], False
    seen[start] = 1
    while stack:
        i = stack.pop()
        cells_.append(i)
        x, y = i % W, i // W
        if x in (0, W - 1) or y in (0, H - 1):
            open_ = True
        for j in (i - 1 if x else -1, i + 1 if x < W - 1 else -1, i - W, i + W):
            if 0 <= j < W * H and not seen[j] and not both[j]:
                seen[j] = 1
                stack.append(j)
    if not open_:
        area = sum(1 for i in cells_ if (i % W) * R > 18.0) * R * R
        if area > 3:
            rings.append(round(area, 1))
print("info: antenna-area mm2 enclosed by ground copper:", sorted(rings, reverse=True)[:10] or "none above 3 mm2")
sys.exit(1 if bad else 0)
