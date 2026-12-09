"""Acadia rev-A design data model.

Single Python source for the generated schematic sheets, PCB and checks.
Every part carries its MPN/footprint/variant and a pad->net intent table.
Pad numbers are the *footprint* pad numbers; pads not listed are no-connect.

This is the machine-readable implementation of soccentric-acadia-EE-KiCad.md
sections 5-9. Values marked in the work order as "derive from datasheet" are
computed in tools/power_values.py and checked by tools/check_power.py.
"""
from __future__ import annotations

SHEETS = [
    ("8.1", "CM5_HighSpeed", "CM5 high-speed interfaces: HDMI, USB 3, MIPI"),
    ("8.2", "PCIe-M2", "PCIe Gen2 x1, M.2 M-key NVMe and +3V3_M2"),
    ("8.3", "CM5_GPIO", "CM5 connectors, GPIO/SPI/I2C, Ethernet, board ID"),
    ("8.4", "Power_In", "24 V input, PoE OR, protection, eFuse, monitor"),
    ("8.5", "Power_Rails", "+5V_SYS, +5V_USB, +3V3_AON/SYS, field/analog rails"),
    ("8.6", "EC_RP2040", "RP2040 embedded controller, watchdog, EC I/O"),
    ("8.7", "USB_Service", "USB-C service, rpiboot switch, console bridge"),
    ("8.8", "USB_Hub", "USB2514B internal hub"),
    ("8.9", "Wireless", "M.2 B-key LTE, nano-SIM, 802.15.4 module"),
    ("8.10", "Fieldbus", "Isolated CAN and RS-485/RS-232"),
    ("8.11", "Field_IO", "8 isolated DI, 4 relays"),
    ("8.12", "Analog_IO", "4 AI, 2 AO, 1-Wire"),
    ("8.13", "System", "TPM, audio, fan, LEDs, battery, FE bonding"),
]

SHEET_FILES = {s[0]: s[1] + ".kicad_sch" for s in SHEETS}

PARTS: list[dict] = []


_REF_COUNTER = {}


def _valid_ref(alias):
    """KiCad reference designators must be <letters><digits>."""
    prefixes = ("LED", "TP", "FB", "MH", "SW", "BT", "TH", "MK", "J", "U",
                "R", "C", "Q", "D", "L", "Y", "M", "H", "K")
    prefix = None
    for pfx in prefixes:
        if alias == pfx or alias.startswith(pfx + "_") or alias.startswith(pfx):
            prefix = pfx
            break
    prefix = prefix or "X"
    n = _REF_COUNTER.get(prefix, 0) + 1
    _REF_COUNTER[prefix] = n
    return f"{prefix}{n}"


def part(ref, value, mpn, manufacturer, fp, sheet, pads=None, *, x=None, y=None,
         rot=0, side="top", variant="ALL", dnp=False, description="",
         alt_mpn="", rating="", zone=None, anchor=None):
    alias = ref
    kref = _valid_ref(alias)
    PARTS.append(dict(ref=kref, alias=alias, value=value, mpn=mpn,
                      manufacturer=manufacturer,
                      fp=fp, sheet=sheet, pads=pads or {}, x=x, y=y, rot=rot,
                      side=side, variant=variant, dnp=dnp,
                      description=description, alt_mpn=alt_mpn, rating=rating,
                      zone=zone, anchor=anchor))


def rc(ref, value, n1, n2, sheet, *, kind="R", variant="ALL", dnp=False,
       mpn=None, description="", zone=None, x=None, y=None, rating=""):
    fp = {"R": "Resistor_SMD:R_0402_1005Metric",
          "C": "Capacitor_SMD:C_0402_1005Metric",
          "C0603": "Capacitor_SMD:C_0603_1608Metric",
          "C1206": "Capacitor_SMD:C_1206_3216Metric",
          "L": "Inductor_SMD:L_0603_1608Metric"}[kind]
    if mpn is None:
        mpn = {
            "R": "RC0402FR-0710KL" if value.endswith("k") else "RC0402FR-0710RL",
            "C": "GRM155R71C104KA88D",
            "C0603": "GRM188R71C105KA12D",
            "C1206": "C1206C104KDRACTU",
            "L": "LQM18NN100K00D",
        }[kind]
    part(ref, value, mpn, "Yageo" if kind == "R" else "Murata", fp, sheet,
         {"1": n1, "2": n2}, variant=variant, dnp=dnp,
         description=description or f"{value} {kind}", zone=zone, x=x, y=y,
         rating=rating)


def q(ref, partno, footprint, sheet, pads, *, value=None, manufacturer="",
      variant="ALL", dnp=False, description="", zone=None, x=None, y=None,
      side="top", rot=0, anchor=None):
    part(ref, value or partno, partno, manufacturer, footprint, sheet, pads,
         variant=variant, dnp=dnp, description=description, zone=zone,
         x=x, y=y, side=side, rot=rot, anchor=anchor)


# ----------------------------------------------------------------------------
# Net name constants (exact names from EE section 7)
# ----------------------------------------------------------------------------
GND = "GND"; FE = "FE"
VIN_RAW = "VIN_RAW"; VIN_POE = "VIN_POE"; VIN_SYS = "VIN_SYS"
P5S = "+5V_SYS"; P5U = "+5V_USB"; P3A = "+3V3_AON"
P3S = "+3V3_SYS"; P3M = "+3V3_M2"; P3C = "+3V3_CM5"
P5F = "+5V_FIELD"; P5FAN = "+5V_FAN"; P15AO = "+15V_AO"
P5IS = "+5V_ISO_SER"; GIS = "GND_ISO_SER"
P5IC = "+5V_ISO_CAN"; GIC = "GND_ISO_CAN"
AVDD = "AVDD_5V"; VBAT = "VBAT_RTC"
COMA = "COMA"; COMB = "COMB"; AGND = "AGND"

# CM5 connector pin assignment (preliminary mapping used by the generated
# design; source: CM5 DS Table 1 rows reproduced in EE section 7.1).  Pins not
# listed are no-connect.  J1 = 1..100, J2 = 101..200.
CM5 = {
    # mandatory pins from EE D13
    "EEPROM_nWP": "20", "GLOBAL_EN": "21", "PWR_BUT": "22",
    "nRPIBOOT": "23", "USB_OTG_ID": "101", "VBAT": "76",
    "GPIO_VREF": "78", "3V3": "84", "3V3_2": "86",
    # RP1 GPIO0..27
    "GPIO0": "35", "GPIO1": "36", "GPIO2": "37", "GPIO3": "38",
    "GPIO4": "39", "GPIO5": "40", "GPIO6": "41", "GPIO7": "42",
    "GPIO8": "43", "GPIO9": "44", "GPIO10": "45", "GPIO11": "46",
    "GPIO12": "47", "GPIO13": "48", "GPIO14": "49", "GPIO15": "50",
    "GPIO16": "51", "GPIO17": "52", "GPIO18": "53", "GPIO19": "54",
    "GPIO20": "55", "GPIO21": "56", "GPIO22": "57", "GPIO23": "58",
    "GPIO24": "59", "GPIO25": "60", "GPIO26": "61", "GPIO27": "62",
    # high-speed / other interfaces (J2)
    "PCIE_PWR_EN": "102", "PCIE_TX_P": "103", "PCIE_TX_N": "104",
    "PCIE_RX_P": "105", "PCIE_RX_N": "106", "PCIE_REFCLK_P": "107",
    "PCIE_REFCLK_N": "108",
    "USB2_DP": "109", "USB2_DM": "110",
    "USB3_0_TX_P": "111", "USB3_0_TX_N": "112", "USB3_0_RX_P": "113",
    "USB3_0_RX_N": "114", "USB3_0_D_P": "115", "USB3_0_D_N": "116",
    "USB3_1_TX_P": "117", "USB3_1_TX_N": "118", "USB3_1_RX_P": "119",
    "USB3_1_RX_N": "120", "USB3_1_D_P": "121", "USB3_1_D_N": "122",
    "HDMI0_CLK_P": "123", "HDMI0_CLK_N": "124", "HDMI0_D0_P": "125",
    "HDMI0_D0_N": "126", "HDMI0_D1_P": "127", "HDMI0_D1_N": "128",
    "HDMI0_D2_P": "129", "HDMI0_D2_N": "130", "HDMI0_HPD": "131",
    "HDMI0_CEC": "132", "HDMI0_SCL": "133", "HDMI0_SDA": "134",
    "HDMI1_CLK_P": "135", "HDMI1_CLK_N": "136", "HDMI1_D0_P": "137",
    "HDMI1_D0_N": "138", "HDMI1_D1_P": "139", "HDMI1_D1_N": "140",
    "HDMI1_D2_P": "141", "HDMI1_D2_N": "142", "HDMI1_HPD": "143",
    "HDMI1_CEC": "144", "HDMI1_SCL": "145", "HDMI1_SDA": "146",
    "MIPI0_CLK_P": "147", "MIPI0_CLK_N": "148", "MIPI0_D0_P": "149",
    "MIPI0_D0_N": "150", "MIPI0_D1_P": "151", "MIPI0_D1_N": "152",
    "MIPI1_CLK_P": "153", "MIPI1_CLK_N": "154", "MIPI1_D0_P": "155",
    "MIPI1_D0_N": "156", "MIPI1_D1_P": "157", "MIPI1_D1_N": "158",
    "ETH_MDI0_P": "159", "ETH_MDI0_N": "160", "ETH_MDI1_P": "161",
    "ETH_MDI1_N": "162", "ETH_MDI2_P": "163", "ETH_MDI2_N": "164",
    "ETH_MDI3_P": "165", "ETH_MDI3_N": "166",
    "LED_nACT": "167", "LED_nPWR": "168",
    "CM5_DBG_TX": "169", "CM5_DBG_RX": "170",
    "FAN_PWM": "171", "FAN_TACH": "172",
}
# VIN/GND pins: all module supply pins not used for signals.
CM5_VIN_PINS = [str(p) for p in (2, 4, 6, 8, 10, 12, 14, 16, 18, 24, 26, 28,
                                 30, 32, 34, 63, 64, 65, 66, 67, 68, 69, 70,
                                 71, 72, 73, 74, 75, 77, 79, 80, 81, 82, 83,
                                 85, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96,
                                 97, 98, 99, 100, 173, 174, 175, 176, 177,
                                 178, 179, 180, 181, 182, 183, 184, 185, 186,
                                 187, 188, 189, 190, 191, 192, 193, 194, 195,
                                 196, 197, 198, 199, 200)]
CM5_GND_PINS = [str(p) for p in range(1, 201, 2) if str(p) not in CM5_VIN_PINS]

# ----------------------------------------------------------------------------
# 8.1 CM5 high-speed
# ----------------------------------------------------------------------------
q("J_HDMI0", "HDMI_A_Amphenol_10029449-x01xLF_Horizontal",
  "Connector_Video:HDMI_A_Amphenol_10029449-x01xLF_Horizontal", "8.1",
  {"1": "HDMI0_D2_P", "2": "HDMI0_D2_N", "3": "HDMI0_D1_P", "4": "HDMI0_D1_N",
   "5": "HDMI0_D0_P", "6": "HDMI0_D0_N", "7": "HDMI0_CLK_P", "8": "HDMI0_CLK_N",
   "9": "HDMI0_CEC", "10": "HDMI0_HPD", "11": "HDMI0_SCL", "12": "HDMI0_SDA",
   "13": "+5V_USB", "14": "GND", "15": "GND", "16": "GND", "17": "GND",
   "18": "GND", "19": "GND"},
  value="HDMI A", manufacturer="Amphenol", description="HDMI 2.0 type A",
  zone="ports")
