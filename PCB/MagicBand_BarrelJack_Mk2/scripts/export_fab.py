"""Gerbers zip, CPL (JLCPCB format) and renders; the BOM is maintained by hand. Run in WSL with python3; needs ~/.local/bin/kicad-cli."""
import csv
import io
import os
import pathlib
import subprocess
import tempfile
import zipfile

here = pathlib.Path(__file__).resolve().parent.parent
pcb, name = here / "MagicBand_BarrelJack.kicad_pcb", "MagicBand_BarrelJack_Mk2"
cli = os.path.expanduser("~/.local/bin/kicad-cli")
FITTED_OFF = {"J2", "J3", "J11", "J12", "J15", "U4"}
# degrees added to KiCad's rotation for JLCPCB (public correction table; rev1 checks for Q1, J9)
ROT = {"Q1": 180, "U1": 270, "U2": 180, "Y1": 0, "U3": 270, "U5": -90, "J9": -90, "J6": 180, "J8": 180}   # J6, J8: from the JLCPCB preview; J14: none known
# through-hole parts: JLCPCB wants the pin centre, KiCad reports pin 1
CENTRE = {"J8": (0, 1.25), "J9": (2.54, 1.27)}  # J8 is turned 90: pin 2 is above pin 1


def run(*a):
    subprocess.run([cli, "pcb", "export", *a, str(pcb)], check=True, stdout=subprocess.DEVNULL)


with tempfile.TemporaryDirectory() as d:
    run("gerbers", "--layers", "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts", "-o", d + "/")
    run("drill", "--excellon-separate-th", "-o", d + "/")
    with zipfile.ZipFile(here / f"{name}_Gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(d)):
            z.write(os.path.join(d, f), f)
    pos = os.path.join(d, "pos.csv")
    run("pos", "--format", "csv", "--units", "mm", "-o", pos)
    rows = [r for r in csv.DictReader(open(pos)) if r["Ref"] not in FITTED_OFF]

with open(here / f"{name}_CPL.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in rows:
        rot = (float(r["Rot"]) + ROT.get(r["Ref"], 0)) % 360
        dx, dy = CENTRE.get(r["Ref"], (0, 0))
        w.writerow([r["Ref"], f'{float(r["PosX"]) + dx:.4f}mm', f'{float(r["PosY"]) + dy:.4f}mm', r["Side"].title(), round(rot)])
for side in ("top", "bottom"):
    subprocess.run([cli, "pcb", "render", "--side", side, "--width", "1600", "--height", "900",
                    "-o", str(here / f"board_{side}.png"), str(pcb)], check=True, stdout=subprocess.DEVNULL)
print(len(rows), "placements")
