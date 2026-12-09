"""Generate the schematics for every board in the keyboard.

Run from the repository root with KiCad's Python:
    & "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/schgen/build.py [board ...]

Pin maps for the inter-board connectors follow docs/architecture.md.
"""
import json
import os
import sys

import schgen
from schgen import Board, NC, REPO

OUT = os.path.join(REPO, "pcb")

# Footprints for parts imported from LCSC (their symbols carry no footprint field)
schgen.FP_DEFAULTS.update({
    "keyboard:BQ24074RGTR": "Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm",  # KiCad standard: the imported pads were too wide
    "keyboard:FE1.1S": "keyboard:SSOP-28_L9.9-W3.9-P0.635-LS6.0-BL-1",
    "keyboard:TPS25810RVCR": "keyboard:WQFN-20_L4.0-W3.0-P0.50-BL-EP",
    "keyboard:MAX17048G+T10": "keyboard:TDFN-8_L2.0-W2.0-P0.50-BL-EP1.2",
    "keyboard:E73-2G4M08S1C": "keyboard:WIRELM-SMD_E73-2G4M08S1C",
    "keyboard:BM83SM1-00TA": "keyboard:COMM-SMD_BM83SM1-00AA",
    "keyboard:PCM2912APJTR": "keyboard:TQFP-32_L7.0-W7.0-P0.80-LS9.0-TL",
    "keyboard:TS5A23157DGSR": "keyboard:MSOP-10_L3.0-W3.0-P0.50-LS5.0-BL",
    "keyboard:TPA6138A2PWR": "keyboard:TSSOP-14_L5.0-W4.4-P0.65-LS6.4-BL",
    "keyboard:MT3608": "keyboard:SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL",
    "keyboard:DRV5032FBDBZR": "keyboard:SOT-23_L2.9-W1.3-P1.90-LS2.4-BR",
    "LED:SK6812MINI": "LED_SMD:LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount",
    "Connector_Audio:AudioJack4": "Connector_Audio:Jack_3.5mm_KoreanHropartsElec_PJ-320D-4A_Horizontal",
    "Device:Buzzer": "Buzzer_Beeper:MagneticBuzzer_CUI_CMT-8504-100-SMT",
})

# Common footprints
SOT23 = "Package_TO_SOT_SMD:SOT-23_Handsoldering"     # hand-solder pad variants
SOT235 = "Package_TO_SOT_SMD:SOT-23-5_HandSoldering"
SOT236 = "Package_TO_SOT_SMD:SOT-23-6_Handsoldering"
MH = "MountingHole:MountingHole_2.2mm_M2_Pad_Via"
TP = "TestPoint:TestPoint_Pad_D1.5mm"
HDR127 = "Connector_PinHeader_1.27mm:PinHeader_2x%02d_P1.27mm_Vertical"
SKT127 = "Connector_PinSocket_1.27mm:PinSocket_2x%02d_P1.27mm_Vertical"
MICROFIT = {3: "Connector_Molex:Molex_Micro-Fit_3.0_43045-0600_2x03_P3.00mm_Horizontal",
            5: "Connector_Molex:Molex_Micro-Fit_3.0_43045-1000_2x05_P3.00mm_Horizontal",
            6: "Connector_Molex:Molex_Micro-Fit_3.0_43045-1200_2x06_P3.00mm_Horizontal",
            8: "Connector_Molex:Molex_Micro-Fit_3.0_43045-1600_2x08_P3.00mm_Horizontal"}
USBC = "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal"
XTAL3225 = "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"

# ---------------------------------------------------------------------------
# Inter-board connector pin maps (docs/architecture.md)
# ---------------------------------------------------------------------------
J_PWR_MAP = {
    1: "VLED", 2: "VLED", 3: "VLED", 4: "VLED", 5: "GND", 6: "GND", 7: "VSYS", 8: "VSYS",
    9: "VSYS", 10: "GND", 11: "+3V3", 12: "+3V3", 13: "GND", 14: "GND", 15: "USB_DP", 16: "AUD_DP",
    17: "USB_DN", 18: "AUD_DN", 19: "GND", 20: "GND", 21: "VBUS_SENSE", 22: "VBUS_AUD",
    23: "CC1_SENSE", 24: "CC2_SENSE", 25: "I2C_SDA", 26: "I2C_SCL", 27: "LED_EN", 28: "CHG_STAT",
    29: "PGOOD", 30: "FG_ALRT", 31: "PT_FAULT", 32: "GND", 33: "CHG_FAST", 34: NC,
}
J_CORE_A_MAP = {
    1: "+3V3", 2: "+3V3", 3: "GND", 4: "GND", 5: "USB_DP", 6: "VBUS_SENSE", 7: "USB_DN", 8: "NRESET",
    9: "GND", 10: "GND", 11: "DISP_SCK", 12: "DISP_MOSI", 13: "DISP_CS", 14: "DISP_DC",
    15: "DISP_BL_PWM", 16: "RGB_DATA", 17: "GND", 18: "GND", 19: "I2C_SDA", 20: "I2C_SCL",
    21: "GND", 22: NC,
}
J_CORE_B_MAP = {
    1: "ROW0", 2: "ROW1", 3: "ROW2", 4: "ROW3", 5: "ROW4", 6: "ROW5", 7: "SR_DATA", 8: "SR_CLK",
    9: "SR_LATCH", 10: "GND", 11: "ENC_A", 12: "ENC_B", 13: "INT_TOUCH", 14: "INT_PROX",
    15: "INT_ACCEL", 16: "INT_EXP", 17: "INT_FADER", 18: "INT_AUDIO", 19: "CC1_SENSE",
    20: "CC2_SENSE", 21: "BUZZER_PWM", 22: "GND",
}
FADER_MAP = {1: "VSYS", 2: "VSYS", 3: "VSYS", 4: "GND", 5: "GND", 6: "GND", 7: "+3V3",
             8: "I2C_SDA", 9: "I2C_SCL", 10: "INT_FADER"}
DISPLAY_MAP = {1: "+3V3", 2: "+3V3", 3: "GND", 4: "DISP_CS", 5: "DISP_RST", 6: "GND", 7: "INT_TOUCH",
               8: "TOUCH_RST", 9: "GND", 10: "DISP_SCK", 11: "DISP_MOSI", 12: "DISP_DC",
               13: "DISP_BL_PWM", 14: "I2C_SDA", 15: "I2C_SCL", 16: "GND"}
AUDIO_MAP = {1: "VSYS", 2: "VSYS", 3: "GND", 4: "GND", 5: "VBUS_AUD", 6: "+3V3", 7: "AUD_DP",
             8: "AUD_DN", 9: "I2C_SDA", 10: "I2C_SCL", 11: "INT_AUDIO", 12: "GND"}