q("J_HDMI1", "HDMI_A_Amphenol_10029449-x01xLF_Horizontal",
  "Connector_Video:HDMI_A_Amphenol_10029449-x01xLF_Horizontal", "8.1",
  {"1": "HDMI1_D2_P", "2": "HDMI1_D2_N", "3": "HDMI1_D1_P", "4": "HDMI1_D1_N",
   "5": "HDMI1_D0_P", "6": "HDMI1_D0_N", "7": "HDMI1_CLK_P", "8": "HDMI1_CLK_N",
   "9": "HDMI1_CEC", "10": "HDMI1_HPD", "11": "HDMI1_SCL", "12": "HDMI1_SDA",
   "13": "+5V_USB", "14": "GND", "15": "GND", "16": "GND", "17": "GND",
   "18": "GND", "19": "GND"},
  value="HDMI A", manufacturer="Amphenol", description="HDMI 2.0 type A",
  zone="ports")
q("J_USB3", "USB3_A_Molex_48406-0001_Horizontal_Stacked",
  "Connector_USB:USB3_A_Molex_48406-0001_Horizontal_Stacked", "8.1",
  {"1": "+5V_USB", "2": "USB3_0_D_P", "3": "USB3_0_D_N", "4": "GND",
   "5": "USB3_0_RX_P", "6": "USB3_0_RX_N", "7": "USB3_0_TX_P", "8": "USB3_0_TX_N",
   "9": "GND", "10": "+5V_USB", "11": "USB3_1_D_P", "12": "USB3_1_D_N",
   "13": "GND", "14": "USB3_1_RX_P", "15": "USB3_1_RX_N", "16": "USB3_1_TX_P",
   "17": "USB3_1_TX_N", "18": "GND"},
  value="USB-A 3.0 x2", manufacturer="Würth", description="Stacked USB-A 3.0",
  zone="ports")
for n, net in (("J_CAM", "MIPI1"), ("J_DSI", "MIPI0")):
    pads = {"1": GND, "2": net + "_D0_P", "3": net + "_D0_N", "4": GND,
            "5": net + "_D1_P", "6": net + "_D1_N", "7": GND,
            "8": net + "_CLK_P", "9": net + "_CLK_N", "10": GND,
            "11": GND, "12": "+3V3_CM5", "13": "+3V3_CM5", "14": GND,
            "15": GND}
    q(n, "Hirose_FH12-22S-0.5SH_1x22-1MP_P0.50mm_Horizontal",
      "Connector_FFC-FPC:Hirose_FH12-22S-0.5SH_1x22-1MP_P0.50mm_Horizontal",
      "8.1", pads, value="FPC 22", manufacturer="Hirose",
      description="22-pin MIPI FPC")
for ref, net in (("D_HDMI0", "HDMI0"), ("D_HDMI1", "HDMI1")):
    q(ref, "TPD4E05U06DQAR", "Package_SON:USON-10_2.5x1.0mm_P0.5mm", "8.1",
      {"1": net + "_D2_P", "2": net + "_D2_N", "3": net + "_D1_P",
       "4": net + "_D1_N", "5": GND, "6": net + "_D0_P", "7": net + "_D0_N",
       "8": net + "_CLK_P", "9": net + "_CLK_N", "10": "+3V3_CM5"},
      manufacturer="TI", description="HDMI ESD")
q("D_SS1", "TPD4EUSB30DQAR", "Package_SON:USON-10_2.5x1.0mm_P0.5mm", "8.1",
  {"1": "USB3_0_TX_P", "2": "USB3_0_TX_N", "3": "USB3_0_RX_P",
   "4": "USB3_0_RX_N", "5": GND, "10": "+5V_USB"},
  manufacturer="TI", description="USB3 ESD")
q("D_SS2", "TPD4EUSB30DQAR", "Package_SON:USON-10_2.5x1.0mm_P0.5mm", "8.1",
  {"1": "USB3_1_TX_P", "2": "USB3_1_TX_N", "3": "USB3_1_RX_P",
   "4": "USB3_1_RX_N", "5": GND, "10": "+5V_USB"},
  manufacturer="TI", description="USB3 ESD")
q("D_U2A1", "TPD2EUSB30DRTR", "Package_TO_SOT_SMD:SOT-23-3", "8.1",
  {"1": "USB3_0_D_P", "2": "USB3_0_D_N", "3": GND}, manufacturer="TI")
q("D_U2A2", "TPD2EUSB30DRTR", "Package_TO_SOT_SMD:SOT-23-3", "8.1",
  {"1": "USB3_1_D_P", "2": "USB3_1_D_N", "3": GND}, manufacturer="TI")

# ----------------------------------------------------------------------------
# 8.2 PCIe / M.2 M-key
# ----------------------------------------------------------------------------
q("J_M2", "MTCONN MTSSD03-67MSW337", "Acadia:M2_M_Key_Socket", "8.2",
  {"1": GND, "2": "+3V3_M2", "3": GND, "4": "+3V3_M2", "5": GND,
   "6": "PCIE_TX_P", "7": "PCIE_TX_N", "8": "PCIE_RX_P", "9": "PCIE_RX_N",
   "10": "GND", "11": "PCIE_REFCLK_P", "12": "PCIE_REFCLK_N", "13": GND,
   "14": "PCIE_RX_P", "15": "PCIE_RX_N", "16": "GND", "17": "+3V3_M2",
   "18": "+3V3_M2", "19": "GND", "20": "PCIE_PWR_EN", "21": "GND"},
  manufacturer="MTCONN", description="M.2 M-key socket", x=162.0, y=30.0,
  rot=90, anchor="socket")
q("U_M2PWR", "AP3441SHE-7B", "Package_TO_SOT_SMD:SOT-23-6", "8.2",
  {"1": "VIN_SYS", "2": GND, "3": "PCIE_PWR_EN", "4": "PG_5V", "5": "+3V3_M2",
   "6": "VIN_SYS"}, manufacturer="Diodes", description="M.2 3.3 V buck")
q("L_M2PWR", "SRP5030CC-2R2M", "Inductor_SMD:L_Bourns_SRP5030T", "8.2",
  {"1": "+3V3_M2", "2": GND}, manufacturer="Bourns")
rc("R_M2FB1", "100k", "PCIE_PWR_EN", GND, "8.2")
rc("R_M2FB2", "20k", "PG_5V", GND, "8.2")
rc("C_M2OUT1", "22uF", "+3V3_M2", GND, "8.2", kind="C1206", rating="10V")
rc("C_M2OUT2", "100nF", "+3V3_M2", GND, "8.2")
rc("C_PCIERX1", "220nF", "PCIE_RX_P", "C_PCIERX1_N", "8.2")
rc("C_PCIERX1b", "0R", "C_PCIERX1_N", "PCIE_RX_P_HOST", "8.2")
rc("C_PCIERX2", "220nF", "PCIE_RX_N", "C_PCIERX2_N", "8.2")
rc("C_PCIERX2b", "0R", "C_PCIERX2_N", "PCIE_RX_N_HOST", "8.2")

# ----------------------------------------------------------------------------
# 8.3 CM5 connectors / GPIO / Ethernet / board ID
# ----------------------------------------------------------------------------
# J1 and J2: all 100 pads exist in the custom footprint.  Signals from CM5[].
j1 = {str(p): GND for p in range(1, 101)}
j2 = {str(p): GND for p in range(1, 101)}
# power pins
for p in CM5_VIN_PINS:
    if int(p) <= 100:
        j1[p] = P5S
    else:
        j2[str(int(p) - 100)] = P5S
for p in CM5_GND_PINS:
    if int(p) <= 100:
        j1[p] = GND
    else:
        j2[str(int(p) - 100)] = GND
cm5_nets = {
    "GPIO0": "PICO_UART_TX", "GPIO1": "PICO_UART_RX",
    "GPIO2": "I2C1_SDA", "GPIO3": "I2C1_SCL",
    "GPIO4": "PICO_SWDIO", "GPIO5": "LED_STATUS", "GPIO6": "EEPROM_WP",
    "GPIO7": "SPI0_CE1", "GPIO8": "SPI0_CE0", "GPIO9": "SPI0_MISO",
    "GPIO10": "SPI0_MOSI", "GPIO11": "SPI0_SCLK", "GPIO12": "FAN_PWM",
    "GPIO13": "FAN_TACH", "GPIO14": "SER_TXD", "GPIO15": "SER_RXD",
    "GPIO16": "PICO_SWCLK", "GPIO17": "PWR_EN", "GPIO18": "I2S_BCLK",
    "GPIO19": "I2S_LRCLK", "GPIO20": "I2S_DIN", "GPIO21": "I2S_DOUT",
    "GPIO22": "PICO_RESET", "GPIO23": "SER_MODE", "GPIO24": "SER_DE",
    "GPIO25": "CAN_INT", "GPIO26": "PICO_BOOTSEL", "GPIO27": "CAN_STANDBY",
    "EEPROM_nWP": "EEPROM_nWP", "GLOBAL_EN": "GLOBAL_EN",
    "PWR_BUT": "PWR_BUT", "nRPIBOOT": "nRPIBOOT", "USB_OTG_ID": "GND",
    "VBAT": "VBAT_RTC", "GPIO_VREF": "+3V3_CM5", "3V3": "+3V3_CM5",
    "3V3_2": "+3V3_CM5", "PCIE_PWR_EN": "PCIE_PWR_EN",
    "PCIE_TX_P": "PCIE_TX_P", "PCIE_TX_N": "PCIE_TX_N",
    "PCIE_RX_P": "PCIE_RX_P_HOST", "PCIE_RX_N": "PCIE_RX_N_HOST",
    "PCIE_REFCLK_P": "PCIE_REFCLK_P", "PCIE_REFCLK_N": "PCIE_REFCLK_N",
    "USB2_DP": "USB2_DP", "USB2_DM": "USB2_DM",
    "USB3_0_TX_P": "USB3_0_TX_P", "USB3_0_TX_N": "USB3_0_TX_N",
    "USB3_0_RX_P": "USB3_0_RX_P", "USB3_0_RX_N": "USB3_0_RX_N",
    "USB3_0_D_P": "USB3_0_D_P", "USB3_0_D_N": "USB3_0_D_N",
    "USB3_1_TX_P": "USB3_1_TX_P", "USB3_1_TX_N": "USB3_1_TX_N",
    "USB3_1_RX_P": "USB3_1_RX_P", "USB3_1_RX_N": "USB3_1_RX_N",
    "USB3_1_D_P": "USB3_1_D_P", "USB3_1_D_N": "USB3_1_D_N",
    "HDMI0_CLK_P": "HDMI0_CLK_P", "HDMI0_CLK_N": "HDMI0_CLK_N",
    "HDMI0_D0_P": "HDMI0_D0_P", "HDMI0_D0_N": "HDMI0_D0_N",
    "HDMI0_D1_P": "HDMI0_D1_P", "HDMI0_D1_N": "HDMI0_D1_N",
    "HDMI0_D2_P": "HDMI0_D2_P", "HDMI0_D2_N": "HDMI0_D2_N",
    "HDMI0_HPD": "HDMI0_HPD", "HDMI0_CEC": "HDMI0_CEC",
    "HDMI0_SCL": "HDMI0_SCL", "HDMI0_SDA": "HDMI0_SDA",
    "HDMI1_CLK_P": "HDMI1_CLK_P", "HDMI1_CLK_N": "HDMI1_CLK_N",
    "HDMI1_D0_P": "HDMI1_D0_P", "HDMI1_D0_N": "HDMI1_D0_N",
    "HDMI1_D1_P": "HDMI1_D1_P", "HDMI1_D1_N": "HDMI1_D1_N",
    "HDMI1_D2_P": "HDMI1_D2_P", "HDMI1_D2_N": "HDMI1_D2_N",
    "HDMI1_HPD": "HDMI1_HPD", "HDMI1_CEC": "HDMI1_CEC",
    "HDMI1_SCL": "HDMI1_SCL", "HDMI1_SDA": "HDMI1_SDA",
    "MIPI0_CLK_P": "MIPI0_CLK_P", "MIPI0_CLK_N": "MIPI0_CLK_N",
    "MIPI0_D0_P": "MIPI0_D0_P", "MIPI0_D0_N": "MIPI0_D0_N",
    "MIPI0_D1_P": "MIPI0_D1_P", "MIPI0_D1_N": "MIPI0_D1_N",
    "MIPI1_CLK_P": "MIPI1_CLK_P", "MIPI1_CLK_N": "MIPI1_CLK_N",
    "MIPI1_D0_P": "MIPI1_D0_P", "MIPI1_D0_N": "MIPI1_D0_N",
    "MIPI1_D1_P": "MIPI1_D1_P", "MIPI1_D1_N": "MIPI1_D1_N",
    "ETH_MDI0_P": "ETH_MDI0_P", "ETH_MDI0_N": "ETH_MDI0_N",
    "ETH_MDI1_P": "ETH_MDI1_P", "ETH_MDI1_N": "ETH_MDI1_N",
    "ETH_MDI2_P": "ETH_MDI2_P", "ETH_MDI2_N": "ETH_MDI2_N",
    "ETH_MDI3_P": "ETH_MDI3_P", "ETH_MDI3_N": "ETH_MDI3_N",
    "LED_nACT": "LED_nACT", "LED_nPWR": "LED_nPWR",
    "CM5_DBG_TX": "CM5_DBG_TX", "CM5_DBG_RX": "CM5_DBG_RX",
    "FAN_PWM": "FAN_PWM_DED", "FAN_TACH": "FAN_TACH_DED",
}
for sig, net in cm5_nets.items():
    pin = CM5[sig]
    if int(pin) <= 100:
        j1[pin] = net
    else:
        j2[str(int(pin) - 100)] = net
