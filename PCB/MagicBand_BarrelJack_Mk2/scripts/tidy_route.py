"""Straightens the grid router's tracks: replaces staircases and small jogs with one straight run plus one
45-degree run wherever that keeps the router's clearances. Ends at pads, vias and branches stay put; widths,
layers and nets are unchanged. Run with KiCad's python after route_board.py, then refill zones with
`kicad-cli pcb drc --refill-zones --save-board` and check with check_power.py."""
import math
import pathlib
import sys
import pcbnew

BOARD = sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path(__file__).resolve().parent.parent / "MagicBand_BarrelJack.kicad_pcb")
CLEAR, EDGE, NPTH = 0.212, 0.5, 0.53
m, MM = pcbnew.ToMM, pcbnew.FromMM

b = pcbnew.LoadBoard(BOARD)
key = lambda v: (v.x, v.y)
pt = lambda k: (m(k[0]), m(k[1]))
segs, vias = {}, []
for i, t in enumerate(list(b.GetTracks())):
    if t.GetClass() == "PCB_VIA":
        vias.append((pt(key(t.GetPosition())), m(t.GetWidth(pcbnew.F_Cu)) / 2, t.GetNetname(), key(t.GetPosition())))
    else:
        segs[i] = (key(t.GetStart()), key(t.GetEnd()), m(t.GetWidth()), t.GetLayer(), t.GetNetname(), t)
pads = []
for f in b.GetFootprints():
    for p in f.Pads():
        r = p.GetBoundingBox()
        pads.append(((m(r.GetLeft()), m(r.GetTop()), m(r.GetRight()), m(r.GetBottom())), p.GetNetname(),
                     p.HasHole(), p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH, f.GetReference(), p))
keepouts = []
for z in b.Zones():
    if z.GetIsRuleArea():
        r = z.GetBoundingBox()
        keepouts.append((m(r.GetLeft()), m(r.GetTop()), m(r.GetRight()), m(r.GetBottom())))
e = b.GetBoardEdgesBoundingBox()
X0, Y0, X1, Y1 = m(e.GetLeft()), m(e.GetTop()), m(e.GetRight()), m(e.GetBottom())


def point_seg(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    d = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / d)) if d else 0.0
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def cross(a, c, d, f):
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return side(a, c, d) * side(a, c, f) < 0 and side(d, f, a) * side(d, f, c) < 0


def seg_seg(a, c, d, f):
    if cross(a, c, d, f):
        return 0.0
    return min(point_seg(a, d, f), point_seg(c, d, f), point_seg(d, a, c), point_seg(f, a, c))


def seg_rect(a, c, r):
    if any(r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3] for p in (a, c)):
        return 0.0
    q = ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]))
    return min(seg_seg(a, c, q[i], q[(i + 1) % 4]) for i in range(4))


def clear(a, c, w, layer, net):
    h = w / 2
    for p in (a, c):
        if not (X0 + EDGE + h - 0.001 <= p[0] <= X1 - EDGE - h + 0.001 and Y0 + EDGE + h - 0.001 <= p[1] <= Y1 - EDGE - h + 0.001):
            return False
    if any(seg_rect(a, c, r) < h for r in keepouts):
        return False
    for r, n, hole, npth, _, _p in pads:
        if (n != net or npth) and (hole or layer == pcbnew.F_Cu):
            if seg_rect(a, c, r) < h + (NPTH if npth else CLEAR) - 0.002:
                return False
    for p, r, n, _ in vias:
        if n != net and point_seg(p, a, c) < h + r + CLEAR - 0.002:
            return False
    for s, t, w2, l2, n2, _ in segs.values():
        if n2 != net and l2 == layer and seg_seg(a, c, pt(s), pt(t)) < h + w2 / 2 + CLEAR - 0.002:
            return False
    return True


def doglegs(a, c):
    """The two 45-degree routes between two points (internal units), as lists of points."""
    dx, dy = c[0] - a[0], c[1] - a[1]
    d = min(abs(dx), abs(dy))
    sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
    for mid in ((a[0] + sx * d, a[1] + sy * d), (c[0] - sx * d, c[1] - sy * d)):
        yield [a, c] if mid in (a, c) else [a, mid, c]


