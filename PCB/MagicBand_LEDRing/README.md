# LED board (idea stage)

`LED_board_dummy.stl` is a fit dummy, not a PCB design. It is in the coordinates of the front shell 3MF, so it drops into that assembly. 0.8 mm board, 38 outer and 34 mouse side-emitting LEDs (4 x 2 x 1.7 mm envelope, height not yet checked against the datasheet), LEDs on the reader side.

- Outline: 0.3 mm clearance to both clear walls. Narrowest web 5 mm.
- 4 holes, 3.1 mm: one over the existing stake pin in this area, three new pin positions, relative to the shell axis (file X, Y): (-36, 6), (0, 36), (-11.75, -34).
- Plug: JST PH 4-pin (5V, GND, outer data, mouse data), reader side, at 12 o'clock, file (0, 27.75) from the axis, 3.5 mm clear of the reader; top stake pin moved to (0, 36). 2 A contacts, so keep the 40% brightness limit.
- Replaces the LED Host part entirely (@user 2026-12-25; nothing depends on it).
- The main board changes from two LED sockets to one 4-pin PH to match.
- `make_dummy.py` regenerates it (needs the pickled shell model from the session scratchpad).
