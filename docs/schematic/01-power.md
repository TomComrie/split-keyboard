# Power module

> The generated schematic `pcb/power/power.kicad_sch` (from `tools/schgen/build.py`) is the source of truth for connections and values. This page explains the design choices behind it.

Shared by both halves. Plugs into the main board through J_PWR (1.27 mm 2x17 header, pinout in [../architecture.md](../architecture.md)). Sits at the back edge so USB-C and the power switch reach the case wall.

Values marked **verify** depend on constants in the current datasheet revision; check them before ordering.

## 0. Board connector

| Ref | Part | Notes |
|---|---|---|
| J_PWR | Generic 1.27 mm 2x17 male pin header, through-hole (symbol `Connector_Generic:Conn_02x17_Odd_Even`, footprint `Connector_PinHeader_1.27mm:PinHeader_2x17_P1.27mm_Vertical`) | Mates with a 1.27 mm 2x17 female socket on the main board. Pin 34 removed for keying. Pinout per `architecture.md` |
| H1-H2 | M2 mounting holes, 2.2 mm, plated | Either side of J_PWR, into standoffs on the main board, so the screws carry the load |
| TP1-TP5 | Test points | `VBUS`, `VSYS`, `+BATT`, `+3V3`, `VLED`, labelled on silkscreen |

## 1. USB-C connector, fuse, ESD

| Ref | Part | Footprint | Notes |
|---|---|---|---|
| J1 | GCT USB4105-GF-A USB-C receptacle (symbol `Connector:USB_C_Receptacle_USB2.0_16P`) | `Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` | Through-hole shell legs for strain relief. Board edge |
| F1 | PTC resettable fuse, 3 A hold, 6 V+ | 1812 | Between J1 VBUS and the `VBUS` net |
| U1 | USBLC6-2SC6 | SOT-23-6 | As close to J1 as possible |
| R1, R2 | 5.1 kΩ 1% | 0402 or 0603 | CC1 to GND, CC2 to GND. One resistor each; never shared |
| R3, R4 | 10 kΩ | 0603 | Series from CC1 / CC2 to `CC1_SENSE` / `CC2_SENSE` (ADC protection) |
| C1, C2 | 10 nF | 0603 | `CC1_SENSE` / `CC2_SENSE` to GND (ADC filter) |
| C3 | 1 µF | 0603 | `VBUS` to GND near J1. Keep total VBUS capacitance at attach under 10 µF |

Connections:

- J1 VBUS pins (all) → F1 → `VBUS`.
- J1 GND pins and shield → GND.
- J1 D+ (both A6/B6) → U1 I/O1 → hub upstream D+; J1 D- (A7/B7) → U1 I/O2 → hub upstream D- (section 7). Join the two D+ pins and the two D- pins at the connector. Route all USB pairs as 90 Ω differential pairs on every board and keep them short.
- `VBUS` → ferrite bead FB2 → `VBUS_SENSE` (to J_PWR). This feeds the nRF52840's internal USB regulator, which draws a few mA, so it must not go through a resistor.
- U1 VBUS pin → `VBUS`, U1 GND → GND.
- J1 CC1 → R1 to GND, and R3 → `CC1_SENSE`. Same for CC2 with R2, R4.
- SBU1/SBU2: no connect.

CC sense (read in firmware): voltage across the 5.1 kΩ shows what the port offers. About 0.25-0.61 V = default USB power, 0.70-1.16 V = 1.5 A, 1.31-2.04 V = 3 A.

## 2. Charger (BQ24074, power path)

| Ref | Part | Value | Notes |
|---|---|---|---|
| U2 | BQ24074RGTR | VQFN-16 3x3 | Thermal pad to GND with vias |
| C4 | Capacitor | 1 µF 25 V | IN to GND |
| C5 | Capacitor | 10 µF 10 V | OUT to GND |
| C6 | Capacitor | 10 µF 10 V | BAT to GND |
| R5 | RISET | 887 Ω 1% | ICHG = KISET / RISET, KISET = 890 A·Ω → about 1.0 A. **verify** |
| R6 | RILIM | 1.1 kΩ 1% | IIN(max) = KILIM / RILIM. Datasheet example uses KILIM = 1550 A·Ω → about 1.4 A. Minimum allowed 1.1 kΩ. **verify** |
| R7 | RTMR | 75 kΩ | Safety timer ≈ RTMR × 10 × KTMR / 3600 with KTMR = 48 → about 10 h, long enough for a 5 Ah cell at 1 A. **verify** KTMR and the allowed range |
| R8, R9 | 10 kΩ | | Pull-ups from CHG and PGOOD to +3V3 |

