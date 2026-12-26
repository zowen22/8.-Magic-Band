"""Run once, with any Python 3: adds the speaker circuit to the schematic as labelled pins."""
import pathlib
from speaker_parts import PARTS, uid

here = pathlib.Path(__file__).resolve().parent.parent
ROOT = "bcfef247-dfd6-4ae3-b42f-2bc22ccfcf8a"
G = 1.27


def custom_pins(name):
    """[(number, pin name, x, y, angle)] in library coordinates (y up)."""
    if name == "D_Schottky":
        return [("1", "K", -3 * G, 0, 0), ("2", "A", 3 * G, 0, 180)], 1.5 * G, 1.5 * G
    if name == "WT2003H4_16S":
        names = ["CS", "DAT", "CLK", "DM", "DP", "RXD", "KEY", "AGND", "DAC", "VOUT", "VCC", "GND", "PWM+", "PWM-", "BUSY", "TXD"]
        order = [str(i) for i in range(1, 17)]
    elif name == "SPI_Flash_8":
        names = ["CS", "DO", "WP", "GND", "DI", "CLK", "HOLD", "VCC"]
        order = [str(i) for i in range(1, 9)]
    else:  # USB_C_16P
        order = ["A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12", "B1", "B4", "B5", "B6", "B7", "B8", "B9", "B12", "SH"]
        names = ["GND", "VBUS", "CC1", "D+", "D-", "SBU1", "VBUS", "GND", "GND", "VBUS", "CC2", "D+", "D-", "SBU2", "VBUS", "GND", "SHIELD"]
    half = (len(order) + 1) // 2
    pins = []
    for i, (n, pn) in enumerate(zip(order, names)):
        left = i < half
        row = i if left else len(order) - 1 - i
        y = (half - 1) * G - row * 2 * G
        pins.append((n, pn, -8 * G if left else 8 * G, y, 0 if left else 180))
    return pins, 6 * G, (half + 1) * G


def lib_symbol(lib_id):
    name = lib_id.split(":")[1]
    pins, w, h = custom_pins(name)
    fx = "(effects (font (size 1.27 1.27)))"
    p = "".join(f'\n(pin passive line (at {x:.2f} {y:.2f} {a}) (length {2*G if name != "D_Schottky" else 1.5*G:.2f}) '
                f'(name "{pn}" {fx}) (number "{n}" {fx}))' for n, pn, x, y, a in pins)
    return (f'(symbol "{lib_id}" (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            f'(property "Reference" "{name[0]}" (at 0 {h+G:.2f} 0) {fx})\n'
            f'(property "Value" "{name}" (at 0 {-h-G:.2f} 0) {fx})\n'
            f'(symbol "{name}_0_1" (rectangle (start {-w:.2f} {h:.2f}) (end {w:.2f} {-h:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))\n'
            f'(symbol "{name}_1_1"{p}))\n')


STD_PINS = {"Device:C": [("1", 0, 3.81), ("2", 0, -3.81)], "Device:R": [("1", 0, 3.81), ("2", 0, -3.81)],
            "Connector_Generic:Conn_01x02": [("1", -5.08, 0), ("2", -5.08, -2.54)]}

# sheet positions (multiples of 1.27), in the empty strip along the bottom of the A3 page
POS = {"J14": (40, 204), "U3": (90, 204), "U4": (136, 204), "D3": (20, 212), "D2": (20, 222),
       "J13": (170, 200), "J15": (170, 214), "C10": (30, 222), "C11": (48, 222), "C12": (66, 222), "C13": (84, 222),
       "R4": (102, 222), "R5": (120, 222), "R6": (138, 222), "R7": (156, 222)}


def symbol(ref):
    value, lib_id, fp, lcsc, dnp, nets, _ = PARTS[ref]
    X, Y = (round(v / G) * G for v in POS[ref])
    pins = ([(n, x, y) for n, x, y in STD_PINS[lib_id]] if lib_id in STD_PINS
            else [(n, x, y) for n, _, x, y, _ in custom_pins(lib_id.split(":")[1])[0]])
    hide = "(effects (font (size 1.27 1.27)) (hide yes))"
    out = (f'\t(symbol (lib_id "{lib_id}") (at {X:.2f} {Y:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom {"no" if ref == "J15" else "yes"}) '
           f'(on_board yes) (dnp {"yes" if dnp else "no"}) (uuid "{uid(ref)}")\n'
           f'\t\t(property "Reference" "{ref}" (at {X:.2f} {Y-15.24:.2f} 0) (effects (font (size 1.27 1.27))))\n'
           f'\t\t(property "Value" "{value}" (at {X:.2f} {Y-12.7:.2f} 0) (effects (font (size 1.27 1.27))))\n'
           f'\t\t(property "Footprint" "{fp}" (at {X:.2f} {Y:.2f} 0) {hide})\n'
           f'\t\t(property "Datasheet" "" (at {X:.2f} {Y:.2f} 0) {hide})\n'
           + (f'\t\t(property "LCSC" "{lcsc}" (at {X:.2f} {Y:.2f} 0) {hide})\n' if lcsc else "")
           + "".join(f'\t\t(pin "{n}" (uuid "{uid(ref+"/"+n)}"))\n' for n, _, _ in pins)
           + f'\t\t(instances (project "MagicBand_BarrelJack" (path "/{ROOT}" (reference "{ref}") (unit 1))))\n\t)\n')
    for n, x, y in pins:
        px, py = X + x, Y - y
        net = nets.get(n)
        if net is None:
            out += f'\t(no_connect (at {px:.2f} {py:.2f}) (uuid "{uid(ref+"/nc/"+n)}"))\n'
            continue
        if lib_id in ("Device:C", "Device:R"):
            angle, just = (90, "left") if y > 0 else (270, "right")
        else:
            angle, just = (180, "right") if x < 0 else (0, "left")
        out += (f'\t(global_label "{net}" (shape passive) (at {px:.2f} {py:.2f} {angle}) '
                f'(effects (font (size 1.27 1.27)) (justify {just})) (uuid "{uid(ref+"/label/"+n)}"))\n')
    return out


if __name__ == "__main__":
    f = here / "MagicBand_BarrelJack.kicad_sch"
    s = f.read_text(encoding="utf8")
    if uid("U3") in s:
        raise SystemExit("already added")
    custom = sorted({p[1] for p in PARTS.values() if p[1].startswith("MagicBand:")})
    i = s.index("(lib_symbols") + len("(lib_symbols")
    s = s[:i] + "\n" + "".join(lib_symbol(l) for l in custom) + s[i:]
    j = s.index("\t(sheet_instances")
    s = s[:j] + "".join(symbol(r) for r in PARTS) + s[j:]
    f.write_text(s, encoding="utf8", newline="\n")
    (here / "MagicBand.kicad_sym").write_text(
        '(kicad_symbol_lib (version 20251024) (generator "add_speaker_sch")\n'
        + "".join(lib_symbol(l).replace('"MagicBand:', '"') for l in custom) + ")\n", encoding="utf8", newline="\n")
    (here / "sym-lib-table").write_text(
        '(sym_lib_table\n  (version 7)\n  (lib (name "MagicBand")(type "KiCad")(uri "${KIPRJMOD}/MagicBand.kicad_sym")(options "")(descr "Project symbols"))\n)\n',
        encoding="utf8", newline="\n")
    print("added", len(PARTS))
