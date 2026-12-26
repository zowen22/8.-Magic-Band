"""Lays out the 2026-12-26 board: reader outline 39.12 x 60 mm, new J6/J12/J14, silk.
Run with KiCad's python; it can be re-run (removes all copper, outline and silk text first).
Follow with route_board.py. Coordinates below are board-local: x 0..60 (header end = LEFT), y 0..39.12.
Reader (antenna module) coordinates map as  x = reader_y + 30,  y = reader_x + 19.56."""
import json
import math
import pathlib
import pcbnew

here = pathlib.Path(__file__).resolve().parent.parent
BOARD = str(here / "MagicBand_BarrelJack.kicad_pcb")
LIBS = "/home/zowen22/.local/opt/squashfs-root/usr/share/kicad/footprints/"
MM, M = pcbnew.FromMM, pcbnew.ToMM
OX, OY, W, H = 100.0, 80.0, 60.0, 39.12
V = lambda x, y: pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))
R_HOLE = 2.75                                   # stake-head clearance, pins are 3 mm
NOTCH_X, NOTCH_Y = 15.45, (2.36, H - 2.36)      # reader (+-17.2, -14.55): open to the long edges
HOLES = ((53.04, 6.89), (53.04, 32.23))         # reader (+-12.67, 23.04)

b = pcbnew.LoadBoard(BOARD)
for t in list(b.GetTracks()):
    b.Delete(t)
for z in list(b.Zones()):
    b.Delete(z)
for d in list(b.GetDrawings()):
    b.Delete(d)


def fp(ref):
    return b.FindFootprintByReference(ref)


def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
    return n


def set_field(f, name, text):
    fld = next((x for x in f.GetFields() if x.GetName() == name), None)
    if fld is None:
        fld = pcbnew.PCB_FIELD(f, pcbnew.FIELD_T_USER, name)
        fld.SetPosition(f.GetPosition())
        fld.SetLayer(pcbnew.F_Fab)
        f.Add(fld)
    fld.SetText(text)
    fld.SetVisible(False)


def swap(ref, lib, name, path, nets, value, lcsc=None):
    path_dir = str(here / "MagicBand.pretty") if lib == "MagicBand" else LIBS + lib + ".pretty"
    new = pcbnew.FootprintLoad(path_dir, name)
    assert new, name
    new.SetFPID(pcbnew.LIB_ID(lib, name))
    b.Add(new)
    new.SetReference(ref)
    new.SetValue(value)
    new.SetPath(path)
    for p in new.Pads():
        if p.GetNumber() in nets:
            p.SetNet(net(nets[p.GetNumber()]))
    if lcsc:
        set_field(new, "LCSC", lcsc)


# ---- footprint changes (skipped on a re-run) ----
if fp("J10"):
    old6, old10, old12, old14 = fp("J6"), fp("J10"), fp("J12"), fp("J14")
    p6, p12, p14 = (pcbnew.KIID_PATH(o.GetPath().AsString()) for o in (old10, old12, old14))
    n12 = {p.GetNumber(): p.GetNetname() for p in old12.Pads()}
    n14 = {p.GetNumber(): p.GetNetname() for p in old14.Pads() if p.GetNetname()}
    n14["SH"] = "GND"
    for o in (old6, old10, old12, old14):
        b.Delete(o)
    swap("J6", "MagicBand", "XH_4P_SMD_Vertical_C3029469", p6,
         {"1": "+5V", "2": "LED1_OUT", "3": "LED2_OUT", "4": "GND"}, "LED_BOARD_XH4", "C3029469")
    swap("J12", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", p12, n12, "SPARE_HOLES_1x04")
    swap("J14", "MagicBand", "USB_C_Receptacle_SHOUHAN_TYPE-C-16PLT-H6.5_Vertical", p14, n14,
         "USB_C_AUDIO_LOAD", "C3151748")
    for ref in ("R16", "R18"):
        fp(ref).SetValue("100R")
        set_field(fp(ref), "LCSC", "C22775")

fp("J12").SetDNP(True)
body = pcbnew.FootprintLoad(str(here / "MagicBand.pretty"), "USB_C_Receptacle_SHOUHAN_TYPE-C-16PLT-H6.5_Vertical")
fp("J14").Models().clear()
for model in body.Models():
    fp("J14").Models().push_back(model)

for f in b.GetFootprints():
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)


# ---- placement ----
def at(ref, x, y, rot=0):
    """Footprint origin."""
    f = fp(ref)
    f.SetOrientationDegrees(rot)
    f.SetPosition(V(x, y))


def mid(ref, x, y, rot=0):
    """Courtyard centre."""
    f = fp(ref)
    f.SetOrientationDegrees(rot)
    f.SetPosition(V(x, y))
    f.BuildCourtyardCaches()
    c = f.GetCourtyard(pcbnew.F_CrtYd).BBox().Centre()
    f.SetPosition(pcbnew.VECTOR2I(2 * MM(OX + x) - c.x, 2 * MM(OY + y) - c.y))


at("J2", 1.86, 9.87)                             # reader header row: the reader's own pin positions
# level dividers and reader select: one column beside the header
mid("D4", 8.2, 7.7, 90)
for i, ref in enumerate(("R15", "R13", "R11", "R12", "R10", "R8", "R9")):
    mid(ref, 8.2, 11.8 + 3.12 * i, 90)
# row above the MCU: crystal load caps, LED1 and switch resistors (1.9 mm pitch)
for i, ref in enumerate(("C1", "C2", "R16", "R17", "R20")):
    mid(ref, 11.7 + 1.9 * i, 8.3, 90)
