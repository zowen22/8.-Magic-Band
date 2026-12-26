"""Lays out the 2026-12-26 board: reader outline 39.12 x 60 mm, stake-head clearances, new J6/J12/J14, silk.
Run with KiCad's python; it can be re-run (removes all copper, outline and silk text first).
Follow with route_board.py. Coordinates below are board-local: x 0..60 (header end = LEFT), y 0..39.12.
Reader (antenna module) coordinates map as  x = reader_y + 30,  y = reader_x + 19.56."""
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
# level dividers and reader select, beside the header
mid("D4", 8.2, 7.7, 90)
mid("R15", 8.2, 11.8, 90)
mid("R13", 8.2, 15.0, 90)
mid("R11", 8.2, 18.1, 90)
mid("R12", 8.2, 21.2, 90)
mid("R10", 8.2, 24.3, 90)
mid("R8", 8.2, 27.4, 90)
mid("R9", 8.2, 30.5, 90)
# MCU and crystal (pins 9-16 face the header, XTAL pins top left)
mid("U1", 16.0, 20.0, 270)
mid("Y1", 12.7, 12.2)
mid("C1", 10.4, 8.3, 90)
mid("C2", 12.2, 8.3, 90)
mid("R16", 14.2, 8.3, 90)
mid("R17", 16.0, 8.3, 90)
mid("C3", 16.6, 12.6, 90)
mid("C4", 18.9, 27.0, 90)
mid("C8", 20.8, 27.0, 90)
mid("R1", 22.7, 19.0, 90)
mid("R19", 22.7, 14.4, 90)
mid("R18", 24.5, 14.4, 90)
mid("R20", 22.6, 9.5, 90)
mid("R4", 24.5, 19.0, 90)
mid("R5", 26.4, 19.0, 90)
# 3.3 V regulator
mid("U2", 25.6, 25.6)
mid("C5", 22.6, 25.6, 90)
mid("C6", 28.6, 25.6, 90)
mid("C7", 24.0, 22.6, 180)
# LED board plug at the top (12 o'clock, beside the LED board's own plug)
mid("J6", 33.0, 4.9)
# power in: J8 top right, fuse, reverse protection, TVS, bulk
mid("J8", 45.2, 4.9, 90)
mid("F1", 46.6, 11.4)
mid("Q1", 42.0, 12.0, 180)
mid("R2", 42.0, 15.2, 180)
mid("C9", 36.6, 11.7)
mid("D1", 31.4, 11.7)
# sound
mid("U3", 43.6, 23.4, 90)
mid("U4", 33.0, 21.6)
mid("C13", 32.0, 17.9)
mid("C12", 38.3, 17.6, 90)
mid("D2", 35.0, 15.6)
mid("C10", 44.5, 17.3, 90)
mid("C11", 46.3, 17.3, 90)
mid("J13", 52.3, 19.0, 90)
mid("J15", 52.7, 26.4, 90)
# USB
at("J14", 43.625, 35.25)
mid("U5", 43.625, 30.2, 90)
mid("R6", 38.0, 36.0, 90)
mid("R7", 49.0, 30.2, 90)
mid("D3", 39.1, 29.2)
mid("R21", 37.3, 32.4)
# RF transmitter on the right end; pin 1 = DATA, EN above it, antenna pin above that
at("J3", 57.8, 17.0)
mid("R14", 46.9, 14.3)
mid("R3", 51.0, 12.2, 90)
# hand-soldered holes along the bottom edge; J9 ISP
mid("J12", 6.4, 37.0, 90)
mid("J11", 4.0, 31.9, 90)
mid("J9", 27.6, 33.9, 90)


# ---- outline with stake-head notches and holes ----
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


l, r = NOTCH_X - R_HOLE, NOTCH_X + R_HOLE
line((0, 0), (l, 0))
line((l, 0), (l, NOTCH_Y[0]))
arc((l, NOTCH_Y[0]), (NOTCH_X, NOTCH_Y[0] + R_HOLE), (r, NOTCH_Y[0]))
line((r, NOTCH_Y[0]), (r, 0))
line((r, 0), (W, 0))
line((W, 0), (W, H))
line((W, H), (r, H))
line((r, H), (r, NOTCH_Y[1]))
arc((r, NOTCH_Y[1]), (NOTCH_X, NOTCH_Y[1] - R_HOLE), (l, NOTCH_Y[1]))
line((l, NOTCH_Y[1]), (l, H))
line((l, H), (0, H))
line((0, H), (0, 0))
for x, y in HOLES:
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_CIRCLE)
    s.SetCenter(V(x, y))
    s.SetEnd(V(x + R_HOLE, y))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(MM(0.05))
    b.Add(s)


# ---- keepouts: no copper under a melted stake head, none at the RF module's antenna pin ----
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


k = R_HOLE + 0.5
for x, y in HOLES:
    keepout("stake head", x - k, y - k, x + k, y + k)
keepout("stake head", NOTCH_X - k, 0, NOTCH_X + k, NOTCH_Y[0] + k)
keepout("stake head", NOTCH_X - k, NOTCH_Y[1] - k, NOTCH_X + k, H)
keepout("RF antenna pin", 57.8 - 2.0, 17.0 - 7.54, W, 17.0 - 3.94)


# ---- silk ----
def text(s, x, y, layer=pcbnew.F_SilkS, size=0.8, angle=0):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(0.15))
    t.SetMirrored(layer == pcbnew.B_SilkS)
    t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    b.Add(t)


exec((here / "scripts" / "silk.py").read_text())
pcbnew.SaveBoard(BOARD, b)
print("ok", len(b.GetFootprints()), "footprints")
