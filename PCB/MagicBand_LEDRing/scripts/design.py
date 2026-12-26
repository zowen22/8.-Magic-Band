"""Generates the LED ring design from geometry.json: footprints, schematic, project file and layout.json
(placement, pad nets, hand-laid power copper). Then run build_pcb.py with KiCad's python.
Needs numpy and shapely. Coordinates here: mm, shell axis at 0,0, +y up (the KiCad top view, y negated)."""
import json
import math
import pathlib
import uuid

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely import affinity
from shapely.ops import substring

HERE = pathlib.Path(__file__).resolve().parent.parent
NAME = "MagicBand_LEDRing"
LIB = "LEDRing"
G = json.load(open(HERE / "geometry.json"))
board = Polygon(G["outline"]["exterior"], G["outline"]["holes_in_outline"])
cut = Polygon(G["outline"]["cut_exterior"])
holes = [np.array(p) for p in G["stake_holes"]["xy"]]
HEAD = G["stake_holes"]["head_dia"] / 2
DRILL = G["stake_holes"]["drill"]
KEEP = [DRILL / 2 + 0.2] + [HEAD] * 4     # keepout radius per hole; nothing is staked on the board at H1
VIA, VDRILL = 0.5, 0.3

# ---------------- footprints: pads in KiCad footprint coordinates (y down), rotation 0 ----------------
# WS2812B-4020-V6, datasheet p.2 and p.5. Seen from above with the light going up (-y), pin 1 (DIN) is at +x.
# Checked two ways: the pinout view is from the solder side, and the chamfer drawn hidden there is on the
# top face in the front view. Emitting face at y=-0.825, rear face at +0.825, leads from y=-0.175 back.
# Pads stop 0.28 past the rear face (not 0.5): at the mouse's ears the two LED rows are back to back and the
# longer pads walled in data pins.
LED_PADS = [("1", 1.575, 0.55, 0.70, 1.1), ("2", 0.40, 0.55, 0.70, 1.1),
            ("3", -0.62, 0.55, 0.55, 1.1), ("4", -1.60, 0.55, 0.70, 1.1)]
C0402 = [("1", -0.48, 0, 0.56, 0.62), ("2", 0.48, 0, 0.56, 0.62)]
C0805 = [("1", -0.95, 0, 1.0, 1.45), ("2", 0.95, 0, 1.0, 1.45)]
# XUNPU WAFER-XH2.54-4PLB (C3029469) drawing "P.C.B LAYOUT", turned so the lead side is +y (pin 1 at left,
# same convention as KiCad's JST B4B-XH-A).
XH = [(str(i + 1), -3.75 + 2.5 * i, 1.25, 1.2, 5.5) for i in range(4)] + [("", s * 6.85, -2.5, 1.5, 3.0) for s in (-1, 1)]     # solder tabs: no pin number

FPS = {  # name: (pads, courtyard x0 y0 x1 y1, fab x0 y0 x1 y1, type)
    "LED_WS2812B-4020_Side": (LED_PADS, (-2.0, -0.86, 2.0, 1.13), (-1.99, -0.825, 1.99, 0.825), "smd"),
    "C_0402": (C0402, (-0.93, -0.47, 0.93, 0.47), (-0.5, -0.25, 0.5, 0.25), "smd"),
    "R_0402": (C0402, (-0.93, -0.47, 0.93, 0.47), (-0.5, -0.25, 0.5, 0.25), "smd"),
    "C_0805": (C0805, (-1.7, -0.98, 1.7, 0.98), (-1.0, -0.625, 1.0, 0.625), "smd"),
    "XH_4P_SMD_Vertical_C3029469": (XH, (-7.85, -4.95, 7.85, 4.25), (-7.5, -4.7, 7.5, 1.0), "smd"),
}


# plain box bodies so the renders and the STEP show real volumes: x, y (footprint coords, y down), height
BODY = {"LED_WS2812B-4020_Side": (-1.99, -0.825, 1.99, 0.825, 2.0, (0.85, 0.85, 0.8)),
        "C_0402": (-0.5, -0.25, 0.5, 0.25, 0.5, (0.55, 0.4, 0.3)),
        "R_0402": (-0.5, -0.25, 0.5, 0.25, 0.35, (0.1, 0.1, 0.1)),
        "C_0805": (-1.0, -0.625, 1.0, 0.625, 1.25, (0.55, 0.4, 0.3)),
        "XH_4P_SMD_Vertical_C3029469": (-7.5, -4.7, 7.5, 1.0, 7.9, (0.9, 0.85, 0.7))}


