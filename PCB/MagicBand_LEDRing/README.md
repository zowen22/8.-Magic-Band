# LED board (idea stage)

`LED_board_dummy.stl` is a fit dummy, not a PCB design. It is in the coordinates of the front shell 3MF, so it drops into that assembly. 0.8 mm board, 38 outer and 34 mouse side-emitting LEDs (C52941387 datasheet: 3.98 long, 2.0 tall mounted, 1.65 deep; stack 2.8 mm on a 0.8 mm board), LEDs on the reader side.

- Outline: 0.3 mm clearance to both clear walls. Narrowest web 5 mm.
- 5 holes, 3.1 mm, relative to the shell axis (file X, Y): one over the existing stake pin (25.5, -6.2), and four new symmetrical stake pins at (0, 35.3), (0, -35.3), (-34.8, 0), (34.8, 0).
- Plug: XH 4-pin, surface mount (candidate LCSC C3029469, size and JLCPCB assembly not yet checked), 12 o'clock at file (0, 27.9), 1.9 mm clear of the reader. Flat double-ended cables are reversed (pin 1 to pin 4), so set the LED board pin order from the real cable.
- Replaces the LED Host part entirely (@user 2026-12-25; nothing depends on it).
- The main board changes from two LED sockets to one XH 4-pin.
- Backup: 4 plated holes, 2.54 mm pitch, at file (-8.5, 24.2 to 31.8), one per signal, to solder wires if a cable is wrong. Solder tails on the face side need trimming flush or a shallow relief in the shell.
- `make_dummy.py` regenerates it (needs the pickled shell model from the session scratchpad).
