# Hardware architecture

Each half is a main board plus plug-in modules. Expensive, wear-prone or likely-to-be-upgraded parts live on modules joined by keyed, latching connectors. Nothing is soldered between boards, so any module can be replaced, upgraded or reused in a later version.

Modules marked *shared* are identical on both halves, so one spare fits either side. Both halves carry the same power/USB module, so USB passthrough works on whichever half is plugged in. The audio module is fitted to one half (both main boards have its connector, so it can move).

## Boards

| Board | KiCad project | Shared | Contents |
|---|---|---|---|
| Main board, left | `pcb/main-left` | | Switch sockets, diodes, per-key LEDs and level shifter, 74HC595 column driver, TCA9555 expander, encoder, haptic driver + LRA, buzzer, Hall sensor, Qwiic port, module connectors |
| Main board, right | `pcb/main-right` | | As left, without the toggle connector |
| Core module | `pcb/core` | Yes | nRF52840 (E73), SWD header, reset button |
| Power/USB module | `pcb/power` | Yes | Host USB-C, ESD, fuse, CC sense, USB 2.0 hub, passthrough USB-C port with a source controller, BQ24074 charger, battery connector with reverse-polarity protection, fuel gauge, 3.3 V regulator, power switch, LED rail switching |
| Audio module | `pcb/audio` | Fitted to one half | USB audio (PCM2912A) and Bluetooth audio (Microchip BM83) sources, selector, headphone amp, mic bias; 3.5 mm TRRS headset jack and mini-XLR (TA4) headset socket |
| Fader module | `pcb/fader` | Yes | 2 x motorized fader, STM32G031 controller, TB6612FNG, 10 V boost, touch-sense ICs. Talks to the core over I2C |
| Display adapter | `pcb/display` | Yes | FPC sockets for the 2.4" panel and its touch flex, backlight driver |
| Toggle board | `pcb/toggles` | Left only | 4 sub-miniature toggles |
| Sensor breakouts | Off the shelf | Yes | Accelerometer (LIS3DH), temperature/humidity (SHT40), light + proximity (VCNL4040) on Qwiic/STEMMA QT boards, daisy-chained from the Qwiic port. Their chips are leadless and hard to hand-solder, so buying them on breakouts keeps them swappable |

## USB topology

```
Host USB-C ── power/USB module ── hub upstream
   (one cable)                     ├── port 1 ── core module (nRF52840 keyboard)
                                   ├── port 2 ── passthrough USB-C (source controller, current-limited)
                                   ├── port 3 ── audio module (USB sound card)
                                   └── port 4 ── spare
```

- Everything shares the single host USB-C cable.
- The hub is powered from VBUS, so it only runs when the half is plugged in and draws nothing on battery.
- The hub is USB 2.0 high-speed (480 Mbit/s): fine for a mouse dongle, a headset or a flash drive. USB 3 data and video can't pass through.

## Audio

```
USB (hub port 3) ── PCM2912A USB codec ──┐
                                         ├── selector ── headphone amp ──┬── 3.5 mm TRRS (CTIA)
Bluetooth ── BM83 Bluetooth audio ───────┘                              └── mini-XLR TA4
                                                                         
Mic (TRRS or TA4) ── bias + coupling ──┬── PCM2912A mic in
                                       └── BM83 mic in
```

- **USB audio** appears to the computer as a standard USB headset, no drivers. Needs the USB cable.
- **Bluetooth audio** uses a separate Bluetooth Classic audio module (Microchip BM83: A2DP for music, HFP for calls with the mic). It pairs with phones and computers independently of the keyboard's own Bluetooth link. Works on battery.
- The nRF52840 can't stream audio, which is why the BM83 is separate. A newer LE Audio module could replace it later.
- The core switches the selector through the expander: automatic (whichever source is playing) or manual from the touchscreen.
- Mini-XLR TA4 pinouts differ between headphone brands; the TA4 socket is wired to the module with flying leads, so the order can be changed at assembly.
- The audio module's regulators are enabled by the keyboard's `+3V3` (J_AUDIO pin 6), so the power switch turns Bluetooth audio off too and nothing back-powers the core.

## Connectors

**Every wire-to-board connector is Molex Micro-Fit (3.0 or the newer Micro-Fit+)**, so one crimper, one terminal type and one set of spares covers the whole keyboard. Board-to-board connectors need no cables at all.

| Use | Connector | Assembly |
|---|---|---|
| Core and power modules to main board | Generic 1.27 mm dual-row pin header (on the module) into a matching female socket (on the main board) | No cable. Keyed by one removed pin and a plugged socket hole; held down by M2 screws into standoffs so the screws, not the pins, take the load |
| All cables: battery, display, fader, toggles, audio link | Molex Micro-Fit, 3.0 mm pitch, single or dual row, right-angle headers | Crimped with one generic ratchet crimper. Positive latch, polarised, about 5 A per contact. Pre-crimped leads also available |
| Expansion port | Qwiic / STEMMA QT, JST SH 4-pin | Kept for off-the-shelf breakouts and cables |
| Host and passthrough USB | GCT USB4105-GF-A USB-C receptacles | Through-hole shell legs survive cable strain |
| Headset | 3.5 mm TRRS jack (CTIA) and mini-XLR TA4 socket | Panel/through-hole mounted for strength |
| Debug | 10-pin Cortex debug pinout on a generic 1.27 mm 2x5 header | Standard SWD pinout for any debugger |