def length(path):
    return sum(math.dist(p, q) for p, q in zip(path, path[1:]))


def fixed(node, layer, net, group):
    """A node the chain may not move: not a plain corner, on a via or pad, or touched by another track."""
    if len(group.get(node, ())) != 2:
        return True
    if any(k == node for _, _, n, k in vias if n == net):
        return True
    p = pt(node)
    for r, n, hole, _, _, _p in pads:
        if n == net and (hole or layer == pcbnew.F_Cu) and r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3]:
            return True
    own = set(group[node])
    return any(i not in own and s[3] == layer and s[4] == net and point_seg(p, pt(s[0]), pt(s[1])) < s[2] / 2 and
               node not in (s[0], s[1]) for i, s in segs.items())


def holds(old, new, w, layer, net):
    """Everything of this net that touched the old sub-path mid-run still touches the new one."""
    def on(path, dist):
        return any(dist(s, t) for s, t in zip(path, path[1:]))
    o, n = [pt(k) for k in old], [pt(k) for k in new]
    tests = [lambda s, t, p=p, r=r: point_seg(p, s, t) < w / 2 + r - 0.05 for p, r, nn, _ in vias if nn == net]
    tests += [lambda s, t, r=r: seg_rect(s, t, r) < w / 2 - 0.02 for r, nn, hole, _, _, _p in pads
              if nn == net and (hole or layer == pcbnew.F_Cu)]
    tests += [lambda s, t, p=pt(k), r=x[2] / 2: point_seg(p, s, t) < w / 2 + r - 0.02 for x in segs.values()
              if x[3] == layer and x[4] == net for k in x[:2]]
    return all(on(n, d) for d in tests if on(o, d))


def chains():
    groups = {}
    for i, (a, c, w, l, n, _) in segs.items():
        g = groups.setdefault((w, l, n), {})
        g.setdefault(a, []).append(i)
        g.setdefault(c, []).append(i)
    for (w, l, n), g in groups.items():
        ends = {k for k in g if fixed(k, l, n, g)}
        used = set()
        for start in sorted(ends):
            for first in g[start]:
                if first in used:
                    continue
                nodes, ids, i, node = [start], [], first, start
                while True:
                    used.add(i)
                    ids.append(i)
                    node = segs[i][1] if segs[i][0] == node else segs[i][0]
                    nodes.append(node)
                    if node in ends:
                        break
                    i = next(j for j in g[node] if j != i)
                yield w, l, n, nodes, ids


next_id = max(segs, default=0) + 1
removed = added = 0
for _pass in range(3):
    changed = 0
    for w, layer, net, nodes, ids in list(chains()):
        if len(ids) < 2 or any(i not in segs for i in ids):
            continue
        own = {i: segs.pop(i) for i in ids}            # the chain is not an obstacle to itself
        out, i = [nodes[0]], 0
        while i < len(nodes) - 1:
            for j in range(len(nodes) - 1, i + 1, -1):
                old = length(nodes[i:j + 1])
                best = next((p for p in doglegs(nodes[i], nodes[j])
                             if len(p) - 1 < j - i and length(p) <= old + 10 and
                             all(clear(pt(s), pt(t), w, layer, net) for s, t in zip(p, p[1:])) and
                             holds(nodes[i:j + 1], p, w, layer, net)), None)
                if best:
                    out += best[1:]
                    i = j
                    break
            else:
                out.append(nodes[i + 1])
                i += 1
        if out == nodes:
            segs.update(own)
            continue
        changed += 1
        for s in own.values():
            b.Delete(s[5])
        removed += len(own)
        for s, t in zip(out, out[1:]):
            tr = pcbnew.PCB_TRACK(b)
            tr.SetStart(pcbnew.VECTOR2I(*s))
            tr.SetEnd(pcbnew.VECTOR2I(*t))
            tr.SetWidth(MM(w))
            tr.SetLayer(layer)
            tr.SetNet(b.FindNet(net))
            b.Add(tr)
            segs[next_id] = (s, t, w, layer, net, tr)
            next_id += 1
            added += 1
    if not changed:
        break
pcbnew.SaveBoard(BOARD, b)
print(f"tidied: {removed} segments replaced by {added}; {len(segs)} segments now")
