# Bill of materials (purchasing list)

Quantities are for the **complete keyboard (both halves)**, with a suggested order quantity that includes spares. Passives (resistors, capacitors) are listed per board in the schematic specs and ordered from LCSC alongside the PCBs.

**Prices and stock are snapshots gathered in December 2026 from distributor listings; they change often, so check the live page before ordering.** Prices are shown in the currency of the listing (single-unit price unless noted). Estimated line totals are in GBP. "est." means no listing was checked and the figure is a typical market price.

Status key: **OK** in stock at a major distributor · **Low** limited stock or long lead time · **Replaced** original choice unavailable, alternative listed · **TBD** part not chosen yet.

- LCSC search: `https://www.lcsc.com/search?q=<MPN>` (ships with JLCPCB orders)
- Mouser UK search: `https://www.mouser.co.uk/c/?q=<MPN>`

## Keys and switches

| Part | MPN | Pair qty | Order | Unit price | Status | Est. total | Buy |
|---|---|---|---|---|---|---|---|
| Switches | Outemu Silent Peach V3 (LED window version) | 89 | 100 | $0.30-0.38 | OK | £27 | Divinikey, MonacoKeys, keyboard retailers |
| Hot-swap socket | Kailh CPG151101S11 | 89 | 100 | $0.07-0.13 | Low at LCSC (base part out of stock, -1 variant limited); stocked by keyboard retailers | £10 | [LCSC](https://www.lcsc.com/search?q=CPG151101S11), keyboard retailers |
| Key diode | 1N4148W (SOD-123) | 91 | 120 | ~$0.01 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=1N4148W) |
| Per-key LED | SK6812MINI-E | 89 | 110 | $0.05-0.09 | OK (tens of thousands) | £7 | [LCSC](https://www.lcsc.com/search?q=SK6812MINI-E) |
| LED decoupling | 100 nF 0603 | 89 | 150 | <$0.01 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=0603%20100nF) |
| Keycap filament | Matte PETG (body) + translucent PETG (legends) | | 1 kg + 0.5 kg | est. | OK | £35 | Bambu / any |
| | | | | | | **£81** | |

## Main boards (left and right)

