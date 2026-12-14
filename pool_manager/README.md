# Pool manager

[Waveshare ESP32-S3](https://a.co/d/0ga62LVe) that controls the pump and measures the salt cell.

## Usage

### Pump

The pump must be set to external control mode and armed to be controlled by pool manager.

**To enter external control mode**: Press and hold the Start button for 10 seconds (external control LED will light)

**To arm** (in external control mode): Press the Start button quickly to arm (light next to Start button will light)

Reverse the process to stop external control.

## Pump connector

![Pump connector](./assets/pump-connector.svg)

_Pump receptacle (looking at male pins)_

| Pin | Function                            | Factory 356324Z wire | Candice wire | Waveshare            |
|-----|-------------------------------------|----------------------|--------------|----------------------|
| 1   | +5 V output (for triggering inputs) | Red                  | Red          | Ch 1, 2, 3, 4 common |
| 2   | RS-485 (A or B)                     | Yellow or green      | Blue         | RS-485 A+            |
| 3   | RS-485 (B or A)                     | Green or yellow      | White        | RS-485 B-            |
| 4   | Speed 1 digital input               | White                | Green        | Ch 4 NO              |
| 5   | Speed 2 digital input               | Blue                 | Brown        | Ch 3 NO              |
| 6   | Speed 3 digital input               | Orange               | Orange       | Ch 2 NO              |
| 7   | Quick Clean digital input           | Brown                | Yellow       | Ch 1 NO              |
| 8   | Common ground                       | Black                | Black        | RS-485 ground        |

5V output limited to 0-20 mA.

RS-485 A (+, yellow) and B (-, green) may be switched.  Common ground connects to RS-485 module's GND.  Must set pump into External Control mode from keypad.

Each digital input accepts 0 or 5–30 V AC/DC. Feed it from pin 1 through a relay contact, or from an external supply with pin 8 as the return. If more than one is on, the order is Quick Clean > Speed 3 > Speed 2 > Speed 1.

## Salt cell

![Cell plug](./assets/cell_plug.png)
![Controller plug](./assets/controller_plug.png)

```
Cell plug, looking at the contacts
(cord hanging down)
   ┌─────┬─────┐
   │  1  │  2  │  power
   │  3  │  4  │  power
   │  5  │  6  │  unused / thermistor
   │  7  │  8  │  OEM cell sense
   │  9  │ 10  │  unused / thermistor
   └─────┴─────┘
         ↓ cord
```

| Pin | OEM    | Breakout    | Pool manager | Control side   | Cell side      |
|-----|--------|-------------|--------------|----------------|----------------|
| 1   | Black  | Right-red   | Red          | INA228 U1 VIN+ | INA228 U1 VIN- |
| 2   | White  | Left-brown  | Yellow       | INA228 U3 VIN+ | INA228 U3 VIN- |
| 3   | Black  | Right-green | Green        | INA228 U2 VIN+ | INA228 U2 VIN- |
| 4   | White  | Left-blue   | Blue         | INA228 U4 VIN+ | INA228 U4 VIN- |
| 5   | Brown  | Right-white |
| 6   | Red    | Left-white  | White        |
| 7   | Orange | Right-blue  |
| 8   | Yellow | Left-green  |
| 9   | Green  | Right-brown |
| 10  | Blue   | Left-red    | Black        | INA228 ground  |

| Chip | Address | A1      | A0      |
|------|---------|---------|---------|
| U1   | 0x40    | Open    | Open    |
| U2   | 0x41    | Open    | Bridged |
| U3   | 0x44    | Bridged | Open    |
| U4   | 0x45    | Bridged | Bridged |

ESP32 connects to INA228s via [I2C and power isolator](https://www.pololu.com/product/5393).  Solder the INA228 VBUS/V+ jumper closed.  The Left‑red tap must be the only ground connection on the isolated side, and nothing else on that side may touch earth.

Use the Pico HAT expansion header on the ESP32-S3-Relay-6CH and the input connector on the Pololu 5393. Use the labels printed by the header pins. Waveshare's diagram shows the GND between IO9 and IO8 and the 3V3 between IO7 and IO6. [Waveshare header diagram](https://docs.waveshare.com/ESP32-S3-Relay-6CH#interface-introduction)

With power off, set the Pololu output to 3.3 V by bridging VSEL to GND2 on the isolator. The Pololu pulls SDA1 and SCL1 up to its input supply, so use 3V3 for VCCIN. [Pololu 5393 wiring](https://www.pololu.com/product/5393)

| Pin purpose    | Waveshare   | Connector pin | Wire color |
|----------------|-------------|---------------|------------|
| Ground (GND1)  | GND         | 1             | Black      |
| Power (VCCIN)  | 3V3         | 2             | Red        |
| I2C SDA (SDA1) | IO8 (GPIO8) | 3             | Blue       |
| I2C SCL (SCL1) | IO9 (GPIO9) | 4             | Yellow     |
