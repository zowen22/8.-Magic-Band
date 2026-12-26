"""Routes what design.py did not lay by hand (data lines and pad-to-rail stubs): a two-layer grid router with
rip-up and reroute. Run with KiCad's python on a freshly built board (build_pcb.py); existing copper is kept."""
import heapq
import math
import pathlib
import random

import pcbnew

HERE = pathlib.Path(__file__).resolve().parent.parent
PCB = HERE / "MagicBand_LEDRing.kicad_pcb"
STEP, W, CLEAR, VIA, DRILL = 0.1, 0.2, 0.15, 0.5, 0.3
WIDTH = 0.188       # drawn width: absorbs the grid's rounding on diagonals (spacing stays at least 0.15)
m, MM = pcbnew.ToMM, pcbnew.FromMM
X0, Y0, NX, NY = 108.5, 58.5, 831, 831
N = NX * NY
pro = PCB.with_suffix(".kicad_pro").read_text()
b = pcbnew.LoadBoard(str(PCB))
rnd = random.Random(1)

# ---- shapes on the board: (kind, geometry, net or None, layers) ----
shapes = []
for f in b.GetFootprints():
    for p in f.Pads():
        pos = (m(p.GetPosition().x), m(p.GetPosition().y))
        if p.HasHole():
            npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
            r = m(p.GetSize().x) / 2 + (0.05 if npth else 0)     # NPTH: hole clearance is 0.2
            shapes.append(("circle", (pos, r), None if npth else p.GetNetname(), (0, 1)))
        else:
            ang = math.radians(p.GetOrientation().AsDegrees())
            shapes.append(("rect", (pos, m(p.GetSize().x) / 2, m(p.GetSize().y) / 2, math.cos(ang), math.sin(ang)),
                           p.GetNetname(), (0,)))
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        shapes.append(("circle", ((m(t.GetPosition().x), m(t.GetPosition().y)), VIA / 2), t.GetNetname(), (0, 1)))
    else:
        a, c = t.GetStart(), t.GetEnd()
        shapes.append(("seg", ((m(a.x), m(a.y)), (m(c.x), m(c.y)), m(t.GetWidth()) / 2), t.GetNetname(),
                       (0,) if t.GetLayer() == pcbnew.F_Cu else (1,)))
edges = []
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        a, c = d.GetStart(), d.GetEnd()
        edges.append(("seg", ((m(a.x), m(a.y)), (m(c.x), m(c.y)), 0.0), None, (0, 1)))


def dist(kind, g, x, y):
    if kind == "circle":
        return math.hypot(x - g[0][0], y - g[0][1]) - g[1]
    if kind == "rect":
        (cx, cy), hw, hh, co, si = g
        dx, dy = x - cx, y - cy
        lx, ly = dx * co - dy * si, dx * si + dy * co      # KiCad angles are counter-clockwise with y down
        return math.hypot(max(abs(lx) - hw, 0), max(abs(ly) - hh, 0))
    (ax, ay), (cx, cy), r = g
    dx, dy = cx - ax, cy - ay
    d2 = dx * dx + dy * dy
    s = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / d2)) if d2 else 0.0
    return math.hypot(x - ax - s * dx, y - ay - s * dy) - r


def bbox(kind, g):
    if kind == "circle":
        return g[0][0] - g[1], g[0][1] - g[1], g[0][0] + g[1], g[0][1] + g[1]
    if kind == "rect":
        r = math.hypot(g[1], g[2])
        return g[0][0] - r, g[0][1] - r, g[0][0] + r, g[0][1] + r
    r = g[2]
    return min(g[0][0], g[1][0]) - r, min(g[0][1], g[1][1]) - r, max(g[0][0], g[1][0]) + r, max(g[0][1], g[1][1]) + r


def cells(kind, g, grow):
    x0, y0, x1, y1 = bbox(kind, g)
    for j in range(max(0, math.ceil((y0 - grow - Y0) / STEP)), min(NY - 1, int((y1 + grow - Y0) / STEP)) + 1):
        for i in range(max(0, math.ceil((x0 - grow - X0) / STEP)), min(NX - 1, int((x1 + grow - X0) / STEP)) + 1):
            if dist(kind, g, X0 + i * STEP, Y0 + j * STEP) < grow - 1e-4:
                yield j * NX + i


