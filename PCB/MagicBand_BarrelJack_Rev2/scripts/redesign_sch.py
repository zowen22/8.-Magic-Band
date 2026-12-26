"""Run once, any Python 3: 2026-12-26 redesign of the schematic. J6 + J10 become one XH 4-pin (J6),
J12 becomes through holes, J14 the vertical USB-C, R16/R18 become 100R."""
import pathlib
import re
import uuid

f = pathlib.Path(__file__).resolve().parent.parent / "MagicBand_BarrelJack.kicad_sch"
s = f.read_text(encoding="utf8")
if "XH_4P_SMD" in s:
    raise SystemExit("already applied")


def blocks(s):
    depth, out, start, quoted, i = 0, [], 0, False, 0
    while i < len(s):
        c = s[i]
        if quoted:
            if c == "\\":
                i += 1
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c == "(":
            depth += 1
            if depth == 2:
                start = i
        elif c == ")":
            if depth == 2:
                out.append((start, i + 1))
            depth -= 1
        i += 1
    return out


def at(b):
    m = re.search(r"\(at ([\d.]+) ([\d.]+)", b)
    return (round(float(m[1]), 2), round(float(m[2]), 2)) if m else None


def prop(b, name, value):
    b, n = re.subn(r'(\(property "%s" )"[^"]*"' % name, r'\g<1>"%s"' % value, b, count=1)
    assert n == 1, (name, value)
    return b


def ref(b):
    m = re.search(r'\(property "Reference" "([^"]*)"', b)
    return m[1] if b.startswith("(symbol") and m else None


out, pos, done = "", 0, set()
for a, z in blocks(s):
    b = s[a:z]
    keep = b
    r = ref(b)
    if r == "J6" or (r and r.startswith("#PWR") and at(b) in ((247.46, 97.46), (255.08, 100.0))):
        keep = ""
        done.add("j6" if r == "J6" else r)
    elif b.startswith("(wire") and re.search(r"\(xy 244\.92 (97\.46|100\.0|102\.54)\)", b):
        keep = ""
    elif b.startswith('(global_label "LED1_OUT"') and at(b) == (250.0, 102.54):
        keep = ""
        done.add("label")
    elif b.startswith("(no_connect") and at(b) == (330.2, 106.68):
        keep = ""
        done.add("nc")
    elif r == "J10":
        keep = b.replace('"J10"', '"J6"')
        keep = prop(keep, "Value", "LED_BOARD_XH4")
        keep = prop(keep, "LCSC", "C3029469")
        keep = prop(keep, "Footprint", "MagicBand:XH_4P_SMD_Vertical_C3029469")
        done.add("j10")
    elif r == "#PWRJ102":  # ground moves from pin 2 to pin 4
        keep = b.replace("101.6 0)", "106.68 0)").replace("93.98 0)", "99.06 0)").replace("106.68 0)\n", "111.76 0)\n", 1)
        keep = re.sub(r"\(at 325\.12 [\d.]+ 0\)", "(at 325.12 106.68 0)", keep)
        done.add("gnd")
    elif r == "J12":
        keep = prop(prop(b, "Value", "SPARE_HOLES_1x04"), "Footprint",
                    "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
        done.add("j12")
    elif r == "J14":
        keep = prop(prop(b, "Footprint", "MagicBand:USB_C_Receptacle_SHOUHAN_TYPE-C-16PLT-H6.5_Vertical"),
                    "LCSC", "C3151748")
        done.add("j14")
    elif r in ("R16", "R18"):
        keep = prop(prop(b, "Value", "100R"), "LCSC", "C22775")
        done.add(r)
    out += s[pos:a] + keep
    pos = z
out += s[pos:]
assert {"j6", "j10", "j12", "j14", "R16", "R18", "label", "nc", "gnd"} <= done, done
uid = lambda k: str(uuid.uuid5(uuid.NAMESPACE_URL, "magicband-rev2-redesign/" + k))
extra = (f'\t(global_label "LED1_OUT" (shape passive) (at 325.12 101.6 180) (effects (font (size 1.27 1.27)) (justify right)) (uuid "{uid("led1")}"))\n'
         f'\t(wire (pts (xy 325.12 106.68) (xy 330.2 106.68)) (stroke (width 0) (type default)) (uuid "{uid("gndw")}"))\n')
# the old wire to pin 2 stays and now carries LED1_OUT
i = out.index("\t(sheet_instances")
f.write_text(out[:i] + extra + out[i:], encoding="utf8", newline="\n")
print("ok", sorted(done))
