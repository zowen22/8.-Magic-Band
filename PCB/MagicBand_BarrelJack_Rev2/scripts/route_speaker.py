"""Routes only the speaker-circuit connections (grid A*, two layers); existing copper is never moved.
Run with KiCad's python after add_speaker_pcb.py, then refill zones (kicad-cli pcb drc --refill-zones --save-board)."""
import heapq
import math
import pathlib
import pcbnew
from speaker_parts import PARTS, TOP

BOARD = str(pathlib.Path(__file__).resolve().parent.parent / "MagicBand_BarrelJack.kicad_pcb")
STEP, CLEAR, EDGE = 0.125, 0.2, 0.5
VIA, DRILL = 0.6, 0.3
NX, NY = int(37 / STEP) + 1, int((25 - TOP) / STEP) + 1
F, Bk = 0, 1
m, MM = pcbnew.ToMM, pcbnew.FromMM

b = pcbnew.LoadBoard(BOARD)

# copper and keepouts as rectangles (x0,y0,x1,y1) or segments (x1,y1,x2,y2,radius)
shapes = []   # (kind, geometry, layers, net)
holes = []    # (x, y, radius) of every drilled hole
smd = []      # rectangles of all SMD pads: no vias inside them
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        r = (m(bb.GetLeft()), m(bb.GetTop()), m(bb.GetRight()), m(bb.GetBottom()))
        th = p.HasHole()
        npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
        shapes.append(("rect", r, (F, Bk) if th else (F,), None if npth else p.GetNetname()))
        if th:
            d = p.GetDrillSize()
            holes.append((m(p.GetPosition().x), m(p.GetPosition().y), max(m(d.x), m(d.y)) / 2))
        else:
            smd.append(r)
for t in b.GetTracks():
    s, e = t.GetStart(), t.GetEnd()
    if t.GetClass() == "PCB_VIA":
        x, y = m(s.x), m(s.y)
        shapes.append(("seg", (x, y, x, y, m(t.GetWidth(pcbnew.F_Cu)) / 2), (F, Bk), t.GetNetname()))
        holes.append((x, y, m(t.GetDrillValue()) / 2))
    else:
        lay = (F,) if t.GetLayer() == pcbnew.F_Cu else (Bk,)
        shapes.append(("seg", (m(s.x), m(s.y), m(e.x), m(e.y), m(t.GetWidth()) / 2), lay, t.GetNetname()))
for z in b.Zones():
    if z.GetIsRuleArea():
        bb = z.GetBoundingBox()
        shapes.append(("rect", (m(bb.GetLeft()), m(bb.GetTop()), m(bb.GetRight()), m(bb.GetBottom())), (F, Bk), None))


def xy(i, j):
    return i * STEP, TOP + j * STEP


def cells(x0, y0, x1, y1):
    for i in range(max(0, math.ceil(x0 / STEP - 1e-6)), min(NX - 1, math.floor(x1 / STEP + 1e-6)) + 1):
        for j in range(max(0, math.ceil((y0 - TOP) / STEP - 1e-6)), min(NY - 1, math.floor((y1 - TOP) / STEP + 1e-6)) + 1):
            yield i, j


def dist(kind, g, x, y):
    if kind == "rect":
        return math.hypot(max(g[0] - x, 0, x - g[2]), max(g[1] - y, 0, y - g[3]))
    x1, y1, x2, y2, r = g
    dx, dy = x2 - x1, y2 - y1
    t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy))) if dx or dy else 0
    return math.hypot(x - x1 - t * dx, y - y1 - t * dy) - r


def bbox(kind, g, grow):
    if kind == "rect":
        return g[0] - grow, g[1] - grow, g[2] + grow, g[3] + grow
    grow += g[4]
    return min(g[0], g[2]) - grow, min(g[1], g[3]) - grow, max(g[0], g[2]) + grow, max(g[1], g[3]) + grow


def blocked_map(net, radius):
    """Cells where copper of this radius, on this net, may not be centred."""
    grid = [bytearray(NX * NY), bytearray(NX * NY)]
    lim = EDGE + radius
    for i in range(NX):
        for j in range(NY):
            x, y = xy(i, j)
            if x < lim or x > 37 - lim or y < TOP + lim or y > 25 - lim:
                grid[F][i * NY + j] = grid[Bk][i * NY + j] = 1
    for kind, g, layers, n in shapes:
        if n == net and n is not None:
            continue
        need = radius + (CLEAR if n is not None else 0.25)   # 0.25: hole clearance for unplated pegs
        for i, j in cells(*bbox(kind, g, need)):
            x, y = xy(i, j)
            if dist(kind, g, x, y) < need - 0.002:
                for lay in layers:
                    grid[lay][i * NY + j] = 1
    return grid


