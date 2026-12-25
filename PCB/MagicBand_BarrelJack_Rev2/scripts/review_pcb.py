"""Run once with KiCad's python: applies the 2026-12-25 review changes to the board (parts, placement,
outline, silk) and removes all copper. Follow with route_board.py."""
import math
import pathlib
import pcbnew
from review_parts import NEW, CHANGE, uid

BOARD = str(pathlib.Path(__file__).resolve().parent.parent / "MagicBand_BarrelJack.kicad_pcb")
LIBS = "/home/zowen22/.local/opt/squashfs-root/usr/share/kicad/footprints/"
MM, M = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
LEFT, TOP, RIGHT, BOTTOM = -3.0, -14.5, 37.0, 25.0   # 40 x 39.5 mm

b = pcbnew.LoadBoard(BOARD)
if b.FindFootprintByReference("F1"):
    raise SystemExit("already applied")

zones = list(b.Zones())
for t in list(b.GetTracks()):
    b.Delete(t)
for z in zones:
    if not z.GetIsRuleArea():
        b.Delete(z)
        continue
    ol = z.Outline()
    xs = [M(ol.CVertex(i).x) for i in range(ol.TotalVertices())]
    for i in range(ol.TotalVertices()):
        p = ol.CVertex(i)
        x = M(p.x)
        if x <= 0.01 or max(xs) <= 0.41:
            ol.SetVertex(i, pcbnew.VECTOR2I(p.x + MM(LEFT), p.y))
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        for get, put in ((d.GetStart, d.SetStart), (d.GetEnd, d.SetEnd)):
            p = get()
            if M(p.x) <= 0.01:
                put(pcbnew.VECTOR2I(p.x + MM(LEFT), p.y))


def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
    return n


def fp(ref):
    return b.FindFootprintByReference(ref)


def load(fpid):
    lib, name = fpid.split(":")
    f = pcbnew.FootprintLoad(LIBS + lib + ".pretty", name)
    assert f, fpid
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    return f


def set_field(f, name, text):
    fld = next((x for x in f.GetFields() if x.GetName() == name), None)
    if fld is None:
        fld = pcbnew.PCB_FIELD(f, pcbnew.FIELD_T_USER, name)
        fld.SetPosition(f.GetPosition())
        fld.SetLayer(pcbnew.F_Fab)
        f.Add(fld)
    fld.SetText(text)
    fld.SetVisible(False)


# silicon rectifiers in SOD-123FL replace the Schottkys
for ref in ("D2", "D3"):
    old = fp(ref)
    new = load("Diode_SMD:D_SOD-123F")
    b.Add(new)
    new.SetReference(ref)
    new.SetPosition(old.GetPosition())
    new.SetOrientationDegrees(old.GetOrientationDegrees())
    new.SetPath(old.GetPath())
    for p in new.Pads():
        p.SetNet(old.FindPadByNumber(p.GetNumber()).GetNet())
    new.Reference().SetVisible(False)
    new.Value().SetVisible(False)
    b.Delete(old)
for ref, (value, lcsc) in CHANGE.items():
    fp(ref).SetValue(value)
    set_field(fp(ref), "LCSC", lcsc)

# nets that change on existing pads
for ref, num, name in (("J2", "1", "RDR_SS"), ("J2", "2", "RDR_SCK"), ("J2", "3", "RDR_MOSI"), ("J2", "7", "RDR_RST"),
                       ("J3", "1", "TX_DATA"), ("R3", "1", "TX_DATA"), ("J6", "3", "LED1_OUT"), ("J10", "3", "LED2_OUT"),
                       ("J11", "1", "SW_IN"), ("J8", "1", "PWR_RAW"), ("Q1", "3", "PWR_FUSED"), ("D3", "2", "VBUS_F")):
    fp(ref).FindPadByNumber(num).SetNet(net(name))


def move(ref, x, y, rot=None):
    f = fp(ref)
    f.SetPosition(V(x, y))
    if rot is not None:
        f.SetOrientationDegrees(rot)


# existing parts that make room
move("J8", 33.4, 0.95)
move("U4", 4.3, -2.4)
move("D3", 17.1, -12.3)

texts = {}
for d in b.GetDrawings():
    if isinstance(d, pcbnew.PCB_TEXT):
        texts.setdefault((d.GetText(), b.GetLayerName(d.GetLayer())), []).append(d)