def step_box(x0, y0, z0, x1, y1, z1, rgb):
    """A minimal AP214 STEP file holding one solid box."""
    ent = []

    def add(t):
        ent.append(t)
        return f"#{len(ent)}"

    pt = lambda p: add("CARTESIAN_POINT('',(%.4f,%.4f,%.4f))" % p)
    dr = lambda p: add("DIRECTION('',(%.1f,%.1f,%.1f))" % p)
    P = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    V_ = [add(f"VERTEX_POINT('',{pt(p)})") for p in P]
    edges = {}

    def edge(a, b):
        key = (min(a, b), max(a, b))
        if key not in edges:
            d = np.subtract(P[key[1]], P[key[0]])
            n = float(np.linalg.norm(d))
            line_ = add(f"LINE('',{pt(P[key[0]])},{add(f'VECTOR({chr(39)*2},{dr(tuple(d / n))},1.0)')})")
            edges[key] = add(f"EDGE_CURVE('',{V_[key[0]]},{V_[key[1]]},{line_},.T.)")
        return add(f"ORIENTED_EDGE('',*,*,{edges[key]},{'.T.' if a == key[0] else '.F.'})")

    faces = []
    for loop, n, ref in (((0, 2, 3, 1), (0, 0, -1), (1, 0, 0)), ((4, 5, 7, 6), (0, 0, 1), (1, 0, 0)),
                         ((0, 1, 5, 4), (0, -1, 0), (1, 0, 0)), ((2, 6, 7, 3), (0, 1, 0), (1, 0, 0)),
                         ((0, 4, 6, 2), (-1, 0, 0), (0, 1, 0)), ((1, 3, 7, 5), (1, 0, 0), (0, 1, 0))):
        oe = [edge(a, b) for a, b in zip(loop, loop[1:] + loop[:1])]
        el = add("EDGE_LOOP('',(%s))" % ",".join(oe))
        bound = add(f"FACE_OUTER_BOUND('',{el},.T.)")
        ax = add(f"AXIS2_PLACEMENT_3D('',{pt(P[loop[0]])},{dr(n)},{dr(ref)})")
        faces.append(add(f"ADVANCED_FACE('',({bound}),{add(f'PLANE({chr(39)*2},{ax})')},.T.)"))
    shell = add("CLOSED_SHELL('',(%s))" % ",".join(faces))
    solid = add(f"MANIFOLD_SOLID_BREP('body',{shell})")
    mm = add("(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.))")
    rad = add("(NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.))")
    sr = add("(NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT())")
    unc = add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-05),{mm},'distance_accuracy_value','')")
    ctx = add(f"(GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({unc})) "
              f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({mm},{rad},{sr})) REPRESENTATION_CONTEXT('',''))")
    origin = add(f"AXIS2_PLACEMENT_3D('',{pt((0.0, 0.0, 0.0))},{dr((0, 0, 1))},{dr((1, 0, 0))})")
    rep_ = add(f"ADVANCED_BREP_SHAPE_REPRESENTATION('',({origin},{solid}),{ctx})")
    app = add("APPLICATION_CONTEXT('automotive_design')")
    prod_ctx = add(f"PRODUCT_CONTEXT('',{app},'mechanical')")
    prod = add(f"PRODUCT('body','body','',({prod_ctx}))")
    form = add(f"PRODUCT_DEFINITION_FORMATION('','',{prod})")
    pdc = add(f"PRODUCT_DEFINITION_CONTEXT('part definition',{app},'design')")
    pd = add(f"PRODUCT_DEFINITION('design','',{form},{pdc})")
    pds = add(f"PRODUCT_DEFINITION_SHAPE('','',{pd})")
    add(f"SHAPE_DEFINITION_REPRESENTATION({pds},{rep_})")
    col = add("COLOUR_RGB('',%.2f,%.2f,%.2f)" % rgb)
    fc = add(f"FILL_AREA_STYLE_COLOUR('',{col})")
    fas = add(f"FILL_AREA_STYLE('',({fc}))")
    ssfa = add(f"SURFACE_STYLE_FILL_AREA({fas})")
    sss = add(f"SURFACE_SIDE_STYLE('',({ssfa}))")
    ssu = add(f"SURFACE_STYLE_USAGE(.BOTH.,{sss})")
    psa = add(f"PRESENTATION_STYLE_ASSIGNMENT(({ssu}))")
    si = add(f"STYLED_ITEM('color',({psa}),{solid})")
    add(f"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({si}),{ctx})")
    return ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION((''),'2;1');\nFILE_NAME('body.step','',(''),(''),'','','');\n"
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));\nENDSEC;\nDATA;\n"
            + "".join(f"#{i + 1}={t};\n" for i, t in enumerate(ent)) + "ENDSEC;\nEND-ISO-10303-21;\n")


(HERE / "3d").mkdir(exist_ok=True)
for n_, (x0, y0, x1, y1, h, rgb) in BODY.items():      # model y axis points up, footprint y down
    (HERE / "3d" / f"{n_}.step").write_text(step_box(x0, -y1, 0.0, x1, -y0, h, rgb), newline="\n")


