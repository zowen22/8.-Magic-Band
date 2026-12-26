"""Builds the .kicad_pcb from layout.json (written by design.py). Run with KiCad's python, after exporting
the netlist:  kicad-cli sch export netlist -o netlist.net MagicBand_LEDRing.kicad_sch
Then route_board.py routes what is left."""
import json
import pathlib
import re
import uuid

import pcbnew

HERE = pathlib.Path(__file__).resolve().parent.parent
NAME, LIB = "MagicBand_LEDRing", "LEDRing"
L = json.load(open(HERE / "layout.json"))
MM = pcbnew.FromMM
OX, OY = 150.0, 100.0
U = lambda *s: str(uuid.uuid5(uuid.NAMESPACE_URL, "ledring/" + "/".join(map(str, s))))


def V(x, y):  # design coordinates (+y up) -> KiCad
    return pcbnew.VECTOR2I(MM(round(OX + x, 4)), MM(round(OY - y, 4)))


# schematic nets, pin by pin
net_text = (HERE / "netlist.net").read_text()
sch = {}
for block in re.split(r"\(net\s+\(code", net_text)[1:]:
    name = re.search(r'\(name\s+"([^"]*)"\)', block).group(1).lstrip("/")
    for ref, pin in re.findall(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', block):
        sch[ref, pin] = name

board = pcbnew.NewBoard(str(HERE / f"{NAME}.kicad_pcb"))
ds = board.GetDesignSettings()
ds.SetBoardThickness(MM(0.8))
nets = {}


def net(name):
    if name not in nets:
        nets[name] = pcbnew.NETINFO_ITEM(board, name)
        board.Add(nets[name])
    return nets[name]


mismatch = []
for p in L["parts"]:
    f = pcbnew.FootprintLoad(str(HERE / f"{LIB}.pretty"), p["fp"])
    f.SetFPID(pcbnew.LIB_ID(LIB, p["fp"]))
    f.SetReference(p["ref"])
    f.SetValue(p["value"])
    board.Add(f)
    f.SetPosition(V(p["x"], p["y"]))
    f.SetOrientationDegrees(p["rot"])
    f.SetPath(pcbnew.KIID_PATH("/" + U(p["ref"])))
    f.SetField("LCSC", p["lcsc"])
    f.GetField("LCSC").SetVisible(False)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    for pad in f.Pads():
        num = pad.GetNumber()
        if not num:
            continue
        want, got = p["nets"].get(num), sch.get((p["ref"], num))
        if got is None:
            mismatch.append((p["ref"], num, want, got))
            continue
        if want != got and not (got.startswith("unconnected") and (want is None or want.startswith("unconnected"))):
            mismatch.append((p["ref"], num, want, got))
        pad.SetNet(net(got))
refs = {p["ref"] for p in L["parts"]}
mismatch += [("schematic only", r, n) for (r, n) in sch if r not in refs]
assert not mismatch, mismatch
print("schematic netlist matches the design:", len(sch), "pins")


def line(a, b, layer, w):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*a))
    s.SetEnd(V(*b))
    s.SetLayer(layer)
    s.SetWidth(MM(w))
    board.Add(s)


for ring in [L["outline"]["exterior"], *L["outline"]["holes_in_outline"]]:
    for a, b in zip(ring, ring[1:]):
        if a != b:
            line(a, b, pcbnew.Edge_Cuts, 0.05)

for name, layer, w, pts in L["tracks"]:
    for a, b in zip(pts, pts[1:]):
        if a == b:
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(V(*a))
        t.SetEnd(V(*b))
        t.SetWidth(MM(w))
        t.SetLayer(pcbnew.F_Cu if layer == "F" else pcbnew.B_Cu)
        t.SetNet(net(name))
        t.SetLocked(True)
        board.Add(t)
for name, x, y in L["vias"]:
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(V(x, y))
    v.SetWidth(MM(0.5))
    v.SetDrill(MM(0.3))
    v.SetNet(net(name))
    v.SetLocked(True)
    board.Add(v)

for s, x, y, size, angle in L["texts"]:
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(0.15))
    t.SetTextAngleDegrees(angle)
    t.SetLayer(pcbnew.F_SilkS)
    board.Add(t)

pro = (HERE / f"{NAME}.kicad_pro").read_text()
pcbnew.SaveBoard(str(HERE / f"{NAME}.kicad_pcb"), board)
(HERE / f"{NAME}.kicad_pro").write_text(pro, newline="\n")   # saving resets the rules and net classes
print("saved", len(L["parts"]), "footprints")