Pin connections:

| Pin | Connect to |
|---|---|
| IN | `VBUS` |
| OUT | `VSYS` |
| BAT | `+BATT` |
| ISET | R5 to GND |
| ILIM | R6 to GND |
| TMR | R7 to GND |
| ITERM | No connect (default termination current) |
| TS | Battery NTC (J2 pin 2). The NTC's other end is GND |
| EN2 | `CHG_FAST` (100k pull-down; driven by the main-board expander) |
| EN1 | CHG_EN1: 100k pull-up to VBUS, pulled low by Q5 when CHG_FAST is high. Default EN2 = 0, EN1 = 1 is the 500 mA USB limit; firmware sets CHG_FAST after reading the CC sense to select the ILIM resistor limit |
| CE | GND (charging always enabled) |
| CHG | `CHG_STAT` (open drain, R8 pull-up) |
| PGOOD | `PGOOD` (open drain, R9 pull-up) |
| VSS, thermal pad | GND |

Charge current is set to 1 A rather than the 1.5 A maximum: at 5 V in and 3.7 V battery, 1.5 A would dissipate about 2 W in a 3x3 mm package and the chip would throttle anyway. A 5000 mAh cell takes roughly 5-6 hours.

## 3. Battery connector and thermistor

| Ref | Part | Footprint | Notes |
|---|---|---|---|
| J2 | Molex Micro-Fit 3.0, 3-circuit single-row, right-angle header | Per chosen part | Pin 1 `BATT_RAW`, pin 2 NTC, pin 3 GND. Positive latch, about 5 A per contact, easy to crimp |
| TH1 | 10 kΩ NTC, B = 3435 (103AT type) | On the cell, wired to J2 | Taped to the battery pouch |
| Q1 | Low-resistance P-MOSFET, 30 mΩ or less at Vgs = -2.5 V (e.g. Si2333CDS, SOT-23) | | Reverse-polarity protection: drain `BATT_RAW`, source `+BATT`, gate to GND through 10 kΩ. **verify** Rds(on) at low gate voltage |

Q1 conducts in both directions once on, so charging still works. If the battery is plugged in backwards, its gate is at the wrong polarity and it stays off, protecting everything downstream. Silkscreen the polarity next to J2 anyway: hobby LiPo leads are not standardised.

If the cell has no thermistor, fit a 10 kΩ resistor from TS to GND instead (charging works, but without temperature protection).

## 4. Fuel gauge (MAX17048)

| Ref | Part | Notes |
|---|---|---|
| U3 | MAX17048G+T10 (TDFN-8 2x2) | Powered straight from the cell |
| C7 | 1 µF | VDD to GND |

| Pin | Connect to |
|---|---|
| VDD, CELL | `+BATT` |
| GND, exposed pad | GND |
| SDA, SCL | `I2C_SDA`, `I2C_SCL` |
| ALRT | `FG_ALRT` (open drain; pull-up on the MCU sheet) |
| QSTRT | GND |
| CTG | GND |

## 5. 3.3 V regulator and power switch

| Ref | Part | Footprint | Notes |
|---|---|---|---|
| U4 | AP2112K-3.3 (symbol `Regulator_Linear:AP2112K-3.3`) | SOT-23-5 | 600 mA, low dropout |
| C8 | 10 µF | 0805 | VIN to GND |
| C9 | 10 µF | 0805 | VOUT to GND |
| SW1 | SPDT slide switch (e.g. MSK12C02 type) | SMD | Back edge, next to J1 |

| Pin | Connect to |
|---|---|
| U4 VIN | `VSYS` |
| U4 VOUT | `+3V3` |
| U4 EN | SW1 common |
| SW1 throw A (ON) | `VSYS` |
| SW1 throw B (OFF) | GND |

The switch only carries the enable signal, so any small slide switch works.

## 6. LED rail