def mod_text(name):
    pads, cy, fab, _ = FPS[name]
    o = [f'(footprint "{name}" (version 20240108) (generator "design.py") (layer "F.Cu") (attr smd)',
         '  (property "Reference" "REF**" (at 0 0) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))',
         f'  (property "Value" "{name}" (at 0 1) (layer "F.Fab") (hide yes) (effects (font (size 0.6 0.6) (thickness 0.1))))']
    for layer, (x0, y0, x1, y1), w in (("F.CrtYd", cy, 0.05), ("F.Fab", fab, 0.1)):
        o.append(f'  (fp_rect (start {x0} {y0}) (end {x1} {y1}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))')
    if name.startswith("LED"):  # fab-layer marks: emitting side bar and pin 1 dot
        o.append('  (fp_line (start -1.6 -0.6) (end 1.6 -0.6) (stroke (width 0.15) (type solid)) (layer "F.Fab"))')
        o.append('  (fp_circle (center 1.6 0.25) (end 1.8 0.25) (stroke (width 0.1) (type solid)) (fill yes) (layer "F.Fab"))')
    for num, x, y, w, h in pads:
        o.append(f'  (pad "{num}" smd rect (at {x:g} {y:g}) (size {w:g} {h:g}) (layers "F.Cu" "F.Paste" "F.Mask"))')
    if name in BODY:
        o.append(f'  (model "${{KIPRJMOD}}/3d/{name}.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    return "\n".join(o) + "\n)\n"


def npth_text(name, r):
    return f'''(footprint "{name}" (version 20240108) (generator "design.py") (layer "F.Cu") (attr exclude_from_pos_files exclude_from_bom)
  (property "Reference" "REF**" (at 0 0) (layer "F.Fab") (hide yes) (effects (font (size 0.6 0.6) (thickness 0.1))))
  (property "Value" "{name}" (at 0 1) (layer "F.Fab") (hide yes) (effects (font (size 0.6 0.6) (thickness 0.1))))
  (fp_circle (center 0 0) (end {r} 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))
  (pad "" np_thru_hole circle (at 0 0) (size {DRILL} {DRILL}) (drill {DRILL}) (layers "*.Cu" "*.Mask"))
)
'''


def backup_text():
    o = ['(footprint "BackupHoles_1x04_P2.54mm" (version 20240108) (generator "design.py") (layer "F.Cu") (attr through_hole exclude_from_pos_files exclude_from_bom)',
         '  (property "Reference" "REF**" (at 0 -2) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))',
         '  (property "Value" "BackupHoles" (at 0 2) (layer "F.Fab") (hide yes) (effects (font (size 0.6 0.6) (thickness 0.1))))',
         '  (fp_rect (start -1.1 -1.1) (end 1.1 8.72) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))']
    for i in range(4):
        o.append(f'  (pad "{i + 1}" thru_hole circle (at 0 {2.54 * i:g}) (size 1.7 1.7) (drill 1) (layers "*.Cu" "*.Mask"))')
    return "\n".join(o) + "\n)\n"


(HERE / f"{LIB}.pretty").mkdir(exist_ok=True)
for n in FPS:
    (HERE / f"{LIB}.pretty" / f"{n}.kicad_mod").write_text(mod_text(n), newline="\n")
for n, r in (("StakeHole_3.1mm", HEAD - 0.03), ("PinHole_3.1mm_NoHead", 1.6)):
    (HERE / f"{LIB}.pretty" / f"{n}.kicad_mod").write_text(npth_text(n, r), newline="\n")
(HERE / f"{LIB}.pretty" / "BackupHoles_1x04_P2.54mm.kicad_mod").write_text(backup_text(), newline="\n")

FPS["BackupHoles_1x04_P2.54mm"] = ([(str(i + 1), 0, 2.54 * i, 1.7, 1.7) for i in range(4)], (-1.1, -1.1, 1.1, 8.72), None, "tht")

# ---------------- placement ----------------
parts = []    # dict ref, fp, value, lcsc, x, y, rot, nets{pad: net}
tracks = []   # net, layer, width, [points]
vias = []     # net, x, y


def place(ref, fp, value, x, y, rot, nets, lcsc=""):
    parts.append(dict(ref=ref, fp=fp, value=value, lcsc=lcsc, x=round(float(x), 4), y=round(float(y), 4),
                      rot=round(float(rot) % 360, 3), nets=nets))


def rot_mat(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])


def to_board(x, y, rot, fx, fy):  # footprint coords (y down) -> board (y up)
    return np.array([x, y]) + rot_mat(rot) @ np.array([fx, -fy])


def pad_polys(p):
    out = []
    for num, fx, fy, w, h in (FPS[p["fp"]][0] if p["fp"] in FPS else []):
        out.append((num, Polygon([to_board(p["x"], p["y"], p["rot"], fx + a * w / 2, fy + b * h / 2)
                                  for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])))
    return out


def courtyard(p, shrink=0.0):
    x0, y0, x1, y1 = FPS[p["fp"]][1]
    return Polygon([to_board(p["x"], p["y"], p["rot"], a, b) for a, b in
                    ((x0 + shrink, y0 + shrink), (x1 - shrink, y0 + shrink), (x1 - shrink, y1 - shrink), (x0 + shrink, y1 - shrink))])


def led_frame(entry, outer):
    c, t = np.array(entry["c"]), np.array(entry["t"])
    n = np.array([-t[1], t[0]])
    if outer:
        e = n if n @ c > 0 else -n
    else:
        q = np.array(cut.exterior.interpolate(cut.exterior.project(Point(c))).coords[0])
        e = n if n @ (q - c) > 0 else -n
    e = e / np.linalg.norm(e)
    u = np.array([e[1], -e[0]])     # pin 1 side
    return c, e, u


# chain order, both clockwise seen from the top (LED) copper = counter-clockwise seen from the ornament front
outer_order = [(9 - i) % 38 for i in range(38)]      # starts just right of 12 o'clock
mouse_order = [(10 + i) % 34 for i in range(34)]     # starts at top centre of the mouse outline
leds = []
for k, gi in enumerate(outer_order):
    leds.append(("O", k, *led_frame(G["leds_outer"][gi], True)))
for k, gi in enumerate(mouse_order):
    leds.append(("M", k, *led_frame(G["leds_mouse"][gi], False)))


