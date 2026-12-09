# Hardware architecture

Each half is **one PCB** carrying everything: keys, LEDs, the nRF52840, power and USB, the motorized faders, the display connection, and (left half) the audio circuit and toggles. There are no board-to-board connectors; the only internal cables are the battery lead and the two fader cables (the faders screw under the top panel and plug into JST XH headers).

The design started modular (separate power, core, fader, audio, display and toggle boards). It was merged into one board per half to cut connectors, cables, standoffs and board count. The schematics still group each former module as a block, numbered by hundreds so a block is easy to find on the board:

| Block | Part numbers | On | Where on the board |
|---|---|---|---|
| Keys, LEDs, matrix, expander, haptics, buzzer, Hall sensor | below 100 | Both | Keys across the board; small parts under the screen and in the gap below the Z-B row |
| Power/USB: USB-C host and passthrough, hub, charger, fuel gauge, 3.3 V regulator, LED rail | 200s | Both | Back-edge tab on both halves: USB-C to the computer, power switch, battery connector, hub and charger. Passthrough USB-C: left half on the inner edge below the screen (its controller and ESD beside it), right half on the back-edge tab |
| Core: nRF52840 module, SWD, reset | 300s | Both | Inner edge above the screen (antenna at the board edge) |
| Faders: 2 x motorized fader, STM32G031, motor driver, 10 V boost, touch sense | 400s | Both | Faders above the back band (case-mounted), PCB cut-outs under their motors, cable headers and electronics underneath |
| Audio: BM83 Bluetooth audio, PCM2912A USB audio, selector, headphone amp, jacks | 500s | Left | Jacks on the inner edge with the passthrough USB-C; BM83 at the outer edge (its antenna well away from the nRF52840's), other parts under the screen and fader band |
| Display: panel and touch FPC sockets, backlight driver | 600s | Both | Under the screen |
| Toggles: 4 sub-miniature toggles | 700s | Left | Outer strip |

Both halves share one schematic generator; the left adds the audio and toggle blocks.

## USB topology

```
Host USB-C ── hub upstream
   (one cable)  ├── port 1 ── nRF52840 (keyboard)
                ├── port 2 ── passthrough USB-C (source controller, current-limited)
                ├── port 3 ── USB audio codec (left half only)
                └── port 4 ── spare
```

- Everything shares the single host USB-C cable.
- The hub is powered from VBUS, so it only runs when the half is plugged in.
- USB 2.0 high-speed: fine for a mouse dongle, a headset or a flash drive. USB 3 data and video can't pass through.
- Between the halves the link is Bluetooth (ZMK split); the computer sees one keyboard.

## Audio (left half)

```
USB (hub port 3) ── PCM2912A USB codec ──┐
                                         ├── selector ── headphone amp ──┬── 3.5 mm TRRS (CTIA)
Bluetooth ── BM83 Bluetooth audio ───────┘                              └── mini-XLR TA4

Mic (TRRS or TA4) ── bias + coupling ──┬── PCM2912A mic in
                                       └── BM83 mic in
```

- USB audio appears to the computer as a standard USB headset, no drivers; needs the USB cable.
- Bluetooth audio uses the BM83 (A2DP music, HFP calls). It shows up as a separate Bluetooth device from the keyboard, because the nRF52840 can't stream audio. Works on battery.
- The BM83's supply input must stay within 3.2-4.2 V (absolute maximum 4.3 V), so it has its own 3.3 V regulator and a 3.0 V open-drain reset supervisor.
- A small STM32G031 talks to the nRF52840 over I2C, controls the BM83 over UART and drives the source selector.
- The audio regulators are enabled by the keyboard's +3V3, so the power switch turns audio off too.

## nRF52840 pin assignment (E73 pad names)

Display SPI on P0.13/P0.15/P0.17/P0.20, backlight PWM P0.22, LED data P0.24, shift register P0.06/P0.08/P0.26, I2C P0.12/P0.07, rows P1.00/P1.02/P1.04/P1.06/P1.09/P1.11, encoder P1.10/P1.13, interrupts P0.29 (touch), P0.30 (proximity), P0.31 (accelerometer), P0.28 (expander), P0.04 (faders), P0.05 (audio), USB-C CC sense on AIN0/AIN1 (P0.02/P0.03), buzzer P0.09 (NFC pin used as GPIO), second I2C bus to the fader and audio STM32s on P0.00 (SDA) / P0.01 (SCL). Spare: P0.10.

`VBUS_SENSE` feeds the nRF52840's USB supply pin through a ferrite bead (no resistor: the nRF draws a few mA from it).

## Connectors

| Use | Connector |
|---|---|
| Host and passthrough USB | GCT USB4105-GF-A USB-C receptacles (through-hole shell legs) |
| Battery | Molex Micro-Fit 3.0, 3-circuit, positive latch |
| Headset (left) | 3.5 mm TRRS jack (CTIA) on the inner edge, and a mini-XLR TA4 socket panel-mounted in the case wall beside it, wired to a header |
| Display panel and touch | Hirose FH12 0.5 mm FPC sockets (8-way, 6-way) as placeholders until the panel is chosen |
| Faders | JST XH 7-way (track) and 2-way (motor) headers, cabled to the PSM60's snap-in connectors |
| Expansion | Qwiic / STEMMA QT (JST SH 4-pin) for sensor breakouts |
| Debug | 10-pin Cortex SWD headers (1.27 mm) for the nRF52840 and each STM32 |

## Design rules for repairability

- Passives 0603 or larger.
- Labelled test points on every rail (`VBUS`, `VSYS`, `+BATT`, `+3V3`, `VLED`).
- Reverse-polarity protection on the battery input.
- Current-limited passthrough port.
- Hot-swap key switches; case uses heat-set inserts and screws, no glue.
