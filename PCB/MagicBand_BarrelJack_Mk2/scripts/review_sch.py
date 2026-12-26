"""Run once, any Python 3: applies the 2026-12-25 review changes to the schematic."""
import pathlib
import re
from review_parts import NEW, CHANGE, uid

here = pathlib.Path(__file__).resolve().parent.parent
ROOT = "bcfef247-dfd6-4ae3-b42f-2bc22ccfcf8a"
G = 1.27
f = here / "MagicBand_BarrelJack.kicad_sch"
s = f.read_text(encoding="utf8")
lib = (here / "MagicBand.kicad_sym").read_text(encoding="utf8")
if uid("F1") in s:
    raise SystemExit("already applied")


def relabel(old, x, y, new):
    """Rename the one global label at (x, y)."""
    global s
    pat = re.compile(r'\(global_label "%s"(?=\s*\(shape \w+\)\s*\(at %s %s )' % (re.escape(old), re.escape(x), re.escape(y)))
    s, n = pat.subn('(global_label "%s"' % new, s)
    assert n == 1, (old, x, y, n)


# the driven side keeps the MCU net name; the connector side gets its own
relabel("D4", "250.0", "32.38", "RDR_SS")
relabel("D13", "250.0", "34.92", "RDR_SCK")
relabel("D11", "250.0", "37.46", "RDR_MOSI")
relabel("D9", "250.0", "47.62", "RDR_RST")
relabel("D8", "290.0", "37.46", "TX_DATA")
relabel("D8", "360.68", "176.53", "TX_DATA")
relabel("D5", "250.0", "102.54", "LED1_OUT")
relabel("D2", "325.12", "104.14", "LED2_OUT")
relabel("SWITCH", "325.12", "127", "SW_IN")

# break the J8.1 - Q1.3 wire for the PTC
wires = re.findall(r'\n\t\(wire\s*\(pts\s*\(xy 242 [\d.]+\)\s*\(xy 242 [\d.]+\)\s*\).*?\n\t\)', s, re.S)
assert len(wires) == 1, wires
s = s.replace(wires[0], "")


def label(net, x, y, angle, just, key):
    return (f'\t(global_label "{net}" (shape passive) (at {x:.2f} {y:.2f} {angle}) '
            f'(effects (font (size 1.27 1.27)) (justify {just})) (uuid "{uid(key)}"))\n')


extra = label("PWR_RAW", 242, 130, 180, "right", "lbl/raw") + label("PWR_FUSED", 242, 182.54, 180, "right", "lbl/fused")

# symbol values / part numbers of changed parts
for ref, (value, lcsc) in CHANGE.items():
    i = s.index('(property "Reference" "%s"' % ref)
    start = s.rindex("(symbol", 0, i)
    end = s.find("\n\t(", i)
    block = s[start:end]
    block = re.sub(r'(\(property "Value" )"[^"]*"', r'\g<1>"%s"' % value, block, count=1)
    if '(property "LCSC"' in block:
        block = re.sub(r'(\(property "LCSC" )"[^"]*"', r'\g<1>"%s"' % lcsc, block, count=1)
    s = s[:start] + block + s[end:]

# silicon diodes replace the Schottkys
s = s.replace("D_Schottky", "D")
lib = lib.replace("D_Schottky", "D")
if "D_SOD-123F" not in s:
    for ref in ("D2", "D3"):
        i = s.index('(property "Reference" "%s"' % ref)
        j = s.index("Diode_SMD:D_SOD-123", i)
        s = s[:j] + "Diode_SMD:D_SOD-123F" + s[j + len("Diode_SMD:D_SOD-123"):]
# D3 is now fed through R21
relabel("VBUS", "24.13", "212.09", "VBUS_F")