def text(s, x, y, layer=pcbnew.F_SilkS, size=1.0, angle=0):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(V(size, size))
    t.SetTextThickness(MM(0.15))
    t.SetMirrored(layer == pcbnew.B_SilkS)
    t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    b.Add(t)
    return t


def shift(s, layer, x=None, y=None, near=None):
    for t in texts[s, layer]:
        p = t.GetPosition()
        if near and math.dist((M(p.x), M(p.y)), near) > 1:
            continue
        t.SetPosition(V(M(p.x) if x is None else x, M(p.y) if y is None else y))


# J8 polarity centred on the pins (pin 1 = + at x 33.4, pin 2 = GND at x 30.9)
b.Delete(texts.pop(("- +", "F.Silkscreen"))[0])
text("+", 33.4, -3.2, size=0.8)
text("-", 30.9, -3.2, size=0.8)
for t in texts["5V", "F.Silkscreen"]:
    b.Delete(t)
texts.pop(("5V", "F.Silkscreen"))
text("5V", 35.9, -3.2, size=0.8)
shift("GND", "B.Silkscreen", 30.6, 3.2, near=(30.6, 6.2))
shift("+5V", "B.Silkscreen", 33.9, 3.2)
shift("J8 POWER IN", "B.Silkscreen", 31.5, 5.2)
shift("U4 OPTIONAL", "B.Silkscreen", 4.3, -2.4)
# J3: pin 1 and the end the module's antenna pin reaches toward
text("1", 33.0, 15.95)
text("ANT", 35.15, 10.3, size=0.9)

# ---- placement of new parts: nearest spot to the target with no courtyard overlap ----


def box(item):
    r = item.GetBoundingBox()
    return M(r.GetLeft()), M(r.GetTop()), M(r.GetRight()), M(r.GetBottom())


def courtyard(f):
    r = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
    return M(r.GetLeft()), M(r.GetTop()), M(r.GetRight()), M(r.GetBottom())


def hit(a, c, gap=0.0):
    return a[0] < c[2] + gap and c[0] < a[2] + gap and a[1] < c[3] + gap and c[1] < a[3] + gap


keepouts = [box(z) for z in b.Zones() if z.GetIsRuleArea()]
silk = [box(t) for t in b.GetDrawings() if isinstance(t, pcbnew.PCB_TEXT) and t.GetLayer() == pcbnew.F_SilkS]
placed = [courtyard(f) for f in b.GetFootprints()]


def fits(f):
    c = courtyard(f)
    if any(hit(c, o) for o in placed):
        return False
    for p in f.Pads():
        r = box(p)
        if r[0] < LEFT + 0.55 or r[1] < TOP + 0.55 or r[2] > RIGHT - 0.55 or r[3] > BOTTOM - 0.55:
            return False
        if any(hit(r, k, 0.1) for k in keepouts) or any(hit(r, t, 0.05) for t in silk):
            return False
    return True


def place(f, x, y, rot):
    offs = sorted(((i * 0.2, j * 0.2) for i in range(-190, 191) for j in range(-190, 191)), key=lambda o: math.hypot(*o))
    for dx, dy in offs:
        for a in (rot, (rot + 90) % 360):
            f.SetPosition(V(x + dx, y + dy))
            f.SetOrientationDegrees(a)
            if fits(f):
                placed.append(courtyard(f))
                return (round(x + dx, 2), round(y + dy, 2), a, round(math.hypot(dx, dy), 1))
    raise SystemExit("no room for " + f.GetReference())


# existing small parts first, then the new ones, largest first
for ref, target in (("C8", (19.35, 5.6, 90)), ("D2", (26.6, -2.3, 90)), ("C9", (28.4, 5.4, 180))):
    f = fp(ref)
    placed.remove(courtyard(f))
    print(ref, place(f, *target))

order = ["F1", "U5", "D4", "R15", "R13", "R11", "R9", "R18", "R19", "R8", "R10", "R12", "R14", "R16", "R17", "R20", "R21"]
assert set(order) == set(NEW)
for ref in order:
    value, sym, fpid, lcsc, nets, target = NEW[ref]
    f = load(fpid)
    f.SetReference(ref)
    f.SetValue(value)
    f.SetPath(pcbnew.KIID_PATH("/" + uid(ref)))
    b.Add(f)
    set_field(f, "LCSC", lcsc)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    for p in f.Pads():
        p.SetNet(net(nets[p.GetNumber()]))
    print(ref, place(f, *target))

pcbnew.SaveBoard(BOARD, b)
print("ok")