# MCU and crystal (pins 9-16 face the header, XTAL pins top left); decoupling caps at their pins
mid("U1", 16.0, 20.0, 270)
mid("Y1", 12.65, 12.2)
mid("C3", 16.6, 12.2, 90)
mid("C4", 14.0, 26.75, 90)
mid("C8", 15.9, 26.75, 90)
# resistors right of the MCU: two rows, same pitch
mid("R19", 22.7, 14.4, 90)
mid("R18", 24.6, 14.4, 90)
mid("R1", 22.7, 19.0, 90)
mid("R4", 24.6, 19.0, 90)
mid("R5", 26.5, 19.0, 90)
# 3.3 V regulator
mid("C7", 24.7, 22.6, 180)
mid("C5", 22.15, 25.6, 90)
mid("U2", 24.7, 25.6)
mid("C6", 27.3, 25.6, 90)
# plugs along the top: LED board (12 o'clock) and power in
mid("J6", 33.0, 4.9)
mid("J8", 44.6, 4.9, 90)
# power row: TVS, bulk, reverse protection, fuse
mid("D1", 31.4, 12.0)
mid("C9", 36.5, 12.0)
mid("Q1", 41.6, 12.0, 180)
mid("F1", 46.2, 12.0)
# second row under it
mid("D2", 35.0, 15.1)
for i, (ref, rot) in enumerate((("R2", 180), ("R3", 180), ("R14", 0))):
    mid(ref, 39.4 + 3.4 * i, 15.1, rot)
# sound: caps in a row above U3 (C12 at pin 10, C11/C10 at pin 11), optional flash beside it
mid("C10", 42.8, 17.6, 90)
mid("C11", 44.5, 17.6, 90)
mid("C12", 46.2, 17.6, 90)
mid("C13", 35.6, 19.4)
mid("U4", 32.8, 23.4)
mid("U3", 42.75, 23.4, 90)
mid("J13", 51.1, 19.0, 90)
mid("J15", 51.1, 26.4, 90)
# USB: connector, ESD array on its axis, CC resistors either side, D3 over R21
at("J14", 43.625, 35.25)
mid("U5", 43.625, 30.15, 90)
mid("R6", 37.3, 35.25, 90)
mid("R7", 49.55, 35.25, 90)
mid("D3", 37.3, 30.2)
mid("R21", 37.3, 32.4)
# RF transmitter on the right end; pin 1 = DATA, EN above it, antenna pin above that
at("J3", 57.8, 17.0)
# hand-soldered holes along the bottom edge; J9 ISP
mid("J12", 6.4, 37.0, 90)
mid("J11", 4.0, 31.9, 90)
mid("J9", 26.8, 33.9, 90)


# ---- outline (no stake cutouts: the reader is staked before this board goes on) ----
def line(a, c):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*a))
    s.SetEnd(V(*c))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(MM(0.05))
    b.Add(s)


def arc(a, m_, c):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(V(*a), V(*m_), V(*c))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(MM(0.05))
    b.Add(s)


for seg in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
    line(*seg)


# ---- keepouts: no copper at the RF module's antenna pin ----
def keepout(name, x0, y0, x1, y1):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ol = z.Outline()
    ol.NewOutline()
    for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(MM(OX + p[0]), MM(OY + p[1]))
    b.Add(z)


keepout("RF antenna pin", 57.8 - 2.0, 17.0 - 7.54, W, 17.0 - 3.94)


# ---- silk ----
def text(s, x, y, layer=pcbnew.F_SilkS, size=0.8, just=None, width=None):
    """Horizontal silk text centred at (x, y); just "L"/"R": x is its left/right end as seen from the top."""
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(width or size), MM(size)))
    t.SetTextThickness(MM(0.15))
    t.SetMirrored(layer == pcbnew.B_SilkS)
    b.Add(t)
    if just:
        box = t.GetBoundingBox()
        edge = box.GetLeft() if just == "L" else box.GetRight()
        t.Move(pcbnew.VECTOR2I(MM(OX + x) - edge, 0))


def art(path, x, y, scale):
    """Filled silk polygons from JSON [{"o": outline, "h": [holes]}] in mm; (x, y) = top left of their extent."""
    data = json.loads(path.read_text())
    x0 = min(p[0] for d in data for p in d["o"])
    y0 = min(p[1] for d in data for p in d["o"])
    at_ = lambda p: (MM(OX + x + (p[0] - x0) * scale), MM(OY + y + (p[1] - y0) * scale))
    ps = pcbnew.SHAPE_POLY_SET()
    for d in data:
        i = ps.NewOutline()
        for p in d["o"]:
            ps.Append(*at_(p), i)
        for hole in d["h"]:
            h = ps.NewHole(i)
            for p in hole:
                ps.Append(*at_(p), i, h)
    ps.Fracture()                        # KiCad silk polygons have no holes: cut them into the outline
    for i in range(ps.OutlineCount()):
        one = pcbnew.SHAPE_POLY_SET()
        one.AddOutline(ps.Outline(i))
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_POLY)
        s.SetPolyShape(one)
        s.SetFilled(True)
        s.SetWidth(0)
        s.SetLayer(pcbnew.F_SilkS)
        b.Add(s)


exec((here / "scripts" / "silk.py").read_text())
pcbnew.SaveBoard(BOARD, b)
print("ok", len(b.GetFootprints()), "footprints")