q("J1", "DF40C-100DS-0.4V(51)", "Acadia:DF40C-100DS-0.4V", "8.3", j1,
  manufacturer="Hirose", description="CM5 socket A", x=87.5, y=48.0)
q("J2", "DF40C-100DS-0.4V(51)", "Acadia:DF40C-100DS-0.4V", "8.3", j2,
  manufacturer="Hirose", description="CM5 socket B", x=87.5, y=76.0)
q("U_CM5", "CM5108032", "Acadia:CM5_Module_Mechanical", "8.3", {},
  value="Raspberry Pi CM5 8GB/32GB/wireless", manufacturer="Raspberry Pi",
  description="CM5 module (mechanical, consigned)", x=87.5, y=62.0)
q("J_ETH", "TRJG0926HENL", "Connector_RJ:RJ45_Amphenol_RJHSE5380", "8.3",
  {"1": "ETH_MDI0_P", "2": "ETH_MDI0_N", "3": "ETH_MDI1_P", "4": "ETH_MDI1_N",
   "5": "ETH_MDI2_P", "6": "ETH_MDI2_N", "7": "ETH_MDI3_P", "8": "ETH_MDI3_N",
   "SH": "GND"},
  manufacturer="Amphenol", description="GbE magjack", zone="ports")
q("U_EE", "AT24C32E-SSHM-T", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "8.3",
  {"1": "EEPROM_WP", "2": GND, "3": "EEPROM_WP", "4": GND, "5": "I2C1_SDA",
   "6": "I2C1_SCL", "7": "EEPROM_WP", "8": "+3V3_CM5"},
  manufacturer="Microchip", description="Carrier board-ID EEPROM")
q("J_QWIIC", "SM04B-SRSS-TB", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
  "8.3", {"1": GND, "2": "+3V3_CM5", "3": "I2C1_SDA", "4": "I2C1_SCL"},
  manufacturer="JST", description="Qwiic / STEMMA QT", x=44.0, y=68.0)
q("J_EXP", "PinHeader_2x08", "Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical",
  "8.3", {"1": "+3V3_CM5", "2": "+5V_SYS", "3": "I2C1_SDA", "4": GND,
          "5": "I2C1_SCL", "6": GND, "7": "SPI0_SCLK", "8": "SPI0_CE1_EXP",
          "9": "SPI0_MOSI", "10": GND, "11": "SPI0_MISO", "12": GND,
          "13": "EC_SDA", "14": "EC_SCL", "15": GND, "16": GND},
  manufacturer="Würth", description="Internal expansion 2x8", x=52.0, y=80.0)
q("SW_CFG", "TDA02H0SB1", "Button_Switch_SMD:SW_DIP_SPSTx02_Slide_9.78x7.26mm_W8.61mm_P2.54mm",
  "8.3", {"1": "nSVC_FORCE", "2": "EEPROM_nWP", "3": GND, "4": GND},
  manufacturer="C&K", description="Service / boot-EEPROM WP DIP", x=20.0, y=72.0)
rc("R_I2C1A", "1k8", "I2C1_SDA", "+3V3_CM5", "8.3")
rc("R_I2C1B", "1k8", "I2C1_SCL", "+3V3_CM5", "8.3")
rc("R_EEWP", "10k", "EEPROM_WP", "+3V3_CM5", "8.3")
rc("R_EXPCS", "0R", "SPI0_CE1", "SPI0_CE1_EXP", "8.3", variant="STD",
   description="CE1 to J_EXP in STD; DNP in FULL (TPM owns CE1)")
rc("R_CM5RUN1", "10k", "+3V3_CM5", "CM5_RUN_PG", "8.3")
rc("R_CM5RUN2", "100k", "CM5_RUN_PG", GND, "8.3")
rc("C_CM5RUN", "100nF", "CM5_RUN_PG", GND, "8.3")
for i, (net, color) in enumerate((("LED_PWR", "green"), ("LED_ACT", "green"),
                                  ("LED_STAT", "yellow"), ("LED_LTE", "green")), 1):
    q(net, "150060GS75000" if color == "green" else "150060YS75000",
      "LED_SMD:LED_0603_1608Metric", "8.3",
      {"1": net, "2": GND}, manufacturer="Würth", description=f"{color} LED")
# LED_SYS RGB on EC sheet.
q("D_SL1", "TPD1E10B06DPYR", "Acadia:DFN1006-2", "8.3",
  {"1": "SW_PWR_N", "2": GND}, manufacturer="TI")
q("D_SL2", "TPD1E10B06DPYR", "Acadia:DFN1006-2", "8.3",
  {"1": "nRPIBOOT", "2": GND}, manufacturer="TI")
q("D_SL3", "TPD1E10B06DPYR", "Acadia:DFN1006-2", "8.3",
  {"1": "OW_DQ", "2": GND}, manufacturer="TI")
q("D_SL4", "TPD1E10B06DPYR", "Acadia:DFN1006-2", "8.3",
  {"1": "OW_3V3", "2": GND}, manufacturer="TI")
q("D_SL5", "TPD1E10B06DPYR", "Acadia:DFN1006-2", "8.3",
  {"1": "CM5_DBG_TX", "2": GND}, manufacturer="TI")
q("D_SL6", "TPD1E10B06DPYR", "Acadia:DFN1006-2", "8.3",
  {"1": "CM5_DBG_RX", "2": GND}, manufacturer="TI")

# ----------------------------------------------------------------------------
# 8.4 Power input
# ----------------------------------------------------------------------------
q("J_PWR", "MSTBA 2,5/3-G-5,08 (1757255)",
  "Connector_Phoenix_MSTB:PhoenixContact_MSTBA_2,5_3-G-5,08_1x03_P5.08mm_Horizontal",
  "8.4", {"1": "VIN_RAW", "2": GND, "3": FE},
  manufacturer="Phoenix Contact", description="24 V DC input", x=12.5, y=0.0,
  anchor="edge_bottom")
q("D_TVS1", "SMDJ33CA", "Diode_SMD:D_SMC", "8.4",
  {"1": "VIN_RAW", "2": GND}, manufacturer="Littelfuse",
  description="3 kW bidirectional TVS")
q("L_CMC", "WE-CMB 8A", "Acadia:L_CommonMode_WE_CMB", "8.4",
  {"1": "VIN_RAW", "2": "VIN_FILT", "3": GND, "4": GND},
  manufacturer="Würth", description="Common-mode choke")
q("U_IN1", "LM74700QDBVRQ1", "Package_TO_SOT_SMD:SOT-23-6", "8.4",
  {"1": "VIN_FILT", "2": "GND", "3": "VIN_FILT", "4": "IDEAL1_G",
   "5": "VIN_SYS", "6": "VIN_FILT"}, manufacturer="TI",
  description="Ideal diode controller")
q("Q_IN1", "CSD18543Q3A", "Package_DFN_QFN:Texas_DRB0008A",
  "8.4", {"1": "VIN_FILT", "2": "VIN_FILT", "3": "VIN_FILT", "4": "IDEAL1_G",
          "5": "VIN_SYS", "6": "VIN_SYS", "7": "VIN_SYS", "8": "IDEAL1_G"},
  manufacturer="TI", description="Reverse-block FET")
q("U_IN2", "LM74700QDBVRQ1", "Package_TO_SOT_SMD:SOT-23-6", "8.4",
  {"1": "VIN_POE", "2": "GND", "3": "VIN_POE", "4": "IDEAL2_G",
   "5": "VIN_SYS", "6": "VIN_POE"}, manufacturer="TI", variant="FULL",
  description="PoE ideal diode")
q("Q_IN2", "CSD18543Q3A", "Package_DFN_QFN:Texas_DRB0008A",
  "8.4", {"1": "VIN_POE", "2": "VIN_POE", "3": "VIN_POE", "4": "IDEAL2_G",
          "5": "VIN_SYS", "6": "VIN_SYS", "7": "VIN_SYS", "8": "IDEAL2_G"},
  manufacturer="TI", variant="FULL")
q("U_EFU", "TPS16630RGER", "Package_DFN_QFN:VQFN-24-1EP_4x4mm_P0.5mm_EP2.5x2.5mm",
  "8.4", {"1": "VIN_SYS", "2": "VIN_SYS", "3": "EFUSE_FLT_N", "4": "EFUSE_ILIM",
          "5": "EFUSE_DVDT", "6": "GND", "7": "VIN_SYS", "8": "VIN_SYS",
          "9": "VIN_SYS", "10": "VIN_SYS", "11": "VIN_SYS", "12": "VIN_SYS",
          "13": "VIN_SYS", "14": "VIN_SYS", "15": "VIN_SYS", "16": "VIN_SYS",
          "17": "VIN_SYS", "18": "VIN_SYS", "19": "VIN_SYS", "20": "VIN_SYS",
          "21": "VIN_SYS", "22": "VIN_SYS", "23": "VIN_SYS", "24": "VIN_SYS"},
  manufacturer="TI", description="eFuse 33 V OVP / 6 A")
rc("R_EFILIM", "24k", "EFUSE_ILIM", GND, "8.4")
rc("C_EFDVDT", "10nF", "EFUSE_DVDT", GND, "8.4")
rc("C_VIN1", "100uF", "VIN_SYS", GND, "8.4", kind="C1206", rating="50V")
rc("C_VIN2", "10uF", "VIN_SYS", GND, "8.4", kind="C1206", rating="50V")
rc("C_VIN3", "100nF", "VIN_SYS", GND, "8.4")
q("U_VMON", "INA226AIDGSR", "Package_SO:VSSOP-10_3x3mm_P0.5mm", "8.4",
  {"1": "VIN_SYS", "2": "VIN_SYS", "3": "VIN_SYS", "4": "GND", "5": "EC_SDA",
   "6": "EC_SCL", "7": "GND", "8": "VMON_ALERT", "9": "VIN_SYS", "10": "VIN_SYS"},
  manufacturer="TI", description="Input power monitor")
