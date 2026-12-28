"""JLCPCB files (Gerbers zip, BOM.csv, CPL.csv), renders and STEP. Run in WSL with python3."""
import csv
import os
import pathlib
import subprocess
import tempfile
import zipfile

here = pathlib.Path(__file__).resolve().parent.parent
name = "MagicBand_LEDRing"
pcb = here / f"{name}.kicad_pcb"
cli = os.path.expanduser("~/.local/bin/kicad-cli")
PARTS = {"C52941387": ("WS2812B-4020-V6", "LED_SMD_4020_side"), "C1525": ("100nF 16V X7R", "0402"),
         "C25104": ("330R 1%", "0402"), "C45783": ("22uF 25V X5R", "0805"), "C3029469": ("XH 2.5mm 4P SMD vertical", "SMD")}


def run(*a, src=pcb):
    subprocess.run([cli, *a, str(src)], check=True, stdout=subprocess.DEVNULL)


with tempfile.TemporaryDirectory() as d:
    run("pcb", "export", "gerbers", "--layers", "F.Cu,B.Cu,F.Paste,F.SilkS,F.Mask,B.Mask,Edge.Cuts", "-o", d + "/")
    run("pcb", "export", "drill", "--excellon-separate-th", "-o", d + "/")
    with zipfile.ZipFile(here / f"{name}_Gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(d)):
            z.write(os.path.join(d, f), f)
    pos = os.path.join(d, "pos.csv")
    run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "--exclude-dnp", "-o", pos)
    rows = [r for r in csv.DictReader(open(pos)) if r["Ref"][0] in "DCRJ" and r["Ref"] != "J2"]
    bom = os.path.join(d, "bom.csv")
    run("sch", "export", "bom", "--fields", "Reference,LCSC", "--labels", "Reference,LCSC", "-o", bom,
        src=here / f"{name}.kicad_sch")
    lcsc = {r["Reference"]: r["LCSC"] for r in csv.DictReader(open(bom))}

assert all(lcsc.get(r["Ref"]) in PARTS for r in rows), [r["Ref"] for r in rows if lcsc.get(r["Ref"]) not in PARTS]
with open(here / f"{name}_CPL.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in rows:      # KiCad rotations; J1 and the LEDs turned 180: JLCPCB's footprints (part pages, C3029469 and C52941387) are drawn that way round
        w.writerow([r["Ref"], f'{float(r["PosX"]):.4f}mm', f'{float(r["PosY"]):.4f}mm', "Top", round((float(r["Rot"]) + (180 if r["Ref"] == "J1" or r["Ref"].startswith("D") else 0)) % 360, 2)])
with open(here / f"{name}_BOM.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"])
    for part, (comment, footprint) in PARTS.items():
        refs = sorted((r["Ref"] for r in rows if lcsc[r["Ref"]] == part), key=lambda x: (x[0], int(x[1:])))
        w.writerow([comment, ",".join(refs), footprint, part])
        print(part, comment, len(refs))

run("pcb", "render", "--side", "top", "--width", "1600", "--height", "1600", "-o", str(here / "board_top.png"))
run("pcb", "render", "--side", "bottom", "--width", "1600", "--height", "1600", "-o", str(here / "board_bottom.png"))
run("pcb", "export", "svg", "--mode-single", "--fit-page-to-board", "--exclude-drawing-sheet", "--layers",
    "F.Cu,F.SilkS,Edge.Cuts", "-o", str(here / "layout_top.svg"))
run("pcb", "export", "svg", "--mode-single", "--fit-page-to-board", "--exclude-drawing-sheet", "--layers",
    "B.Cu,Edge.Cuts", "-o", str(here / "layout_bottom.svg"))
run("pcb", "export", "step", "--force", "--subst-models", "-o", str(here / f"{name}_board.step"))
print(len(rows), "placements")
