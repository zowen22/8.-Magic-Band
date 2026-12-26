"""Collision check of the exported STEP against the shell model.
usage: python -I check_shell.py <dir with lib/ (numpy, trimesh, cascadio, rtree)> <shell.pkl> <board.step>
The shell pickle holds (id, name, vertices, faces) per part, in the 3MF's coordinates (axis at 128,128).
The board's bottom face sits at shell z = 2.0 (as in the dummy). Part "7" is being deleted and is skipped."""
import pickle
import sys
import tempfile

sys.path.append(sys.argv[1] + "/lib")
import cascadio
import numpy as np
import trimesh

BOARD_Z = 2.0
parts = [p for p in pickle.load(open(sys.argv[2], "rb")) if p[1] != "7"]
with tempfile.TemporaryDirectory() as d:
    cascadio.step_to_glb(sys.argv[3], d + "/a.glb", 0.01, 0.1)
    scene = trimesh.load(d + "/a.glb")
    meshes = [m for m in scene.dump() if len(m.faces)]
whole = trimesh.util.concatenate(meshes)
scale = 1000.0 if whole.extents.max() < 1 else 1.0
whole.apply_scale(scale)
print("STEP bounds (mm):", np.round(whole.bounds, 2).tolist())
assert 60 < whole.extents[0] < 90, "unexpected units"
# the STEP keeps KiCad's page position: axis at (150, -100), board bottom at z=0 (GLB may swap y and z)
ext = whole.extents
up = int(np.argmin(ext))
M = np.eye(4)
if up == 1:      # y-up file: rotate back to z-up
    M = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
whole.apply_transform(M)
lo, hi = whole.bounds
centre = (lo[:2] + hi[:2]) / 2
print("STEP outline centre:", np.round(centre, 2).tolist(), "size", np.round(hi - lo, 2).tolist())

bodies = []
for m in meshes:
    c = m.copy()
    c.apply_scale(scale)
    c.apply_transform(M)
    bodies.append(c)
bottom = min(b.bounds[0][2] for b in bodies)
shift = np.array([128.0 - 150.0, 128.0 + 100.0, BOARD_Z - bottom])
for b in bodies:
    b.apply_translation(shift)

rng = np.random.default_rng(1)
pts = []
for b in bodies:
    s, _ = trimesh.sample.sample_surface(b, max(30, int(b.area * 1.5)), seed=1)
    pts.append(np.vstack([s, b.vertices]))
pts = np.vstack(pts)
# ignore the faces that are meant to touch (board resting on the shell face)
pts[:, 2] = np.where(pts[:, 2] < BOARD_Z + 0.02, BOARD_Z + 0.02, pts[:, 2])
print(len(bodies), "solids,", len(pts), "sample points; highest part", round(pts[:, 2].max() - BOARD_Z, 2), "mm above the board bottom")
# the mated cable plug is not in the STEP: an XHP-4 envelope (12.4 x 5.75) over the header, up to 12 mm above the board
plug = trimesh.creation.box((12.4, 5.75, 12.0 - 0.8))
plug.apply_translation((128.0, 128.0 + 27.0, BOARD_Z + 0.8 + (12.0 - 0.8) / 2))
plug_pts = trimesh.sample.sample_surface(plug, 3000, seed=1)[0]
for pid, name, v, f in parts:
    shell = trimesh.Trimesh(v, f, process=True)
    inside = plug_pts[shell.contains(plug_pts)]
    if len(inside):
        print(f"plug envelope meets shell part {name} from {inside[:, 2].min() - BOARD_Z:.1f} mm above the board bottom")
total = 0
for pid, name, v, f in parts:
    shell = trimesh.Trimesh(v, f, process=True)
    lo_, hi_ = shell.bounds
    near = pts[np.all((pts >= lo_) & (pts <= hi_), axis=1)]
    hit = near[shell.contains(near)] if len(near) else near
    if len(hit):
        d = trimesh.proximity.closest_point(shell, hit[:3000])[1]
        hit_deep = hit[:3000][d > 0.05]
    else:
        hit_deep = hit
    total += len(hit_deep)
    msg = f"shell part {name}: {len(hit_deep)} points inside"
    if len(hit_deep):
        msg += f"; x,y rel axis {np.round(hit_deep.min(0) - [128, 128, 0], 1).tolist()} .. {np.round(hit_deep.max(0) - [128, 128, 0], 1).tolist()}"
    print(msg)
print("NO COLLISIONS" if not total else "COLLISIONS FOUND")