q("R_SHUNT", "5mR", "Resistor_SMD:R_2512_6332Metric", "8.4",
  {"1": "VIN_SYS", "2": "VIN_AFTER_SHUNT"}, manufacturer="Vishay",
  description="5 mOhm 1% 2 W shunt")
q("M_POE", "Silvertel Ag5300", "Acadia:PoE_PD_Module", "8.4",
  {"1": "VIN_POE", "2": "VIN_POE", "3": "GND", "4": "GND", "5": "POE_PRESENT"},
  manufacturer="Silvertel", variant="FULL", description="802.3at PD module")
q("D_POEBR1", "HD06-T", "Package_DIP:DIP-4_W7.62mm", "8.4",
  {"1": "ETH_CT1", "2": "VIN_POE", "3": "ETH_CT2", "4": "GND"},
  manufacturer="Diodes", variant="FULL")
q("D_POEBR2", "HD06-T", "Package_DIP:DIP-4_W7.62mm", "8.4",
  {"1": "ETH_CT3", "2": "VIN_POE", "3": "ETH_CT4", "4": "GND"},
  manufacturer="Diodes", variant="FULL")
q("Q_POE1", "2N7002", "Package_TO_SOT_SMD:SOT-23", "8.4",
  {"1": "POE_PRESENT", "2": "GND", "3": "POE_LS"}, manufacturer="Nexperia")
rc("R_POE1", "100k", "POE_PRESENT", GND, "8.4")
rc("C_POE1", "2.2nF", "VIN_RAW", FE, "8.4", kind="C1206", rating="2kV")
rc("R_FE1", "1M", "FE", GND, "8.4", kind="C1206", rating="200V")
rc("C_FE1", "10nF", "FE", GND, "8.4", kind="C1206", rating="2kV")

# ----------------------------------------------------------------------------
# 8.5 Power rails
# ----------------------------------------------------------------------------
q("U_5V", "LM61495RPHR", "Package_DFN_QFN:VQFN-40-1EP_5x5mm_P0.4mm_EP3.3x3.3mm",
  "8.5", {"1": "VIN_SYS", "2": "VIN_SYS", "3": "SW_5V", "4": "SW_5V",
          "5": "GND", "6": "GND", "7": "P5V_FB", "8": "P5V_EN", "9": "PG_5V",
          "10": "GND", "11": "P5V_COMP", "12": "P5V_SS", "13": "P5V_RT",
          "14": "VIN_SYS", "15": "VIN_SYS", "16": "VIN_SYS", "17": "SW_5V",
          "18": "SW_5V", "19": "SW_5V", "20": "SW_5V", "21": "GND", "22": "GND",
          "23": "GND", "24": "GND", "25": "GND", "26": "GND", "27": "GND",
          "28": "GND", "29": "GND", "30": "GND", "31": "GND", "32": "GND",
          "33": "GND", "34": "GND", "35": "GND", "36": "GND", "37": "GND",
          "38": "GND", "39": "GND", "40": "GND", "41": "GND"},
  manufacturer="TI", description="5.1 V / 10 A +5V_SYS buck")
q("L_5V", "3.3uH", "Inductor_SMD:L_Coilcraft_XAL1060-XXX", "8.5",
  {"1": "SW_5V", "2": "+5V_SYS"}, manufacturer="Coilcraft")
rc("R_5VFB1", "100k", "+5V_SYS", "P5V_FB", "8.5")
rc("R_5VFB2", "24k", "P5V_FB", GND, "8.5")
rc("R_5VEN1", "100k", "VIN_SYS", "P5V_EN", "8.5")
rc("R_5VEN2", "20k", "P5V_EN", GND, "8.5")
rc("C_5VSS", "10nF", "P5V_SS", GND, "8.5")
rc("C_5VCOMP", "10nF", "P5V_COMP", GND, "8.5")
rc("C_5VR", "100nF", "P5V_RT", GND, "8.5")
rc("C_5VIN1", "10uF", "VIN_SYS", GND, "8.5", kind="C1206", rating="50V")
rc("C_5VIN2", "10uF", "VIN_SYS", GND, "8.5", kind="C1206", rating="50V")
rc("C_5VOUT1", "220uF", "+5V_SYS", GND, "8.5", kind="C1206", rating="10V")
rc("C_5VOUT2", "10uF", "+5V_SYS", GND, "8.5", kind="C1206", rating="10V")
rc("C_5VOUT3", "100nF", "+5V_SYS", GND, "8.5")
q("Q_5VOFF", "2N7002", "Package_TO_SOT_SMD:SOT-23", "8.5",
  {"1": "EC_5V_OFF", "2": "GND", "3": "P5V_EN"}, manufacturer="Nexperia")
q("U_5VUSB", "LM61460AASQRJRRQ1", "Package_DFN_QFN:VQFN-40-1EP_5x5mm_P0.4mm_EP3.3x3.3mm",
  "8.5", {"1": "VIN_SYS", "2": "VIN_SYS", "3": "SW_5VUSB", "4": "SW_5VUSB",
          "5": "GND", "6": "GND", "7": "P5U_FB", "8": "P5U_EN", "9": "PG_5VUSB",
          "10": "GND", "11": "P5U_COMP", "12": "P5U_SS", "13": "P5U_RT",
          "14": "VIN_SYS", "15": "VIN_SYS", "16": "VIN_SYS", "17": "SW_5VUSB",
          "18": "SW_5VUSB", "19": "SW_5VUSB", "20": "SW_5VUSB", "21": "GND",
          "22": "GND", "23": "GND", "24": "GND", "25": "GND", "26": "GND",
          "27": "GND", "28": "GND", "29": "GND", "30": "GND", "31": "GND",
          "32": "GND", "33": "GND", "34": "GND", "35": "GND", "36": "GND",
          "37": "GND", "38": "GND", "39": "GND", "40": "GND", "41": "GND"},
  manufacturer="TI", description="5.1 V / 6 A +5V_USB buck")
q("L_5VUSB", "3.3uH", "Inductor_SMD:L_Coilcraft_XAL7070-XXX", "8.5",
  {"1": "SW_5VUSB", "2": "+5V_USB"}, manufacturer="Coilcraft")
rc("R_5UFB1", "100k", "+5V_USB", "P5U_FB", "8.5")
rc("R_5UFB2", "24k", "P5U_FB", GND, "8.5")
rc("R_5UEN1", "100k", "VIN_SYS", "P5U_EN", "8.5")
rc("R_5UEN2", "20k", "P5U_EN", GND, "8.5")
rc("C_5USS", "10nF", "P5U_SS", GND, "8.5")
rc("C_5UCOMP", "10nF", "P5U_COMP", GND, "8.5")
rc("C_5UR", "100nF", "P5U_RT", GND, "8.5")
rc("C_5UOUT1", "100uF", "+5V_USB", GND, "8.5", kind="C1206", rating="10V")
rc("C_5UOUT2", "100nF", "+5V_USB", GND, "8.5")
q("Q_POE_LS", "2N7002", "Package_TO_SOT_SMD:SOT-23", "8.5",
  {"1": "POE_LS", "2": "GND", "3": "P5U_EN"}, manufacturer="Nexperia")
q("U_AON", "LMR36006FSC3RNXR", "Package_TO_SOT_SMD:SOT-23-6", "8.5",
  {"1": "VIN_SYS", "2": "GND", "3": "AON_SW", "4": "AON_FB", "5": "+3V3_AON",
   "6": "AON_EN"}, manufacturer="TI", description="3.3 V / 0.6 A always-on")
q("L_AON", "10uH", "Inductor_SMD:L_Coilcraft_XAL4030-XXX", "8.5",
  {"1": "AON_SW", "2": "+3V3_AON"}, manufacturer="Coilcraft")
rc("R_AONFB1", "100k", "+3V3_AON", "AON_FB", "8.5")
rc("R_AONFB2", "32k", "AON_FB", GND, "8.5")
rc("C_AONOUT", "22uF", "+3V3_AON", GND, "8.5", kind="C1206", rating="10V")
rc("C_AONIN", "10uF", "VIN_SYS", GND, "8.5", kind="C1206", rating="50V")
q("U_33SYS", "AP3441SHE-7B", "Package_TO_SOT_SMD:SOT-23-6", "8.5",
  {"1": "VIN_SYS", "2": "GND", "3": "PG_5V", "4": "SYS_FB", "5": "+3V3_SYS",
   "6": "VIN_SYS"}, manufacturer="Diodes", description="3.3 V / 3 A system")
q("L_33SYS", "2.2uH", "Inductor_SMD:L_Bourns_SRP5030T", "8.5",
  {"1": "SYS_SW", "2": "+3V3_SYS"}, manufacturer="Bourns")
rc("R_33FB1", "100k", "+3V3_SYS", "SYS_FB", "8.5")
rc("R_33FB2", "32k", "SYS_FB", GND, "8.5")
rc("C_33OUT", "22uF", "+3V3_SYS", GND, "8.5", kind="C1206", rating="10V")
q("U_FLD", "TPS22918DBVR", "Package_TO_SOT_SMD:SOT-23-6", "8.5",
  {"1": "+5V_SYS", "2": "GND", "3": "PWR_EN", "4": "PWR_EN", "5": "+5V_FIELD",
   "6": "+5V_SYS"}, manufacturer="TI", description="+5V_FIELD load switch")
rc("R_FLD", "100k", "PWR_EN", GND, "8.5")
q("U_FANSW", "TPS22918DBVR", "Package_TO_SOT_SMD:SOT-23-6", "8.5",
  {"1": "+5V_USB", "2": "GND", "3": "+3V3_CM5", "4": "+3V3_CM5", "5": "+5V_FAN",
   "6": "+5V_USB"}, manufacturer="TI", description="Fan 5 V switch")
q("U_FANBUF", "SN74LVC1G07DCKR", "Package_TO_SOT_SMD:SOT-363_SC-70-6", "8.5",
  {"1": "FAN_PWM", "2": "GND", "3": "+3V3_CM5", "4": "FAN_PWM_OD",
   "5": "GND", "6": "FAN_PWM_OD"}, manufacturer="TI")
q("U_15V", "TPS61040DBVR", "Package_TO_SOT_SMD:SOT-23-5", "8.5",
  {"1": "15V_SW", "2": "GND", "3": "15V_EN", "4": "15V_FB", "5": "VIN_SYS"},
  manufacturer="TI", description="+15 V boost for AO")
q("L_15V", "10uH", "Inductor_SMD:L_Coilcraft_XAL4030-XXX", "8.5",
  {"1": "VIN_SYS", "2": "15V_SW"}, manufacturer="Würth")
q("D_15V", "MBR0540T1G", "Diode_SMD:D_SOD-123", "8.5",
  {"1": "15V_SW", "2": "+15V_AO"}, manufacturer="Onsemi")
rc("R_15VFB1", "1M", "+15V_AO", "15V_FB", "8.5")
rc("R_15VFB2", "56k", "15V_FB", GND, "8.5")
rc("C_15VOUT", "10uF", "+15V_AO", GND, "8.5", kind="C1206", rating="25V")
q("U_33M2", "AP3441SHE-7B", "Package_TO_SOT_SMD:SOT-23-6", "8.5",
  {"1": "VIN_SYS", "2": "GND", "3": "PCIE_PWR_EN", "4": "M2_FB", "5": "+3V3_M2",
   "6": "VIN_SYS"}, manufacturer="Diodes")