def via_map(net):
    grid = blocked_map(net, VIA / 2)
    bad = bytearray(a | c for a, c in zip(*grid))
    for r in smd:
        for i, j in cells(*bbox("rect", r, VIA / 2)):
            if dist("rect", r, *xy(i, j)) < VIA / 2:
                bad[i * NY + j] = 1
    for hx, hy, hr in holes:
        need = hr + DRILL / 2 + 0.25
        for i, j in cells(hx - need, hy - need, hx + need, hy + need):
            x, y = xy(i, j)
            if math.hypot(x - hx, y - hy) < need:
                bad[i * NY + j] = 1
    return bad


def search(net, width, starts, goals, to_via=False):
    """starts/goals are sets of (layer, i, j). to_via: stop at the first legal via position."""
    grid, vias = blocked_map(net, width / 2), via_map(net)
    goal_pts = [(i, j) for _, i, j in goals]
    gi = (min(p[0] for p in goal_pts), max(p[0] for p in goal_pts)) if goals else None
    gj = (min(p[1] for p in goal_pts), max(p[1] for p in goal_pts)) if goals else None

    def h(i, j):
        if to_via:
            return 0
        dx, dy = max(gi[0] - i, 0, i - gi[1]), max(gj[0] - j, 0, j - gj[1])
        return max(dx, dy) + 0.414 * min(dx, dy)

    best = {s: 0 for s in starts}
    prev = {}
    q = [(h(i, j), 0, (lay, i, j)) for lay, i, j in starts]
    heapq.heapify(q)
    while q:
        _, cost, node = heapq.heappop(q)
        if cost > best[node]:
            continue
        lay, i, j = node
        if (to_via and not vias[i * NY + j]) or node in goals:
            path = [node]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return path[::-1]
        moves = [(lay, i + di, j + dj, c) for di, dj, c in
                 ((1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414))]
        if not to_via and not vias[i * NY + j]:
            moves.append((1 - lay, i, j, 12))
        for nl, ni, nj, c in moves:
            if not (0 <= ni < NX and 0 <= nj < NY) or grid[nl][ni * NY + nj]:
                continue
            nxt = (nl, ni, nj)
            nc = cost + c + (0.02 if nxt[0] == Bk else 0)
            if nc < best.get(nxt, 1e18):
                best[nxt] = nc
                prev[nxt] = node
                heapq.heappush(q, (nc + h(ni, nj), nc, nxt))
    return None


new_items = []


def add_track(a, c, width, layer, net):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(MM(a[0]), MM(a[1])))
    t.SetEnd(pcbnew.VECTOR2I(MM(c[0]), MM(c[1])))
    t.SetWidth(MM(width))
    t.SetLayer(pcbnew.F_Cu if layer == F else pcbnew.B_Cu)
    t.SetNet(b.FindNet(net))
    b.Add(t)
    shapes.append(("seg", (*a, *c, width / 2), (layer,), net))


def add_via(p, net):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(MM(p[0]), MM(p[1])))
    v.SetWidth(MM(VIA))
    v.SetDrill(MM(DRILL))
    v.SetNet(b.FindNet(net))
    b.Add(v)
    shapes.append(("seg", (*p, *p, VIA / 2), (F, Bk), net))
    holes.append((*p, DRILL / 2))


