"""Collision check of the exported board STEP against the shell model, the reader model and the LED ring board.
usage: python -I check_shell.py <dir with lib/ (numpy, trimesh, cascadio, rtree) and data/{shell,reader}.pkl>
                                <board.step> <LED ring board .step>
Frames: shell coordinates, axis at (128,128), z = mm from the front face. The reader's PCB rests on the
5.5 mm mouse-outline wall, its PCB is 1.56 mm, and our board's bottom face sits GAP behind its back.
The LED ring board's back lies on the shell at z = 2.0. Mated plugs are plain boxes (assumed sizes)."""
import pickle
import sys
import tempfile

S, BOARD_STEP, LED_STEP = sys.argv[1:4]
sys.path.append(S + "/lib")
import cascadio
import numpy as np
import trimesh

GAP, READER_Z, LED_Z = 5.0, 5.5, 2.0
BACK = READER_Z + 1.56                     # reader back face
OX, OY = 100.0, 80.0                       # board-local origin on the KiCad page
a = np.radians(-75)
ROT = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])


def reader_to_shell(p):
    q = p.copy()
    q[:, :2] = p[:, :2] @ ROT.T + 128.0
    q[:, 2] += READER_Z
    return q


def step_meshes(path):
    with tempfile.TemporaryDirectory() as d:
        cascadio.step_to_glb(path, d + "/a.glb", 0.01, 0.2)
        out = [m for m in trimesh.load(d + "/a.glb").dump() if len(m.faces)]
    size = np.ptp(np.vstack([m.vertices for m in out]), axis=0)
    k = 1000.0 if size.max() < 1 else 1.0
    y_up = int(np.argmin(size)) == 1
    for m in out:
        m.apply_scale(k)
        if y_up:
            m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
        m.merge_vertices()
    return out


# ---- our board -> reader frame -> shell. KiCad STEP: x = page x, y = -page y; reader_x = local y - 19.56,
# reader_y = local x - 30, reader z grows away from the front face ----
board = step_meshes(BOARD_STEP)
slab = max(board, key=lambda m: m.extents[0] * m.extents[1])
zb = slab.bounds[0][2]
print("board slab (STEP mm):", np.round(slab.bounds, 2).tolist())
assert abs(slab.extents[0] - 60) < 0.2 and abs(slab.extents[1] - 39.12) < 0.2
for m in board:
    v = np.array(m.vertices)
    m.vertices = reader_to_shell(np.c_[-v[:, 1] - OY - 19.56, v[:, 0] - OX - 30.0, v[:, 2] - zb + 1.56 + GAP])
    if m.volume < 0:
        m.invert()
btop = BACK + GAP + 1.6


def box(local_x, local_y, w, h, z0, z1):
    """Box over board-local (x, y), from z0 to z1 above the board's top face."""
    m = trimesh.creation.box((h, w, z1 - z0))          # reader x = local y, reader y = local x
    m.apply_translation((local_y - 19.56, local_x - 30.0, 0))
    v = np.array(m.vertices)
    v[:, :2] = v[:, :2] @ ROT.T + 128.0
    v[:, 2] += btop + (z0 + z1) / 2
    m.vertices = v
    return m


# mated plugs (assumed envelopes, mm above the board top): where each footprint sits in redesign_pcb.py
PLUGS = {"J6 XH-4 plug": box(33.0, 4.9, 12.4, 5.8, 4.0, 14.0), "J8 XH-2 plug": box(44.6, 4.9, 5.8, 7.4, 3.0, 13.0),
         "J13 PicoBlade plug": box(51.1, 19.0, 4.0, 4.5, 2.0, 9.0), "J14 USB-C plug": box(43.625, 35.25, 12.5, 6.8, 6.5, 30.0)}

shell = [(n, trimesh.Trimesh(v, f, process=True)) for _, n, v, f in pickle.load(open(S + "/data/shell.pkl", "rb"))]
reader = [(g, trimesh.Trimesh(reader_to_shell(v * 1000), f, process=True))
          for _, g, v, f in pickle.load(open(S + "/data/reader.pkl", "rb"))]
led = step_meshes(LED_STEP)
for m in led:                              # LED board STEP keeps its page position: axis at (150, -100)
    v = np.array(m.vertices)
    m.vertices = v + [128.0 - 150.0, 128.0 + 100.0, LED_Z - min(x.bounds[0][2] for x in led)] if False else v
lo = min(m.bounds[0][2] for m in led)
for m in led:
    m.apply_translation((128.0 - 150.0, 128.0 + 100.0, LED_Z - lo))
ledplug = trimesh.creation.box((12.4, 5.75, 11.2))
ledplug.apply_translation((128.0, 155.0, LED_Z + 0.8 + 5.6))


def samples(m):
    s, _ = trimesh.sample.sample_surface(m, max(200, int(m.area * 3)), seed=1)
    return np.vstack([s, m.vertices])


def deep(points, solid, tol=0.05):
    """Points more than tol inside the solid."""
    lo_, hi_ = solid.bounds
    p = points[np.all((points >= lo_) & (points <= hi_), axis=1)]
    if not len(p):
        return p
    p = p[solid.contains(p)][:2000]
    return p[trimesh.proximity.closest_point(solid, p)[1] > tol] if len(p) else p


ours = [(f"board solid {i}", m) for i, m in enumerate(board)] + list(PLUGS.items())
others = ([(f"shell part {n}", m) for n, m in shell if n != "7"] + [(f"reader {g}", m) for g, m in reader]
          + [(f"LED board solid {i}", m) for i, m in enumerate(led)] + [("LED board mated plug", ledplug)])
cloud = {n: samples(m) for n, m in ours}
ocloud = {n: samples(m) for n, m in others}
bad = []
for n, m in ours:
    for o, om in others:
        if np.any(m.bounds[0] > om.bounds[1]) or np.any(om.bounds[0] > m.bounds[1]):
            continue
        hit = np.vstack([deep(cloud[n], om), deep(ocloud[o], m)])
        if len(hit):
            local = (hit.mean(0)[:2] - 128.0) @ ROT   # back to board-local
            bad.append(f"{n} x {o}: {len(hit)} points, near board-local x={local[1] + 30:.1f} y={local[0] + 19.56:.1f}, "
                       f"z={hit[:, 2].min():.2f}..{hit[:, 2].max():.2f}")
print("\n".join(bad) if bad else "NO COLLISIONS")

# clearances
allb = np.vstack(list(cloud[n] for n, _ in ours if n.startswith("board")))
rcloud = np.vstack([ocloud[f"reader {g}"] for g, _ in reader])
below = allb[allb[:, 2] < BACK + GAP - 0.01]
print("lowest tail below our board: %.2f mm (gap %.1f)" % (BACK + GAP - allb[:, 2].min(), GAP))
if len(below):
    from scipy.spatial import cKDTree
    d, _ = cKDTree(rcloud).query(below)
    print("closest tail to any reader point: %.2f mm" % d.min())
print("highest point of board+parts: %.1f mm from the front face" % allb[:, 2].max())
r = np.linalg.norm(allb[:, :2] - 128, axis=1).max()
print("largest board radius from the axis: %.1f mm" % r)