# H1 passes one of the reader's existing heat-stake pins (25.5, -6.2). It stakes the reader above this board, so
# no head sits on the board there. The pin is only 3.6 mm from the cutout and the dummy had one LED's pads
# inside the hole, so the LEDs nearby are slid along the cutout until they clear the drilled hole.
def led_area(c, e, u):
    R = lambda x0, x1, y0, y1: Polygon([c + u * x + e * y for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
    return shapely.union_all([R(-1.99, 1.99, -0.825, 0.825), R(-1.95, 1.93, -1.1, 0)])


def on_path(c, ds, sink):
    """Frame of a mouse LED moved ds along its path and sink mm closer to the cutout."""
    d = cut.exterior.distance(Point(c))
    ring = cut.buffer(d, quad_segs=64).exterior
    c2 = np.array(ring.interpolate(ring.project(Point(c)) + ds).coords[0])
    q = np.array(cut.exterior.interpolate(cut.exterior.project(Point(c2))).coords[0])
    e2 = (q - c2) / np.linalg.norm(q - c2)
    c2 = c2 + e2 * sink
    return c2, e2, np.array([e2[1], -e2[0]])


orig = {i: leds[i][2] for i in range(len(leds))}
for i in range(38, 72):
    c = leds[i][2]
    if led_area(*leds[i][2:]).distance(Point(holes[0])) >= KEEP[0]:
        continue
    for ds, sink in sorted(((ds, k) for ds in np.arange(-3, 3.001, 0.05) for k in (0, 0.05, 0.1, 0.15)),
                           key=lambda t: abs(t[0]) + 4 * t[1]):
        f = on_path(c, ds, sink)
        if led_area(*f).distance(Point(holes[0])) >= KEEP[0] + 0.03:
            break
    else:
        raise SystemExit(f"LED D{i + 1} cannot clear the H1 hole")
    leds[i] = (*leds[i][:2], *f)
    if abs(ds) > 0.5:      # spread the squeeze over the two neighbours on the side it moved toward
        step = min((-1, 1), key=lambda st: np.linalg.norm(f[0] - orig[i + st]))
        for n, frac in ((1, 0.66), (2, 0.33)):
            j = i + step * n
            fj = max((on_path(leds[j][2], sign * abs(ds) * frac, 0) for sign in (1, -1)),
                     key=lambda g: np.linalg.norm(g[0] - f[0]))
            leds[j] = (*leds[j][:2], *fj)
moved = {f"D{i + 1}": round(float(np.linalg.norm(leds[i][2] - orig[i])), 2) for i in range(72)
         if np.linalg.norm(leds[i][2] - orig[i]) > 0.01}
gap = min(led_area(*leds[i][2:]).distance(led_area(*leds[j][2:])) for i in range(72) for j in range(i))
print("LEDs moved from the dummy positions (mm):", moved, " closest two LEDs %.2f" % gap,
      min((round(led_area(*leds[i][2:]).distance(led_area(*leds[j][2:])), 2), f"D{i + 1}", f"D{j + 1}") for i in range(72) for j in range(i)))

for i, (ch, k, c, e, u) in enumerate(leds):
    n = 38 if ch == "O" else 34
    din = f"D{ch}{k}"
    dout = f"D{ch}{k + 1}" if k + 1 < n else f"unconnected-(D{i + 1}-DOUT-Pad3)"
    rot = math.degrees(math.atan2(e[1], e[0])) - 90
    place(f"D{i + 1}", "LED_WS2812B-4020_Side", "WS2812B-4020-V6", c[0], c[1], rot,
          {"1": din, "2": "+5V", "3": dout, "4": "GND"}, "C52941387")

# connector: 12 o'clock. The real body is 15 mm wide (dummy assumed 12.5), so it sits 0.6 mm lower than the dummy.
CON = (0.0, 27.0)
place("J1", "XH_4P_SMD_Vertical_C3029469", "XH 4P SMD vertical", *CON, 0,
      {"1": "GND", "2": "J_MOUSE", "3": "J_OUTER", "4": "+5V"}, "C3029469")
# backup holes: moved 0.8 mm left of the dummy to clear the connector's solder tabs
BX, BY = -9.3, G["backup_holes"]["xy"][0][1]
place("J2", "BackupHoles_1x04_P2.54mm", "backup holes", BX, BY + 3 * 2.54, 0, {"1": "+5V", "2": "GND", "3": "J_MOUSE", "4": "J_OUTER"})
for i, p in enumerate(holes):
    fp = "StakeHole_3.1mm" if i else "PinHole_3.1mm_NoHead"
    place(f"H{i + 1}", fp, fp, p[0], p[1], 0, {})
place("R1", "R_0402", "330", 1.25, 21.3, 90, {"1": "J_OUTER", "2": "DO0"}, "C25104")
place("R2", "R_0402", "330", -1.25, 21.3, 90, {"1": "J_MOUSE", "2": "DM0"}, "C25104")
# pad 1 of a footprint turned 90 deg is at the bottom (-y); turn so the connector side is pad 1
parts[-2]["rot"], parts[-1]["rot"] = 270.0, 270.0
place("C73", "C_0805", "22uF", 4.75, 21.3, 0, {"1": "+5V", "2": "GND"}, "C45783")
place("C74", "C_0805", "22uF", 4.75, 19.3, 0, {"1": "+5V", "2": "GND"}, "C45783")

# ---------------- power copper ----------------
# Two concentric pairs on the bottom layer, each a tree that is open at 6 o'clock (no closed loop).
W_RAIL, OUT_GND_R, OUT_5V_R = 0.6, 38.1, 39.0
MOUSE_5V_D, MOUSE_GND_D = 0.7, 1.5   # distance from the cutout edge
GAP_HALF = 0.5


def circle_rail(r):
    a = np.radians(np.linspace(270 + math.degrees(GAP_HALF / r), 630 - math.degrees(GAP_HALF / r), 721))
    return LineString(np.c_[r * np.cos(a), r * np.sin(a)])


def mouse_rail(d, gap_x):
    ring = cut.buffer(d, quad_segs=32)
    ring = shapely.union_all([ring] + [Point(p).buffer(k + 0.1 + W_RAIL / 2, quad_segs=24) for p, k in zip(holes, KEEP)
                                       if Point(p).distance(ring.exterior) < k + 0.1 + W_RAIL / 2]).exterior
    low = LineString([(gap_x, -45), (gap_x, -20)]).intersection(ring)
    s = ring.project(low if low.geom_type == "Point" else low.geoms[0])
    loop = LineString(ring.coords)
    L = loop.length
    a, b = (s + GAP_HALF) % L, (s - GAP_HALF) % L
    if a < b:
        return substring(loop, a, b)
    return LineString(list(substring(loop, a, L).coords) + list(substring(loop, 0, b).coords)[1:])


# mouse rails open between the two bottom mouse LEDs nearest 6 o'clock
bottom = sorted((G["leds_mouse"][i]["c"] for i in range(34)), key=lambda c: c[1])[:3]
xs = sorted(c[0] for c in bottom)
mid = min(((xs[i] + xs[i + 1]) / 2 for i in range(2)), key=abs)
rails = {("O", "GND"): circle_rail(OUT_GND_R), ("O", "+5V"): circle_rail(OUT_5V_R),
         ("M", "GND"): mouse_rail(MOUSE_GND_D, mid), ("M", "+5V"): mouse_rail(MOUSE_5V_D, mid)}
taps = {k: [] for k in rails}
allpads = [(p["nets"].get(n), q) for p in parts for n, q in pad_polys(p)]
for i, (ch, k, c, e, u) in enumerate(leds):
    for net, lx, ly in (("+5V", 0.40, 0.36), ("GND", -2.35, -0.54)):
        rail = rails[ch, net]
        s0 = rail.project(Point(c + u * lx + e * ly))
        for ds in sorted(np.arange(-3.0, 3.001, 0.05), key=abs):
            s = s0 + ds
            q = np.array(rail.interpolate(s).coords[0])
            if (all(n == net or pg.distance(Point(q)) >= VIA / 2 + 0.16 for n, pg in allpads)
                    and all(n == net or math.dist(q, (x, y)) >= VIA + 0.16 for n, x, y in vias)):
                break
        else:
            raise SystemExit(f"no via spot for D{i + 1} {net}")
        taps[ch, net].append((s, q))
        vias.append((net, *q))
def at_x(line, x, near_y):
    hit = LineString([(x, near_y - 8), (x, near_y + 8)]).intersection(line)
    pts = [hit] if hit.geom_type == "Point" else list(hit.geoms)
    return min((np.array(p.coords[0]) for p in pts), key=lambda p: abs(p[1] - near_y))


def t(net, layer, w, *pts):
    tracks.append((net, layer, w, [np.array(p, float) for p in pts]))


def v(net, *pts):
    for p in pts:
        vias.append((net, float(p[0]), float(p[1])))


# plug pads down to the trunks, two vias each
for net, x in (("GND", -3.75), ("+5V", 3.75)):
    t(net, "F", 1.2, (x, 24.0), (x, 22.55))
    v(net, (x - 0.3, 22.55), (x + 0.3, 22.55))      # side by side in the gap between J1's and C73's pads
    for layer in "FB":
        t(net, layer, 0.5, (x - 0.3, 22.55), (x, 22.55), (x + 0.3, 22.55))
# outer GND trunk, up beside the top stake hole
top_y = math.sqrt(OUT_GND_R ** 2 - 2.8 ** 2)
t("GND", "B", 1.5, (-3.75, 22.55), (-3.75, 29.0), (-2.8, 33.5), (-2.8, 36.6))
t("GND", "B", 0.6, (-2.8, 36.6), (-2.8, top_y))
# outer 5V trunk; it hops over the GND rail on the top layer in the gap at 12 o'clock
t("+5V", "B", 1.2, (3.75, 22.55), (3.75, 29.0), (2.5, 33.8), (2.5, 36.5))
t("+5V", "B", 0.5, (2.5, 36.5), (1.7, 37.35), (0, 37.35))
t("+5V", "F", 0.5, (0, 37.35), (0, OUT_5V_R))
v("+5V", (0, 37.35), (0, OUT_5V_R))
# mouse trunks
g_low = at_x(rails["M", "GND"], -3.75, 15)
t("GND", "B", 1.5, (-3.75, 22.55), g_low + [0, 1.6])
t("GND", "B", 0.6, g_low + [0, 1.6], g_low)
# 5V hops over the GND rail where no ground via sits nearby
def hop_room(x):
    line_ = LineString([(x, at_x(rails["M", "GND"], x, 15)[1] + 1.2), at_x(rails["M", "+5V"], x, 14)])
    return min([line_.distance(q) - 0.3 for n, q in allpads if n != "+5V"]
               + [line_.distance(Point(vx, vy)) - 0.3 - VIA / 2 for n, vx, vy in vias if n != "+5V"])


hx = max(np.arange(-6.0, 6.01, 0.1), key=lambda x: min(hop_room(x), 0.4) - 0.01 * abs(x - 2.7))
print("5V hop at x=%.1f, clearance %.2f" % (hx, hop_room(hx)))
p5 = at_x(rails["M", "+5V"], hx, 14)
pg = at_x(rails["M", "GND"], hx, 15)
hop = np.array([hx, pg[1] + 1.2])
t("+5V", "B", 1.2, (3.75, 22.55), (hx, 20.0), hop)
t("+5V", "F", 0.6, hop, p5)
v("+5V", hop, p5)
joins = {("O", "GND"): [(-2.8, top_y)], ("O", "+5V"): [(0, OUT_5V_R)], ("M", "GND"): [g_low, at_x(rails["M", "GND"], 5.7, 15)], ("M", "+5V"): [p5]}
# bulk caps: both on the right of the plug, wide into the 5V pin and down to the mouse GND rail
t("+5V", "F", 1.0, (3.75, 22.55), (3.8, 21.3), (3.8, 19.3))
g_bulk = at_x(rails["M", "GND"], 5.7, 15)
t("GND", "F", 1.0, (5.7, 21.3), (5.7, 19.3), (5.7, 18.0))
v("GND", (5.7, 18.0), (5.7, 17.3))
t("GND", "F", 0.6, (5.7, 18.0), (5.7, 17.3))
t("GND", "B", 0.6, (5.7, 18.0), (5.7, 17.3), g_bulk)

# rail copper: from the first tap to the last, with the trunk joints as vertices
for key, rail in rails.items():
    used = taps[key]
    pts = [(rail.project(Point(p)), np.array(p)) for p in rail.coords] + used
    pts += [(rail.project(Point(p)), np.array(p, float)) for p in joins[key]]
    lo, hi = min(t_[0] for t_ in used), max(t_[0] for t_ in used)
    pts = sorted((t_ for t_ in pts if lo - 1e-6 <= t_[0] <= hi + 1e-6), key=lambda t_: t_[0])
    out = [pts[0][1]]
    for _, p in pts[1:]:
        if np.linalg.norm(p - out[-1]) > 0.02:
            out.append(p)
        elif any(np.allclose(p, q) for _, q in used):
            out[-1] = p
    tracks.append((key[1], "B", W_RAIL, out))

# backup holes to the plug, wide enough for supply current
y1 = BY + 3 * 2.54
t("+5V", "F", 1.0, (BX, y1), (BX + 1.2, 31.9), (2.6, 31.9), (3.75, 30.6), (3.75, 28.0))
t("GND", "F", 0.9, (BX, BY + 2 * 2.54), (-8.0, 27.25), (-3.75, 27.25))

# drop duplicate vias
seen, uniq = set(), []
for net, x, y in vias:
    key = (net, round(x, 2), round(y, 2))
    if key not in seen:
        seen.add(key)
        uniq.append((net, x, y))
vias = uniq

# ---------------- decoupling caps ----------------
obst = shapely.union_all([courtyard(p) for p in parts if not p["fp"].startswith(("StakeHole", "PinHole"))]
                         + [Point(x, y).buffer(VIA / 2 + 0.1) for _, x, y in vias]
                         + [Point(p).buffer(k) for p, k in zip(holes, KEEP)]
                         + [LineString(p).buffer(w / 2 + 0.15) for n, l, w, p in tracks if l == "F"])
inside = board.buffer(-0.3)

# reserve a way out for every LED data pad (a short top-layer stub and a free via site) before placing caps,
# so that no cap walls a pad in where the two LED rows are tight
padlist = [(p["ref"], n, p["nets"].get(n), q) for p in parts for n, q in pad_polys(p)]
padtree = shapely.STRtree([q for *_, q in padlist])
rail_lines = shapely.union_all([LineString(pts) for n, l, w, pts in tracks if l == "B"])
f_tracks = shapely.union_all([LineString(pts).buffer(w / 2) for n, l, w, pts in tracks if l == "F"])
hole_area = shapely.union_all([Point(p).buffer(DRILL / 2 + 0.2 + VIA / 2) for p in holes])
reserved, spots = [], Polygon()
offsets = sorted(((dx, dy) for dx in np.arange(-3, 3.01, 0.2) for dy in np.arange(-3, 3.01, 0.2)), key=lambda d: math.hypot(*d))
for ref, num, netname, poly in padlist:
    if not (ref.startswith("D") and num in "13") or netname.startswith("unconnected"):
        continue
    c0 = np.array(poly.centroid.coords[0])
    for off in offsets:
        q = Point(c0 + off)
        if (rail_lines.distance(q) < VIA / 2 + W_RAIL / 2 + 0.16 or hole_area.intersects(q) or not board.buffer(-0.56).contains(q)
                or spots.distance(q) < VIA / 2 + 0.17 or f_tracks.distance(q) < VIA / 2 + 0.16
                or any(math.dist(q.coords[0], (x, y)) < VIA + 0.17 for _, x, y in vias)):
            continue
        near = [j for j in padtree.query(q.buffer(1.0)) if padlist[j][2] != netname]
        if any(padlist[j][3].distance(q) < VIA / 2 + 0.16 for j in near) or poly.distance(q) < VIA / 2 + 0.06:
            continue
        stub = LineString([c0, q.coords[0]])
        if (any(padlist[j][3].distance(stub) < 0.26 for j in padtree.query(stub.buffer(0.3)) if padlist[j][2] != netname)
                or any(Point(x, y).distance(stub) < VIA / 2 + 0.26 for n, x, y in vias if n != netname)
                or spots.distance(stub) < 0.26 or f_tracks.distance(stub) < 0.26):
            continue
        reserved.append(q.buffer(VIA / 2 + 0.15).union(stub.buffer(0.1 + 0.15)))
        spots = spots.union(q.buffer(VIA / 2).union(stub.buffer(0.1)))
        break
    else:
        print("no escape for", ref, num)
obst = shapely.union_all([obst] + reserved)
cands = []
for lx in np.arange(-4.0, 4.01, 0.1):
    for ly in np.arange(0.9, -3.81, -0.1):
        for a in (90, 0):
            cands.append((lx, ly, a))
caps = []
for i, (ch, k, c, e, u) in enumerate(leds):
    vdd, vss = c + u * 0.40 - e * 0.3, c + u * -1.62 - e * 0.6
    base = math.degrees(math.atan2(e[1], e[0])) - 90
    best = None
    for lx, ly, a in cands:
        pos = c + u * lx + e * ly
        # cheap bound before building geometry
        lb = abs(np.linalg.norm(pos - vdd) + np.linalg.norm(pos - vss))
        if best and lb - 1.0 >= best[0]:
            continue
        for flip in (0, 180):
            p = dict(fp="C_0402", x=pos[0], y=pos[1], rot=base + a + flip)
            pads = [to_board(p["x"], p["y"], p["rot"], f, 0) for f in (-0.48, 0.48)]
            score = np.linalg.norm(pads[0] - vdd) + np.linalg.norm(pads[1] - vss)
            if -2.6 < ly < -1.4 or (ly <= -2.6):
                score += 0.8     # keep the lane behind the LEDs free for data
            if best and score >= best[0]:
                continue
            cy = courtyard(p)
            if cy.intersects(obst) or not inside.contains(cy):
                continue
            best = (score, p)
    assert best, f"no room for the cap of D{i + 1}"
    p = best[1]
    place(f"C{i + 1}", "C_0402", "100nF", p["x"], p["y"], p["rot"], {"1": "+5V", "2": "GND"}, "C1525")
    obst = shapely.union_all([obst, courtyard(parts[-1])])
    caps.append(best[0])
print("cap placement score: mean %.2f max %.2f" % (np.mean(caps), max(caps)))

# ---------------- checks on placement ----------------
bad = []
cys = [(p["ref"], courtyard(p, 0.01)) for p in parts if not p["fp"].startswith(("StakeHole", "PinHole"))]
for i, (a, pa) in enumerate(cys):
    for b_, pb in cys[:i]:
        if pa.intersects(pb) and pa.intersection(pb).area > 0.005:
            bad.append(("courtyard", a, b_, round(pa.intersection(pb).area, 3)))
heads = shapely.union_all([Point(p).buffer(k) for p, k in zip(holes, KEEP)])
minhead = 9
for p in parts:
    if p["fp"].startswith(("StakeHole", "PinHole")):
        continue
    for num, poly in pad_polys(p):
        minhead = min(minhead, poly.distance(heads))
        if not board.buffer(-0.2).contains(poly):
            bad.append(("pad off board", p["ref"], num))
for net, x, y in vias:
    for p in parts:
        if p["fp"].startswith(("StakeHole", "PinHole")):
            continue
        for num, poly in pad_polys(p):
            d = poly.distance(Point(x, y)) - VIA / 2
            if p["nets"].get(num) != net and d < 0.15:
                bad.append(("via", net, round(x, 2), round(y, 2), p["ref"], num, round(d, 3)))
print("min hole-keepout (4.6 head on H2-H5) to pad gap %.2f" % minhead)
print("placement problems:", len(bad), bad[:20])

# ---------------- silk text: each goes to the free spot nearest its preferred position ----------------
silk_block = shapely.union_all([courtyard(p) for p in parts if not p["fp"].startswith(("StakeHole", "PinHole"))]
                               + [Point(x, y).buffer(VIA / 2) for _, x, y in vias]
                               + [Point(p).buffer(DRILL / 2 + 0.2) for p in holes])
texts = []


def text(s, x, y, size=1.0, angle=0, reach=8.0):
    global silk_block
    w, h = len(s) * size * 0.86 + 0.2, size + 0.25
    for dx, dy in sorted(((dx, dy) for dx in np.arange(-reach, reach + 0.01, 0.25) for dy in np.arange(-reach, reach + 0.01, 0.25)),
                         key=lambda d: math.hypot(*d)):
        r = affinity.rotate(box(x + dx - w / 2, y + dy - h / 2, x + dx + w / 2, y + dy + h / 2), angle)
        if board.buffer(-0.3).contains(r) and not r.intersects(silk_block):
            texts.append((s, round(float(x + dx), 3), round(float(y + dy), 3), size, angle))
            silk_block = silk_block.union(r)
            return
    print("NO ROOM for silk text", s)


for name, x in (("GND", -3.9), ("MSE", -1.35), ("OUT", 1.35), ("5V", 3.75)):
    text(name, x, 32.6, 0.8, reach=1.5)
for i, name in enumerate(("5V", "GND", "MSE", "OUT")):
    text(name, BX - 2.3, BY + 3 * 2.54 - 2.54 * i, 0.9, reach=5)
d1, d39 = parts[0], parts[38]
text("OUT0 >", d1["x"] + 1.5, d1["y"] - 3.0, 1.0)
text("MSE0 >", d39["x"] + 1.0, d39["y"] + 3.2, 1.0)
text("MAGICBAND LED", -18, -30, 1.0, 45, 16)
text("RING REV A", 18, -30, 1.0, -45, 16)
text("REVERSED XH CABLE", 17, 29, 1.0, 0, 12)

json.dump(dict(parts=parts, vias=[(n, round(float(x), 4), round(float(y), 4)) for n, x, y in vias],
               tracks=[(n, l, w, [[round(float(a), 4), round(float(b), 4)] for a, b in p]) for n, l, w, p in tracks],
               outline=G["outline"], texts=texts), open(HERE / "layout.json", "w"))

# ---------------- schematic ----------------
U = lambda *s: str(uuid.uuid5(uuid.NAMESPACE_URL, "ledring/" + "/".join(map(str, s))))
ROOT = U("root")


def pin(kind, x, y, ang, num, name):
    return (f'(pin {kind} line (at {x} {y} {ang}) (length 2.54) (name "{name}" (effects (font (size 1.27 1.27)))) '
            f'(number "{num}" (effects (font (size 1.27 1.27)))))')


SYMS = {
    "WS2812B4020": ("D", [("input", -7.62, 0, 0, "1", "DIN"), ("power_in", 0, 7.62, 270, "2", "VDD"),
                          ("output", 7.62, 0, 180, "3", "DOUT"), ("power_in", 0, -7.62, 90, "4", "VSS")], (-5.08, 5.08)),
    "C": ("C", [("passive", 0, 3.81, 270, "1", "~"), ("passive", 0, -3.81, 90, "2", "~")], (-1.27, 1.27)),
    "R": ("R", [("passive", 0, 3.81, 270, "1", "~"), ("passive", 0, -3.81, 90, "2", "~")], (-1.27, 1.27)),
    "Conn4": ("J", [("passive", -5.08, 3.81 - 2.54 * i, 0, str(i + 1), "~") for i in range(4)], (-2.54, 5.08)),
    "Hole": ("H", [], (-1.27, 1.27)),
    "PWR_FLAG": ("#FLG", [("power_out", 0, 0, 90, "1", "pwr")], (-1.27, 3.81)),
}


def lib_symbol(name):
    ref, pins, (a, b) = SYMS[name]
    power = "(power) " if name == "PWR_FLAG" else ""
    body = f'(rectangle (start {a} {-a}) (end {-a} {a}) (stroke (width 0.2)) (fill (type none)))' if name != "PWR_FLAG" else ""
    return (f'(symbol "{LIB}:{name}" {power}(pin_names (offset 0.5)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            f' (property "Reference" "{ref}" (at 0 {b + 1.27} 0) (effects (font (size 1.27 1.27))))\n'
            f' (property "Value" "{name}" (at 0 {-b - 1.27} 0) (effects (font (size 1.27 1.27))))\n'
            f' (symbol "{name}_0_1" {body})\n'
            f' (symbol "{name}_1_1" {" ".join(pin(*p) for p in pins)}))')


def instance(sym, ref, value, fp, lcsc, x, y, nets):
    prop = lambda n, val, dy, hide: (f'(property "{n}" "{val}" (at {x} {y + dy} 0) (effects (font (size 1.27 1.27))'
                                     f'{" (hide yes)" if hide else ""}))')
    in_bom = "no" if (sym in ("Hole", "PWR_FLAG") or ref == "J2") else "yes"
    o = [f'(symbol (lib_id "{LIB}:{sym}") (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom {in_bom}) (on_board yes) (dnp no) (uuid "{U(ref)}")',
         prop("Reference", ref, -10.16, sym == "PWR_FLAG"), prop("Value", value, 10.16, False),
         prop("Footprint", f"{LIB}:{fp}" if fp else "", 12.7, True), prop("LCSC", lcsc, 15.24, True)]
    for p in SYMS[sym][1]:
        o.append(f'(pin "{p[4]}" (uuid "{U(ref, p[4])}"))')
    o.append(f'(instances (project "{NAME}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
    out = ["\n ".join(o)]
    for kind, px, py, ang, num, _ in SYMS[sym][1]:
        sx, sy = round(x + px, 2), round(y - py, 2)
        net = nets.get(num)
        if net is None or net.startswith("unconnected"):
            out.append(f'(no_connect (at {sx} {sy}) (uuid "{U(ref, num, "nc")}"))')
        else:
            la = {0: 180, 180: 0, 270: 90, 90: 270}[ang]
            just = "right" if la in (180, 270) else "left"
            out.append(f'(global_label "{net}" (shape passive) (at {sx} {sy} {la}) (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{U(ref, num, "l")}"))')
    return "\n".join(out)


G_ = 2.54
items = []
for p in parts:
    ref, i = p["ref"], int("".join(filter(str.isdigit, p["ref"])))
    if ref.startswith("D"):
        sym, x, y = "WS2812B4020", 10 + 10 * ((i - 1) % 12), 12 + 14 * ((i - 1) // 12)
    elif ref.startswith("C"):
        sym, x, y = "C", 10 + 6 * ((i - 1) % 20), 108 + 10 * ((i - 1) // 20)
    elif ref.startswith("R"):
        sym, x, y = "R", 10 + 10 * i, 150
    elif ref == "J1":
        sym, x, y = "Conn4", 50, 150
    elif ref == "J2":
        sym, x, y = "Conn4", 70, 150
    else:
        sym, x, y = "Hole", 90 + 6 * i, 150
    items.append(instance(sym, ref, p["value"], p["fp"], p["lcsc"], round(x * G_, 2), round(y * G_, 2), p["nets"]))
for i, net in enumerate(("+5V", "GND")):
    items.append(instance("PWR_FLAG", f"#FLG0{i + 1}", "PWR_FLAG", "", "", round((135 + 8 * i) * G_, 2), round(150 * G_, 2), {"1": net}))
sch = (f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT}") (paper "A2")\n'
       f'(title_block (title "MagicBand LED ring") (rev "A"))\n(lib_symbols\n' + "\n".join(lib_symbol(n) for n in SYMS) + ")\n"
       + "\n".join(items) + f'\n(sheet_instances (path "/" (page "1"))))\n')
(HERE / f"{NAME}.kicad_sch").write_text(sch, newline="\n")
(HERE / f"{LIB}.kicad_sym").write_text('(kicad_symbol_lib (version 20241209) (generator "design.py")\n'
                                       + "\n".join(lib_symbol(n).replace(f'"{LIB}:', '"') for n in SYMS) + ")\n", newline="\n")
(HERE / "sym-lib-table").write_text(f'(sym_lib_table\n (version 7)\n (lib (name "{LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{LIB}.kicad_sym")(options "")(descr ""))\n)\n', newline="\n")
(HERE / "fp-lib-table").write_text(f'(fp_lib_table\n (version 7)\n (lib (name "{LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{LIB}.pretty")(options "")(descr ""))\n)\n', newline="\n")


# ---------------- project: rules and net classes ----------------
def netclass(name, width, **kw):
    return dict(name=name, clearance=0.15, track_width=width, via_diameter=VIA, via_drill=VDRILL,
                diff_pair_gap=0.25, diff_pair_width=0.2, microvia_diameter=0.3, microvia_drill=0.1,
                wire_width=6, bus_width=12, line_style=0, pcb_color="rgba(0, 0, 0, 0.000)",
                schematic_color="rgba(0, 0, 0, 0.000)", **kw)


pro = {
    "meta": {"filename": f"{NAME}.kicad_pro", "version": 3},
    "board": {"design_settings": {"rules": {
        "min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.45, "min_through_hole_diameter": 0.3,
        "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.2, "min_hole_to_hole": 0.25, "min_via_annular_width": 0.1}}},
    "net_settings": {"meta": {"version": 4}, "classes": [netclass("Default", 0.2, priority=2147483647), netclass("Power", 0.4, priority=0)],
                     "netclass_patterns": [{"netclass": "Power", "pattern": "+5V"}, {"netclass": "Power", "pattern": "GND"}]},
}
json.dump(pro, open(HERE / f"{NAME}.kicad_pro", "w"), indent=1)
print(len(parts), "parts,", len(vias), "pre-placed vias")