Connector rules:

- Every connector is keyed and latching.
- Use 26-28 AWG wire for signals and 22-24 AWG for power. Pick Micro-Fit terminals rated for that gauge.
- Twist signal wires with a ground wire where possible (SPI to the display, USB to the audio module), and keep cables under about 150 mm.
- Every inter-board connector has its pinout on the silkscreen and in the tables below. Micro-Fit dual-row pin numbers follow Molex's numbering (pins 1 to n/2 on one row, the rest on the other); the tables below list pins in that order.

## Interface pinouts

### Core module (2 x 1.27 mm 2x11 header/socket, J_CORE_A and J_CORE_B)

44 positions: the 40 signals below, one keying position (J_CORE_A pin 22, removed from the header and plugged in the socket) and three extra `GND`.

**J_CORE_A**

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | `+3V3` | 2 | `+3V3` |
| 3 | `GND` | 4 | `GND` |
| 5 | `USB_DP` | 6 | `VBUS_SENSE` |
| 7 | `USB_DN` | 8 | `NRESET` |
| 9 | `GND` | 10 | `GND` |
| 11 | `DISP_SCK` | 12 | `DISP_MOSI` |
| 13 | `DISP_CS` | 14 | `DISP_DC` |
| 15 | `DISP_BL_PWM` | 16 | `RGB_DATA` |
| 17 | `GND` | 18 | `GND` |
| 19 | `I2C_SDA` | 20 | `I2C_SCL` |
| 21 | `GND` | 22 | Key (no pin) |

**J_CORE_B**

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | `ROW0` | 2 | `ROW1` |
| 3 | `ROW2` | 4 | `ROW3` |
| 5 | `ROW4` | 6 | `ROW5` |
| 7 | `SR_DATA` | 8 | `SR_CLK` |
| 9 | `SR_LATCH` | 10 | `GND` |
| 11 | `ENC_A` | 12 | `ENC_B` |
| 13 | `INT_TOUCH` | 14 | `INT_PROX` |
| 15 | `INT_ACCEL` | 16 | `INT_EXP` |
| 17 | `INT_FADER` | 18 | `INT_AUDIO` |
| 19 | `CC1_SENSE` | 20 | `CC2_SENSE` |
| 21 | `BUZZER_PWM` | 22 | `GND` |

`VBUS_SENSE` feeds the nRF52840's USB supply pin directly (through a ferrite bead on the power module), not through a resistor: the nRF draws a few mA from it.

nRF52840 pin assignment (E73 pad names): display SPI on P0.13/P0.15/P0.17/P0.20, backlight PWM P0.22, LED data P0.24, shift register P0.06/P0.08/P0.26, I2C P0.12/P0.07, rows P1.00/P1.02/P1.04/P1.06/P1.09/P1.11, encoder P1.10/P1.13, interrupts P0.29/P0.30/P0.31/P0.28/P0.04/P0.05, CC sense on AIN0/AIN1 (P0.02/P0.03), buzzer P0.09 (NFC pin used as GPIO). Spare: P0.10, P0.00, P0.01.

Signal groups:

| Group | Signals | Pins |
|---|---|---|
| Power | `+3V3` x2, `GND` x9 | 11 |
| Matrix | `ROW0`-`ROW5`, `SR_DATA`, `SR_CLK`, `SR_LATCH` | 9 |
| Encoder | `ENC_A`, `ENC_B` | 2 |
| LEDs | `RGB_DATA` | 1 |
| Display | `DISP_SCK`, `DISP_MOSI`, `DISP_CS`, `DISP_DC`, `DISP_BL_PWM` | 5 |
| I2C | `I2C_SDA`, `I2C_SCL` | 2 |
| Interrupts | `INT_TOUCH`, `INT_PROX`, `INT_ACCEL`, `INT_EXP`, `INT_FADER` | 5 |
| USB | `USB_DP`, `USB_DN`, `VBUS_SENSE` | 3 |
| USB-C sense | `CC1_SENSE`, `CC2_SENSE` | 2 |
| Other | `BUZZER_PWM`, `NRESET`, `INT_AUDIO` | 3 |
| Key | | 1 |
| **Total** | | **44** |

`USB_DP`/`USB_DN` here are hub downstream port 1.

### Power/USB module (1.27 mm 2x17 header/socket, J_PWR)

2x17 gives the 32 signals below plus one keying position (pin 34, removed and plugged) and one extra `GND`.