TOGGLE_MAP = {1: "TOGGLE1", 2: "TOGGLE2", 3: "TOGGLE3", 4: "TOGGLE4", 5: "GND", 6: "+3V3"}


def conn(b, ref, value, fp, mapping, rows):
    sym = "Connector_Generic:Conn_02x%02d_Odd_Even" % rows
    b.add(sym, ref, value, fp, {str(k): v for k, v in mapping.items()})


def swd_header(b, ref, swdio, swclk, nrst, vref="+3V3"):
    """10-pin Cortex debug header (1.27 mm)."""
    b.add("Connector_Generic:Conn_02x05_Odd_Even", ref, "SWD (Cortex 10-pin)", HDR127 % 5,
          {"1": vref, "2": swdio, "3": "GND", "4": swclk, "5": "GND", "6": NC, "7": NC, "8": NC,
           "9": "GND", "10": nrst})


def holes(b, prefix, n, net="GND"):
    for i in range(1, n + 1):
        b.add("Mechanical:MountingHole_Pad", "%s%d" % (prefix, i), "M2", MH, {"1": net})


# ---------------------------------------------------------------------------
# Power/USB module
# ---------------------------------------------------------------------------
def power():
    b = Board("power", "Power/USB module")
    b.note("Shared by both halves. Plugs into the main board through J_PWR (pin map: docs/architecture.md).")
    b.note("Values marked 'verify' depend on datasheet constants; see docs/schematic/01-power.md.")

    b.group("Board connector, mounting, test points")
    conn(b, "J_PWR", "1.27mm 2x17 header (pin 34 removed)", HDR127 % 17, J_PWR_MAP, 17)
    holes(b, "H", 2)
    for i, net in enumerate(("VBUS", "VSYS", "+BATT", "+3V3", "VLED"), 1):
        b.add("Connector:TestPoint", "TP%d" % i, net, TP, {"1": net})
    for net in ("GND", "VBUS_RAW", "VBUS", "VSYS", "+BATT", "BATT_RAW"):
        b.flag(net)

    b.group("Host USB-C input, fuse, ESD, CC sense")
    b.add("Connector:USB_C_Receptacle_USB2.0_16P", "J1", "USB4105-GF-A (host)", USBC,
          {"VBUS": "VBUS_RAW", "GND": "GND", "CC1": "CC1", "CC2": "CC2", "D+": "USB_IN_DP",
           "D-": "USB_IN_DN", "SBU1": NC, "SBU2": NC, "SHIELD": "GND"}, MPN="USB4105-GF-A")
    b.add("Device:Polyfuse", "F1", "PTC 3A hold", "Fuse:Fuse_1812_4532Metric", {"1": "VBUS_RAW", "2": "VBUS"})
    b.C("C3", "1uF", "VBUS", "GND")
    b.add("Power_Protection:USBLC6-2SC6", "U1", "USBLC6-2SC6", SOT236,
          {"I/O1": "USB_IN_DP", "I/O2": "USB_IN_DN", "VBUS": "VBUS", "GND": "GND"})
    b.R("R1", "5.1k 1%", "CC1", "GND")
    b.R("R2", "5.1k 1%", "CC2", "GND")
    b.R("R3", "10k", "CC1", "CC1_SENSE")
    b.R("R4", "10k", "CC2", "CC2_SENSE")
    b.C("C1", "10nF", "CC1_SENSE", "GND")
    b.C("C2", "10nF", "CC2_SENSE", "GND")
    b.add("Device:FerriteBead", "FB2", "600R@100MHz", "Inductor_SMD:L_0603_1608Metric_Pad1.05x0.95mm_HandSolder", {"1": "VBUS", "2": "VBUS_SENSE"})
    b.C("C21", "1uF", "VBUS_SENSE", "GND")
    b.add("Device:FerriteBead", "FB1", "600R@100MHz", "Inductor_SMD:L_0603_1608Metric_Pad1.05x0.95mm_HandSolder", {"1": "VBUS", "2": "VBUS_AUD"})

    b.group("USB 2.0 hub (FE1.1s, bus powered, verify against current datasheet)")
    b.add("keyboard:FE1.1S", "U5", "FE1.1S-BSOP28BCN", "",
          {"VSS": "GND", "XOUT": "HUB_XO", "XIN": "HUB_XI", "DM1": "USB_DN", "DP1": "USB_DP",
           "DM2": "PT_DN", "DP2": "PT_DP", "DM3": "AUD_DN", "DP3": "AUD_DP", "DM4": NC, "DP4": NC,
           "NC": NC, "REXT": "HUB_REXT", "DMU": "USB_IN_DN", "DPU": "USB_IN_DP", "XRSTJ": "HUB_RSTJ",
           "VBUSM": "HUB_VBUSM", "BUSJ": "GND", "VDD5": "VBUS", "VD33F": "HUB_3V3", "DRV": NC,
           "LED1": NC, "LED2": NC, "PWRJ": NC, "OVCJ": "HUB_OVCJ", "TESTJ": NC}, LCSC="C9359")
    b.add("Device:Crystal_GND24", "Y1", "12MHz", XTAL3225, {"1": "HUB_XI", "3": "HUB_XO", "G": "GND"})
    b.C("C22", "20pF", "HUB_XI", "GND")
    b.C("C23", "20pF", "HUB_XO", "GND")
    b.R("R20", "2.7k 1%", "HUB_REXT", "GND")
    b.R("R21", "10k", "HUB_3V3", "HUB_RSTJ")
    b.C("C24", "100nF", "HUB_RSTJ", "GND")
    b.R("R22", "10k", "VBUS", "HUB_VBUSM")
    b.R("R23", "20k", "HUB_VBUSM", "GND")
    b.C("C25", "2.2uF", "VBUS", "GND")
    b.C("C26", "100nF", "VBUS", "GND")
    b.C("C27", "10uF", "HUB_3V3", "GND", "0805")
    b.C("C28", "100nF", "HUB_3V3", "GND")
    b.R("R24", "10k", "HUB_3V3", "HUB_OVCJ")

    b.group("USB-C passthrough port (TPS25810 source controller)")
    b.add("keyboard:TPS25810RVCR", "U6", "TPS25810RVCR", "",
          {"~{FAULT}": "PT_FAULT", "IN1": "VBUS", "IN2": "VBUS", "AUX": "VBUS", "EN": "VBUS",
           "CHG": "GND", "CHG_HI": "GND", "REF_RTN": "PT_REF_RTN", "REF": "PT_REF", "CC1": "PT_CC1",
           "GND": "GND", "CC2": "PT_CC2", "OUT": "PT_VBUS", "~{DEBUG}": NC, "~{AUDIO}": NC,
           "~{POL}": NC, "~{UFP}": NC, "~{LD_DET}": NC, "EP": "GND"}, LCSC="C473913")
    b.R("R25", "100k 1% 100ppm", "PT_REF", "PT_REF_RTN")
    b.C("C29", "2.2uF", "VBUS", "GND")
    b.C("C30", "100nF", "VBUS", "GND")
    b.C("C31", "6.8uF", "PT_VBUS", "GND", "0805")
    b.add("Connector:USB_C_Receptacle_USB2.0_16P", "J3", "USB4105-GF-A (passthrough)", USBC,
          {"VBUS": "PT_VBUS", "GND": "GND", "CC1": "PT_CC1", "CC2": "PT_CC2", "D+": "PT_DP",
           "D-": "PT_DN", "SBU1": NC, "SBU2": NC, "SHIELD": "GND"}, MPN="USB4105-GF-A")
    b.add("Power_Protection:USBLC6-2SC6", "U7", "USBLC6-2SC6", SOT236,
          {"I/O1": "PT_DP", "I/O2": "PT_DN", "VBUS": "PT_VBUS", "GND": "GND"})

    b.group("Charger (BQ24074) and battery")
    b.add("keyboard:BQ24074RGTR", "U2", "BQ24074RGTR", "",
          {"TS": "NTC", "BAT": "+BATT", "~{CE}": "GND", "EN2": "CHG_FAST", "EN1": "CHG_EN1",
           "~{PGOOD}": "PGOOD", "VSS": "GND", "~{CHG}": "CHG_STAT", "OUT": "VSYS", "ILIM": "CHG_ILIM",
           "IN": "VBUS", "TMR": "CHG_TMR", "ITERM": NC, "ISET": "CHG_ISET", "EP": "GND"}, LCSC="C54313")
    b.C("C4", "1uF 25V", "VBUS", "GND")
    b.C("C5", "10uF", "VSYS", "GND", "0805")
    b.C("C6", "10uF", "+BATT", "GND", "0805")
    b.R("R5", "887R 1% (1.0A, verify)", "CHG_ISET", "GND")
    b.R("R6", "1.1k 1% (1.4A, verify)", "CHG_ILIM", "GND")
    b.R("R7", "75k (~10h, verify)", "CHG_TMR", "GND")
    b.R("R8", "10k", "+3V3", "CHG_STAT")
    b.R("R9", "10k", "+3V3", "PGOOD")
    # Input limit: default 500 mA (EN2=0, EN1=1); firmware sets CHG_FAST after reading CC sense -> ILIM mode (EN2=1, EN1=0)
    b.R("R14", "100k", "CHG_FAST", "GND")
    b.R("R15", "100k", "VBUS", "CHG_EN1")
    b.add("Transistor_FET:2N7002", "Q5", "2N7002", SOT23, {"G": "CHG_FAST", "S": "GND", "D": "CHG_EN1"})
    b.add("Connector_Generic:Conn_01x03", "J2", "Battery (Micro-Fit 3.0)",
          "Connector_Molex:Molex_Micro-Fit_3.0_43650-0300_1x03_P3.00mm_Horizontal",
          {"Pin_1": "BATT_RAW", "Pin_2": "NTC", "Pin_3": "GND"})
    b.add("Transistor_FET:Q_PMOS_GSD", "Q1", "Si2333CDS (reverse polarity)", SOT23,
          {"G": "Q1_G", "S": "+BATT", "D": "BATT_RAW"})
    b.R("R13", "10k", "Q1_G", "GND")

    b.group("Fuel gauge (MAX17048)")
    b.add("keyboard:MAX17048G+T10", "U3", "MAX17048G+T10", "",
          {"CTG": "GND", "CELL": "+BATT", "VDD": "+BATT", "GND": "GND", "~{ALRT}": "FG_ALRT",
           "QSTRT": "GND", "SCL": "I2C_SCL", "SDA": "I2C_SDA", "EP": "GND"}, LCSC="C2682616")
    b.C("C7", "1uF", "+BATT", "GND")

    b.group("3.3 V regulator and power switch")
    b.add("Regulator_Linear:AP2112K-3.3", "U4", "AP2112K-3.3", SOT235,
          {"VIN": "VSYS", "GND": "GND", "EN": "LDO_EN", "NC": NC, "VOUT": "+3V3"})
    b.C("C8", "10uF", "VSYS", "GND", "0805")
    b.C("C9", "10uF", "+3V3", "GND", "0805")
    b.add("Switch:SW_SPDT", "SW1", "MSK12C02 (power)", "Button_Switch_SMD:SW_SPDT_PCM12",
          {"A": "VSYS", "B": "LDO_EN", "C": "GND"})

    b.group("LED rail: USB or battery, switched")
    b.add("Device:D_Schottky", "D1", "SS54", "Diode_SMD:D_SMC", {"A": "VBUS", "K": "VLED_SRC"})
    b.add("Transistor_FET:AO3401A", "Q2", "AO3401A (load share)", SOT23,
          {"G": "VBUS", "S": "VLED_SRC", "D": "+BATT"})
    b.R("R10", "100k", "VBUS", "GND")
    b.add("Transistor_FET:AO3401A", "Q3", "AO3401A (LED switch)", SOT23,
          {"G": "Q3_G", "S": "VLED_SRC", "D": "VLED"})
    b.R("R11", "100k", "Q3_G", "VLED_SRC")
    b.C("C10", "10nF", "Q3_G", "VLED_SRC")
    b.add("Transistor_FET:2N7002", "Q4", "2N7002", SOT23, {"G": "LED_EN", "S": "GND", "D": "Q3_G"})
    b.R("R12", "10k (overrides expander pull-up)", "LED_EN", "GND")
    b.C("C11", "100uF 10V", "VLED", "GND", "1210")
    return b


