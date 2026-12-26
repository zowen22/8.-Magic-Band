"""Run once on the pre-speaker board with KiCad's python: grows the board upward and places the speaker circuit."""
import pathlib
import pcbnew
from speaker_parts import PARTS, TOP, uid

BOARD = str(pathlib.Path(__file__).resolve().parent.parent / "MagicBand_BarrelJack.kicad_pcb")
# names KiCad gives no-connect pins in the schematic netlist
NC_NETS = {("U3", n): f"unconnected-(U3-{p}-Pad{n})" for n, p in (("7", "KEY"), ("9", "DAC"), ("15", "BUSY"), ("16", "TXD"))}
NC_NETS.update({("J14", n): f"unconnected-(J14-{p}-Pad{n})" for n, p in (("A8", "SBU1"), ("B8", "SBU2"))})
LIBS = "/home/zowen22/.local/opt/squashfs-root/usr/share/kicad/footprints/"
MM, V = pcbnew.FromMM, lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))

b = pcbnew.LoadBoard(BOARD)
if b.FindFootprintByReference("U3"):
    raise SystemExit("already added")


def shift(p):
    """Move points that sat on or near the old top edge (y <= 0.4) up to the new one."""
    y = pcbnew.ToMM(p.y)
    return pcbnew.VECTOR2I(p.x, p.y + MM(TOP)) if y <= 0.41 else p


for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        d.SetStart(shift(d.GetStart()))
        d.SetEnd(shift(d.GetEnd()))
for z in b.Zones():
    ol = z.Outline()
    ys = [pcbnew.ToMM(ol.CVertex(i).y) for i in range(ol.TotalVertices())]
    top_strip = max(ys) <= 0.41                 # the top edge keepout strip moves whole
    for i in range(ol.TotalVertices()):
        p = ol.CVertex(i)
        y = pcbnew.ToMM(p.y)
        side_strip = z.GetIsRuleArea() and 0.39 < y < 0.41 and max(ys) > 20
        if top_strip or y <= 0.01 or side_strip:
            ol.SetVertex(i, pcbnew.VECTOR2I(p.x, p.y + MM(TOP)))
    z.UnFill()


def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
    return n


for ref, (value, sym, fpid, lcsc, dnp, nets, (x, y, rot)) in PARTS.items():
    lib, name = fpid.split(":")
    f = pcbnew.FootprintLoad(LIBS + lib + ".pretty", name)
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    f.SetReference(ref)
    f.SetValue(value)
    f.SetPath(pcbnew.KIID_PATH("/" + uid(ref)))
    b.Add(f)
    f.SetPosition(V(x, y))
    f.SetOrientationDegrees(rot)
    f.SetDNP(dnp)
    if lcsc:
        fld = pcbnew.PCB_FIELD(f, pcbnew.FIELD_T_USER, "LCSC")
        fld.SetText(lcsc)
        fld.SetVisible(False)
        fld.SetPosition(V(x, y))
        fld.SetLayer(pcbnew.F_Fab)
        f.Add(fld)
    if ref == "J15":
        f.SetExcludedFromBOM(True)
        f.SetExcludedFromPosFiles(True)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    for p in f.Pads():
        n = nets.get(p.GetNumber())
        if n:
            p.SetNet(net(n))
        elif p.GetNumber() and p.GetNumber() != "MP":
            p.SetNet(net(NC_NETS[ref, p.GetNumber()]))


def text(s, x, y, layer=pcbnew.F_SilkS, size=1.0):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(V(size, size))
    t.SetTextThickness(MM(0.15))
    t.SetMirrored(layer == pcbnew.B_SilkS)
    b.Add(t)


text("SPK", 31.5, -13.5)
text("USB", 21.5, -13.7)
for s, x, y in [("J14 AUDIO LOAD (USB-C)", 19.0, -9.5), ("J13 SPEAKER 8 OHM", 27.0, -13.2),
                ("J15 SPEAKER HOLES", 27.0, -2.0), ("U4 OPTIONAL", 9.0, -2.4)]:
    text(s, x, y, pcbnew.B_SilkS)
b.Save(BOARD)
print("ok")