Pin map (odd pins on one row, even on the other; each USB pair sits side by side in one row with ground rows either side):

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | `VLED` | 2 | `VLED` |
| 3 | `VLED` | 4 | `VLED` |
| 5 | `GND` | 6 | `GND` |
| 7 | `VSYS` | 8 | `VSYS` |
| 9 | `VSYS` | 10 | `GND` |
| 11 | `+3V3` | 12 | `+3V3` |
| 13 | `GND` | 14 | `GND` |
| 15 | `USB_DP` | 16 | `AUD_DP` |
| 17 | `USB_DN` | 18 | `AUD_DN` |
| 19 | `GND` | 20 | `GND` |
| 21 | `VBUS_SENSE` | 22 | `VBUS_AUD` |
| 23 | `CC1_SENSE` | 24 | `CC2_SENSE` |
| 25 | `I2C_SDA` | 26 | `I2C_SCL` |
| 27 | `LED_EN` | 28 | `CHG_STAT` |
| 29 | `PGOOD` | 30 | `FG_ALRT` |
| 31 | `PT_FAULT` | 32 | `GND` |
| 33 | `CHG_FAST` | 34 | Key (no pin) |

| Group | Signals | Pins |
|---|---|---|
| LED rail | `VLED` x4 | 4 |
| System rail (to fader module) | `VSYS` x3 | 3 |
| Logic rail | `+3V3` x2 | 2 |
| Ground | `GND` x8 | 8 |
| USB (hub port 1 to core) | `USB_DP`, `USB_DN`, `VBUS_SENSE` | 3 |
| USB-C sense | `CC1_SENSE`, `CC2_SENSE` | 2 |
| I2C (fuel gauge) | `I2C_SDA`, `I2C_SCL` | 2 |
| Control and status | `LED_EN`, `CHG_STAT`, `PGOOD`, `FG_ALRT` | 4 |
| Passthrough port status | `PT_FAULT` (over-current flag) | 1 |
| Audio USB (hub port 3, passed through the main board) | `AUD_DP`, `AUD_DN`, `VBUS_AUD` (5 V for the USB codec, about 50 mA) | 3 |
| Spare | | 1 |
| **Total** | | **32** |

### Cable pinouts (Molex Micro-Fit, pin numbers as printed on the header)

**Audio module (2x6, main board to audio module)**

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | `VSYS` | 7 | `AUD_DP` |
| 2 | `VSYS` | 8 | `AUD_DN` |
| 3 | `GND` | 9 | `I2C_SDA` |
| 4 | `GND` | 10 | `I2C_SCL` |
| 5 | `VBUS_AUD` | 11 | `INT_AUDIO` |
| 6 | `+3V3` (enable) | 12 | `GND` |

The audio module makes its own 3.3 V from `VSYS`, so Bluetooth audio works on battery. The BM83's supply input must stay within 3.2-4.2 V (absolute maximum 4.3 V), so it has its own 3.3 V regulator and a 3.0 V open-drain reset supervisor, as its data sheet requires. A small STM32G031 on the module (the same chip as the fader module) talks to the core over I2C, controls the BM83 over its UART, and drives the source selector. Both audio sources feed an analog switch while still DC-biased, then one pair of coupling capacitors into a ground-referenced headphone amplifier (TPA6138A2). The electret mic is biased from 3.3 V and AC-coupled to both the USB codec and the BM83.

**Fader module (2x5)**

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | `VSYS` | 6 | `GND` |
| 2 | `VSYS` | 7 | `+3V3` |
| 3 | `VSYS` | 8 | `I2C_SDA` |
| 4 | `GND` | 9 | `I2C_SCL` |
| 5 | `GND` | 10 | `INT_FADER` |

**Display adapter (2x8)**

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | `+3V3` | 9 | `GND` |
| 2 | `+3V3` | 10 | `DISP_SCK` |
| 3 | `GND` | 11 | `DISP_MOSI` |
| 4 | `DISP_CS` | 12 | `DISP_DC` |
| 5 | `DISP_RST` (from expander) | 13 | `DISP_BL_PWM` |
| 6 | `GND` | 14 | `I2C_SDA` |
| 7 | `INT_TOUCH` | 15 | `I2C_SCL` |
| 8 | `TOUCH_RST` (from expander) | 16 | `GND` |

**Toggle board (2x3, left only)**

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | `TOGGLE1` | 4 | `TOGGLE4` |
| 2 | `TOGGLE2` | 5 | `GND` |
| 3 | `TOGGLE3` | 6 | `+3V3` (spare, for lit guards later) |

Toggles go to the expander, pulled up.

**Battery (1x3)**: 1 `BATT_RAW`, 2 NTC, 3 `GND`.

## Design rules for repairability

- Passives 0603 or larger. QFN only where there is no leaded alternative (charger), and then on a module.
- Labelled test points on every rail (`VBUS`, `VSYS`, `+BATT`, `+3V3`, `VLED`, `+10V`).
- Reverse-polarity protection on the battery input.
- Current-limited passthrough port, so a faulty device can't brown out the keyboard.
- Case uses heat-set threaded inserts and screws, press-fit magnets, no glue.
- Cables are home-made with one connector family (Micro-Fit) and one crimper, so any cable can be remade in minutes.