# ---------------------------------------------------------------------------
# Core module (nRF52840)
# ---------------------------------------------------------------------------
NRF_PINS = {
    "P0.13": "DISP_SCK", "P15": "DISP_MOSI", "P17": "DISP_CS", "P0.20": "DISP_DC",
    "P0.22": "DISP_BL_PWM", "P0.24": "RGB_DATA", "P0.06": "SR_DATA", "P0.08": "SR_CLK",
    "P0.26": "SR_LATCH", "P12": "I2C_SDA", "P0.07": "I2C_SCL",
    "P1.00": "ROW0", "P1.02": "ROW1", "P1.04": "ROW2", "P1.06": "ROW3", "P1.09": "ROW4", "P1.11": "ROW5",
    "P1.10": "ENC_A", "P1.13": "ENC_B",
    "AI5": "INT_TOUCH", "AI6": "INT_PROX", "AI7": "INT_ACCEL", "AI4": "INT_EXP", "AI2": "INT_FADER",
    "AI3": "INT_AUDIO", "AI0": "CC1_SENSE", "P0.03": "CC2_SENSE", "NF1": "BUZZER_PWM",
    "NF2": NC, "XL1": "I2C2_SDA", "XL2": "I2C2_SCL",   # second I2C bus: the two STM32s (no 32 kHz crystal; firmware uses the RC oscillator)
    "VCC": "+3V3", "VDH": "+3V3", "DCH": NC, "GND": "GND", "RST": "NRESET", "VBS": "VBUS_SENSE",
    "D-": "USB_DN", "D+": "USB_DP", "SWD": "SWDIO", "SWC": "SWDCLK",
}


