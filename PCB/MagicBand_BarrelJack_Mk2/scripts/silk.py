# Silk text, executed by redesign_pcb.py (uses its text(), fp(), b). Board-local mm, seen from the top side.
F, Bk = pcbnew.F_SilkS, pcbnew.B_SilkS

# these two headers get their own labels instead of the library outline
for ref in ("J3", "J12"):
    f = fp(ref)
    for g in list(f.GraphicalItems()):
        if g.GetLayer() == F:
            f.Remove(g)

PIN = lambda ref, n: ((pcbnew.ToMM(fp(ref).FindPadByNumber(n).GetPosition().x) - OX),
                      (pcbnew.ToMM(fp(ref).FindPadByNumber(n).GetPosition().y) - OY))

# all text is horizontal, 0.8 mm (edge markers 1.0), aligned in columns and rows

# edge markers, both sides, same physical edges
for side in (F, Bk):
    text("TOP", 21.6, 1.4, side, 1.0)
    text("BOTTOM", 55.0, 37.5, side, 1.0)
    text("LEFT", 3.0, 3.0, side, 1.0)
    text("RIGHT", 56.8, 32.5, side, 1.0)

# J2 reader header (soldered from the top side, so both sides carry the names)
names = ("SDA", "SCK", "MOSI", "MISO", "NC", "GND", "RST", "3V3")
for side in (F, Bk):
    for i, n in enumerate(names):
        text(n, 3.45, PIN("J2", str(i + 1))[1], side, just="L")
    text("J2 RFID", 1.0, 6.6, side, just="L")

# J11 switch holes
for side, title in ((F, "J11 SW"), (Bk, "J11 SWITCH")):
    text(title, 1.0, 29.72, side, just="L")
    text("SW", PIN("J11", "1")[0], 33.95, side)
    text("GND", PIN("J11", "2")[0], 33.95, side)
# J12 spare holes
for side in (F, Bk):
    for n, s in (("1", "D7"), ("2", "D10"), ("3", "RX"), ("4", "TX")):
        text(s, PIN("J12", n)[0], 35.3, side)
    text("J12", 12.0, 37.0, side, just="L")

# J9 ISP
for side, x, just in ((F, 9.3, "L"), (Bk, 17.7, "R")):    # left-aligned as read from either side
    for y, s in ((29.05, "J9 ISP"), (30.57, "1 MISO 2 5V"), (32.09, "3 SCK 4 MOSI"), (33.61, "5 RST 6 GND")):
        text(s, x, y, side, just=just)
text("1", PIN("J9", "1")[0], 28.2, F)

# J6 LED board plug
for n, s in (("1", "5V"), ("2", "OUT"), ("3", "MSE"), ("4", "GND")):
    for side in (F, Bk):                         # narrow letters: the pins are 2.5 mm apart
        text(s, PIN("J6", n)[0], 10.05, side, width=0.65)
text("J6 LED", 21.9, 3.9, F)
text("BOARD", 21.9, 5.5, F)
text("J6 LED BOARD", 33.0, 11.8, Bk)

# J8 power in: pin 1 = +5V
text("+", 48.75, PIN("J8", "1")[1], F, 1.0)
text("-", 48.75, PIN("J8", "2")[1], F, 1.0)
text("J8 5V", 45.6, 9.75, F)
text("+5V", 46.4, PIN("J8", "1")[1], Bk, just="L")
text("GND", 46.4, PIN("J8", "2")[1], Bk, just="L")
text("J8 5V DC ONLY", 44.6, 11.0, Bk)

# speaker
text("J13 SPK", 51.3, 13.1, F)
text("J15 SPKR", 51.1, 29.0, F)
text("J13 SPEAKER 8R", 53.0, 16.0, Bk, just="R")
text("J15 SPEAKER 8R", 53.0, 23.7, Bk, just="R")

# J3 RF transmitter module: names in one column left of the pads
for n, s in (("4", "EN"), ("1", "DATA"), ("2", "3V3"), ("3", "GND")):
    y = PIN("J3", n)[1]
    text(s, 56.75, y, F, just="R")
    text(s, 56.75, y, Bk, just="R")
for side in (F, Bk):
    text("ANT", 57.8, 12.8, side)
    text("J3 RF", 57.4, 24.4, side)

text("J14 USB", 51.0, 35.25, F, just="L")
text("J14 AUDIO LOAD", 43.6, 28.0, Bk)
text("U4 OPT", 33.0, 23.4, F)
text("MagicBand Mk2", 34.0, 27.8, F)
text("READER THIS SIDE", 30.0, 20.0, Bk, 1.2)
text("MagicBand Mk2", 30.0, 23.0, Bk, 1.0)

art(here / "art" / "pirate_head.json", 49.9, 1.9, 0.9)
text("YO HO YO HO", 54.6, 1.0, F, 0.9, width=0.75)
text("A PIRATE'S LIFE", 54.6, 10.45, F, 0.9, width=0.7)
text("FOR ME", 54.6, 11.8, F, 0.9, width=0.75)
