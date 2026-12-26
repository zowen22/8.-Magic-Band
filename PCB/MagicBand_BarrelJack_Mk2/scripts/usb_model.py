"""Plain box body (8.94 x 3.16 x 6.5 mm) for the vertical USB-C socket, so the STEP and renders show its volume.
Reuses the STEP writer of the LED ring board (read only). Needs numpy."""
import pathlib
import numpy as np

here = pathlib.Path(__file__).resolve().parent.parent
src = (here.parent / "MagicBand_LEDRing" / "scripts" / "design.py").read_text(encoding="utf8")
exec(src[src.index("def step_box"):src.index('(HERE / "3d").mkdir')])
(here / "3d" / "USB_C_vertical_box.step").write_text(step_box(-4.47, -1.58, 0.0, 4.47, 1.58, 6.5, (0.7, 0.7, 0.72)), newline="\n")