def core():
    b = Board("core", "Core module (nRF52840)", paper="A3")
    b.note("nRF52840 in normal-voltage mode: VDDH tied to VDD (3.3 V). P0.09 (NF1) needs NFC pins set as GPIO in firmware.")
    b.group("nRF52840 module")
    b.add("keyboard:E73-2G4M08S1C", "U1", "E73-2G4M08S1C", "", NRF_PINS, LCSC="C356849")
    b.C("C1", "4.7uF", "+3V3", "GND", "0805")
    b.C("C2", "100nF", "+3V3", "GND")
    b.C("C3", "1uF", "VBUS_SENSE", "GND")
    b.add("Switch:SW_Push", "SW1", "Reset", "Button_Switch_SMD:SW_SPST_PTS810", {"1": "NRESET", "2": "GND"})
    b.C("C4", "100nF", "NRESET", "GND")
    b.group("Connectors and debug")
    conn(b, "J_CORE_A", "1.27mm 2x11 header (pin 22 removed)", HDR127 % 11, J_CORE_A_MAP, 11)
    conn(b, "J_CORE_B", "1.27mm 2x11 header", HDR127 % 11, J_CORE_B_MAP, 11)
    swd_header(b, "J1", "SWDIO", "SWDCLK", "NRESET")
    holes(b, "H", 2)
    b.flag("+3V3")
    b.flag("GND")
    return b


# ---------------------------------------------------------------------------
# Fader module
# ---------------------------------------------------------------------------
def fader():
    b = Board("fader", "Fader module (2 x motorized fader)", paper="A3")
    b.note("Faders: Bourns PSM60 snap-in connector version, screwed under the top panel and cabled to J2/J3 (track) and J5/J6 (motor). The PC-pin version mounts on a board perpendicular to the panel, so it does not suit this flat PCB.")
    b.group("Connector and controller")
    conn(b, "J1", "Micro-Fit 3.0 2x5", MICROFIT[5], FADER_MAP, 5)
    b.add("MCU_ST_STM32G0:STM32G031F6Px", "U1", "STM32G031F6P6", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
          {"PB7/PB8": "I2C2_SDA", "PB9/PC14": "INT_FADER", "PC15": "BOOST_EN", "VDD": "+3V3", "VSS": "GND",
           "PF2": "NRST_F", "PA0": "F1_WIPER", "PA1": "F2_WIPER", "PA2": "AIN1", "PA3": "AIN2",
           "PA4": "BIN1", "PA5": "BIN2", "PA6": "PWMA", "PA7": "PWMB", "PA8/PB0/PB1/PB2": "MOT_STBY",
           "PA9/PA11": "F1_TOUCH", "PA10/PA12": "F2_TOUCH", "PA13": "SWDIO_F", "PA14/PA15": "SWCLK_F",
           "PB3/PB4/PB5/PB6": "I2C2_SCL"})
    b.C("C1", "4.7uF", "+3V3", "GND", "0805")
    b.C("C2", "100nF", "+3V3", "GND")
    b.C("C3", "100nF", "NRST_F", "GND")
    swd_header(b, "J4", "SWDIO_F", "SWCLK_F", "NRST_F")
    holes(b, "H", 2)
    for n in ("VSYS", "+3V3", "GND", "+10V"):
        b.flag(n)

    b.group("Boost input switch (true off: no leak through L1/D1 and the feedback divider)")
    b.note("Q1 cuts VSYS to the boost when BOOST_EN is low. C15 (gate to drain) sets the turn-on slew: about 0.6 A inrush, "
           "0.4 ms (sim/boost.cir). R9/C17 hold off the MT3608 enable ~4.5 ms so it starts after Q1 is fully on.")
    b.add("Transistor_FET:AO3401A", "Q1", "AO3401A (boost input switch)", SOT23,
          {"G": "BOOST_PG", "S": "VSYS", "D": "BOOST_VIN"})
    b.R("R7", "100k", "VSYS", "BOOST_PG")
    b.C("C15", "22nF", "BOOST_PG", "BOOST_VIN")
    b.R("R8", "10k", "BOOST_PG", "BOOST_PGD")
    b.add("Transistor_FET:2N7002", "Q2", "2N7002", SOT23, {"G": "BOOST_EN", "S": "GND", "D": "BOOST_PGD"})

    b.group("10 V boost (MT3608)")
    b.add("keyboard:MT3608", "U3", "MT3608", "",
          {"IN": "BOOST_VIN", "GND": "GND", "EN": "BOOST_EN_D", "SW": "BOOST_SW", "FB": "BOOST_FB", "NC": NC},
          LCSC="C84817")
    b.R("R1", "100k", "BOOST_EN", "GND")
    b.R("R9", "100k", "BOOST_EN", "BOOST_EN_D")
    b.C("C17", "100nF", "BOOST_EN_D", "GND")
    b.add("Device:L", "L1", "22uH 3A", "Inductor_SMD:L_Bourns_SRN6045TA", {"1": "BOOST_VIN", "2": "BOOST_SW"})
    b.add("Device:D_Schottky", "D1", "SS34", "Diode_SMD:D_SMA", {"A": "BOOST_SW", "K": "+10V"})
    b.R("R2", "34k 1%", "+10V", "BOOST_FB")
    b.R("R3", "2.2k 1%", "BOOST_FB", "GND")
    b.C("C4", "22uF 10V", "BOOST_VIN", "GND", "1206")
    b.C("C5", "22uF 25V", "+10V", "GND", "1206")

    b.group("Motor driver (TB6612FNG)")
    b.add("Driver_Motor:TB6612FNG", "U2", "TB6612FNG", "",
          {"AO1": "M1_A", "AO2": "M1_B", "BO1": "M2_A", "BO2": "M2_B", "PGND1": "GND", "PGND2": "GND",
           "GND": "GND", "VM1": "+10V", "VM2": "+10V", "VM3": "+10V", "VCC": "+3V3", "STBY": "MOT_STBY",
           "AIN1": "AIN1", "AIN2": "AIN2", "PWMA": "PWMA", "BIN1": "BIN1", "BIN2": "BIN2", "PWMB": "PWMB"})
    b.C("C6", "10uF 25V", "+10V", "GND", "1206")
    b.C("C7", "100nF", "+10V", "GND")
    b.note("D2 and C16 absorb back-EMF when a fader is pushed by hand (the boost can't sink current). "
           "SMAJ11A breaks down at 12.2-13.5 V, under the TB6612FNG's 15 V VM limit and above the 9.9 V rail.")
    b.add("Device:D_Zener", "D2", "SMAJ11A (TVS, at VM)", "Diode_SMD:D_SMA", {"K": "+10V", "A": "GND"})
    b.C("C16", "22uF 25V", "+10V", "GND", "1206")
    b.C("C8", "100nF", "+3V3", "GND")
    b.R("R4", "100k", "MOT_STBY", "GND")

    for i in (1, 2):
        b.group("Fader %d and touch sense" % i)
        # PSM60 snap-in connector version, cabled: 7-way (3' 2' 1' T 1 2 3) and 2-way (B- A+) on the
        # fader (mating housing CH325), JST XH headers here. 1'/2'/3' are the second track (unused).
        b.add("Connector_Generic:Conn_01x07", "J%d" % (i + 1), "Fader %d track (JST XH 7)" % i,
              "Connector_JST:JST_XH_B7B-XH-A_1x07_P2.50mm_Vertical",
              {"Pin_1": NC, "Pin_2": NC, "Pin_3": NC, "Pin_4": "F%d_PAD" % i, "Pin_5": "GND",
               "Pin_6": "F%d_WIPER" % i, "Pin_7": "+3V3"})
        b.add("Connector_Generic:Conn_01x02", "J%d" % (i + 4), "Fader %d motor (JST XH 2)" % i,
              "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
              {"Pin_1": "M%d_B" % i, "Pin_2": "M%d_A" % i})
        b.C("C%d" % (8 + i), "100nF", "F%d_WIPER" % i, "GND")
        b.add("Sensor_Touch:AT42QT1010-TSHR", "U%d" % (3 + i), "AT42QT1010-TSHR", SOT236,
              {"OUT": "F%d_TOUCH" % i, "VSS": "GND", "SNSK": "F%d_SNSK" % i, "SNS": "F%d_SNS" % i,
               "VDD": "+3V3", "SYNC": "GND"})
        b.C("C%d" % (10 + i), "22nF (Cs)", "F%d_SNS" % i, "F%d_SNSK" % i)
        b.R("R%d" % (4 + i), "4.7k (Rs)", "F%d_SNSK" % i, "F%d_PAD" % i)
        b.C("C%d" % (12 + i), "100nF", "+3V3", "GND")
    return b