def lay_path(path, width, net):
    start = 0
    for k in range(1, len(path)):
        a, c = path[k - 1], path[k]
        end = k == len(path) - 1
        turn = not end and (path[k + 1][0] - c[0], path[k + 1][1] - c[1], path[k + 1][2] - c[2]) != (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        if a[0] != c[0]:
            add_via(xy(a[1], a[2]), net)
            start = k
        elif end or turn:
            add_track(xy(*path[start][1:]), xy(*c[1:]), width, c[0], net)
            start = k


def pad(ref, num):
    """All pads with this number on a footprint."""
    return [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num]


def pad_cells(ref, num):
    out = set()
    for p in pad(ref, num):
        bb = p.GetBoundingBox()
        cx, cy = m(p.GetPosition().x), m(p.GetPosition().y)
        # end points near the pad's centre line, so tracks land squarely
        hw, hh = max(0.001, m(bb.GetWidth()) / 2 - 0.15), max(0.001, m(bb.GetHeight()) / 2 - 0.15)
        layers = (F, Bk) if p.HasHole() else (F,)
        out |= {(lay, i, j) for lay in layers for i, j in cells(cx - hw, cy - hh, cx + hw, cy + hh)}
    assert out, (ref, num)
    return out


def net_cells(net):
    """Cells on the centre line of copper already on a net."""
    out = set()
    for kind, g, layers, n in shapes:
        if n == net and kind == "seg":
            for i, j in cells(*bbox(kind, g, 0)):
                if dist(kind, g, *xy(i, j)) < -g[4] + 0.07:
                    out |= {(lay, i, j) for lay in layers}
    return out


# (net, width, from, to) ; to=None means "any copper already on the net"; net GND means drop a via
JOBS = [
    ("USB_DM", 0.2, ("J14", "A7"), ("J14", "B7")),
    ("USB_DP", 0.2, ("J14", "A6"), ("J14", "B6")),
    ("USB_DM", 0.2, ("U3", "4"), None),
    ("USB_DP", 0.2, ("U3", "5"), None),
    ("CC1", 0.2, ("J14", "A5"), ("R6", "1")),
    ("CC2", 0.2, ("J14", "B5"), ("R7", "1")),
    ("VBUS", 0.4, ("J14", "A4"), ("J14", "A9")),
    ("VBUS", 0.4, ("D3", "2"), None),
    ("FL_CS", 0.2, ("U3", "1"), ("U4", "1")),
    ("FL_DAT", 0.2, ("U3", "2"), ("U4", "2")),
    ("FL_DAT", 0.2, ("U4", "5"), None),
    ("FL_CLK", 0.2, ("U3", "3"), ("U4", "6")),
    ("SPK_P", 0.5, ("U3", "13"), ("J13", "1")),
    ("SPK_N", 0.5, ("U3", "14"), ("J13", "2")),
    ("SPK_P", 0.5, ("J15", "1"), None),
    ("SPK_N", 0.5, ("J15", "2"), None),
    ("SND_VCC", 0.5, ("U3", "11"), ("C11", "1")),
    ("SND_VCC", 0.5, ("C10", "1"), None),
    ("SND_VCC", 0.5, ("D3", "1"), None),
    ("SND_VCC", 0.5, ("D2", "1"), None),
    ("SND_3V3", 0.4, ("U3", "10"), ("C12", "1")),
    ("SND_3V3", 0.4, ("C13", "1"), ("U4", "8")),
    ("SND_3V3", 0.3, ("U4", "7"), None),
    ("SND_3V3", 0.3, ("U4", "3"), None),
    ("SND_3V3", 0.4, ("C13", "1"), ("C12", "1")),
    ("SND_RX", 0.2, ("U3", "6"), ("R4", "2")),
    ("SND_RX", 0.2, ("R5", "1"), None),
    ("TXD", 0.2, ("R4", "1"), None),
    ("+5V", 0.5, ("D2", "2"), None),
]
JOBS += [("GND", 0.3, (ref, n), None) for ref, p in PARTS.items() for n, net in p[5].items()
         if net == "GND" and not any(x.HasHole() for x in pad(ref, n))]


def run(order):
    for job in order:
        net, width, a, z = job
        starts = pad_cells(*a)
        if net == "GND":
            path = search(net, width, starts, set(), to_via=True)
        else:
            goals = pad_cells(*z) if z else net_cells(net) - starts
            path = search(net, width, starts, goals)
        if path is None:
            return job
        if len(path) > 1:
            lay_path(path, width, net)
        if net == "GND":
            add_via(xy(path[-1][1], path[-1][2]), net)
    return None


base_shapes, base_holes = list(shapes), list(holes)
order = list(JOBS)
for attempt in range(40):
    shapes[:] = base_shapes
    holes[:] = base_holes
    for t in new_items:
        b.Remove(t)
    before = {t.m_Uuid.AsString() for t in b.GetTracks()}
    failed = run(order)
    new_items = [t for t in b.GetTracks() if t.m_Uuid.AsString() not in before]
    print("attempt", attempt, "failed:", failed, flush=True)
    if failed is None:
        pcbnew.SaveBoard(BOARD, b)
        break
    order.remove(failed)
    order.insert(0, failed)
else:
    raise SystemExit("no complete routing found")