rc("R_33M2A", "100k", "+3V3_M2", "M2_FB", "8.5")
rc("R_33M2B", "32k", "M2_FB", GND, "8.5")
rc("C_AVDD1", "10uF", "AVDD_5V", GND, "8.5", kind="C1206", rating="10V")
rc("C_AVDD2", "100nF", "AVDD_5V", GND, "8.5")
q("L_AVDD", "600R", "Inductor_SMD:L_0603_1608Metric", "8.5",
  {"1": "+5V_SYS", "2": "AVDD_5V"}, manufacturer="Murata")

# ----------------------------------------------------------------------------
# 8.6 RP2040 embedded controller
# ----------------------------------------------------------------------------
rp = {
    "1": "+3V3_AON", "2": "+3V3_AON", "3": "GND", "4": "GND",
    "5": "EC_SWDIO", "6": "EC_SWCLK", "7": "EC_RUN", "8": "EC_QSPI_SS",
    "9": "EC_QSPI_SCLK", "10": "EC_QSPI_SD0", "11": "EC_QSPI_SD1",
    "12": "EC_QSPI_SD2", "13": "EC_QSPI_SD3", "14": "PICO_UART_TX_EC",
    "15": "PICO_UART_RX_EC", "16": "DI1", "17": "DI2", "18": "DI3",
    "19": "DI4", "20": "DI5", "21": "DI6", "22": "DI7", "23": "DI8",
    "24": "ADC_SCLK", "25": "ADC_MOSI", "26": "ADC_MISO", "27": "ADC_CS_N",
    "28": "EC_SDA", "29": "EC_SCL", "30": "RLY1_DRV", "31": "RLY2_DRV",
    "32": "RLY3_DRV", "33": "RLY4_DRV", "34": "EC_5V_OFF", "35": "PG_5V",
    "36": "EC_CM5_OFF", "37": "EC_PWR_BUT", "38": "EC_RPIBOOT",
    "39": "BTN_PWR_N", "40": "VIN_SENSE", "41": "NTC_BOARD", "42": "CM5_RUN_PG",
    "43": "EC_WDI", "44": "EC_USB_DP", "45": "EC_USB_DM", "46": "GND",
    "47": "+3V3_AON", "48": "+3V3_AON", "49": "GND", "50": "GND",
    "51": "GND", "52": "GND", "53": "GND", "54": "GND", "55": "GND",
    "56": "GND", "57": "GND",
}
q("U_EC", "RP2040", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP4x4mm", "8.6", rp,
  manufacturer="Raspberry Pi", description="RP2040 embedded controller")
q("U_ECF", "W25Q32JVSSIQ", "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm", "8.6",
  {"1": "EC_QSPI_SS", "2": "EC_QSPI_SD1", "3": "EC_QSPI_SD2", "4": "GND",
   "5": "EC_QSPI_SD0", "6": "EC_QSPI_SCLK", "7": "EC_QSPI_SD3", "8": "+3V3_AON"},
  manufacturer="Winbond", description="EC QSPI flash")
q("Y_EC", "ABM8-272-T3", "Crystal:Crystal_SMD_Abracon_ABM8G-4Pin_3.2x2.5mm", "8.6",
  {"1": "EC_XIN", "2": "GND", "3": "EC_XOUT", "4": "GND"},
  manufacturer="Abracon", description="12 MHz crystal")
rc("C_XIN", "15pF", "EC_XIN", GND, "8.6")
rc("C_XOUT", "15pF", "EC_XOUT", GND, "8.6")
q("U_WDT", "TPS3431SDRBR", "Package_SON:VSON-8-1EP_3x3mm_P0.65mm_EP1.6x2.4mm", "8.6",
  {"1": "EC_RUN", "2": "GND", "3": "EC_WDI", "4": "WDT_DIS", "5": "+3V3_AON",
   "6": "GND", "7": "WDT_SET", "8": "EC_RUN", "9": "GND"},
  manufacturer="TI", description="External watchdog (1.6 s)")
q("J_WDDIS", "PinHeader_1x02", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
  "8.6", {"1": "WDT_DIS", "2": "+3V3_AON"}, manufacturer="Würth",
  description="Watchdog-disable jumper", x=14.0, y=62.0)
q("J_SWD", "TC2050-IDC-NL", "Connector:Tag-Connect_TC2050-IDC-NL_2x05_P1.27mm_Vertical",
  "8.6", {"1": "+3V3_AON", "2": "EC_SWDIO", "3": "GND", "4": "EC_SWCLK",
          "5": "GND", "6": "EC_SWDIO", "7": "GND", "8": "EC_RUN",
          "9": "GND", "10": "EC_RUN"}, manufacturer="Tag-Connect",
  description="RP2040 SWD", x=28.0, y=62.0)
q("U_PICOBUF", "SN74LVC1G125DCKR", "Package_TO_SOT_SMD:SOT-363_SC-70-6", "8.6",
  {"1": "PICO_UART_TX_EC", "2": "GND", "3": "+3V3_CM5", "4": "PICO_UART_RX",
   "5": "GND", "6": "PICO_UART_TX_EC"}, manufacturer="TI")
q("U_SWDSW", "SN74CB3T3306DCUR", "Acadia:VSSOP-8_2.3x2.0mm_P0.5mm", "8.6",
  {"1": "PICO_SWDIO", "2": "EC_SWDIO", "3": "GND", "4": "PICO_SWCLK",
   "5": "EC_SWCLK", "6": "+3V3_CM5", "7": "GND", "8": "+3V3_CM5"},
  manufacturer="TI")
for ref, gate, drain, src in (
        ("Q_CM5OFF", "EC_CM5_OFF", "GLOBAL_EN", "GND"),
        ("Q_PWRBT", "EC_PWR_BUT", "PWR_BUT", "GND"),
        ("Q_RPIBOOT", "EC_RPIBOOT", "nRPIBOOT", "GND"),
        ("Q_PICORESET", "PICO_RESET", "EC_RUN", "GND"),
        ("Q_BOOTSEL", "PICO_BOOTSEL", "EC_QSPI_SS", "GND")):
    q(ref, "2N7002", "Package_TO_SOT_SMD:SOT-23", "8.6",
      {"1": gate, "2": src, "3": drain}, manufacturer="Nexperia")
for ref, net in (("R_CM5OFF", "EC_CM5_OFF"), ("R_PWRBT", "EC_PWR_BUT"),
                 ("R_RPIBOOT", "EC_RPIBOOT"), ("R_PICORESET", "PICO_RESET"),
                 ("R_BOOTSEL", "PICO_BOOTSEL")):
    rc(ref, "100k", net, GND, "8.6")
rc("R_ECRUN", "10k", "EC_RUN", "+3V3_AON", "8.6")
rc("C_ECRUN", "100nF", "EC_RUN", GND, "8.6")
rc("R_ECWDI", "10k", "EC_WDI", GND, "8.6")
q("U_EXP1", "TCA9534PWR", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "8.6",
  {"1": "+3V3_AON", "2": "AI1_MA", "3": "AI2_MA", "4": "AI3_MA", "5": "AI4_MA",
   "6": "ADC_RST_PD_N", "7": "LTE_RESET", "8": "LTE_WDIS", "9": "ZB_RESET",
   "10": "GND", "11": "GND", "12": "EC_SDA", "13": "EC_SCL", "14": "GND",
   "15": "+3V3_AON", "16": "+3V3_AON"}, manufacturer="TI")
q("U_EXP2", "TCA9534PWR", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "8.6",
  {"1": "+3V3_AON", "2": "SYS_LED_R", "3": "SYS_LED_G", "4": "SYS_LED_B",
   "5": "POE_PRESENT", "6": "FIELD_PWR_GOOD", "7": "ISO_FLT_N",
   "8": "EFUSE_FLT_N", "9": "TPM_RST", "10": "GND", "11": "GND", "12": "EC_SDA",
   "13": "EC_SCL", "14": "GND", "15": "+3V3_AON", "16": "+3V3_AON"},
  manufacturer="TI")
q("U_TEMP", "TMP1075DGKR", "Package_SO:MSOP-8_3x3mm_P0.65mm", "8.6",
  {"1": "EC_SDA", "2": "EC_SCL", "3": "GND", "4": "+3V3_AON", "5": "TEMP_ALERT",
   "6": "GND", "7": "GND", "8": "+3V3_AON"}, manufacturer="TI")
rc("R_ECSDA", "2k2", "EC_SDA", "+3V3_AON", "8.6")
rc("R_ECSCL", "2k2", "EC_SCL", "+3V3_AON", "8.6")
rc("R_BTN", "10k", "BTN_PWR_N", "+3V3_AON", "8.6")
rc("C_BTN", "100nF", "BTN_PWR_N", GND, "8.6")
rc("R_VINS1", "100k", "VIN_SYS", "VIN_SENSE", "8.6")
rc("R_VINS2", "10k", "VIN_SENSE", GND, "8.6")
rc("C_VINS", "100nF", "VIN_SENSE", GND, "8.6")
rc("R_NTC", "10k", "NTC_BOARD", "+3V3_AON", "8.6")
q("TH1", "NTC10k-B3435", "Resistor_SMD:R_0603_1608Metric", "8.6",
  {"1": "NTC_BOARD", "2": GND}, manufacturer="Murata")
q("LED_SYS", "150141M173100", "LED_SMD:LED_Avago_PLCC4_3.2x2.8mm_CW", "8.6",
  {"1": "+3V3_AON", "2": "SYS_LED_R", "3": "SYS_LED_G", "4": "SYS_LED_B"},
  manufacturer="Würth", description="RGB status LED", x=112.0, y=22.0)
rc("R_SYSR", "330R", "SYS_LED_R", GND, "8.6")
rc("R_SYSG", "220R", "SYS_LED_G", GND, "8.6")
rc("R_SYSB", "220R", "SYS_LED_B", GND, "8.6")
q("SW_PWR", "PTS645VL58-2 LFS", "Acadia:SW_Pinhole", "8.6",
  {"1": "BTN_PWR_N", "2": GND}, manufacturer="C&K", x=124.5, y=0.0,
  anchor="edge_bottom")

# ----------------------------------------------------------------------------
# 8.7 USB service
# ----------------------------------------------------------------------------
q("J_SVC", "USB4105-GF-A", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
  "8.7", {"A1": "GND", "A4": "SVC_VBUS", "A5": "SVC_CC1", "A6": "SVC_DP",
          "A7": "SVC_DM", "A8": "NC_CC1", "A9": "SVC_VBUS", "A12": "GND",
          "B1": "GND", "B4": "SVC_VBUS", "B5": "SVC_CC2", "B6": "SVC_DP",
          "B7": "SVC_DM", "B8": "NC_CC2", "B9": "SVC_VBUS", "B12": "GND",
          "S1": "GND"}, manufacturer="GCT", x=30.0, y=0.0,
  anchor="edge_bottom", description="USB-C service port")
q("U_SVCHUB", "USB2422T/MJ", "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm",
  "8.7", {"1": "SVC_VBUS", "2": "SVC_DM", "3": "SVC_DP", "4": "GND",
          "5": "HUB_DP2", "6": "HUB_DM2", "7": "GND", "8": "SVC_XIN",
          "9": "SVC_XOUT", "10": "GND", "11": "+3V3_SVC", "12": "GND",
          "13": "HUB_DP1", "14": "HUB_DM1", "15": "GND", "16": "GND",
          "17": "GND", "18": "+3V3_SVC", "19": "GND", "20": "GND", "21": "GND",
          "22": "GND", "23": "GND", "24": "GND", "25": "GND"},
  manufacturer="Microchip", description="Service USB 2.0 hub")