# ---------------------------------------------------------------------------
# Audio module
# ---------------------------------------------------------------------------
def audio():
    b = Board("audio", "Audio module (USB + Bluetooth audio)", paper="A2")
    b.note("BM83 BAT_IN must stay within 3.2-4.2 V (abs max 4.3 V), so it runs from its own 3.3 V LDO with a 3.0 V open-drain supervisor on RST_N.")
    b.note("Mini-XLR (J3) pinout differs by headphone brand; confirm against your cable before fitting.")

    b.group("Connector, supplies, controller")
    conn(b, "J1", "Micro-Fit 3.0 2x6", MICROFIT[6], AUDIO_MAP, 6)
    b.add("Regulator_Linear:AP2112K-3.3", "U1", "AP2112K-3.3 (logic/analog)", SOT235,
          {"VIN": "VSYS", "GND": "GND", "EN": "+3V3", "NC": NC, "VOUT": "+3V3A"})
    b.C("C1", "10uF", "VSYS", "GND", "0805")
    b.C("C2", "10uF", "+3V3A", "GND", "0805")
    b.add("Regulator_Linear:AP2112K-3.3", "U2", "AP2112K-3.3 (BM83 BAT_IN)", SOT235,
          {"VIN": "VSYS", "GND": "GND", "EN": "+3V3", "NC": NC, "VOUT": "BT_VBAT"})
    b.R("R18", "100k", "+3V3", "GND")  # enable follows the keyboard's power switch
    b.C("C3", "10uF", "BT_VBAT", "GND", "0805")
    b.add("Power_Supervisor:MCP120-xxxxTT", "U3", "MCP120T-300I/TT", SOT23,
          {"~{RST}": "BT_RST_N", "VDD": "BT_VBAT", "VSS": "GND"})
    b.add("MCU_ST_STM32G0:STM32G031F6Px", "U8", "STM32G031F6P6", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
          {"PB7/PB8": "I2C2_SDA", "PB9/PC14": "INT_AUDIO", "PC15": "BT_MFB", "VDD": "+3V3A", "VSS": "GND",
           "PF2": "NRST_A", "PA0": "AUD_SEL", "PA1": "AMP_MUTE", "PA2": "BT_RXD", "PA3": "BT_TXD",
           "PA4": "BT_RST_N", "PA5": "BT_WAKE", "PA6": "USB_ACTIVE", "PA7": "MIC_MUTE",
           "PA8/PB0/PB1/PB2": "PCM_PLAY", "PA9/PA11": "PCM_REC", "PA10/PA12": NC, "PA13": "SWDIO_A",
           "PA14/PA15": "SWCLK_A", "PB3/PB4/PB5/PB6": "I2C2_SCL"})
    b.C("C4", "4.7uF", "+3V3A", "GND", "0805")
    b.C("C5", "100nF", "+3V3A", "GND")
    b.C("C6", "100nF", "NRST_A", "GND")
    swd_header(b, "J4", "SWDIO_A", "SWCLK_A", "NRST_A", vref="+3V3A")
    holes(b, "H", 2)
    for n in ("VSYS", "GND", "VBUS_AUD"):
        b.flag(n)

    b.group("Bluetooth audio (BM83)")
    bm = {n: NC for n in ("DR1", "RFS1", "SCLK1", "DT1", "MCLK1", "AOHPM", "MICN2", "MICP2", "AIR", "AIL",
                          "MICBIAS", "DMIC_CLK", "DMIC1_R", "DMIC1_L", "P3_2", "P2_6", "ADAP_IN", "SYS_PWR",
                          "VDD_IO", "SKI1_AMB_DET", "SK2_KEY_AD", "LED1", "P0_2", "LED2", "P0_6", "DM", "DP",
                          "P0_3", "P2_7", "P0_5", "P1_6/PWM1", "P2_3", "P0_1", "P0_7", "P3_7/UART_CTS")}
    bm.update({"AOHPR": "BT_R", "AOHPL": "BT_L", "MICN1": "BT_MICN", "MICP1": "BT_MICP", "GND": "GND",
               "BAT_IN": "BT_VBAT", "PWR(MFB)": "BT_MFB", "P8_6/UART_RXD": "BT_RXD",
               "P8_5/UART_TXD": "BT_TXD", "P3_4/UART_RTS": "BT_RTS", "RST_N": "BT_RST_N",
               "P1_2/TDI_CPU/SCL": "BT_DBG_SCL", "P1_3/TCK_CPU/SDA": "BT_DBG_SDA",
               "P0_0/UART_TX_IND": "BT_WAKE"})
    b.add("keyboard:BM83SM1-00TA", "U4", "BM83SM1-00TA", "", bm, LCSC="C6752723")
    b.C("C7", "10uF", "BT_VBAT", "GND", "0805")
    b.C("C8", "100nF", "BT_VBAT", "GND")
    b.R("R1", "10k", "+3V3A", "BT_RTS")
    b.R("R2", "100k", "BT_MFB", "GND")
    b.R("R19", "10k", "BT_VBAT", "BT_RST_N")
    for i, net in enumerate(("BT_RXD", "BT_TXD", "BT_DBG_SCL", "BT_DBG_SDA"), 1):
        b.add("Connector:TestPoint", "TP%d" % i, net, TP, {"1": net})

    b.group("USB audio codec (PCM2912A, per datasheet Figure 37)")
    b.add("keyboard:PCM2912APJTR", "U5", "PCM2912APJTR", "",
          {"BGND": "GND", "VBUS": "PCM_VBUS", "D-": "PCM_DM", "D+": "PCM_DP", "VDD": "PCM_VDD",
           "DGND": "GND", "XTO": "PCM_XTO", "XTI": "PCM_XTI", "FL": "PCM_FL", "FR": "PCM_FR",
           "VCOM1": "PCM_VCOM1", "VCOM2": "PCM_VCOM2", "AGND": "GND", "NC": NC, "VCCA": "PCM_VCCA",
           "VIN": "PCM_VIN", "MBIAS": "PCM_MBIAS", "VOUTL": "USB_L", "VCCL": "PCM_VCCL", "HGND": "GND",
           "VCCR": "PCM_VCCR", "VOUTR": "USB_R", "MAMP": "PCM_VDD", "POWER": "GND", "PGND": "GND",
           "VCCP": "PCM_VCCP", "TEST1": "PCM_VDD", "TEST0": "GND", "#SSPND": "USB_ACTIVE",
           "MMUTE": "MIC_MUTE", "#REC": "PCM_REC", "#PLAY": "PCM_PLAY"}, LCSC="C475497")
    b.add("Device:L", "L1", "1uH (<0.6R)", "Inductor_SMD:L_0805_2012Metric_Pad1.05x1.20mm_HandSolder", {"1": "VBUS_AUD", "2": "PCM_VBUS"})
    b.C("C9", "1uF", "PCM_VBUS", "GND")
    b.R("R3", "22R", "AUD_DN", "PCM_DM")
    b.R("R4", "22R", "AUD_DP", "PCM_DP")
    b.R("R5", "1.5k", "PCM_VDD", "PCM_DP")
    for i, net in enumerate(("PCM_VDD", "PCM_VCCA", "PCM_VCCL", "PCM_VCCR", "PCM_VCCP"), 10):
        b.C("C%d" % i, "1uF", net, "GND")
    b.add("Device:Crystal", "Y1", "6MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", {"1": "PCM_XTI", "2": "PCM_XTO"})
    b.R("R6", "1M", "PCM_XTI", "PCM_XTO")
    b.C("C15", "22pF", "PCM_XTI", "GND")
    b.C("C16", "22pF", "PCM_XTO", "GND")
    b.C("C17", "100pF", "PCM_FL", "GND")
    b.C("C18", "100pF", "PCM_FR", "GND")
    b.C("C19", "3.3uF", "PCM_VCOM1", "GND", "0805")
    b.C("C20", "3.3uF", "PCM_VCOM2", "GND", "0805")
    b.C("C21", "1uF", "PCM_MBIAS", "GND")
    b.R("R7", "100k", "MIC_MUTE", "GND")
    b.R("R8", "3.3k", "PCM_VDD", "PCM_REC")
    b.R("R9", "3.3k", "PCM_VDD", "PCM_PLAY")

    b.group("Source selector and headphone amp")
    b.add("keyboard:TS5A23157DGSR", "U6", "TS5A23157DGSR", "",
          {"IN1": "AUD_SEL", "IN2": "AUD_SEL", "NO1": "BT_L", "NC1": "USB_L", "COM1": "SEL_L",
           "NO2": "BT_R", "NC2": "USB_R", "COM2": "SEL_R", "V+": "+3V3A", "GND": "GND"}, LCSC="C11133")
    b.C("C22", "100nF", "+3V3A", "GND")
    b.C("C23", "1uF", "SEL_L", "AMP_INL")
    b.C("C24", "1uF", "SEL_R", "AMP_INR")
    b.add("keyboard:TPA6138A2PWR", "U7", "TPA6138A2PWR", "",
          {"+INR": "GND", "-INR": "AMP_NR", "OUTR": "HP_R", "GND": "GND", "~{MUTE}": "AMP_MUTE",
           "VSS": "AMP_VSS", "CN": "AMP_CN", "CP": "AMP_CP", "VDD": "+3V3A", "UVP": "AMP_UVP",
           "OUTL": "HP_L", "-INL": "AMP_NL", "+INL": "GND"}, LCSC="C183097")
    b.R("R10", "10k", "AMP_INL", "AMP_NL")
    b.R("R11", "10k", "AMP_NL", "HP_L")
    b.R("R12", "10k", "AMP_INR", "AMP_NR")
    b.R("R13", "10k", "AMP_NR", "HP_R")
    b.C("C25", "1uF", "AMP_CP", "AMP_CN")
    b.C("C26", "1uF", "AMP_VSS", "GND")
    b.C("C27", "1uF", "+3V3A", "GND")
    b.R("R14", "100k", "+3V3A", "AMP_UVP")
    b.R("R15", "75k (UVP ~1.4 V, trips ~1.25 V)", "AMP_UVP", "GND")
    b.R("R16", "100k", "AMP_MUTE", "GND")

    b.group("Headset jacks and microphone")
    b.add("Connector_Audio:AudioJack4", "J2", "3.5mm TRRS (CTIA)", "",
          {"T": "HP_L", "R1": "HP_R", "R2": "GND", "S": "MIC_IN"})
    b.add("Connector_Generic:Conn_01x04", "J3", "Mini-XLR TA4 (wired to panel jack)",
          "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
          {"Pin_1": "GND", "Pin_2": "HP_L", "Pin_3": "HP_R", "Pin_4": "MIC_IN"})
    b.R("R20", "1k", "+3V3A", "MIC_VB")
    b.C("C31", "10uF", "MIC_VB", "GND", "0805")
    b.R("R17", "2.2k (mic bias)", "MIC_VB", "MIC_IN")
    b.C("C28", "220nF", "MIC_IN", "PCM_VIN")
    b.C("C29", "1uF", "MIC_IN", "BT_MICP")
    b.C("C30", "1uF", "BT_MICN", "GND")
    return b


