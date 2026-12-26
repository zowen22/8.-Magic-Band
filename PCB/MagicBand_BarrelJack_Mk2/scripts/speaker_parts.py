"""Speaker circuit: one parts list shared by add_speaker_sch.py and add_speaker_pcb.py."""
import uuid

TOP = -14.5  # new top board edge, mm (bottom edge stays at y=25)


def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "magicband-rev2-speaker/" + key))


C, R = "Capacitor_SMD:C_0603_1608Metric", "Resistor_SMD:R_0603_1608Metric"
D = "Diode_SMD:D_SOD-123"
NC = None

USB_PINS = {"A1": "GND", "A4": "VBUS", "A5": "CC1", "A6": "USB_DP", "A7": "USB_DM", "A8": NC,
            "A9": "VBUS", "A12": "GND", "B1": "GND", "B4": "VBUS", "B5": "CC2", "B6": "USB_DP",
            "B7": "USB_DM", "B8": NC, "B9": "VBUS", "B12": "GND", "SH": "GND"}

# ref: (value, symbol, footprint, lcsc, dnp, {pin: net}, (x, y, rotation) on PCB)
PARTS = {
    "U3": ("WT2003H4-16S-A21", "MagicBand:WT2003H4_16S", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "C55213603", False,
           {"1": "FL_CS", "2": "FL_DAT", "3": "FL_CLK", "4": "USB_DM", "5": "USB_DP", "6": "SND_RX", "7": NC,
            "8": "GND", "9": NC, "10": "SND_3V3", "11": "SND_VCC", "12": "GND", "13": "SPK_P", "14": "SPK_N",
            "15": NC, "16": NC}, (20.0, -6.5, 90)),
    "U4": ("GD25Q32E_optional", "MagicBand:SPI_Flash_8", "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm", "", True,
           {"1": "FL_CS", "2": "FL_DAT", "3": "SND_3V3", "4": "GND", "5": "FL_DAT", "6": "FL_CLK",
            "7": "SND_3V3", "8": "SND_3V3"}, (8.5, -2.4, 0)),
    "C10": ("10uF", "Device:C", C, "C19702", False, {"1": "SND_VCC", "2": "GND"}, (23.8, -11.9, 90)),
    "C11": ("100nF", "Device:C", C, "C14663", False, {"1": "SND_VCC", "2": "GND"}, (22.0, -11.9, 90)),
    "C12": ("10uF", "Device:C", C, "C19702", False, {"1": "SND_3V3", "2": "GND"}, (25.6, -11.9, 90)),
    "C13": ("100nF", "Device:C", C, "C14663", False, {"1": "SND_3V3", "2": "GND"}, (14.2, -1.2, 90)),
    # D pin 1 = cathode, pin 2 = anode
    "D2": ("B5819W", "MagicBand:D_Schottky", D, "C8598", False, {"1": "SND_VCC", "2": "+5V"}, (29.0, -1.6, 0)),
    "D3": ("B5819W", "MagicBand:D_Schottky", D, "C8598", False, {"1": "SND_VCC", "2": "VBUS"}, (16.6, -12.3, 180)),
    "R4": ("10k", "Device:R", R, "C25804", False, {"1": "TXD", "2": "SND_RX"}, (17.4, -1.2, 90)),
    "R5": ("15k", "Device:R", R, "C22809", False, {"1": "SND_RX", "2": "GND"}, (19.2, -1.2, 90)),
    "R6": ("5.1k", "Device:R", R, "C23186", False, {"1": "CC1", "2": "GND"}, (13.6, -8.0, 90)),
    "R7": ("5.1k", "Device:R", R, "C23186", False, {"1": "CC2", "2": "GND"}, (1.2, -8.0, 90)),
    "J13": ("SPEAKER_2P", "Connector_Generic:Conn_01x02", "Connector_Molex:Molex_PicoBlade_53398-0271_1x02-1MP_P1.25mm_Vertical",
            "C122410", False, {"1": "SPK_P", "2": "SPK_N", "MP": NC}, (31.5, -10.5, 0)),
    "J14": ("USB_C_AUDIO_LOAD", "MagicBand:USB_C_16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            "C165948", False, USB_PINS, (7.5, TOP + 3.65, 180)),
    "J15": ("SPEAKER_SOLDER_HOLES", "Connector_Generic:Conn_01x02", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
            "", True, {"1": "SPK_P", "2": "SPK_N"}, (30.23, -5.0, 90)),
}