def custom_pins(name):
    if name in ("D", "Polyfuse"):
        return [("1", "K" if name == "D" else "1", -3 * G, 0, 0), ("2", "A" if name == "D" else "2", 3 * G, 0, 180)], 1.5 * G, 1.5 * G
    order = [("1", "IO1"), ("2", "GND"), ("3", "IO2"), ("4", "IO2"), ("5", "VBUS"), ("6", "IO1")]
    pins = []
    for i, (n, pn) in enumerate(order):
        left = i < 3
        y = 2 * G - (i if left else 5 - i) * 2 * G
        pins.append((n, pn, -8 * G if left else 8 * G, y, 0 if left else 180))
    return pins, 6 * G, 4 * G


def lib_symbol(name):
    pins, w, h = custom_pins(name)
    fx = "(effects (font (size 1.27 1.27)))"
    p = "".join(f'\n(pin passive line (at {x:.2f} {y:.2f} {a}) (length {1.5*G if name != "USBLC6_2SC6" else 2*G:.2f}) '
                f'(name "{pn}" {fx}) (number "{n}" {fx}))' for n, pn, x, y, a in pins)
    return (f'(symbol "MagicBand:{name}" (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            f'(property "Reference" "{name[0]}" (at 0 {h+G:.2f} 0) {fx})\n'
            f'(property "Value" "{name}" (at 0 {-h-G:.2f} 0) {fx})\n'
            f'(symbol "{name}_0_1" (rectangle (start {-w:.2f} {h:.2f}) (end {w:.2f} {-h:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))\n'
            f'(symbol "{name}_1_1"{p}))\n')


new_syms = ["Polyfuse", "USBLC6_2SC6"]
i = s.index("(lib_symbols") + len("(lib_symbols")
s = s[:i] + "\n" + "".join(lib_symbol(n) for n in new_syms) + s[i:]
lib = lib.rstrip().rstrip(")") + "".join(lib_symbol(n).replace('"MagicBand:', '"') for n in new_syms) + ")\n"

out = ""
for k, (ref, (value, sym, fp, lcsc, nets, _)) in enumerate(NEW.items()):
    X = round((25 + (k % 10) * 25) / G) * G
    Y = round((248 + (k // 10) * 22) / G) * G
    if sym == "Device:R":
        pins = [("1", 0, 3.81), ("2", 0, -3.81)]
    else:
        pins = [(n, x, y) for n, _, x, y, _ in custom_pins(sym.split(":")[1])[0]]
    hide = "(effects (font (size 1.27 1.27)) (hide yes))"
    out += (f'\t(symbol (lib_id "{sym}") (at {X:.2f} {Y:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom yes) '
            f'(on_board yes) (dnp no) (uuid "{uid(ref)}")\n'
            f'\t\t(property "Reference" "{ref}" (at {X:.2f} {Y-10.16:.2f} 0) (effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Value" "{value}" (at {X:.2f} {Y-7.62:.2f} 0) (effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Footprint" "{fp}" (at {X:.2f} {Y:.2f} 0) {hide})\n'
            f'\t\t(property "Datasheet" "" (at {X:.2f} {Y:.2f} 0) {hide})\n'
            f'\t\t(property "LCSC" "{lcsc}" (at {X:.2f} {Y:.2f} 0) {hide})\n'
            + "".join(f'\t\t(pin "{n}" (uuid "{uid(ref+"/"+n)}"))\n' for n, _, _ in pins)
            + f'\t\t(instances (project "MagicBand_BarrelJack" (path "/{ROOT}" (reference "{ref}") (unit 1))))\n\t)\n')
    for n, x, y in pins:
        px, py = X + x, Y - y
        angle, just = ((90, "left") if y > 0 else (270, "right")) if sym == "Device:R" else ((180, "right") if x < 0 else (0, "left"))
        out += label(nets[n], px, py, angle, just, ref + "/label/" + n)

j = s.index("\t(sheet_instances")
s = s[:j] + out + extra + s[j:]
f.write_text(s, encoding="utf8", newline="\n")
(here / "MagicBand.kicad_sym").write_text(lib, encoding="utf8", newline="\n")
print("added", len(NEW))