# ---------------------------------------------------------------------------
# Display adapter, toggles
# ---------------------------------------------------------------------------
def display():
    b = Board("display", "Display adapter", paper="A3")
    b.note("Panel not chosen yet: J2/J3 are placeholders. Replace with the panel's FPC sockets once its pinout is known.")
    b.group("Connectors")
    conn(b, "J1", "Micro-Fit 3.0 2x8", MICROFIT[8], DISPLAY_MAP, 8)
    b.add("Connector_Generic:Conn_01x08", "J2", "Display panel FPC (placeholder until the panel is chosen)", "Connector_FFC-FPC:Hirose_FH12-8S-0.5SH_1x08-1MP_P0.50mm_Horizontal",
          {"Pin_1": "+3V3", "Pin_2": "GND", "Pin_3": "DISP_SCK", "Pin_4": "DISP_MOSI", "Pin_5": "DISP_CS",
           "Pin_6": "DISP_DC", "Pin_7": "DISP_RST", "Pin_8": "LED_K_PANEL"})
    b.add("Connector_Generic:Conn_01x06", "J3", "Touch FPC (placeholder until the panel is chosen)", "Connector_FFC-FPC:Hirose_FH12-6S-0.5SH_1x06-1MP_P0.50mm_Horizontal",
          {"Pin_1": "+3V3", "Pin_2": "GND", "Pin_3": "I2C_SDA", "Pin_4": "I2C_SCL", "Pin_5": "INT_TOUCH",
           "Pin_6": "TOUCH_RST"})
    b.group("Backlight driver")
    b.R("R2", "4.7R (46-70 mA over LED Vf bins, sim/backlight.cir; re-size for the chosen panel)", "LED_K_PANEL", "LED_K")
    b.add("Transistor_FET:AO3400A", "Q1", "AO3400A", SOT23, {"G": "DISP_BL_PWM", "S": "GND", "D": "LED_K"})
    b.R("R1", "100k", "DISP_BL_PWM", "GND")
    b.C("C1", "10uF", "+3V3", "GND", "0805")
    b.C("C2", "100nF", "+3V3", "GND")
    holes(b, "H", 2)
    b.flag("+3V3")
    b.flag("GND")
    return b


