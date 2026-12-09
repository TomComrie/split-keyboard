# Circuit simulation

The analog and power circuits were simulated in LTspice (26.2) before routing. Circuit-level simulation doesn't need the PCB traces; trace parasitics only matter for later signal-integrity and EMI checks.

Netlists, the shared device models and the runner are in [`sim/`](../sim). To rerun everything:

```powershell
python sim/run.py            # or: python sim/run.py boost backemf
```

`sim/run.py` runs LTspice in batch mode and writes every measurement to [`sim/results.md`](../sim/results.md).

## Limits of the models

- The ICs with no SPICE model (MT3608 boost, BQ24074 charger, FE1.1s hub, TPS25810, BM83, PCM2912A, STM32s) aren't simulated as parts. The MT3608 is modelled behaviourally (1.2 MHz peak-current-mode boost, 0.6 V reference, internal soft start, 4 A switch limit); the TPA6138A2 as an ideal op-amp stage.
- MOSFETs and diodes use models fitted to datasheet figures (`sim/models.lib`), with the **maximum** on-resistance, so conduction losses are worst case.
- Fader motor resistance and back-EMF levels are estimates until a PSM60 sample is measured. The headphone amp and microphone input impedances are datasheet-typical assumptions.

## Results

| Circuit | Netlist | Result | Verdict |
|---|---|---|---|
| Boost input switch, off | `boost` | Battery drain with the boost off: **24-28 pA**. The same boost without the switch leaked **92-114 uA** through L401, D401 and the feedback divider | Fix confirmed |
| Boost input switch, turn-on | `boost` | 0.53-0.73 A peak for about 0.4 ms (Miller capacitor C415, 22 nF gate to drain). With the first value (47 nF gate to source) the boost started while Q401 was half on: 2.6 A through it at 0.64 V | **Changed**: C415 moved gate-to-drain, R409/C417 added to delay the MT3608 enable ~4.5 ms |
| 10 V rail regulation | `boost` | 9.87 V idle (set point 9.87 V), 9.87 V at 0.25 A, 9.78-9.87 V at 0.6 A, overshoot 10.6 V on load release, ripple ~30 mV | OK |
| Battery current for the faders | `boost` | 0.25 A on the rail draws 0.65-0.84 A from the cell; 0.6 A draws 1.9-3.05 A; 1 A exceeds the MT3608's 4 A switch limit at a low battery (rail sags to 6.5 V) and draws 3.6 A | **Firmware limit**: keep total motor current at or under ~0.4 A (one fader at a time, PWM cap) |
| Boost start-up | `boost` | Up to 3.5 A from a 3.4 V cell while the output charges; this depends on the MT3608's internal soft-start time, which the datasheet doesn't give | **Bench check** on the first board |
| Fader back-EMF, hand push | `backemf` | Rail peak with D402 + C416: 12.4-13.9 V for 12-25 V generator voltage, across the SMAJ11A's breakdown tolerance. Without them: up to 23.9 V (the TB6612FNG's limit is 15 V) | Fix confirmed |
| TVS in normal running | `boost` | Average D402 current 0.2 nA: it doesn't conduct at 9.9 V | OK |
| LED rail load sharing | `power_path` | No current back into the battery from USB (pA). VLED dips 0.2 V at most on unplug at 2.5 A. On a 3.3 V cell at 2.5 A, VLED is 2.86 V | OK; LEDs dim on a low battery (expected) |
| LED rail dissipation | `power_path` | At 2.5 A (100% white): Q202 and Q203 0.24-0.41 W each, D201 1.0 W on USB | Needs copper pour under Q202/Q203/D201; the firmware's brightness cap keeps normal use far below this |
| Reverse battery | `power_path` | Current with the cell reversed: pA; +BATT stays at 0 V | OK |
| USB-C CC sense | `cc_sense` | ADC voltage for 5 V hosts: default 0.39-0.44 V, 1.5 A 0.90-0.99 V, 3 A 1.62-1.76 V; 3.3 V hosts within 0.05 V of those. All inside the USB-C windows (0.25-0.61 / 0.70-1.16 / 1.31-2.04 V) with 5% Rp and 1% Rd | OK; firmware thresholds 0.66 V and 1.23 V |
| I2C rise time | `i2c` | 4.7k: 236 ns at 50 pF, 834 ns at 200 pF, 1.23 us at 300 pF. 2.2k: 390 ns at 200 pF, 577 ns at 300 pF | **Changed**: main-bus pull-ups R1/R2 to 2.2k (run at 100 kHz). Second bus keeps 4.7k (fine for 400 kHz at ~50 pF) |
| Display backlight | `backlight` | 4 parallel white LEDs from 3.3 V: 10 ohm gave only 28-41 mA; 4.7 ohm gives 46-70 mA across LED bins; 0 ohm is uncontrolled (145-247 mA) | **Changed**: R602 to 4.7 ohm. Re-size once the panel (and its LED spec) is chosen |
| Headphone amp | `audio_ac` | Gain 0 dB at 1 kHz, low-frequency corner 16 Hz | OK |
| Microphone path | `audio_dc`, `audio_ac` | Bias 2.02 V at 0.4 mA (1.70-2.66 V over 0.5-0.2 mA, above the ~1.5 V a typical capsule needs); low corner 19 Hz into the PCM2912A, 11 Hz into the BM83; supply noise on +3V3A attenuated 23 dB at 100 Hz and 42 dB at 1 kHz | OK |
| Headphone amp UVP | `audio_dc` | UVP pin 1.41 V at 3.3 V; the amp shuts down if +3V3A falls below 2.92 V | OK |

## Bench checks the simulation can't replace

1. MT3608 start-up current from a low battery (soft-start time), and its efficiency at 0.25-0.6 A.
2. PSM60 motor current when moving and stalled, and its back-EMF when pushed by hand: confirms the 0.4 A firmware limit and the clamp margin.
3. Q202/Q203/D201 temperature at full LED brightness on USB.
4. Backlight current with the chosen panel.