| Ref | Part | Footprint | Notes |
|---|---|---|---|
| D1 | SS54 Schottky, 5 A 40 V | SMC | `VBUS` (anode) → `VLED_SRC` (cathode) |
| Q2 | AO3401A P-MOSFET | SOT-23 | Load share: drain `+BATT`, source `VLED_SRC`, gate → `VBUS` |
| R10 | 100 kΩ | 0603 | Q2 gate to GND (turns Q2 on when VBUS is absent) |
| Q3 | AO3401A P-MOSFET | SOT-23 | LED switch: source `VLED_SRC`, drain `VLED` |
| R11 | 100 kΩ | 0603 | Q3 gate to `VLED_SRC` (default off) |
| C10 | 10 nF | 0603 | Q3 gate to source. Slows turn-on to limit inrush into C11 |
| Q4 | 2N7002 N-MOSFET | SOT-23 | Gate `LED_EN`, drain → Q3 gate, source GND |
| R12 | 100 kΩ | 0603 | `LED_EN` to GND (off while the MCU boots) |
| C11 | 100 µF 10 V | 1210 or electrolytic | `VLED` to GND |

How it behaves:

- USB present: Q2's gate sits at 5 V, so Q2 is off and the battery is isolated. The LEDs run from VBUS through D1 at about 4.65 V.
- USB absent: R10 pulls Q2's gate low, so Q2 conducts and the LEDs run straight from the cell (3.0-4.2 V).
- `LED_EN` low (default): Q3 is off and the LEDs draw nothing. That saves the ~35 mA they draw when dark.

Route `VBUS` → D1 → Q3 → `VLED` with wide copper (1 mm or more, or pours). It carries up to about 2 A.

## 7. USB hub, passthrough port and audio link

The host USB data lines go to a hub instead of straight to the core. The hub is powered from `VBUS`, so it only runs when plugged in.

| Ref | Part | Footprint | Notes |
|---|---|---|---|
| U5 | FE1.1s USB 2.0 4-port hub | SSOP-28 | Hand-solderable. Bus-powered (BUSJ low). VDD5 from VBUS (10 µF + 100 nF); its internal 3.3 V output VD33F decoupled with 10 µF + 100 nF; REXT 2.7 kΩ 1% to GND; XRSTJ 10 kΩ to VD33F + 100 nF; VBUSM from a 10k/20k divider on VBUS; OVCJ from the passthrough fault line. Pin functions from the datasheet (Rev 1.0); confirm against the current revision, whose SSOP-28 marks pins 12, 13 and 28 as NC |
| Y1 | 12 MHz crystal + 2 x 20 pF | 3225 | Check the load capacitance of the chosen crystal |
| U6 | TPS25810 USB-C source (DFP) controller with integrated power switch | WQFN-20 | Passthrough port. Presents Rp on CC, turns VBUS on only after a device (Rd) is detected, limits current, and blocks back-feed. IN1, IN2, AUX and EN all from VBUS; CHG low = default USB current (CHG high + CHG_HI low = 1.5 A); 100 kΩ 1% 100 ppm between REF and REF_RTN; 10 µF + 100 nF on the input, 6.8 µF on the output |
| J3 | GCT USB4105-GF-A USB-C receptacle | | Passthrough port, same part as the host port |
| U7 | USBLC6-2SC6 | SOT-23-6 | ESD on J3 data lines |
| C12 | Bulk capacitor per the TPS25810 datasheet | | J3 VBUS |
| FB1 | Ferrite bead, 600 Ω at 100 MHz, 0603 | | `VBUS` → `VBUS_AUD` (supply for the audio module's USB codec) |

Connections:

| Hub pin group | Connect to |
|---|---|
| Upstream D+/D- | J1 data (after U1 ESD) |
| Port 1 D+/D- | `USB_DP`/`USB_DN` on J_PWR (to the core) |
| Port 2 D+/D- | J3 via U7 |
| Port 3 D+/D- | `AUD_DP`/`AUD_DN` on J_PWR (through the main board to the audio module) |
| Port 4 | Unused, per datasheet |
| Hub power | `VBUS` |
| Over-current input | U6 fault output (also to `PT_FAULT` on J_PWR) |

U6: power input = `VBUS`, output = J3 VBUS, CC1/CC2 to J3 CC pins, enabled from `VBUS` so it only runs when the keyboard is plugged in.

Everything (keyboard, passthrough device, audio) shares the single host USB-C cable. The passthrough is USB 2.0 high-speed data plus power; it can't carry USB 3 data or video.

Power budget on a 3 A host port: passthrough up to 1.5 A if advertised (0.5 A if set to default), audio about 0.15 A, charging up to 1.4 A, LEDs get the rest. Firmware lowers the LED cap when the passthrough port is in use or the host offers less.

## Checklist before moving on

- [ ] ERC passes with `PWR_FLAG` on `VBUS`, `+BATT` and `GND`.
- [ ] All values marked **verify** checked against the current datasheets.
- [ ] Footprints assigned for every part (Tools > Assign Footprints).
