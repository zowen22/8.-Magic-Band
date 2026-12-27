"""Independent checks on the finished .kicad_pcb (reads the board, not the generator's numbers). KiCad's python."""
import json
import math
import pathlib

import pcbnew

HERE = pathlib.Path(__file__).resolve().parent.parent
b = pcbnew.LoadBoard(str(HERE / "MagicBand_LEDRing.kicad_pcb"))
G = json.load(open(HERE / "geometry.json"))
m, MM = pcbnew.ToMM, pcbnew.FromMM
XY = lambda p: (m(p.x) - 150.0, 100.0 - m(p.y))     # back to design coordinates
F = {f.GetReference(): f for f in b.GetFootprints()}
PAD = {(r, p.GetNumber()): p for r, f in F.items() for p in f.Pads() if p.GetNumber()}
net = lambda r, p: PAD[r, str(p)].GetNetname()
fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)


# ---- connector pin order (reversed cable: board 1=GND, 2=mouse, 3=outer, 4=5V), pin 1 at the left
check([net("J1", i) for i in (1, 2, 3, 4)] == ["GND", "J_MOUSE", "J_OUTER", "+5V"], "J1 pin order")
check(XY(PAD["J1", "1"].GetPosition())[0] < XY(PAD["J1", "4"].GetPosition())[0], "J1 pin 1 side")
for holes_pin, plug_pin in ((1, 4), (2, 1), (3, 2), (4, 3)):
    check(net("J2", holes_pin) == net("J1", plug_pin), f"backup hole {holes_pin} net")

# ---- LED orientation: light leaves away from the pads; pin 1 is clockwise-left of it as in the datasheet
for i in range(1, 73):
    f = F[f"D{i}"]
    c = XY(f.GetPosition())
    pads = {p.GetNumber(): XY(p.GetPosition()) for p in f.Pads()}
    mean = [sum(v[k] for v in pads.values()) / 4 for k in (0, 1)]
    e = (c[0] - mean[0], c[1] - mean[1])
    n = math.hypot(*e)
    e = (e[0] / n, e[1] / n)
    if i <= 38:
        check((e[0] * c[0] + e[1] * c[1]) / math.hypot(*c) > 0.99, f"D{i} does not face outward")
    else:
        q = pcbnew.VECTOR2I(MM(150 + c[0] + 1.6 * e[0]), MM(100 - c[1] - 1.6 * e[1]))
        outline = pcbnew.SHAPE_POLY_SET()
        b.GetBoardPolygonOutlines(outline, True)
        check(not outline.Collide(q), f"D{i} does not face into the cutout")
    # datasheet: facing the emitting side with the board below, pin 1 is on the left = +90 deg clockwise of e
    u = (e[1], -e[0])
    proj = {k: (v[0] - c[0]) * u[0] + (v[1] - c[1]) * u[1] for k, v in pads.items()}
    check(proj["1"] > proj["2"] > proj["3"] > proj["4"], f"D{i} pin order mirrored")

# ---- data chains: walk the nets from the plug
def chain(start_net, resistor):
    check({r for (r, p) in PAD if net(r, p) == start_net} == {"J1", "J2", resistor}, f"{start_net} members")
    here, order = net(resistor, 2), []
    while True:
        nxt = [r for (r, p), pd in PAD.items() if p == "1" and r.startswith("D") and pd.GetNetname() == here]
        if not nxt:
            break
        order.append(nxt[0])
        here = net(nxt[0], 3)
    return order


outer, mouse = chain("J_OUTER", "R1"), chain("J_MOUSE", "R2")
check(outer == [f"D{i}" for i in range(1, 39)], "outer chain order")
check(mouse == [f"D{i}" for i in range(39, 73)], "mouse chain order")
for name, seq in (("outer", outer), ("mouse", mouse)):
    pts = [XY(F[r].GetPosition()) for r in seq]
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) / 2
    check(area < 0, f"{name} chain is not clockwise seen from the top copper")
    ang = math.degrees(math.atan2(pts[0][1], pts[0][0]))
    print(f"{name}: {len(seq)} LEDs, index 0 = {seq[0]} at x={pts[0][0]:.1f} y={pts[0][1]:.1f} ({ang:.0f} deg), "
          f"{'clockwise' if area < 0 else 'COUNTER-clockwise'} seen from the LED side")

