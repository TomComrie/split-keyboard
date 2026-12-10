# Split Keyboard

A wireless, split, column-staggered mechanical keyboard with motorized faders, touchscreens, per-key RGB and a full UK ISO key set. The two halves are mirror images and snap back-to-back with magnets for travel.

![Layout](docs/layout.svg)

## Routed boards

First autorouted pass of both halves: two-layer, with GND pours on both sides. The routing still needs a manual clean-up pass before ordering (see [Status](#status)).

| | Left half | Right half |
|---|---|---|
| Top | ![Left top](docs/renders/main-left-top.png) | ![Right top](docs/renders/main-right-top.png) |
| Bottom | ![Left bottom](docs/renders/main-left-bottom.png) | ![Right bottom](docs/renders/main-right-bottom.png) |
| 3D | ![Left 3D](docs/renders/main-left-iso.png) | ![Right 3D](docs/renders/main-right-iso.png) |

| | Left | Right |
|---|---|---|
| Footprints | 400 | 348 |
| Tracks and vias | 7164 | 5219 |
| Connections left to route by hand | 30 | 23 |
| Schematic parity | clean | clean |

## Specification

### Layout

- Two separate halves, mirror-symmetric outline, one PCB per half (`pcb/main-left`, `pcb/main-right`).
- Column stagger: middle finger highest, pinky and outer columns 0.5u lower, ring and index 0.25u lower.
- Full UK ISO alphanumerics, split 1-5 / 6-= (T|Y, G|H, B|N). Function row F1-F12 with a 0.25u gap above the number row.
- All keys are 1u (no stabilizers).

| | Left half (42 keys) | Right half (47 keys) |
|---|---|---|
| Outer column | 5 macro keys (M1-M5, intended for F13-F24 or app shortcuts) | Ins, Home, End, PgUp, PgDn |
| Outer strip | 4 flip-cover toggle switches | (nav column above) |
| Bottom corner | Ctrl, Gui, Alt | Inverted-T arrows (Up above Down) |
| Thumb keys | `\`, Lower, Space (15 deg), Del (30 deg) | Raise, Enter, Backspace (15 deg), Space (30 deg) |
| Thumb knob | EC11 encoder with push, short shaft | EC11 encoder with push, short shaft |
| Screen | 2.4" portrait IPS touchscreen | 2.4" portrait IPS touchscreen |
| Back edge | 2 motorized 60 mm faders, side by side; power switch, USB-C to the computer | 2 motorized 60 mm faders, side by side; power switch, USB-C to the computer and USB-C passthrough |
| Inner edge, below the screen | USB-C passthrough (for other USB devices), 3.5 mm TRRS, mini-XLR | (same outline, no ports) |

Keys not given a physical position (AltGr, Menu, Scroll Lock, Pause, right Ctrl, media, Bluetooth profile, RGB and bootloader controls) go on firmware layers.

Source files: [`layouts/layout-left.json`](layouts/layout-left.json), [`layouts/layout-right.json`](layouts/layout-right.json) (KLE format, labels are `legend\n\n\nrow,col`) and [`layouts/features.json`](layouts/features.json) (faders, screens, knobs, toggles, component placement).

### Electronics (per half)

Each half is a single PCB carrying all of the electronics below (the left half also has the audio circuit and toggles). Block layout, USB and audio topology and pin assignments: [docs/architecture.md](docs/architecture.md).

| Block | Part | Notes |
|---|---|---|
| MCU | nRF52840 module (Ebyte E73-2G4M08S1C) | Bluetooth LE + native USB. Antenna at the inner board edge with a copper keep-out |
| Firmware | ZMK | Split over Bluetooth; host link via USB-C or Bluetooth (5 profiles) |
| USB passthrough | FE1.1s USB 2.0 hub, USB-C port with TPS25810 source controller | Shares the single host cable; works when the half is plugged in by USB |
| USB | GCT USB4105-GF-A USB-C receptacle, USBLC6-2SC6 ESD, PTC fuse | Separate 5.1 kΩ Rd on CC1 and CC2; CC lines also to ADC to read advertised current (0.5 / 1.5 / 3 A) |
| Charger | BQ24074 | 1.5 A power-path charging, battery thermistor (TS pin) |
| Battery | ~5000 mAh LiPo pouch, about 8 x 60 x 100 mm, with protection circuit rated 3 A or more | ~18.5 Wh per half, well under the 100 Wh carry-on limit |
| Fuel gauge | MAX17048 | Accurate battery percentage |
| 3.3 V rail | Low-quiescent LDO | |
| Switches | Kailh MX hot-swap sockets, 1N4148W diodes (COL2ROW) | |
| Backlight | SK6812MINI-E per key, SN74LV1T125 level shifter | LED rail fed from USB 5 V or battery through a MOSFET switch so it can be cut completely |
| Screen | 2.4" 240x320 IPS, ST7789 or ILI9341 + FT6336U capacitive touch (two-finger gestures) | SPI display, I2C touch, backlight PWM via MOSFET |
| Faders | 2 x Bourns PSM60-082A 60 mm motorized fader (ALPS RS60N11M9 is end-of-life) | Screwed under the top panel at the back, cabled to JST XH headers; the PCB has a cut-out under each motor |
| Audio | Bluetooth (Microchip BM83) and USB (PCM2912A) sources, 3.5 mm TRRS and mini-XLR TA4 outputs | Left half |
| Fader controller | STM32G031 (TSSOP-20) running the motor control loop, MT3608 boost to ~10 V behind a P-channel load switch, TB6612FNG dual H-bridge with a TVS clamp | Own I2C bus to the nRF52840; boost fully disconnected when faders idle |
| Encoder | EC11, 12.5-15 mm shaft, low knob | Push switch in the matrix |
| Toggles (left) | Sub-miniature toggles in a 3 mm well, 3D-printed flip guards | |
| Sensors | VCNL4040 (light + proximity), LIS3DH (accelerometer), SHT40 (temp/humidity) on Qwiic breakouts; DRV5032 (Hall, travel mode) on the main board | All on the shared I2C bus |
| Feedback | DRV2605L + LRA haptic motor, piezo buzzer | |
| Debug | SWD pads, reset button | |

Travel-mode detection: the halves are mirror images and stack mirrored, so each part faces its own twin. The Hall sensor on one half therefore faces a small trigger magnet on the other, which is the one deliberate electrical asymmetry between the PCBs.

### Pin budget (estimate, left half worst case)

| Group | Pins |
|---|---|
| Key matrix 6 rows x 8 cols (columns via 74HC595 shift register) | 6 + 3 |
| Encoder A/B | 2 |
| Display SPI (SCK, MOSI, CS, DC) | 4 |
| Shared I2C (touch, sensors, fuel gauge, haptics, GPIO expander) | 2 |
| Second I2C (fader and audio STM32s) | 2 |
| Interrupts (touch, proximity, accelerometer, expander) | 4 |
| RGB data | 1 |
| Fader controller interrupt (faders handled by an STM32 over I2C) | 1 |
| USB VBUS sense, CC sense (ADC) | 1 + 2 |
| Display backlight PWM, buzzer PWM | 2 |
| **Direct GPIO total** | **~30 (pin assignment in docs/architecture.md, 1 spare)** |
| On a TCA9555 I2C GPIO expander (main board) | Toggles x4, display reset, touch reset, LED rail enable, charge status, power-good, fuel-gauge alert, Hall sensor |

ADC use: 2 of the nRF52840's 8 analog inputs. The pin assignment is in docs/architecture.md.

### Power budget (per half)

| Load | Active | Off / idle |
|---|---|---|
| nRF52840 + BLE | ~1-3 mA typing | ~20 µA |
| Screen + backlight | 40-80 mA | 0 (cut) |
| Touch controller | ~2 mA | µA |
| RGB, 42-47 LEDs | 5% ~120 mA, 20% ~450-500 mA, 100% ~2.2-2.5 A | 0 (rail cut; LEDs draw ~35 mA when dark otherwise) |
| Fader motors (via 10 V boost) | ~0.5 A for under 1 s per move | ~1 µA |
| Haptics | ~200 mA pulses | µA |
| Sensors combined | ~0.3 mA | tens of µA |

| Use (5000 mAh) | Approximate runtime |
|---|---|
| Travel mode (halves stacked, auto-off) | Months |
| Typing, screen asleep, LEDs off | 2-4 months |
| Screen on (dim) + typing | 1-2 weeks of workdays |
| RGB 5% / 20% / 100% | ~35 h / ~11 h / ~2 h |

Estimated parts cost: about £510 for the complete keyboard (see [docs/bom.md](docs/bom.md)).

On USB the firmware caps total LED current from the advertised USB-C current (about 2 A available on a 3 A port, with charging taking priority).

### Keycaps and switches

- Outemu Peach V3 silent linear (MX-style, 5-pin). Buy the version with an LED window; not the magnetic (Hall-effect) variant.
- DES sculpted profile (designed for flat column-staggered boards) on the alpha and number rows; uniform DSA/XDA-height caps on the function row, macro, nav, arrow and thumb keys.
- Printed on a Bambu P1S with AMS: opaque matte PETG bodies with translucent PETG inlaid legends (shine-through), legends added with the slicer's emboss tool, 0.08-0.12 mm layers, stem tolerance tuned on a test cap.

### Mechanical

- Construction: flat PCB, sculpting done by the keycaps (option A).
- Case: 3D-printed, flat bottom for back-to-back stacking, about 19 mm deep at the front and about 40 mm at the back, where the faders (35 mm from the frame top to the bottom of the motor) hang under the top panel.
- Cross brace: an X of 8 mm wide, 3 mm deep ribs in the case floor, running corner to corner under the battery for stiffness. Six of the eight PCB mounting holes sit on its arms (screw bosses), clear of the battery. Wrist rests will make up the extra height at the desk.
- Plate: printed or 1.5 mm aluminium, 14 mm switch cutouts.
- Magnets in 4 mirrored corners, opposite polarity on each half. Rubber feet offset so they don't collide when stacked.
- Optional removable magnetic tent legs and palm rests.

| | Estimate |
|---|---|
| Height per half | ~38 mm at the keys, ~50 mm at the fader knobs |
| Stacked back-to-back | ~88-100 mm (knobs nest less than keys; a recess in the twin's case helps) |
| Weight per half | ~0.75-0.95 kg |
| Pair / with travel case | ~1.5-1.9 kg / ~1.9-2.3 kg |

## Roadmap

1. **Samples and bench tests**
   - Order Peach V3 switches, one motorized fader, a 2.4" touch display, an E73 module (or an nRF52840 dev board) and the sensor breakouts.
   - Flash ZMK on the dev board; drive a fader motor from the 10 V boost and TB6612FNG; bring up the display and touch.
   - Print 3 test keycaps (F, J, a thumb key) and check stem fit, feel and LED shine-through.
   - Confirm exact fader dimensions and depth (also check the Bourns PSL low-profile series) and the E73 pin table.
2. **Schematic** (KiCad, hierarchical sheets): power and USB, MCU, matrix and LEDs, display and touch, faders and motor drive, sensors and feedback, expander and toggles.
3. **PCB layout**: place switches with kbplacer from the KLE files, then MCU and antenna keep-out, USB, power, fader drive; route USB first, then power, then matrix; ground pours; DRC.
4. **Fabrication**: JLCPCB, 2-layer 1.6 mm, 5 of each half, plus a stencil. Every SMD part except the USB-C ports sits on the underside, so it can all be pasted and reflowed in one pass on a hot plate; the passives and SOT-23 parts use hand-solder (long) pads for touch-up with an iron. The QFN/DFN parts (charger, fuel gauge, passthrough controller) need paste and hot air or the hot plate. Interactive HTML BOM for placement.
5. **Case and plate**: export STEP from KiCad, model the case around it, print and test-fit.
6. **Firmware**: ZMK config and keymap, then custom modules for the touchscreen UI and gestures, fader control and sensors.
7. **Host helper app** to keep the motorized faders in sync with system and per-app volume.
8. **Keycaps**: full printed set.

### Later ideas

- Hybrid column PCBs for the alpha block only, for a real keywell (~90-100 mm stacked).
- NFC tap-to-pair using the nRF52840's built-in NFC.
- Wired split link between halves.

## Open questions and risks

- Exact fader body dimensions and whether a lower-profile motorized fader exists.
- E73 usable GPIO and analog pins versus the budget above.
- ZMK support: touchscreen UI, fader control and most sensors need custom modules.
- Printed keycap stem durability and fit on Outemu stems.
- Boost converter and motor noise near the antenna; keep them on the opposite side of the board.

## Repository layout

| Path | Contents |
|---|---|
| `layouts/` | KLE JSON for each half, plus `features.json` |
| `docs/` | Rendered layout image |
| `tools/` | `render-layout.ps1` regenerates `docs/layout.svg` from `layouts/`; `schgen/` generates the board schematics |
| `docs/architecture.md` | Boards, connectors and interface pinouts |
| `docs/schematic/` | Per-board schematic specs |
| `docs/bom.md` | Purchasing list with part numbers and links |
| `pcb/` | KiCad projects `main-left` and `main-right` (one board per half), plus the shared part library `lib` |
| `docs/mockup-*.svg`, `docs/renders/` | Dimensioned mockups and 3D renders of each half |
| `sim/`, `docs/simulation.md` | LTspice netlists for the power, fader, audio and interface circuits, and their results |
| `case/` | Case and plate models |
| `firmware/` | ZMK configuration |

To regenerate the layout image on Windows:

```powershell
powershell -ExecutionPolicy Bypass -File tools/render-layout.ps1
```

## Status

Schematics, placement and a first autorouted layout for both halves. Next: review and clean up the routing, then samples and bench tests (fader, panel, battery current) before ordering boards.

Known layout issues from DRC:

- Right half: the touch FPC socket J603 overlaps the SWD header J301. One of them has to move, and that area needs re-routing.
- Both halves: a few short neck-downs below 0.2 mm where the router entered pads (0.12-0.19 mm; within fab limits, but should be widened).
- Some GND pads have starved thermal reliefs (fewer than two spokes); add spokes or vias.
- Power tracks are at the 0.4 mm class width; the boost, motor and battery paths should be widened by hand.