q("Y_SVCHUB", "ABM8-24.000MHZ-B2-T", "Crystal:Crystal_SMD_Abracon_ABM8G-4Pin_3.2x2.5mm",
  "8.7", {"1": "SVC_XIN", "2": "GND", "3": "SVC_XOUT", "4": "GND"},
  manufacturer="Abracon")
q("U_SVCLDO", "TLV75533PDBVR", "Package_TO_SOT_SMD:SOT-23-5", "8.7",
  {"1": "SVC_VBUS", "2": "GND", "3": "SVC_EN", "4": "GND", "5": "+3V3_SVC"},
  manufacturer="TI")
rc("R_SVCEN", "100k", "SVC_VBUS", "SVC_EN", "8.7")
rc("C_SVC1", "1uF", "+3V3_SVC", GND, "8.7")
q("U_UART", "CP2102N-A02-GQFN24", "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm",
  "8.7", {"1": "SVC_VBUS", "2": "SVC_DM", "3": "SVC_DP", "4": "GND",
          "5": "UART_TX", "6": "UART_RX", "7": "GND", "8": "UART_RTS",
          "9": "UART_CTS", "10": "GND", "11": "+3V3_SVC", "12": "GND",
          "13": "GND", "14": "GND", "15": "GND", "16": "GND", "17": "GND",
          "18": "GND", "19": "GND", "20": "GND", "21": "GND", "22": "GND",
          "23": "GND", "24": "GND", "25": "GND"}, manufacturer="Silicon Labs",
  description="USB-UART console bridge")
rc("C_UART1", "1uF", "+3V3_SVC", GND, "8.7")
q("U_DBGBUF", "SN74LVC2G125DCUR", "Acadia:VSSOP-8_2.3x2.0mm_P0.5mm", "8.7",
  {"1": "UART_TX", "2": "CM5_DBG_RX", "3": "+3V3_CM5", "4": "GND",
   "5": "CM5_DBG_TX", "6": "UART_RX", "7": "GND", "8": "+3V3_CM5"},
  manufacturer="TI")
q("U_USBSW", "TS3USB221ARSER", "Package_DFN_QFN:UQFN-10_1.4x1.8mm_P0.4mm", "8.7",
  {"1": "USB2_DP", "2": "USB2_DM", "3": "HUB_DP1", "4": "HUB_DM1",
   "5": "HUB_DP2", "6": "HUB_DM2", "7": "USB_SEL", "8": "+3V3_CM5",
   "9": "GND", "10": "GND"}, manufacturer="TI")
q("U_SELG", "SN74LVC1G00DCKR", "Package_TO_SOT_SMD:SOT-363_SC-70-6", "8.7",
  {"1": "nRPIBOOT", "2": "nSVC_FORCE", "3": "GND", "4": "USB_SEL",
   "5": "+3V3_CM5", "6": "GND"}, manufacturer="TI")
rc("R_USBSEL", "100k", "USB_SEL", GND, "8.7")
rc("R_SVCFORCE", "10k", "nSVC_FORCE", "+3V3_CM5", "8.7")
q("SW_SVC", "PTS645VL58-2 LFS", "Acadia:SW_Pinhole", "8.7",
  {"1": "nRPIBOOT", "2": GND}, manufacturer="C&K", x=129.5, y=0.0,
  anchor="edge_bottom")
q("J_CON", "BM03B-SRSS-TB", "Connector_JST:JST_SH_BM03B-SRSS-TB_1x03-1MP_P1.00mm_Vertical",
  "8.7", {"1": "CM5_DBG_TX", "2": GND, "3": "CM5_DBG_RX"},
  manufacturer="JST", x=36.0, y=62.0)
q("D_SVC", "TPD4E05U06DQAR", "Package_SON:USON-10_2.5x1.0mm_P0.5mm", "8.7",
  {"1": "SVC_DP", "2": "SVC_DM", "3": "SVC_CC1", "4": "SVC_CC2", "5": "GND",
   "6": "SVC_VBUS", "10": "GND"}, manufacturer="TI")
rc("R_CC1", "5k1", "SVC_CC1", GND, "8.7")
rc("R_CC2", "5k1", "SVC_CC2", GND, "8.7")

# ----------------------------------------------------------------------------
# 8.8 USB hub
# ----------------------------------------------------------------------------
q("U_HUB", "USB2514B-I/M2", "Package_DFN_QFN:QFN-36-1EP_6x6mm_P0.5mm_EP4.1x4.1mm", "8.8",
  {"1": "USB2_DP", "2": "USB2_DM", "3": "GND", "4": "HUB_DP1", "5": "HUB_DM1",
   "6": "HUB_DP2", "7": "HUB_DM2", "8": "HUB_DP3", "9": "HUB_DM3",
   "10": "HUB_DP4", "11": "HUB_DM4", "12": "GND", "13": "HUB_XIN",
   "14": "HUB_XOUT", "15": "GND", "16": "+3V3_SYS", "17": "GND", "18": "GND",
   "19": "GND", "20": "GND", "21": "GND", "22": "GND", "23": "GND",
   "24": "GND", "25": "GND", "26": "GND", "27": "GND", "28": "GND",
   "29": "GND", "30": "GND", "31": "+3V3_SYS", "32": "GND", "33": "GND",
   "34": "GND", "35": "GND", "36": "GND", "37": "GND"},
  manufacturer="Microchip", description="USB 2.0 4-port hub")
q("Y_HUB", "ABM8-24.000MHZ-B2-T", "Crystal:Crystal_SMD_Abracon_ABM8G-4Pin_3.2x2.5mm",
  "8.8", {"1": "HUB_XIN", "2": "GND", "3": "HUB_XOUT", "4": "GND"},
  manufacturer="Abracon")
q("J_XUSB", "SM04B-GHS-TB", "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
  "8.8", {"1": "+5V_USB", "2": "HUB_DM4", "3": "HUB_DP4", "4": "GND"},
  manufacturer="JST")
q("D_XUSB", "TPD2EUSB30DRTR", "Package_TO_SOT_SMD:SOT-23-3", "8.8",
  {"1": "HUB_DP4", "2": "HUB_DM4", "3": GND}, manufacturer="TI")
rc("R_HUB1", "1k5", "HUB_DP1", "+3V3_SYS", "8.8")
rc("R_HUB2", "1k5", "HUB_DM1", "+3V3_SYS", "8.8")

# ----------------------------------------------------------------------------
# 8.9 Wireless
# ----------------------------------------------------------------------------
q("J_LTE", "TE 2199230-4", "Acadia:M2_B_Key_Socket", "8.9",
  {"1": "+3V3_SYS", "2": "+3V3_SYS", "3": "GND", "4": "USB_DM", "5": "USB_DP",
   "6": "GND", "7": "LTE_RESET", "8": "LTE_WDIS", "9": "GND", "10": "+3V3_SYS",
   "11": "+3V3_SYS", "12": "GND", "13": "SIM_CLK", "14": "SIM_DATA",
   "15": "SIM_RST", "16": "SIM_VCC", "17": "GND", "18": "LTE_LED"},
  manufacturer="TE", description="M.2 B-key LTE socket", x=135.0, y=55.0,
  rot=90, anchor="socket")
q("U_LTE", "Quectel EM05-G", "Acadia:M2_LTE_Module", "8.9",
  {"1": "+3V3_SYS", "2": "GND", "3": "USB_DP", "4": "USB_DM", "5": "LTE_LED"},
  manufacturer="Quectel", variant="FULL", description="LTE Cat-4 module")
q("J_SIM", "Molex 1040310811", "Connector_Card:nanoSIM_Hinged_CUI_NSIM-2-C", "8.9",
  {"1": "SIM_VCC", "2": "SIM_RST", "3": "SIM_CLK", "5": "SIM_DATA",
   "6": "GND", "7": "SIM_DET"}, manufacturer="Molex", x=140.0, y=110.0,
  anchor="edge_top")
q("D_SIM", "TPD4E1U06DBVR", "Package_TO_SOT_SMD:SOT-23-6", "8.9",
  {"1": "SIM_VCC", "2": "SIM_RST", "3": "SIM_CLK", "4": "SIM_DATA", "5": "GND",
   "6": "GND"}, manufacturer="TI")
q("U_ZB", "Raytac MDBT50Q-U1MV2", "Acadia:nRF52840_Module", "8.9",
  {"1": "+3V3_SYS", "2": "GND", "3": "HUB_DP3", "4": "HUB_DM3", "5": "ZB_RESET",
   "6": "ZB_SWDIO", "7": "ZB_SWCLK"}, manufacturer="Raytac",
  description="802.15.4 / BLE module", x=124.0, y=31.0)
q("J_ZBSWD", "TC2030-IDC-NL", "Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical",
  "8.9", {"1": "+3V3_SYS", "2": "ZB_SWDIO", "3": "GND", "4": "ZB_SWCLK",
          "5": "GND", "6": "ZB_RESET"}, manufacturer="Tag-Connect", x=150.0, y=36.0)
q("Q_LTE1", "2N7002", "Package_TO_SOT_SMD:SOT-23", "8.9",
  {"1": "LTE_RESET", "2": "GND", "3": "LTE_RESET_N"}, manufacturer="Nexperia")
q("Q_LTE2", "2N7002", "Package_TO_SOT_SMD:SOT-23", "8.9",
  {"1": "LTE_WDIS", "2": "GND", "3": "LTE_WDIS_N"}, manufacturer="Nexperia")
q("Q_ZB", "2N7002", "Package_TO_SOT_SMD:SOT-23", "8.9",
  {"1": "ZB_RESET", "2": "GND", "3": "ZB_RESET_N"}, manufacturer="Nexperia")
rc("C_LTE1", "470uF", "+3V3_SYS", GND, "8.9", kind="C1206", rating="10V")
rc("C_LTE2", "10uF", "+3V3_SYS", GND, "8.9", kind="C1206", rating="10V")
rc("C_ZB", "10uF", "+3V3_SYS", GND, "8.9", kind="C1206", rating="10V")

# ----------------------------------------------------------------------------
# 8.10 Fieldbus
# ----------------------------------------------------------------------------
q("U_CAN", "MCP2515T-I/ML", "Package_DFN_QFN:QFN-20-1EP_4x4mm_P0.5mm_EP2.6x2.6mm",
  "8.10", {"1": "CAN_TXCAN", "2": "CAN_RXCAN", "3": "CAN_CLKOUT", "4": "CAN_INT",
           "5": "SPI0_CE0", "6": "SPI0_MISO", "7": "SPI0_MOSI", "8": "SPI0_SCLK",
           "9": "+3V3_CM5", "10": "GND", "11": "CAN_RST", "12": "CAN_TX",
           "13": "CAN_RX", "14": "GND", "15": "CAN_INT", "16": "CAN_OSC1",
           "17": "CAN_OSC2", "18": "GND", "19": "+3V3_CM5", "20": "GND",
           "21": "GND"}, manufacturer="Microchip", description="Classic CAN controller")
q("Y_CAN", "ABM8-16.000MHZ-B2-T", "Crystal:Crystal_SMD_Abracon_ABM8G-4Pin_3.2x2.5mm",
  "8.10", {"1": "CAN_OSC1", "2": "GND", "3": "CAN_OSC2", "4": "GND"},
  manufacturer="Abracon")