# ---- stake holes: no pad or body inside the keepout
keep = [3.3 / 2 + 0.05] + [2.3] * 4
worst = [9.0] * 5
for r, f in F.items():
    if r.startswith("H") or r == "J2":
        continue
    shapes = [p.GetBoundingBox() for p in f.Pads()]
    for i, h in enumerate(G["stake_holes"]["xy"]):
        for p in f.Pads():
            poly = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(poly, pcbnew.F_Cu, 0, MM(0.002), pcbnew.ERROR_OUTSIDE)
            lo, hi = 0.0, 60.0
            q = pcbnew.VECTOR2I(MM(150 + h[0]), MM(100 - h[1]))
            for _ in range(24):
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if poly.Collide(q, MM(mid)) else (mid, hi)
            worst[i] = min(worst[i], hi)
print("closest pad to each hole centre:", [round(x, 3) for x in worst], "need", keep)
check(all(w >= k - 0.001 for w, k in zip(worst, keep)), "pad inside a stake keepout")

# ---- nothing on the bottom, no zones
check(all(not f.IsFlipped() for f in F.values()), "part on the bottom")
check(len(list(b.Zones())) == 0, "copper zone present")


# ---- power copper as a graph: loops and voltage drop
def graph(netname):
    segs = [(XY(t.GetStart()), XY(t.GetEnd()), m(t.GetWidth()), t.GetLayer()) for t in b.GetTracks()
            if t.GetClass() == "PCB_TRACK" and t.GetNetname() == netname]
    vias = [XY(t.GetPosition()) for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == netname]
    pads = [(r, p, pd) for (r, p), pd in PAD.items() if pd.GetNetname() == netname]
    points = {(s[3], e) for s in segs for e in s[:2]} | {(l, v) for v in vias for l in (pcbnew.F_Cu, pcbnew.B_Cu)}
    ids = {}

    def node(layer, p):
        if (layer, round(p[0], 3), round(p[1], 3)) in ids:
            return ids[layer, round(p[0], 3), round(p[1], 3)]
        for r, n, pd in pads:       # everything ending on a pad is one node
            if pd.IsOnLayer(layer) and pd.HitTest(pcbnew.VECTOR2I(MM(150 + p[0]), MM(100 - p[1]))):
                return ids.setdefault(("pad", r, n), len(ids))
        for v in vias:
            if math.dist(p, v) < 0.12:
                return ids.setdefault(("via", v), len(ids))
        return ids.setdefault((layer, round(p[0], 3), round(p[1], 3)), len(ids))

    edges = []
    for a, c, w, layer in segs:     # split each segment where another one of the same layer ends or vias sit on it
        dx, dy = c[0] - a[0], c[1] - a[1]
        d2 = dx * dx + dy * dy
        cuts = {0.0: a, 1.0: c}
        for l, p in points:
            if l != layer or not d2:
                continue
            s = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / d2
            if 1e-4 < s < 1 - 1e-4 and math.dist(p, (a[0] + s * dx, a[1] + s * dy)) < 0.02:
                cuts[s] = p
        for r, n, pd in pads:       # a track may cross or graze a pad without ending in it
            if pd.IsOnLayer(layer) and d2:
                for i in range(int(math.sqrt(d2) / 0.04) + 1):
                    si = i * 0.04 / math.sqrt(d2)
                    q = (a[0] + si * dx, a[1] + si * dy)
                    if pd.HitTest(pcbnew.VECTOR2I(MM(150 + q[0]), MM(100 - q[1])), MM(w / 2)):
                        cuts.setdefault(si, q)
                        ids.setdefault((layer, round(q[0], 3), round(q[1], 3)), ids.setdefault(("pad", r, n), len(ids)))
        ss = sorted(cuts)
        for s0, s1 in zip(ss, ss[1:]):
            n0, n1 = node(layer, cuts[s0]), node(layer, cuts[s1])
            if n0 != n1:
                length = math.dist(cuts[s0], cuts[s1])
                edges.append((n0, n1, 1.72e-8 * length * 1e-3 / (w * 1e-3 * 35e-6), cuts[s0], cuts[s1]))
    return ids, edges, pads