def xy(k):
    return X0 + (k % NX) * STEP, Y0 + (k // NX) * STEP


codes = {}
code = lambda n: codes.setdefault(n, len(codes) + 1)
own = [[0] * N, [0] * N]    # track centre: 0 free, net code: only that net, -1 nobody
vown = [0] * N              # via centre
smd = bytearray(N)          # no via on or beside any surface pad, whatever its net


def mark(arr, k, c):
    if arr[k] == 0:
        arr[k] = c
    elif arr[k] != c:
        arr[k] = -1


for kind, g, netname, layers in shapes:
    c = code(netname) if netname else -1
    for l in layers:
        for k in cells(kind, g, W / 2 + CLEAR):
            mark(own[l], k, c)
    for k in cells(kind, g, VIA / 2 + CLEAR):
        mark(vown, k, c)
    if kind == "rect":
        for k in cells(kind, g, VIA / 2 + 0.05):
            smd[k] = 1
    if kind == "circle":
        for k in cells(kind, g, DRILL / 2 + 0.25):
            smd[k] = 1
for kind, g, _, _ in edges:
    for k in cells(kind, g, 0.3 + W / 2):
        own[0][k] = own[1][k] = -1
    for k in cells(kind, g, 0.3 + VIA / 2):
        vown[k] = -1


# ---- connections ----
def touches(a, c):
    """Do two shapes of one net touch? Good enough for this board's existing copper."""
    ka, ga, _, la = a
    kc, gc, _, lc = c
    if not set(la) & set(lc):
        return False
    for k1, g1, k2, g2 in ((ka, ga, kc, gc), (kc, gc, ka, ga)):
        pts = [g1[0], g1[1]] if k1 == "seg" else [g1[0]]
        r1 = g1[2] if k1 == "seg" else (g1[1] if k1 == "circle" else 0)
        if any(dist(k2, g2, *p) < r1 + 0.001 for p in pts):
            return True
    return False


nets = {}
for s in shapes:
    if s[2] and not s[2].startswith("unconnected"):
        nets.setdefault(s[2], []).append(s)
jobs = []       # (net name, source cells {(layer, k)}, goal cells)
for name, group in nets.items():
    boxes = [bbox(s[0], s[1]) for s in group]
    parent = list(range(len(group)))

    def top(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(group)):
        bi = boxes[i]
        for j in range(i):
            bj = boxes[j]
            if bi[0] <= bj[2] and bj[0] <= bi[2] and bi[1] <= bj[3] and bj[1] <= bi[3] and touches(group[i], group[j]):
                parent[top(i)] = top(j)
    clusters = {}
    for i, s in enumerate(group):
        clusters.setdefault(top(i), []).append(s)
    if len(clusters) < 2:
        continue

    def states(cl):
        out = set()
        for kind, g, _, layers in cl:
            if kind == "rect":
                pts = list(cells(kind, g, 0.001)) or [round((g[0][1] - Y0) / STEP) * NX + round((g[0][0] - X0) / STEP)]
            elif kind == "circle":
                pts = list(cells(kind, (g[0], max(g[1] - 0.15, 0.08)), 0.001))
            else:
                pts = list(cells(kind, (g[0], g[1], 0.0), min(g[2] * 0.6, 0.12) + 0.01))
            out |= {(l, k) for l in layers for k in pts}
        return out

    # the biggest cluster (rails, or the plug side) is the root; every other one is routed to it
    ordered = sorted(clusters.values(), key=len, reverse=True)
    goals = states(ordered[0])
    for cl in ordered[1:]:
        jobs.append((name, states(cl), goals))
print(len(jobs), "connections to route")

VIA_R = int(round((VIA / 2 + W / 2 + CLEAR) / STEP))


def disc(r):
    n = int(r / STEP) + 1
    return [dj * NX + di for dj in range(-n, n + 1) for di in range(-n, n + 1) if math.hypot(di, dj) * STEP < r - 1e-4]


TT, TV, VV = disc(W + CLEAR), disc(W / 2 + VIA / 2 + CLEAR), disc(VIA + CLEAR)
use = [[0] * N, [0] * N]       # routed copper: how many connections forbid a track centre here
vuse = [0] * N                 # ... a via centre
hist = [[0.0] * N, [0.0] * N]


def footprint(path):
    """Cells this route denies to other nets: (track cells per layer, via cells)."""
    t0, t1, vv = set(), set(), set()
    prev = None
    for l, k in path:
        (t0 if l == 0 else t1).update(k + o for o in TT)
        vv.update(k + o for o in TV)
        if prev is not None and prev[0] != l:
            t0.update(k + o for o in TV)
            t1.update(k + o for o in TV)
            vv.update(k + o for o in VV)
        prev = (l, k)
    return t0, t1, vv


def apply(fp, s):
    for k in fp[0]:
        use[0][k] += s
    for k in fp[1]:
        use[1][k] += s
    for k in fp[2]:
        vuse[k] += s


MOVES = [(1, 1.0), (-1, 1.0), (NX, 1.0), (-NX, 1.0), (NX + 1, 1.414), (NX - 1, 1.414), (-NX + 1, 1.414), (-NX - 1, 1.414)]


def search(c, sources, goals, pres, mine):
    """A* from sources to goals; mine = cells already denied by the same net (not counted against it)."""
    gx = [k % NX for _, k in goals]
    gy = [k // NX for _, k in goals]
    big = len(goals) > 4000
    if big:                                          # rails: heuristic from a coarse set of goal points
        gp = list({(x // 8, y // 8) for x, y in zip(gx, gy)})

        def h(i, j):
            return 0.0
    else:
        x0, x1, y0, y1 = min(gx), max(gx), min(gy), max(gy)

        def h(i, j):
            dx = x0 - i if i < x0 else (i - x1 if i > x1 else 0)
            dy = y0 - j if j < y0 else (j - y1 if j > y1 else 0)
            return max(dx, dy) + 0.414 * min(dx, dy)
    best, prev, q = {}, {}, []
    for l, k in sources:
        if own[l][k] in (0, c):
            best[l, k] = 0.0
            heapq.heappush(q, (h(k % NX, k // NX), 0.0, l, k))
    while q:
        _, cost, l, k = heapq.heappop(q)
        if cost > best[l, k]:
            continue
        if (l, k) in goals:
            path = [(l, k)]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return path[::-1]
        nxt = []
        for d, step in MOVES:
            n = k + d
            if own[l][n] not in (0, c):
                continue
            over = use[l][n] - (n in mine[l])
            step *= (1.05 if l else 1.0) * (1 + hist[l][n]) * (1 + pres * over)
            nxt.append((l, n, step))
        if vown[k] in (0, c) and not smd[k]:
            over = vuse[k] - (k in mine[2])
            nxt.append((1 - l, k, 8.0 * (1 + hist[0][k] + hist[1][k]) * (1 + pres * over)))
        for l2, n, step in nxt:
            nc = cost + step
            if nc < best.get((l2, n), 1e18):
                best[l2, n] = nc
                prev[l2, n] = (l, k)
                heapq.heappush(q, (nc + h(n % NX, n // NX), nc, l2, n))
    return None


# A power stub may share copper only with stubs that start close by: two long stubs crossing would tie different
# rails or distant taps together and close a loop around the antenna.
starts = [xy(min(src)[1]) for _, src, _ in jobs]
kin = lambda i, j: jobs[i][0] == jobs[j][0] and (jobs[i][0] not in ("+5V", "GND") or math.dist(starts[i], starts[j]) < 5)
routes, fps = [None] * len(jobs), [None] * len(jobs)
todo = list(range(len(jobs)))
pres = 0.5
for it in range(60):
    for j in todo:
        name, src, goals = jobs[j]
        if fps[j]:
            apply(fps[j], -1)
            fps[j] = None
        mine = [set(), set(), set()]
        for i, other in enumerate(jobs):
            if i != j and other[0] == name and fps[i] and name not in ("+5V", "GND"):  # signals only
                for n_ in range(3):
                    mine[n_] |= fps[i][n_]
        path = search(code(name), src, goals, pres, mine)
        if path is None:
            for label, st in (("source", src), ("goal", goals if len(goals) < 2000 else set())):
                seen = {x for x in st if own[x[0]][x[1]] in (0, code(name))}
                stack = list(seen)
                while stack and len(seen) < 100000:
                    l, k = stack.pop()
                    nxt = [(l, k + d) for d, _ in MOVES if own[l][k + d] in (0, code(name))]
                    if vown[k] in (0, code(name)) and not smd[k]:
                        nxt.append((1 - l, k))
                    for n_ in nxt:
                        if n_ not in seen:
                            seen.add(n_)
                            stack.append(n_)
                pts = [xy(k) for _, k in seen] or [(0, 0)]
                print(label, "cells", len(st), "reachable", len(seen), "x", min(p[0] for p in pts), max(p[0] for p in pts),
                      "y", min(p[1] for p in pts), max(p[1] for p in pts))
            raise SystemExit(f"no path for {name} from {xy(next(iter(src))[1])}")
        routes[j], fps[j] = path, footprint(path)
        apply(fps[j], 1)
    # a connection conflicts if its path lies in cells another net's route denies
    bad = []
    for j, path in enumerate(routes):
        name = jobs[j][0]
        apply(fps[j], -1)
        cnt = {}
        for i, other in enumerate(jobs):
            if i != j and kin(i, j):
                for n_ in range(3):
                    for k in fps[i][n_]:
                        cnt[n_, k] = cnt.get((n_, k), 0) + 1
        conflict = [(l, k) for l, k in path if use[l][k] - cnt.get((l, k), 0) > 0]
        conflict += [(l, k) for (l0, k0), (l, k) in zip(path, path[1:]) if l0 != l and vuse[k] - cnt.get((2, k), 0) > 0]
        apply(fps[j], 1)
        if conflict:
            bad.append(j)
            for l, k in conflict:
                for o in (0, 1, -1, NX, -NX):
                    hist[l][k + o] += 0.3
    print("iteration", it, "conflicting:", len(bad), sorted({jobs[j][0] for j in bad})[:12], flush=True)
    if not bad:
        break
    todo = bad[:]
    rnd.shuffle(todo)
    pres = min(pres * 1.6, 200)
else:
    for j in bad:
        print("unresolved", jobs[j][0], xy(routes[j][0][1]), xy(routes[j][-1][1]))


# ---- write tracks ----
def V(p):
    return pcbnew.VECTOR2I(MM(round(p[0], 4)), MM(round(p[1], 4)))


netinfo = {p.GetNetname(): p.GetNet() for f in b.GetFootprints() for p in f.Pads()}
vias_done = set()
for (name, _, _), path in zip(jobs, routes):
    start = 0
    for i in range(1, len(path)):
        (l0, k0), (l1, k1) = path[i - 1], path[i]
        if l0 != l1:
            if k0 not in vias_done:
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(V(xy(k0)))
                v.SetWidth(MM(VIA))
                v.SetDrill(MM(DRILL))
                v.SetNet(netinfo[name])
                b.Add(v)
                vias_done.add(k0)
            start = i
            continue
        last = i == len(path) - 1
        if last or path[i + 1][0] != l1 or path[i + 1][1] - k1 != k1 - k0:
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(V(xy(path[start][1])))
            t.SetEnd(V(xy(k1)))
            t.SetWidth(MM(WIDTH))
            t.SetLayer(pcbnew.F_Cu if l1 == 0 else pcbnew.B_Cu)
            t.SetNet(netinfo[name])
            b.Add(t)
            start = i
pcbnew.SaveBoard(str(PCB), b)
PCB.with_suffix(".kicad_pro").write_text(pro, newline="\n")
print("saved,", len(vias_done), "vias added")