| Part | MPN | Pair qty | Order | Unit price | Status | Est. total | Buy |
|---|---|---|---|---|---|---|---|
| Column shift register | SN74HC595PWR (TSSOP-16) | 2 | 4 | ~$0.20 est. | OK | £1 | [TI](https://www.ti.com/product/SN74HC595) |
| GPIO expander | TCA9555PWR (TSSOP-24) | 2 | 4 | $0.55 (LCSC) | OK | £2 | [TI](https://www.ti.com/product/TCA9555) |
| LED level shifter | SN74LV1T125DBVR (SOT-23-5) | 2 | 4 | ~$0.25 est. | OK | £1 | [TI](https://www.ti.com/product/SN74LV1T125) |
| Encoder | Bourns PEC11R-4215F-S0024 | 2 | 3 | $1.50-3.20 | OK | £6 | [LCSC](https://www.lcsc.com/search?q=PEC11R-4215F-S0024) |
| Haptic driver | DRV2605LDGSR (VSSOP-10) | 2 | 3 | $0.72 (LCSC), £1.56 (DigiKey UK) | OK | £3 | [TI](https://www.ti.com/product/DRV2605L) |
| Haptic motor | LRA coin, 8-10 mm (e.g. 0832 type) | 2 | 3 | £1-3 est. | TBD | £6 | Check resonant frequency suits the DRV2605L |
| Buzzer | MLT-8530 passive transducer | 2 | 3 | ~$0.20 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=MLT-8530) |
| Hall sensor | DRV5032 (SOT-23, omnipolar low-power variant) | 2 | 3 | ~$0.50 est. | OK | £2 | [TI](https://www.ti.com/product/DRV5032) |
| Expansion port | JST SM04B-SRSS-TB (Qwiic) | 2 | 4 | ~$0.25 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=SM04B-SRSS-TB) |
| Core sockets | 1.27 mm 2x11 female socket, through-hole (generic) | 4 | 6 | ~$0.30 est. | OK | £2 | [LCSC](https://www.lcsc.com/search?q=1.27mm%20female%20header%202x11) |
| Power socket | 1.27 mm 2x17 female socket, through-hole (generic) | 2 | 3 | ~$0.40 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=1.27mm%20female%20header%202x17) |
| Module standoffs | M2 brass standoffs, 2 per module (core, power) | 8 | 12 | | OK | (in mechanical) | |
| Cable headers | Molex Micro-Fit 3.0 right-angle: 2x5 (fader), 2x8 (display), 2x6 (audio), 2x3 (toggles, left only) | 7 | 10 | £0.80-2.00 | OK | £15 | [RS](https://uk.rs-online.com/web/p/pcb-headers/6704714), [Mouser](https://www.mouser.co.uk/c/?q=Micro-Fit%203.0%20right%20angle) |
| | | | | | | **£41** | |

Board-to-board connectors are generic 1.27 mm headers and sockets: keyed by one removed pin and a plugged socket hole, and held by M2 screws into standoffs so the pins carry no mechanical load.

## Sensors (Qwiic / STEMMA QT breakouts)

Generic (unbranded) breakouts of the same chips, from AliExpress or similar. Pick boards with a Qwiic/STEMMA QT socket, or a 4-pin header to wire to a Qwiic lead. The Adafruit boards are the fallback: better documented, about three times the price.

| Part | Chip | Pair qty | Order | Unit price | Status | Est. total | Fallback |
|---|---|---|---|---|---|---|---|
| Accelerometer | LIS3DH breakout | 2 | 3 | £1-2 est. | OK | £5 | [Adafruit #2809](https://www.adafruit.com/products/2809) ($4.95) |
| Temperature/humidity | SHT40 breakout | 2 | 3 | £1.50-2.50 est. | OK | £6 | [Adafruit #4885](https://www.adafruit.com/products/4885) ($5.95) |
| Light + proximity | VCNL4040 breakout | 2 | 3 | £2-3 est. | OK | £7 | [SparkFun VCNL4040 Qwiic](https://www.sparkfun.com/sparkfun-proximity-sensor-breakout-20cm-vcnl4040-qwiic.html) |
| Qwiic cables | JST SH 4-pin, 50-100 mm | 8 | 10 | £0.30-1 est. | OK | £5 | Adafruit / SparkFun / Pimoroni |
| | | | | | | **£23** | |

## Core module (x2)

| Part | MPN | Pair qty | Order | Unit price | Status | Est. total | Buy |
|---|---|---|---|---|---|---|---|
| nRF52840 module | Ebyte E73-2G4M08S1C (LCSC C356849) | 2 | 2 | $7.60-8.50 | OK (stock varies 99-990; don't confuse with the -CX variant) | £13 | [LCSC](https://www.lcsc.com/product-detail/C356849.html) |
| Board connector | 1.27 mm 2x11 male pin header, through-hole (generic) | 4 | 6 | ~$0.20 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=1.27mm%20pin%20header%202x11) |
| Debug header | 1.27 mm 2x5 male pin header (Cortex debug pinout) | 2 | 4 | ~$0.15 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=1.27mm%20pin%20header%202x5) |
| Reset button | SMD tactile, 3x4 mm | 2 | 4 | <$0.10 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=tactile%20switch%203x4) |
| | | | | | | **£16** | |

## Power/USB module (x2)

| Part | MPN | Pair qty | Order | Unit price | Status | Est. total | Buy |
|---|---|---|---|---|---|---|---|
| USB-C receptacles (host + passthrough) | GCT USB4105-GF-A | 4 | 6 | $0.43-0.80 | OK (thousands) | £4 | [Mouser](https://www.mouser.co.uk/c/?q=USB4105-GF-A) |
| ESD protection | USBLC6-2SC6 | 4 | 8 | ~$0.15 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=USBLC6-2SC6) |
| Fuse | PTC 1812, 3 A hold, 6 V+ | 2 | 4 | ~$0.20 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=1812%20PTC%203A) |
| Charger | BQ24074RGTR (LCSC C54313) | 2 | 4 | $0.80 | OK | £3 | [TI](https://www.ti.com/product/BQ24074) |
| Fuel gauge | MAX17048G+T10 (LCSC C2682616) | 2 | 3 | $2.20-2.50 | OK | £6 | [Analog Devices](https://www.analog.com/en/products/max17048.html) |
| 3.3 V regulator | AP2112K-3.3TRG1 | 2 | 4 | ~$0.10 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=AP2112K-3.3TRG1) |
| Reverse-polarity FET | Si2333CDS | 2 | 4 | ~$0.30 est. | OK | £1 | [Mouser](https://www.mouser.co.uk/c/?q=Si2333CDS) |
| LED rail FETs | AO3401A | 4 | 8 | ~$0.03 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=AO3401A) |
| Small N-FET | 2N7002 | 4 | 10 | ~$0.02 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=2N7002) |
| Schottky | SS54 (SMC) | 2 | 4 | ~$0.05 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=SS54) |
| Power switch | MSK12C02 | 2 | 4 | ~$0.05 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=MSK12C02) |
| USB hub | FE1.1S-BSOP28BCN (SSOP-28, LCSC C9359) + 12 MHz crystal | 2 | 4 | $0.50-0.77 | OK (thousands) | £3 | [LCSC](https://www.lcsc.com/product-detail/C9359.html) |
| Passthrough controller | TPS25810RVCR (WQFN-20) | 2 | 4 | $0.30 (LCSC) to $1.50 | OK | £3 | [TI](https://www.ti.com/product/TPS25810) |
| Board connector | 1.27 mm 2x17 male pin header, through-hole (generic) | 2 | 3 | ~$0.25 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=1.27mm%20pin%20header%202x17) |
| Battery connector | Molex Micro-Fit 3.0 43650-0300 (3-circuit right-angle) + 43645 receptacle housing + 43030 terminals | 2 | 3 | £1.09 header, ~£0.09 per terminal | OK | £5 | [RS](https://uk.rs-online.com/web/p/pcb-headers/6704714) |
| Battery thermistor | Semitec 103AT-2 | 2 | 3 | ~£1 est. | OK | £3 | [Mouser](https://www.mouser.co.uk/c/?q=103AT-2) |
| Battery | LiPo pouch ~5000 mAh, about 8 x 60 x 100 mm, protection circuit rated 3 A or more, with UN38.3 test summary | 2 | 2 | £15-25 est. | TBD | £40 | Choose a seller that supplies a datasheet and UN38.3 summary |
| | | | | | | **£77** | |

## Audio module (fitted to one half)

| Part | MPN | Qty | Order | Unit price | Status | Est. total | Buy |
|---|---|---|---|---|---|---|---|
| Bluetooth audio module | Microchip BM83SM1-00TA | 1 | 1 | £15.23 (Farnell UK, 24 in stock), $19.41 (LCSC, 9 in stock) | Low (small stock; the -00AB variant is out of stock at LCSC). Order early | £16 | [Farnell UK](https://uk.farnell.com/microchip/bm83sm1-00ta/bluetooth-stereo-audio-module/dp/3528677) |
| USB audio codec | PCM2912APJTR (TQFP-32) | 1 | 2 | $2.37-2.57 (LCSC) | OK, active (avoid the older NRND PCM2912) | £4 | [TI](https://www.ti.com/product/PCM2912A) |
| Control MCU (I2C bridge to the BM83, selector control) | STM32G031F6P6 (TSSOP-20) | 1 | 2 | €1.70 (DigiKey), $3.41 (Mouser) | OK at Mouser/DigiKey, **out of stock at LCSC** | £4 | [Mouser](https://www.mouser.co.uk/c/?q=STM32G031F6P6) |
| Headphone amp | TPA6138A2 (TSSOP-14, ground-referenced output) | 1 | 2 | ~$1.50 est. | OK | £3 | [TI](https://www.ti.com/product/TPA6138A2) |
| Source selector | TS5A23157 dual analog switch | 1 | 2 | ~$0.50 est. | OK | £1 | [TI](https://www.ti.com/product/TS5A23157) |
| BM83 supply | AP2112K-3.3 (second regulator, dedicated to the BM83) | 1 | 2 | ~$0.10 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=AP2112K-3.3TRG1) |
| BM83 reset supervisor | MCP120T-300I/TT (3.0 V, open-drain, SOT-23) | 1 | 2 | ~$0.40 est. | OK | £1 | [Mouser](https://www.mouser.co.uk/c/?q=MCP120T-300I%2FTT) |
| Crystal | 6 MHz, 3225 + load capacitors | 1 | 3 | <$0.30 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=6MHz%20crystal%203225) |
| Headset jack | 3.5 mm TRRS, CTIA, through-hole | 1 | 2 | ~£1 est. | TBD exact part | £2 | [LCSC](https://www.lcsc.com/search?q=3.5mm%20TRRS%20jack) |
| Mini-XLR | Switchcraft TB4M (4-pin male, panel mount, solder cup) | 1 | 2 | $6.48-9.02 | OK | £12 | [Full Compass](https://fullcompass.com/prod/019838-switchcraft-tb4m-4-pin-mini-xlrm-tb-series-panel-mount-connector), DigiKey |
| | | | | | | **£45** | |

The TB4M mounts in the case wall and is wired to the audio module with short leads. A PCB-mount alternative is Switchcraft TRAPC4MX (price not checked).

## Fader module (x2)

| Part | MPN | Pair qty | Order | Unit price | Status | Est. total | Buy |
|---|---|---|---|---|---|---|---|
| Motorized fader | **Bourns PSM60-081A-103B2** (60 mm, 10 kΩ) | 4 | 4 | £13.97 (Mouser UK, 641 in stock) | **Replaced**: the ALPS RS60N11M9A0E is end-of-life (32 left at Mouser, 32-week lead time) | £56 | [Mouser UK](https://www.mouser.co.uk/c/?q=PSM60-081A-103B2) |
| Fader knobs | To fit the PSM60 lever (8.2 mm) | 4 | 6 | £1-3 est. | TBD | £12 | Pro-audio spares |
| Controller | STM32G031F6P6 (TSSOP-20) | 2 | 4 | €1.70 (DigiKey), $3.41 (Mouser) | OK at Mouser/DigiKey, out of stock at LCSC | £8 | [Mouser](https://www.mouser.co.uk/c/?q=STM32G031F6P6) |
| Motor driver | Toshiba TB6612FNG (SSOP-24) | 2 | 3 | $1.07 (LCSC, ~3000 in stock) | OK (active, mature) | £3 | [LCSC](https://www.lcsc.com/search?q=TB6612FNG) |
| Boost converter | MT3608 | 2 | 4 | ~$0.10 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=MT3608) |
| Boost inductor | 22 µH, 3 A saturation | 2 | 4 | ~$0.30 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=22uH%203A%20inductor) |
| Boost diode | SS34 | 2 | 4 | ~$0.03 est. | OK | £1 | [LCSC](https://www.lcsc.com/search?q=SS34) |
| Touch-sense IC | AT42QT1010-TSHR (SOT-23-6) | 4 | 6 | £0.62 (Farnell UK), $1.22 (LCSC) | OK | £4 | [Farnell UK](https://uk.farnell.com/microchip/at42qt1010-tshr/touch-sensor-single-key-sot-23/dp/2695479) |
| Cable header | Micro-Fit 3.0 2x5 right-angle | 2 | 4 | ~£1.50 est. | OK | £6 | [Mouser](https://www.mouser.co.uk/c/?q=Micro-Fit%203.0%202x5) |
| | | | | | | **£92** | |

**Check before ordering faders:** the Bourns PSM60's overall length and depth (its datasheet drawing) to update the case model, and whether the -081A variant has a touch-sense track. If it doesn't, touch detection can use the AT42QT1010 on the fader's metal lever.

## Display adapter (x2)

| Part | MPN | Pair qty | Order | Unit price | Status | Est. total | Buy |
|---|---|---|---|---|---|---|---|
| Display | 2.4" IPS 240x320 with capacitive touch (ST7789 or ILI9341 + FT6336U), bare panel with flex | 2 | 3 | £5-8 est. (AliExpress) | TBD | £20 | AliExpress panel sellers. Choose first; its flex pinout sets the adapter design. Order 3 so one can be sacrificed while working out the pinout |
| FPC sockets | 0.5 mm ZIF to match panel and touch flex | 4 | 6 | ~$0.30 est. | TBD | £2 | |
| Cable header | Micro-Fit 3.0 2x8 right-angle | 2 | 4 | ~£2 est. | OK | £8 | [Mouser](https://www.mouser.co.uk/c/?q=Micro-Fit%203.0%202x8) |
| | | | | | | **£30** | |

## Toggle board (left)

| Part | MPN | Qty | Order | Unit price | Status | Est. total | Buy |
|---|---|---|---|---|---|---|---|
| Toggle switch | E-Switch 100SP1T1B4M2QE | 4 | 6 | €2.82 (Farnell IE, 521 in stock), $2.70 (TME) | OK | £15 | [Farnell](https://ie.farnell.com/e-switch/100sp1t1b4m2qe/toggle-switch-spdt-5a-120vac/dp/4050977) |
| Cable header | Micro-Fit 3.0 2x3 right-angle | 1 | 2 | ~£1 est. | OK | £2 | |
| | | | | | | **£17** | |

## Cables (made at home)

| Item | Qty | Est. total | Notes |
|---|---|---|---|
| Micro-Fit 3.0 receptacle housings (2x3, 2x5, 2x6, 2x8, 1x3) | 2 per cable + spares | £10 | |
| Micro-Fit 3.0 female terminals 43030 (26-30 AWG) | 200 | £10 | £8-9 per bag of 100 (RS) |
| Wire: 26 AWG signal, 22-24 AWG power, silicone or PTFE | 5 m assorted | £8 | |
| | | **£28** | |

## Case and mechanical

| Part | Qty | Order | Est. total |
|---|---|---|---|
| Neodymium disc magnets 10 x 3 mm, N52 | 8 | 12 | £6 |
| Neodymium disc magnets 5 x 2 mm | 2 | 4 | £2 |
| M2 heat-set threaded inserts | 40 | 60 | £6 |
| M2 screws, assorted (4-10 mm) | 40 | 60 | £5 |
| M2 standoffs/spacers | 16 | 24 | £4 |
| Rubber feet, small | 8 | 12 | £3 |
| Encoder knobs, low profile, 6 mm D-shaft | 2 | 3 | £6 |
| PETG for the case | | 2 kg | £35 |
| | | | **£67** |

## PCBs (JLCPCB, 2-layer, 5 of each design)

Main left, main right, power, audio, fader, plus one panel holding the core module, display adapter and toggle board with snap-off tabs: 6 orders at roughly £3-8 each plus shipping, **about £40**, covered by JLC credit. Check JLC's current rules for multiple designs in one panel when ordering; if they charge per design, order the three small boards separately.

## Estimated total

| Section | Est. |
|---|---|
| Keys and switches | £81 |
| Main boards | £41 |
| Sensors | £23 |
| Core modules | £16 |
| Power/USB modules | £77 |
| Audio module | £45 |
| Fader modules | £92 |
| Display adapters | £30 |
| Toggle board | £17 |
| Cables | £28 |
| Case and mechanical | £67 |
| PCBs | £40 |
| **Total** | **about £560** (±25%) |

Spares are kept on cheap parts; the expensive ones (faders, Bluetooth audio module, nRF modules) are ordered without spares.

## Tools

| Tool | Est. | Why |
|---|---|---|
| Raspberry Pi Debug Probe (SWD) | £12 | Flash the nRF52840 bootloader and program both STM32s |
| Ratchet crimper for Micro-Fit (generic, e.g. IWISS or Engineer) | £30-45 est. | The genuine Molex tool is £380-700; generic crimpers work well for hobby use |
| Hot-air rework station | £50-80 est. | QFN charger, connector rework |
| Fine-tip iron, flux, solder paste, tweezers, multimeter | | If not already owned |
