"""Parts added or changed by the 2026-12-25 adversarial review, shared by review_sch.py and review_pcb.py."""
import uuid

C_R = "Resistor_SMD:R_0603_1608Metric"
D123 = "Diode_SMD:D_SOD-123"


def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "magicband-rev2-review/" + key))


def r(value, lcsc, a, b, target, rot=90):
    return (value, "Device:R", C_R, lcsc, {"1": a, "2": b}, (*target, rot))


R1K, R2K, R330, R10K = "C21190", "C22975", "C23138", "C25804"

# ref: (value, symbol, footprint, lcsc, {pin: net}, (x, y, preferred rotation) on PCB)
NEW = {
    "F1": ("1.5A PTC 16V", "MagicBand:Polyfuse", "Fuse:Fuse_1206_3216Metric", "C883133",
           {"1": "PWR_RAW", "2": "PWR_FUSED"}, (33.6, 5.4, 180)),
    "R21": r("1R", "C22936", "VBUS", "VBUS_F", (13.7, -11.6)),
    "U5": ("USBLC6-2SC6", "MagicBand:USBLC6_2SC6", "Package_TO_SOT_SMD:SOT-23-6", "C7519",
           {"1": "USB_DM", "2": "GND", "3": "USB_DP", "4": "USB_DP", "5": "VBUS", "6": "USB_DM"}, (11.6, -3.4, 0)),
    "D4": ("1N4148W", "MagicBand:D", D123, "C81598", {"1": "D4", "2": "RDR_SS"}, (-1.4, -0.4, 90)),
    "R15": r("10k", R10K, "RDR_SS", "+3V3", (-1.4, 3.7)),
    "R9": r("2k", R2K, "RDR_RST", "GND", (-1.4, 19.4)),
    "R11": r("2k", R2K, "RDR_MOSI", "GND", (-1.4, 9.3)),
    "R13": r("2k", R2K, "RDR_SCK", "GND", (-1.4, 6.4)),
    "R8": r("1k", R1K, "D9", "RDR_RST", (-1.4, 16.2)),
    "R10": r("1k", R1K, "D11", "RDR_MOSI", (-1.4, 13.1)),
    "R12": r("1k", R1K, "D13", "RDR_SCK", (-1.4, 22.0)),
    "R14": r("1k", R1K, "D8", "TX_DATA", (29.0, 19.0)),
    "R16": r("330R", R330, "D5", "LED1_OUT", (5.0, 1.3)),
    "R17": r("10k", R10K, "D5", "GND", (2.0, 1.3)),
    "R18": r("330R", R330, "D2", "LED2_OUT", (19.35, 2.0)),
    "R19": r("10k", R10K, "D2", "GND", (15.8, -1.2)),
    "R20": r("1k", R1K, "SWITCH", "SW_IN", (24.1, 22.0)),
}
# ref: (value, lcsc) changes to existing parts
CHANGE = {"D2": ("1N4001W", "C18199085"), "D3": ("1N4001W", "C18199085"), "R3": ("2k", R2K)}