def loops(edges):
    parent, adj, out = {}, {}, []

    def top(i):
        while parent.setdefault(i, i) != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, c, _, pa, pc in edges:
        if top(a) != top(c):
            parent[top(a)] = top(c)
            adj.setdefault(a, []).append((c, pc))
            adj.setdefault(c, []).append((a, pa))
            continue
        stack, seen = [(a, [pa])], {a}          # path through the tree closes the loop: measure its area
        while stack:
            n, path = stack.pop()
            if n == c:
                poly = path + [pc]
                out.append((abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))) / 2, poly[0]))
                break
            for nb, p in adj.get(n, []):
                if nb not in seen:
                    seen.add(nb)
                    stack.append((nb, path + [p]))
    return sorted(out, reverse=True)


def solve(edges, source, loads, n):
    """Node voltage drop (V) with the source nodes held at 0 and the given currents drawn (conjugate gradient)."""
    adj = [[] for _ in range(n)]
    for a, c, r, *_ in edges:
        g = 1.0 / max(r, 1e-6)
        adj[a].append((c, g))
        adj[c].append((a, g))
    seen, stack = set(source), list(source)
    while stack:
        for j, _ in adj[stack.pop()]:
            if j not in seen:
                seen.add(j)
                stack.append(j)
    stray = [i for i in loads if loads[i] and i not in seen]
    assert not stray, f"{len(stray)} loads not connected to the source in the drop model"
    free = [i for i in seen if i not in source]
    diag = {i: sum(g for _, g in adj[i]) for i in free}
    x = [0.0] * n
    r = [loads.get(i, 0.0) if i in diag else 0.0 for i in range(n)]
    z = [r[i] / diag[i] if i in diag else 0.0 for i in range(n)]
    p = z[:]
    rz = sum(r[i] * z[i] for i in free)
    for _ in range(20000):
        if rz < 1e-20:
            break
        ap = {i: diag[i] * p[i] - sum(g * p[j] for j, g in adj[i] if j in diag) for i in free}
        alpha = rz / sum(p[i] * ap[i] for i in free)
        for i in free:
            x[i] += alpha * p[i]
            r[i] -= alpha * ap[i]
            z[i] = r[i] / diag[i]
        new = sum(r[i] * z[i] for i in free)
        for i in free:
            p[i] = z[i] + new / rz * p[i]
        rz = new
    return x


drop = {}
for netname, load_pin in (("+5V", "2"), ("GND", "4")):
    ids, edges, pads = graph(netname)
    found = loops(edges)
    big = [(round(a, 2), tuple(round(v, 1) for v in p)) for a, p in found if a > 3.0]
    print(f"{netname}: {len(found)} copper loops, largest {found[0][0] if found else 0:.2f} mm2; over 3 mm2: {big[:8]}")
    check(not big, f"{netname} has a loop over 3 mm2")
    src = {ids["pad", "J1", "4" if netname == "+5V" else "1"]}
    loads = {}
    for i in range(1, 73):
        k = ids.get(("pad", f"D{i}", load_pin))
        check(k is not None, f"D{i} {netname} pad has no track")
        if k is not None:
            loads[k] = loads.get(k, 0) + 0.036
    v = solve(edges, src, loads, max(ids.values()) + 1)
    drop[netname] = max(v[k] for k in loads)
full = drop["+5V"] + drop["GND"]
print(f"voltage drop on the board, all white: 5V {drop['+5V'] * 1000:.0f} mV + GND {drop['GND'] * 1000:.0f} mV = "
      f"{full * 1000:.0f} mV at {72 * 0.036:.2f} A; at the 40% limit {full * 400:.0f} mV at {72 * 0.036 * 0.4:.2f} A")

print("FAILED:" if fails else "all checks passed", *fails[:30], sep="\n  ")
