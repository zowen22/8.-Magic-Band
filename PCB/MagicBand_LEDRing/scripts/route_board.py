"""Routes what design.py did not lay by hand (data lines and pad-to-via stubs) with FreeRouting, headless.
Run with KiCad's python on a freshly built board (build_pcb.py). Power rails and tap vias are locked."""
import os
import pathlib
import subprocess
import sys
import tempfile

import pcbnew

HERE = pathlib.Path(__file__).resolve().parent.parent
PCB = HERE / "MagicBand_LEDRing.kicad_pcb"
JAVA = os.path.expanduser("~/.local/opt/jre25/bin/java")
JAR = os.path.expanduser("~/.local/opt/freerouting-2.2.4.jar")
passes = sys.argv[1] if len(sys.argv) > 1 else "60"

pro = PCB.with_suffix(".kicad_pro").read_text()
board = pcbnew.LoadBoard(str(PCB))
with tempfile.TemporaryDirectory() as d:
    dsn, ses = d + "/b.dsn", d + "/b.ses"
    assert pcbnew.ExportSpecctraDSN(board, dsn)
    subprocess.run([JAVA, "-jar", JAR, "--gui.enabled=false", "-de", dsn, "-do", ses, "-mp", passes], check=True,
                   cwd=d, stdout=open(d + "/fr.log", "w"), stderr=subprocess.STDOUT, timeout=540)
    print("\n".join(open(d + "/fr.log").read().splitlines()[-8:]))
    assert pcbnew.ImportSpecctraSES(board, ses)
pcbnew.SaveBoard(str(PCB), board)
PCB.with_suffix(".kicad_pro").write_text(pro, newline="\n")