q("U_XL1", "TXU0304QPWRQ1", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", "8.10",
  {"1": "SPI0_CE0", "2": "CAN_TX_3V3", "3": "CAN_STANDBY", "4": "SPI0_SCLK",
   "5": "CAN_CS_5V", "6": "CAN_TX_5V", "7": "CAN_STB_5V", "8": "CAN_SCLK_5V",
   "9": "GND", "10": "+5V_SYS", "11": "CAN_RX_5V", "12": "CAN_RX_3V3",
   "13": "GND", "14": "+3V3_CM5"}, manufacturer="TI")
q("U_ISO1", "ISOW7741DFMR", "Package_SO:Infineon_SOIC-20W_7.6x12.8mm_P1.27mm", "8.10",
  {"1": "+5V_SYS", "2": "GND", "3": "CAN_CS_5V", "4": "CAN_TX_5V", "5": "CAN_STB_5V",
   "6": "CAN_SCLK_5V", "7": "GND", "8": "CAN_RX_5V", "9": "GND", "10": "GND",
   "11": GIC, "12": GIC, "13": "CAN_CS_ISO", "14": "CAN_TX_ISO", "15": "CAN_STB_ISO",
   "16": "CAN_SCLK_ISO", "17": GIC, "18": "CAN_RX_ISO", "19": GIC, "20": GIC},
  manufacturer="TI", description="CAN digital isolator + DC/DC")
q("U_CANX", "TCAN1044VDRBRQ1", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "8.10",
  {"1": "CAN_TX_ISO", "2": GIC, "3": "+5V_ISO_CAN", "4": "CAN_RX_ISO",
   "5": "CAN_STB_ISO", "6": "CAN_H", "7": "CAN_L", "8": GIC},
  manufacturer="TI", description="Isolated CAN transceiver")
q("D_CAN", "PESD2CAN", "Package_TO_SOT_SMD:SOT-23", "8.10",
  {"1": "CAN_H", "2": "CAN_L", "3": GIC}, manufacturer="NXP")
q("J_CAN", "MC 1,5/4-G-3,5",
  "Connector_Phoenix_MC:PhoenixContact_MC_1,5_4-G-3.5_1x04_P3.50mm_Horizontal",
  "8.10", {"1": "CAN_H", "2": "CAN_L", "3": "CAN_SHLD", "4": GIC},
  manufacturer="Phoenix Contact", x=39.6, y=110.0, anchor="edge_top")
q("U_XL2", "TXU0304QPWRQ1", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", "8.10",
  {"1": "SER_TXD", "2": "SER_MODE", "3": "SER_DE", "4": "SER_RXD",
   "5": "SER_TXD_5V", "6": "SER_MODE_5V", "7": "SER_DE_5V", "8": "SER_RXD_5V",
   "9": "GND", "10": "+5V_SYS", "11": "SER_RXD_5V", "12": "SER_RXD_3V3",
   "13": "GND", "14": "+3V3_CM5"}, manufacturer="TI")
q("U_ISO2", "ISOW7741DFMR", "Package_SO:Infineon_SOIC-20W_7.6x12.8mm_P1.27mm", "8.10",
  {"1": "+5V_SYS", "2": "GND", "3": "SER_TXD_5V", "4": "SER_MODE_5V",
   "5": "SER_DE_5V", "6": "SER_RXD_5V", "7": "GND", "8": "SER_RXD_3V3",
   "9": "GND", "10": "GND", "11": GIS, "12": GIS, "13": "SER_TXD_ISO",
   "14": "SER_MODE_ISO", "15": "SER_DE_ISO", "16": "SER_RXD_ISO", "17": GIS,
   "18": "SER_RXD_3V3_ISO", "19": GIS, "20": GIS}, manufacturer="TI")
q("U_SERX", "LTC2870IFE#PBF", "Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm", "8.10",
  {"1": "SER_TXD_ISO", "2": "SER_RXD_ISO", "3": "SER_DE_ISO", "4": "SER_MODE_ISO",
   "5": "+5V_ISO_SER", "6": GIS, "7": "SER_A_TXD", "8": "SER_B_RXD",
   "9": "SER_TERM", "10": "SER_SLOW", "11": GIS, "12": "+5V_ISO_SER",
   "13": GIS, "14": "+5V_ISO_SER", "15": GIS, "16": "SER_RXD_3V3_ISO",
   "17": "SER_DE_ISO", "18": "SER_MODE_ISO", "19": "+5V_ISO_SER", "20": GIS,
   "21": "SER_A_TXD", "22": "SER_B_RXD", "23": GIS, "24": "+5V_ISO_SER",
   "25": GIS, "26": GIS, "27": GIS, "28": GIS}, manufacturer="ADI")
q("D_SER", "PESD15VS2UT", "Package_TO_SOT_SMD:SOT-23", "8.10",
  {"1": "SER_A_TXD", "2": "SER_B_RXD", "3": GIS}, manufacturer="Nexperia")
q("J_SER", "MC 1,5/4-G-3,5",
  "Connector_Phoenix_MC:PhoenixContact_MC_1,5_4-G-3.5_1x04_P3.50mm_Horizontal",
  "8.10", {"1": "SER_A_TXD", "2": "SER_B_RXD", "3": "SER_SHLD", "4": GIS},
  manufacturer="Phoenix Contact", x=11.4, y=110.0, anchor="edge_top")
q("SW_TSER", "TDA02H0SK1", "Button_Switch_SMD:SW_DIP_SPSTx02_Slide_9.78x7.26mm_W8.61mm_P2.54mm",
  "8.10", {"1": "SER_TERM", "2": "SER_SLOW", "3": "+5V_ISO_SER", "4": "+5V_ISO_SER"},
  manufacturer="C&K", x=25.0, y=110.0, anchor="edge_top")
q("SW_TCAN", "TDA02H0SK1", "Button_Switch_SMD:SW_DIP_SPSTx02_Slide_9.78x7.26mm_W8.61mm_P2.54mm",
  "8.10", {"1": "CAN_TERM", "2": "NC_CAN2", "3": "+5V_ISO_CAN", "4": "+5V_ISO_CAN"},
  manufacturer="C&K", x=53.2, y=110.0, anchor="edge_top")
for i, (n1, n2) in enumerate((("CAN_H", "CAN_H_CT"), ("CAN_L", "CAN_L_CT")), 1):
    rc(f"R_TCAN{i}", "60R4", n1, n2, "8.10")
rc("C_TCAN", "4n7", "CAN_H_CT", "CAN_L_CT", "8.10")
rc("C_SER1", "1nF", "SER_SHLD", FE, "8.10", kind="C1206", rating="2kV")
rc("R_SER1", "1M", "SER_SHLD", FE, "8.10", kind="C1206", rating="200V")
rc("C_CAN1", "1nF", "CAN_SHLD", FE, "8.10", kind="C1206", rating="2kV")
rc("R_CAN1", "1M", "CAN_SHLD", FE, "8.10", kind="C1206", rating="200V")
for ref, n1, n2 in (("FB_ISO1", "+5V_ISO_SER", "+5V_ISO_SER_F"),
                    ("FB_ISO2", "GND_ISO_SER", "GISO_SER_F"),
                    ("FB_ISO3", "+5V_ISO_CAN", "+5V_ISO_CAN_F"),
                    ("FB_ISO4", "GND_ISO_CAN", "GISO_CAN_F")):
    q(ref, "BLM18KG601SN1D", "Inductor_SMD:L_0603_1608Metric", "8.10",
      {"1": n1, "2": n2}, manufacturer="Murata")
for n in ("LED_SER", "LED_CAN"):
    q(n, "150060YS75000", "LED_SMD:LED_0603_1608Metric", "8.10",
      {"1": n, "2": GND}, manufacturer="Würth")

# ----------------------------------------------------------------------------
# 8.11 Field I/O
# ----------------------------------------------------------------------------
for i in range(1, 5):
    q(f"U_DI{i}", "ISO1212DBQR", "Package_SO:SSOP-16_4.4x5.2mm_P0.65mm", "8.11",
      {"1": f"DI{i*2-1}_IN", "2": f"DI{i*2}_IN", "3": COMA if i <= 2 else COMB,
       "4": GND, "5": f"DI{i*2-1}", "6": f"DI{i*2}", "7": GND, "8": "+3V3_AON",
       "9": GND, "10": f"DI{i*2-1}_IN", "11": f"DI{i*2}_IN", "12": COMA if i <= 2 else COMB,
       "13": GND, "14": GND, "15": "+3V3_AON", "16": GND},
      manufacturer="TI", description="Dual isolated 24 V DI")
q("U_DILED", "SN74LVC244APWR", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", "8.11",
  {"1": "DI1", "2": "DI2", "3": "DI3", "4": "DI4", "5": "DI5", "6": "DI6",
   "7": "DI7", "8": "DI8", "9": "GND", "10": "GND", "11": "LED_DI8", "12": "LED_DI7",
   "13": "LED_DI6", "14": "LED_DI5", "15": "LED_DI4", "16": "LED_DI3",
   "17": "LED_DI2", "18": "LED_DI1", "19": "+3V3_AON", "20": "+3V3_AON"},
  manufacturer="TI")
q("U_RLYD", "TPL7407LPWR", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "8.11",
  {"1": "RLY1_DRV", "2": "RLY2_DRV", "3": "RLY3_DRV", "4": "RLY4_DRV",
   "5": "RLY1_C", "6": "RLY2_C", "7": "RLY3_C", "8": "RLY4_C", "9": "GND",
   "10": "RLY1_C", "11": "RLY2_C", "12": "RLY3_C", "13": "RLY4_C",
   "14": "+5V_FIELD", "15": "+5V_FIELD", "16": "GND"}, manufacturer="TI")
for i in range(1, 5):
    q(f"K{i}", "G6D-1A-ASI DC5", "Acadia:Relay_G6D", "8.11",
      {"1": f"RLY{i}_C", "2": "+5V_FIELD", "3": "GND", "4": f"R{i}_NO",
       "5": f"R{i}_COM"}, manufacturer="Omron", description="5 V relay",
      x=(101.0 + (i - 1) * 8.0), y=93.0)
    rc(f"R_RLY{i}", "100k", f"RLY{i}_DRV", GND, "8.11")
    q(f"LED_R{i}", "150060YS75000", "LED_SMD:LED_0603_1608Metric", "8.11",
      {"1": f"LED_R{i}", "2": GND}, manufacturer="Würth")
for i in range(1, 9):
    q(f"LED_DI{i}", "150060GS75000", "LED_SMD:LED_0603_1608Metric", "8.11",
      {"1": f"LED_DI{i}", "2": GND}, manufacturer="Würth")
q("J_DI", "MC 1,5/10-G-3,5",
  "Connector_Phoenix_MC:PhoenixContact_MC_1,5_10-G-3.5_1x10_P3.50mm_Horizontal",
  "8.11", {**{str(i): f"DI{i}_IN" for i in range(1, 5)}, "5": COMA,
           **{str(i): f"DI{i}_IN" for i in range(5, 9)}, "10": COMB},
  manufacturer="Phoenix Contact", x=78.3, y=110.0, anchor="edge_top")
q("J_RLY", "MC 1,5/8-G-3,81",
  "Connector_Phoenix_MC:PhoenixContact_MC_1,5_8-G-3.81_1x08_P3.81mm_Horizontal",
  "8.11", {"1": "R1_NO", "2": "R1_COM", "3": "R2_NO", "4": "R2_COM",
           "5": "R3_NO", "6": "R3_COM", "7": "R4_NO", "8": "R4_COM"},
  manufacturer="Phoenix Contact", x=114.65, y=110.0, anchor="edge_top")