def toggles():
    b = Board("toggles", "Toggle board (left half)", paper="A4")
    b.note("Each toggle pulls its line to GND when on; the expander on the main board has the pull-ups.")
    b.group("Toggles")
    conn(b, "J1", "Micro-Fit 3.0 2x3", MICROFIT[3], TOGGLE_MAP, 3)
    for i in range(1, 5):
        b.add("Switch:SW_SPDT", "SW%d" % i, "100SP1T1B4M2QE", "keyboard:E-Switch_100SP_M2_SPDT_P4.70mm_Vertical", {"A": "GND", "B": "TOGGLE%d" % i, "C": NC})
    holes(b, "H", 2)
    b.flag("GND")
    b.flag("+3V3")
    return b


# ---------------------------------------------------------------------------
# Main boards
# ---------------------------------------------------------------------------
def kle_keys(path):
    """(legend, row, col) for every key in a KLE layout file, in file order."""
    keys = []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for row in data:
        if isinstance(row, list):
            label = row[1]
            parts = label.split("\n")
            r, c = parts[3].split(",")
            keys.append((parts[0], int(r), int(c)))
    return keys


def main(side):
    left = side == "left"
    b = Board("main-" + side, "Main board, %s half" % side, paper="A1")
    b.note("COL2ROW matrix: columns driven by the 74HC595, rows read by the nRF52840 (pull-downs).")
    b.note("LED chain order here follows the matrix; re-order DIN/DOUT to suit the routing during layout.")

    b.note("Single board per half: the power, core, fader, display%s circuits are on this board (part numbers 200s-700s by block)."
           % (", audio and toggle" if left else ""))
    b.group("Expansion, reset, I2C pull-ups, mounting")
    b.add("Connector_Generic:Conn_01x04", "J_QWIIC", "Qwiic", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
          {"Pin_1": "GND", "Pin_2": "+3V3", "Pin_3": "I2C_SDA", "Pin_4": "I2C_SCL"})
    b.add("Connector_Generic:Conn_01x03", "J_SINT", "Sensor interrupts", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
          {"Pin_1": "INT_PROX", "Pin_2": "INT_ACCEL", "Pin_3": "GND"})
    b.add("Switch:SW_Push", "SW_RST", "Reset (reachable through the case)", "Button_Switch_SMD:SW_SPST_PTS810",
          {"1": "NRESET", "2": "GND"})
    # 2.2k: the main bus is long and busy (~150-250 pF); rise time stays under 1 us at 100 kHz (sim/i2c.cir)
    b.R("R1", "2.2k", "+3V3", "I2C_SDA")
    b.R("R2", "2.2k", "+3V3", "I2C_SCL")
    b.note("I2C2 (P0.00/P0.01) carries only the fader and audio STM32s, so a stuck sensor bus can't stop the faders and vice versa.")
    b.R("R8", "4.7k", "+3V3", "I2C2_SDA")
    b.R("R9", "4.7k", "+3V3", "I2C2_SCL")
    b.R("R3", "10k", "+3V3", "FG_ALRT")
    b.R("R4", "10k", "+3V3", "INT_PROX")
    b.R("R5", "10k", "+3V3", "INT_ACCEL")
    holes(b, "H", 8)
    for n in ("GND", "VBUS_RAW", "VBUS", "VSYS", "+BATT", "BATT_RAW", "VLED", "+10V") + (("VBUS_AUD",) if left else ()):
        b.flag(n)

    b.group("Column driver, I/O expander")
    b.add("74xx:74HC595", "U1", "74HC595 (TSSOP-16)", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
          {"QA": "COL0", "QB": "COL1", "QC": "COL2", "QD": "COL3", "QE": "COL4", "QF": "COL5", "QG": "COL6",
           "QH": "COL7", "QH'": NC, "GND": "GND", "~{SRCLR}": "+3V3", "SRCLK": "SR_CLK", "RCLK": "SR_LATCH",
           "~{OE}": "GND", "SER": "SR_DATA", "VCC": "+3V3"})
    b.C("C1", "100nF", "+3V3", "GND")
    exp = {"~{INT}": "INT_EXP", "A0": "GND", "A1": "GND", "A2": "GND", "GND": "GND", "VCC": "+3V3",
           "SCL": "I2C_SCL", "SDA": "I2C_SDA", "P04": "DISP_RST", "P05": "TOUCH_RST", "P06": "LED_EN",
           "P07": "CHG_STAT", "P10": "PGOOD", "P11": "FG_ALRT", "P12": "HALL_OUT", "P13": "PT_FAULT",
           "P14": "HAPTIC_EN", "P15": "CHG_FAST", "P16": NC, "P17": NC}
    for i, p in enumerate(("P00", "P01", "P02", "P03"), 1):
        exp[p] = "TOGGLE%d" % i if left else NC
    b.add("Interface_Expansion:TCA9555DBR", "U2", "TCA9555PWR", "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm", exp)
    b.C("C2", "100nF", "+3V3", "GND")
    b.R("R6", "10k", "+3V3", "INT_EXP")

    b.group("Encoder, haptics, buzzer, Hall sensor")
    b.add("Device:RotaryEncoder_Switch", "SW_ENC", "PEC11R-4215F-S0024",
          "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm",
          {"A": "ENC_A", "B": "ENC_B", "C": "GND", "S1": "COL7", "S2": "ENC_SW"})
    b.add("Device:D", "D_ENC", "1N4148W", "Diode_SMD:D_SOD-123", {"A": "ENC_SW", "K": "ROW5"})
    b.add("Driver:DRV2605LDGS", "U3", "DRV2605LDGS", "",
          {"REG": "HAP_REG", "SCL": "I2C_SCL", "SDA": "I2C_SDA", "IN/TRIG": "GND", "EN": "HAPTIC_EN",
           "VDD/NC": "+3V3", "OUT+": "LRA_P", "GND": "GND", "OUT-": "LRA_N", "VDD": "+3V3"})
    b.C("C3", "1uF", "HAP_REG", "GND")
    b.C("C4", "1uF", "+3V3", "GND")
    b.add("Connector_Generic:Conn_01x02", "J_LRA", "LRA motor", "Connector_PinHeader_1.27mm:PinHeader_1x02_P1.27mm_Vertical",
          {"Pin_1": "LRA_P", "Pin_2": "LRA_N"})
    b.add("Device:Buzzer", "BZ1", "MLT-8530", "", {"+": "+3V3", "-": "BUZ_N"})
    b.add("Device:D", "D_BZ", "1N4148W", "Diode_SMD:D_SOD-123", {"A": "BUZ_N", "K": "+3V3"})
    b.add("Transistor_FET:2N7002", "Q1", "2N7002", SOT23, {"G": "BUZZER_PWM", "S": "GND", "D": "BUZ_N"})
    b.R("R7", "100k", "BUZZER_PWM", "GND")
    b.add("keyboard:DRV5032FBDBZR", "U4", "DRV5032FBDBZR", "", {"VCC": "+3V3", "OUT": "HALL_OUT", "GND": "GND"},
          LCSC="C2655033")
    b.C("C5", "100nF", "+3V3", "GND")

    b.group("LED level shifter")
    b.add("Logic_LevelTranslator:SN74LV1T125DBV", "U5", "SN74LV1T125DBV", SOT235,
          {"~{OE}": "GND", "A": "RGB_DATA", "GND": "GND", "Y": "LED_D0", "VCC": "VLED"})
    b.C("C6", "100nF", "VLED", "GND")

    keys = kle_keys(os.path.join(REPO, "layouts", "layout-%s.json" % side))
    keys.sort(key=lambda k: (k[1], k[2]))
    b.group("Key matrix (%d keys)" % len(keys), cols=8)
    for i, (legend, r, c) in enumerate(keys, 1):
        b.add("Switch:SW_Push", "SW%d" % i, legend, "PCM_Switch_Keyboard_Hotswap_Kailh:SW_Hotswap_Kailh_MX_1.00u",
              {"1": "COL%d" % c, "2": "K%d" % i}, Matrix="%d,%d" % (r, c))
        b.add("Device:D", "D%d" % i, "1N4148W", "Diode_SMD:D_SOD-123", {"A": "K%d" % i, "K": "ROW%d" % r})

    b.group("Per-key LEDs (%d)" % len(keys), cols=8)
    for i in range(1, len(keys) + 1):
        b.add("LED:SK6812MINI", "LED%d" % i, "SK6812MINI-E", "",
              {"DIN": "LED_D%d" % (i - 1), "DOUT": "LED_D%d" % i if i < len(keys) else NC,
               "VDD": "VLED", "VSS": "GND"})
        b.C("C%d" % (10 + i), "100nF", "VLED", "GND")

    # Merge the former module circuits onto this board. Their inter-board connectors, mounting
    # holes and power flags are dropped; nets with the same name join up directly.
    merge(b, power, 200, "Power/USB", {"J_PWR", "H1", "H2"} | (set() if left else {"FB1"}))
    merge(b, core, 300, "Core", {"J_CORE_A", "J_CORE_B", "H1", "H2"})
    merge(b, fader, 400, "Faders", {"J1", "H1", "H2"})
    merge(b, display, 600, "Display", {"J1", "H1", "H2"})
    if left:
        merge(b, audio, 500, "Audio", {"J1", "H1", "H2", "R18"})
        merge(b, toggles, 700, "Toggles", {"J1", "H1", "H2"})
    return b


def merge(b, block, offset, title, skip):
    """Run a block definition against board b, renumbering its parts by offset."""
    global Board
    original = Board
    Board = lambda *args, **kwargs: b  # noqa: E731  the block function builds onto b
    b.ref_offset, b.skip, b.no_flags, b.block = offset, set(skip), True, title
    try:
        block()
    finally:
        Board = original
        b.ref_offset, b.skip, b.no_flags, b.block = 0, set(), False, ""


BOARDS = {"main-left": lambda: main("left"), "main-right": lambda: main("right")}

if __name__ == "__main__":
    names = sys.argv[1:] or list(BOARDS)
    for n in names:
        board = BOARDS[n]()
        path = board.write(os.path.join(OUT, n))
        print("wrote", os.path.relpath(path, REPO))
        for w in board.warnings:
            print("   warning:", w)
