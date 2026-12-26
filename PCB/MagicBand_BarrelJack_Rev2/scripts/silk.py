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

# edge markers, both sides, same physical edges
for side in (F, Bk):
    text("TOP", 21.6, 1.3, side, 1.0)
    text("BOTTOM", 54.6, 37.6, side, 1.0)
    text("LEFT", 1.2, 4.6, side, 1.0, 90)
    text("RIGHT", 58.8, 34.0, side, 1.0, 90)

# J2 reader header (soldered from the top side, so both sides carry the names)
names = ("SDA", "SCK", "MOSI", "MISO", "NC", "GND", "RST", "3V3")
for i, n in enumerate(names):
    y = PIN("J2", str(i + 1))[1]
    text(n, 5.1, y, F)
    text(n, 5.1, y, Bk)
text("J2 RFID", 4.7, 6.4, F)
text("J2 RFID", 4.7, 6.4, Bk)

# J11 switch holes
text("J11 SW", 4.4, 29.9, F)
text("SW", 2.2, 34.0, F)
text("GND", 5.7, 34.0, F)
text("J11 SWITCH", 4.9, 29.9, Bk)
text("SW", 2.2, 34.0, Bk)
text("GND", 5.7, 34.0, Bk)
# J12 spare holes
for n, s in (("1", "D7"), ("2", "D10"), ("3", "RX"), ("4", "TX")):
    x = PIN("J12", n)[0]
    text(s, x, 35.45, F, 0.8)
    text(s, x, 35.45, Bk, 0.8)
text("J12", 11.9, 37.0, F, 0.8, 90)
text("J12", 11.9, 37.0, Bk, 0.8, 90)

# J9 ISP
for y, s in ((28.9, "J9 ISP"), (30.3, "1 MISO 2 5V"), (31.7, "3 SCK 4 MOSI"), (33.1, "5 RST 6 GND")):
    text(s, 14.6, y, F)
    text(s, 14.6, y, Bk)
text("1", PIN("J9", "1")[0], 28.2, F)

# J6 LED board plug
for n, s in (("1", "5V"), ("2", "OUT"), ("3", "MSE"), ("4", "GND")):
    text(s, PIN("J6", n)[0], 9.9, F)
    text(s, PIN("J6", n)[0], 9.9, Bk)
text("J6 LED", 21.9, 4.0, F)
text("BOARD", 21.9, 5.4, F)
text("J6 LED BOARD", 33.0, 11.8, Bk)

# J8 power in: pin 1 = +5V
text("+", 49.3, PIN("J8", "1")[1], F, 1.0)
text("-", 49.3, PIN("J8", "2")[1], F, 1.0)
text("J8 5V DC", 45.2, 9.75, F)
text("+5V", 48.6, PIN("J8", "1")[1], Bk)
text("GND", 48.6, PIN("J8", "2")[1], Bk)
text("J8 5V DC ONLY", 45.0, 11.0, Bk)

# speaker
text("J13 SPK", 54.0, 14.0, F)
text("J15 SPKR", 52.7, 28.9, F)
text("J13 SPEAKER 8R", 49.0, 16.0, Bk)
text("J15 SPEAKER 8R", 50.0, 23.7, Bk)

# J3 RF transmitter module
for n, s in (("4", "EN"), ("1", "DATA"), ("2", "3V3"), ("3", "GND")):
    y = PIN("J3", n)[1]
    text(s, 59.35, y, F, 0.8, 90)
    text(s, 55.6, y, Bk, 0.8)
text("ANT", 57.8, 10.3, F, 0.8)
text("J3 RF", 57.8, 24.6, F, 0.8)
text("J3 RF", 57.0, 24.6, Bk, 0.8)
text("ANT", 57.8, 10.3, Bk, 0.8)

text("J14 USB", 49.5, 35.0, F, 0.8, 90)
text("J14 AUDIO LOAD", 43.6, 27.8, Bk)
text("U4 OPT", 33.0, 25.4, F)
text("MagicBand REV2", 31.0, 28.0, F)
text("READER THIS SIDE", 30.0, 20.0, Bk, 1.2)
text("MagicBand REV2", 30.0, 23.0, Bk, 1.0)