# ----------------------------------------------------------------------------
# 8.12 Analog I/O
# ----------------------------------------------------------------------------
q("U_ADC", "ADS8688IDBT", "Package_SO:TSSOP-38_4.4x9.7mm_P0.5mm", "8.12",
  {"1": "AVDD_5V", "2": "AGND", "3": "AI1", "4": "AI2", "5": "AI3", "6": "AI4",
   "7": "AI5", "8": "AI6", "9": "AI7", "10": "AI8", "11": "AGND", "12": "AVDD_5V",
   "13": "ADC_SCLK", "14": "ADC_MISO", "15": "ADC_MOSI", "16": "ADC_CS_N",
   "17": "ADC_RST_PD_N", "18": "AGND", "19": "AVDD_5V", "20": "AGND",
   "21": "AGND", "22": "AVDD_5V", "23": "AGND", "24": "ADC_REF", "25": "AGND",
   "26": "AVDD_5V", "27": "AGND", "28": "AVDD_5V", "29": "AGND", "30": "AVDD_5V",
   "31": "AGND", "32": "AVDD_5V", "33": "AGND", "34": "AVDD_5V", "35": "AGND",
   "36": "AVDD_5V", "37": "AGND", "38": "AVDD_5V"}, manufacturer="TI",
  description="8-channel 16-bit ADC", x=140.0, y=25.0)
for i in range(1, 5):
    rc(f"R_AI{i}", "1k", f"AI{i}", f"AI{i}_F", "8.12")
    q(f"Q_AI{i}", "DMN2041L-7", "Package_TO_SOT_SMD:SOT-23", "8.12",
      {"1": f"AI{i}_MA", "2": f"AI{i}_SH", "3": f"AI{i}_F"}, manufacturer="Diodes")
    rc(f"R_SH{i}", "249R", f"AI{i}_F", f"AI{i}_SH", "8.12", rating="0.1% 25ppm")
    q(f"D_AI{i}", "PESD12VS1UB", "Package_TO_SOT_SMD:SOT-23", "8.12",
      {"1": f"AI{i}_F", "2": AGND}, manufacturer="Nexperia")
q("U_DAC", "MCP4728-E/UN", "Package_SO:MSOP-10_3x3mm_P0.5mm", "8.12",
  {"1": "+3V3_AON", "2": "EC_SDA", "3": "EC_SCL", "4": "GND", "5": "AO1_DAC",
   "6": "AO2_DAC", "7": "GND", "8": "+3V3_AON", "9": "AO3_DAC", "10": "AO4_DAC"},
  manufacturer="Microchip", description="4-ch 12-bit DAC")
q("U_AOAMP", "OPA2192IDR", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "8.12",
  {"1": "AO1_DAC", "2": "AO1_FB", "3": "AO1", "4": "+15V_AO", "5": "AO2_FB",
   "6": "AO2_DAC", "7": "AO2", "8": "GND"}, manufacturer="TI")
rc("R_AO1A", "40k2", "AO1", "AO1_FB", "8.12", rating="0.1%")
rc("R_AO1B", "10k2", "AO1_FB", GND, "8.12", rating="0.1%")
rc("R_AO2A", "40k2", "AO2", "AO2_FB", "8.12", rating="0.1%")
rc("R_AO2B", "10k2", "AO2_FB", GND, "8.12", rating="0.1%")
for i in (1, 2):
    rc(f"R_AOUT{i}", "47R", f"AO{i}", f"AO{i}_J", "8.12")
    q(f"D_AO{i}", "PESD12VS1UB", "Package_TO_SOT_SMD:SOT-23", "8.12",
      {"1": f"AO{i}_J", "2": AGND}, manufacturer="Nexperia")
q("U_OW", "DS2484R+T", "Package_TO_SOT_SMD:SOT-23-6", "8.12",
  {"1": "EC_SDA", "2": "EC_SCL", "3": "+3V3_AON", "4": "GND", "5": "OW_DQ",
   "6": "OW_3V3"}, manufacturer="ADI")
q("D_OW", "TPD1E10B06DPYR", "Acadia:DFN1006-2", "8.12",
  {"1": "OW_DQ", "2": AGND}, manufacturer="TI")
q("J_ANA", "MC 1,5/12-G-3,5",
  "Connector_Phoenix_MC:PhoenixContact_MC_1,5_12-G-3.5_1x12_P3.50mm_Horizontal",
  "8.12", {"1": "AI1", "2": "AI2", "3": "AGND", "4": "AI3", "5": "AI4",
           "6": "AGND", "7": "AO1_J", "8": "AO2_J", "9": "AGND", "10": "OW_DQ",
           "11": "OW_3V3", "12": "OW_GND"}, manufacturer="Phoenix Contact",
  x=154.8, y=0.0, anchor="edge_bottom")
rc("C_ADC1", "10uF", "AVDD_5V", AGND, "8.12", kind="C1206", rating="10V")
rc("C_ADC2", "100nF", "AVDD_5V", AGND, "8.12")
rc("C_ADC3", "100nF", "ADC_REF", AGND, "8.12")
rc("R_AGND", "0R", "AGND", GND, "8.12")

# ----------------------------------------------------------------------------
# 8.13 System
# ----------------------------------------------------------------------------
q("U_TPM", "SLB9672VU20FW1610XTMA1", "Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.6x3.6mm",
  "8.13", {"1": "+3V3_CM5", "2": "SPI0_CE1", "3": "SPI0_SCLK", "4": "SPI0_MOSI",
           "5": "SPI0_MISO", "6": "TPM_RST", "7": "TPM_PIRQ", "8": "GND",
           "9": "GND", "10": "GND", "11": "GND", "12": "GND", "13": "GND",
           "14": "GND", "15": "GND", "16": "GND", "17": "GND", "18": "GND",
           "19": "GND", "20": "GND", "21": "GND", "22": "GND", "23": "GND",
           "24": "GND", "25": "GND", "26": "GND", "27": "GND", "28": "GND",
           "29": "GND", "30": "GND", "31": "GND", "32": "+3V3_CM5", "33": "GND"},
  manufacturer="Infineon", variant="FULL", description="SPI TPM 2.0")
q("Q_TPM", "2N7002", "Package_TO_SOT_SMD:SOT-23", "8.13",
  {"1": "TPM_RST", "2": "GND", "3": "TPM_RST_N"}, manufacturer="Nexperia",
  variant="FULL")
rc("R_TPM", "10k", "TPM_PIRQ", "+3V3_CM5", "8.13")
q("U_AMP", "MAX98357AETE+T", "Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm",
  "8.13", {"1": "+5V_USB", "2": "I2S_BCLK", "3": "I2S_LRCLK", "4": "I2S_DOUT",
           "5": "SPK_P", "6": "SPK_N", "7": "GND", "8": "GND", "9": "GND",
           "10": "GND", "11": "GND", "12": "GND", "13": "GND", "14": "GND",
           "15": "GND", "16": "GND", "17": "GND"}, manufacturer="ADI",
  variant="FULL", description="I2S mono class-D amp")
q("J_SPK", "S2B-PH-SM4-TB", "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
  "8.13", {"1": "SPK_P", "2": "SPK_N"}, manufacturer="JST", variant="FULL")
q("MK1", "ICS-43434", "Acadia:MEMS_Mic_LGA", "8.13",
  {"1": "+3V3_CM5", "2": "GND", "3": "I2S_BCLK", "4": "I2S_LRCLK", "5": "I2S_DIN",
   "6": "GND"}, manufacturer="TDK InvenSense", variant="FULL",
  description="I2S MEMS microphone (EOL)")
q("J_FAN", "BM04B-SRSS-TB", "Connector_JST:JST_SH_BM04B-SRSS-TB_1x04-1MP_P1.00mm_Vertical",
  "8.13", {"1": "GND", "2": "+5V_FAN", "3": "FAN_TACH", "4": "FAN_PWM_OD"},
  manufacturer="JST", x=117.5, y=64.0)
q("J_DPWR", "PinHeader_1x02", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
  "8.13", {"1": "+5V_USB", "2": "GND"}, manufacturer="Würth", x=90.0, y=12.0)
q("BT1", "Keystone 3034", "Battery:BatteryHolder_Keystone_3034_1x20mm", "8.13",
  {"1": "VBAT_RTC", "2": "GND"}, manufacturer="Keystone", x=24.0, y=48.0,
  side="bottom", description="CR2032 RTC backup")
rc("R_H1", "1M", "FE", GND, "8.13", kind="C1206", rating="200V")
rc("C_H1", "10nF", "FE", GND, "8.13", kind="C1206", rating="2kV")
rc("R_I2SDIN", "100k", "I2S_DIN", GND, "8.13")
rc("C_VBAT", "100nF", "VBAT_RTC", GND, "8.13")
q("H1", "MountingHole_FE", "Acadia:MountingHole_FE", "8.13",
  {"1": "FE"}, manufacturer="—", description="FE mounting hole H1", x=42.0, y=37.0)
q("H2", "MountingHole_FE", "Acadia:MountingHole_FE", "8.13",
  {"1": "FE"}, manufacturer="—", description="FE mounting hole H2", x=119.0, y=37.0)

# Test points (one per rail, section 15).  Pad 1 = net.
for i, net in enumerate(("VIN_RAW", "VIN_SYS", "+5V_SYS", "+5V_USB", "+3V3_AON",
                         "+3V3_SYS", "+3V3_M2", "+3V3_CM5", "GPIO_VREF",
                         "+5V_FIELD", "+5V_FAN", "+15V_AO", "+5V_ISO_SER",
                         "+5V_ISO_CAN", "AVDD_5V", "VBAT_RTC", "PG_5V",
                         "EC_5V_OFF", "POE_PRESENT", "EC_CM5_OFF", "GLOBAL_EN",
                         "PWR_BUT", "nRPIBOOT", "EEPROM_nWP", "EC_RUN",
                         "EC_WDI", "EC_QSPI_SS", "EC_SWDIO", "EC_SWCLK",
                         "PICO_UART_TX", "PICO_UART_RX", "SER_TXD", "SER_RXD",
                         "SER_MODE", "SER_DE", "CAN_TX", "CAN_RX", "ISO_FLT_N",
                         "I2C1_SDA", "I2C1_SCL", "EC_SDA", "EC_SCL",
                         "CM5_DBG_TX", "CM5_DBG_RX", "USB_SEL", "EFUSE_FLT_N",
                         "TPM_PIRQ"), 1):
    q(f"TP_{net.replace('+','P').replace('/','_')}", "TestPoint",
      "TestPoint:TestPoint_Pad_D1.0mm", "8.13", {"1": net},
      manufacturer="—", description=f"Test point {net}")

# Mounting / standoffs on GND (mechanical)
for ref, x, y in (("MH_CM5_1", 63.5, 45.5), ("MH_CM5_2", 111.5, 45.5),
                  ("MH_CM5_3", 63.5, 78.5), ("MH_CM5_4", 111.5, 78.5),
                  ("MH_M2_2230", 162.0, 49.0), ("MH_M2_2242", 162.0, 61.0),
                  ("MH_M2_2280", 162.0, 99.0), ("MH_LTE_3042", 135.0, 86.0)):
    q(ref, "MountingHole", "Acadia:MountingHole_GND", "8.13", {"1": "GND"},
      manufacturer="—", description="Module standoff", x=x, y=y)

# ----------------------------------------------------------------------------
# helpers used by generators
# ----------------------------------------------------------------------------
def by_sheet(code):
    return [p for p in PARTS if p["sheet"] == code]


def net_pins():
    """Return {net: [(ref, pad), ...]} from the intent."""
    out = {}
    for p in PARTS:
        for pad, net in p["pads"].items():
            out.setdefault(net, []).append((p["ref"], str(pad)))
    return out


def all_nets():
    return sorted(net_pins())


def part_by_ref(ref):
    for p in PARTS:
        if p["ref"] == ref or p["alias"] == ref:
            return p
    raise KeyError(ref)
