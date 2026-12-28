# Interfaces

Where one part meets another: sizes, plugs, voltages and rules. If you change a part and keep this page true, the rest still fits.

> Design, not proof. This page gives the limits for Halt, its switch, Pluma Duo, the charge board and the Nest controller. None of them has been built. Pluma is drawn and has never been built.

New names on this page: **Pluma** is our small ARIS radio board. **Ave** is the program on board that obeys orders. **Halt** is the board that ends a flight without the autopilot. **Nest** is the pad where a drone lands and charges. **Centinela** is the tower.

## Axes and motor order

* +X is the nose, +Y is left, +Z is up. Origin: centre of the four motors, at the seats of the motors in the Nano, at the underside of the main plate in the others.
* Motor order is ArduPilot "Quad X": 1 front right and 2 rear left turn counter-clockwise, 3 front left and 4 rear right turn clockwise, seen from above. The violet motors are 1 and 3.
* Web models (`web/*.glb`): metres, Y up, nose to +Z. Nodes `propeller_1` to `propeller_4` spin about their own vertical axis.

## Who talks to whom

```
Centinela ~~ARIS 868/869 MHz~~ Pluma ──serial──> Ave ──MAVLink──> autopilot ──> ESC ──> motors
Centinela ~~2.4 GHz video~~~~~ video module <── cameras                          ^
safety pilot ~~2.4 GHz ELRS~~~ receiver ──CRSF──> autopilot                      │ battery switch
flight observer ~~own link~~~~ Halt ─────────────────────────────────────────────┘ (and parachute on the Pro)
```

ARIS never carries video. Video never carries orders. Halt listens to nobody else.

## ARIS radio

| | Pluma: Nano, Micro | Pluma Duo: Mini, Plus, Pro (not drawn yet) |
|---|---|---|
| Board | 30 x 30 mm, corners R3, about 4 mm high | 36 x 36 mm, corners R3, keep 8 mm of height |
| Holes | 4 x M2 on 25.5 x 25.5 mm | 4 x M3 on 30.5 x 30.5 mm |
| Mass | 4 to 4.5 g estimated; 5 g in our tables | 9 g target |
| Supply | 4.5 to 5.5 V, 151 mA while sending (calculated) | 4.5 to 5.5 V, plan 300 mA |
| Host | JST-SH, 6 pins: 5V, GND, TX, RX, RST, BT. 3.3 V, 115200 baud | The same, one serial port for both radios |
| Antenna | U.FL | 2 x U.FL: `BACKBONE` and `FLOCK` |

* The first Plus and Pro prototypes may carry an ARIS Classic (76 x 50 mm) with a second radio in its slot, tied down with a printed clip. It does not fit in the place of Pluma Duo: put it in the computer bay.
* **While one radio sends, the other one at the same drone or tower is deaf.** The two channels are 1.2 MHz apart and the antennas are close. The program must share the time between them.
* Keep Pluma out of the space above the ESC, or leave 5 mm of moving air.

### Ave, on its own chip

Mini, Plus and Pro carry a Seeed XIAO ESP32S3 (21 x 17.8 mm, about 3 g) only for Ave. If the camera computer stops, Ave and the radio go on.

| XIAO pin | Goes to | Line |
|---|---|---|
| D0 (TX), D1 (RX) | Pluma or Pluma Duo | 115200 baud, 3.3 V |
| D4 (TX), D5 (RX) | Autopilot, TELEM2 (serial 1 in the Mini) | MAVLink, 921600 baud |
| D6 (TX), D7 (RX), GND | A serial port of the computer | 115200 baud 8N1, 3.3 V, 1 k in series in each signal. **No power wire and no USB** |
| D8 (GPIO7), GND | Charge board, pin PA9 | One open-drain wire for both directions, 9600 baud, 1 k in series |
| 5V | 5.2 V rail of the **autopilot** | 0.2 A, and 0.3 A for the radio. A short in the computer must not pull it down |
| USB | Free | Only to install the program: keep it within reach |

### Antennas

| | Left tail tip | Right tail tip | Below the tail |
|---|---|---|---|
| Nano, under the lip of the front rings | 868 MHz quarter-wave wire, 82 mm, bent round the left ring | 2.4 GHz video, 31 mm, right ring | - |
| Micro | 868 MHz wire of 45 mm with a coil, in the left fin | 2.4 GHz video, 32 mm, in the right fin | - |
| Mini, in the wing tips | 868 MHz flock, wire of 66 mm with a 20 nH coil | 868 MHz backbone, the same | 2.4 GHz video, across the body |
| Plus | 868 MHz flock | 868 MHz backbone | 2 x 2.4 GHz video |
| Pro | 868 MHz flock | 868 MHz backbone | 2 x 2.4 GHz video |

* In the Mini the wing tips take the place of the tail: about 280 mm between both antennas, and about 3 dB less than an upright whip, because they lean 45 degrees (calculated).
* The tail and the wing tips are **never** printed in a material with carbon. Carbon blocks radio.
* Quarter-wave whips need a counterpoise: 82 mm of thin wire, soldered to the braid, laid along the tail. Measure the match on the finished drone with a network analyser: aim for -10 dB or better.
* For 915 MHz countries change the module and the antenna (78 mm), and mark the band on the plate.
* Never power a radio without its antenna.

## Video module

A module, not part of the design. Another band or private 5G can replace it without a new body.

| | Bay | Electrical | First version |
|---|---|---|---|
| Nano, Micro | 21 x 18 x 15 mm, two rows of 7 pins, 2.54 mm | 5 V, serial | XIAO ESP32S3 Sense: camera, Ave and 2.4 GHz Wi-Fi in one board |
| Mini | 35 x 25 x 8 mm, 2 x M2 | USB 2.0 and 5 V 0.5 A, JST-GH 5 pins | 2.4 GHz Wi-Fi |
| Plus | 45 x 40 x 11 mm, 4 x M2.5 | USB 3 and 5 V 1.5 A | 2.4 GHz Wi-Fi |
| Pro | 60 x 45 x 12 mm, 4 x M2.5 | USB 3 and 5 V 2 A, 12 V 1 A spare | 2.4 GHz Wi-Fi |
| Centinela | 150 x 100 x 35 mm on the spine plate | Ethernet with PoE, 15 W | 2.4 GHz access point |
| Nest S and M; L planned | 150 x 100 x 35 mm under the deck | The same module, Ethernet with PoE, 15 W | 2.4 GHz access point |

**Limit in the EU: 100 mW EIRP.** That is module power plus antenna gain minus cable loss. With a 5 dBi antenna, set the module to 15 dBm.

### Three users of 2.4 GHz

Video, remote identification and the safety pilot's ELRS receiver share the band on one small body.

1. Fix the video channel. Use channel 1 or 11, never automatic. Remote ID over Wi-Fi uses channel 6; over Bluetooth it hops.
2. ELRS hops over the whole band and is made for noise. Set its failsafe to RETURN, and check its range with video on.
3. Keep 40 mm between any two 2.4 GHz antennas. In the Micro this is only met between tail and nose: test it.
4. Bench test before flight: all three on, 100 m away, five minutes, no failsafe and all identification messages received.

## Remote identification

| | |
|---|---|
| Module | Dronetag BS or equal. Up to 30 x 14 x 6 mm, 5 V, serial MAVLink (OpenDroneID) at 57600 baud |
| Independence | Own supply branch with its own fuse. It broadcasts even if Ave or the computer stops |
| On | Micro, Mini, Plus, Pro |
| Nano | Place kept: 5 x 14 x 20 mm, upright, between the battery and the camera board, pads for 5 V, GND, TX, RX. Not fitted: the Nano is for indoors. The EU has proposed lowering the threshold to 100 g |

## Halt: the end of the flight

Halt cuts the power of the motors when a person decides it. It shares nothing with the autopilot: own controller, own receiver, own 1S battery.

Sizes are the **whole space available**, with parts, plugs and the cell of Halt, along x, y and z of the drone. They are the boxes drawn in the models.

| Halt board | Mini | Plus | Pro |
|---|---|---|---|
| Space, x, y, z | 21 x 30 x 6 mm | 21 x 30 x 7 mm | 34 x 30 x 9 mm |
| Mass, with its cell | 14 g | 14 g | 20 g |
| Own cell | 1S 100 mAh | 1S 200 mAh | 1S 300 mAh |
| Fixing | Foam tape and one strap | 2 x M2 | 4 x M2 |

| Halt switch | Mini | Plus | Pro |
|---|---|---|---|
| Space, x, y, z | 24 x 24 x 3.6 mm | 26 x 33 x 8 mm | 50 x 40 x 12 mm |
| Mass | 8 g | 15 g | 35 g |
| Battery | 6S, 18 to 25.2 V | 6S, 18 to 25.2 V | 12S, 36 to 52.2 V |
| Rating of the transistors | 40 V | 40 V | 100 V |
| Current in hover, calculated | 11 A | 26 A | 22 A |
| **Continuous, without extra cooling** | 30 A | 60 A | 60 A |
| **Peak, 10 s** | 60 A | 120 A | 150 A |
| Loss allowed in hover | 0.3 W | 0.75 W | 1.0 W |
| Power connection | Solder pads 4 x 6 mm, 14 AWG | Solder pads 7 x 8 mm, 12 AWG | M4 studs or pads 10 x 12 mm, 10 AWG |
| Where it cuts | Between battery and autopilot-ESC board. **It also cuts the autopilot**: they are one board | Between battery and ESC. The autopilot stays alive | Between battery and the four ESC. The autopilot stays alive |
| Also | - | - | Fires the parachute 0.3 s after the cut |

The space of the Mini switch is thin: 3.6 mm in all. If it cannot be done, tell the mechanics before making it thicker.

The switch 6S in design (24 x 24 mm) is only for the Mini. In still air it carries 33 to 39 A without end and 60 A for 10 s, calculated. **The Plus and the Pro need another one**: [schematic and heat](boards/docs/SWITCH-PLUS-PRO.md), not laid out yet.

| Connector | Type | Pins |
|---|---|---|
| Halt to switch | 5 wires, solder pads | 1 SET (on), 2 RESET (off), 3 SENSE (voltage after the switch, divided to 3.3 V), 4 GND of the switch, 5 supply for the cell of Halt, about 7 mA |
| Halt to autopilot, one way | JST-SH, 3 pins, after the opto-coupler | 1 READY (open collector), 2 GND of the autopilot, 3 not used |
| Switch board to parachute, Pro | JST-GH, 2 pins, locks. The relay is on the switch board | 1 FIRE, 2 return. The maker of the parachute gives the pulse |
| Charging the cell | From the main battery, by the fifth wire, whenever the switch is on | No plug |
| Antenna | U.FL, own whip of 434.4 MHz (Europe), away from the 2.4 GHz of video and pilot. Not done: 915 MHz countries | At 40 mm from the others |

In the Mini, Halt with its cell adds up to 5.8 mm of the 6 mm, calculated. It fits only with a cell of 3.0 mm at most, swelling included, and a **low** antenna plug (2.0 mm when joined). The usual 2.5 mm plug does not fit.

The switch must survive the current of a stop: the motors give energy back when they are cut. Put the surge diodes in the switch, not in Halt.

Proposed behaviour. A safety study must confirm it:

1. The switch keeps its last state. **If Halt loses its supply in flight, the motors go on**, and an alarm is sent. A dead cell must not bring down a healthy drone.
2. To take off, Halt must be alive, paired, over 3.7 V, and its self-test done. The autopilot checks one signal line and refuses to arm without it.
3. Two different messages are needed to fire: ARM HALT and then HALT within 3 s. Both are signed and carry a counter.
4. The one connection to the autopilot is that signal line, through an opto-coupler, and it goes only one way.
5. Nothing in Mirador fires Halt. It is a separate control in the hands of the flight observer.
6. Open question: the range of the Halt link beyond sight. It must be solved before any flight beyond sight.

On a Mini and a Plus, Halt makes the drone **fall**. Fly only where nobody is underneath.

## Nest and feet

The feet are the charging contacts: gold-plated brass domes.

| Nest | Drones | Deck | Feet, half distance from the centre (x, y) | Dome radius | Foot may miss by | Voltage, current limit |
|---|---|---|---|---|---|---|
| **S** | Nano, Micro, Mini | **12 flat strips** | Nano 29.9, 68.5 mm; Micro and Mini 50.0, 62.0 mm | 2.2, 2.7 and 4.2 mm | **160 mm**, turned up to 15 degrees | 13.05 V, 1.7 A; 17.4 V, 1.7 A; 25.2 V, 7.5 A |
| **M** | Plus | **13 flat strips** | 105.1, 130.0 mm | 6.2 mm | **160 mm**, turned up to 15 degrees | 25.2 V, 10 A |
| L | Pro | Cones, strips planned | 165.0, 190.0 mm | 9.0 mm | 85 mm | 50.4 V, 22 A |

* Left feet are +, right feet are -. Front and rear of a side are joined inside the drone.
* **The contacts are dead until the Nest knows who landed.** It measures the identification resistor between + and - with a small current through 10 kilo-ohm: Nano 1.0 k, Micro 2.2 k, Mini 4.7 k, Plus 10 k, Pro 22 k. Then it sets voltage and current. Any other value: nothing happens.
* A side has two feet. In normal use each carries half: 0.9, 0.9, 3.8, 6.8 and 11 A. **Each contact, wire and pad must carry the whole current**, because one foot can fail. On stiff legs one foot of the four may hang a little: on the strips that is allowed.
* **Force of the contact.** On the flat strips each foot presses with a quarter of the weight: 0.38 N the Nano, 0.56 N the Micro, 2.4 N the Mini, 7.2 N the Plus. With 7.5 A through one foot of the Mini and 10 milliohm (assumed; the calculated value of clean gold on nickel is 2 to 3) it makes 0.6 W; 13.5 A through one foot of the Plus, 1.8 W: the Nest watches the temperature and lowers the current over 60 C. In the cones a spring must be softer than a quarter of the weight, or it lifts the drone: under 21 N for the Pro.
* A fan under the deck blows up at the drone while it charges. 12 V, IP67: 92 mm (S, M), 120 mm (L).
* Mains: 35, 44, 225, 397 and 1270 W, from the Nano to the Pro. Add about 25 W for the video module, the network switch and the beacon.
* It cuts in 10 ms if the current jumps, if a contact passes 60 C, or if the drone reports a problem.
* 50.4 V is close to the limit of what is considered safe to touch when wet. The L size needs an electrical safety review.

### Landing beacon of the Nests S and M

Not measured. The sensor's full data sheet is not in our hands: its values are to confirm.

| | |
|---|---|
| Points | 5 infrared LED, 850 nm, 90 degrees or wider, at (60, 40), (60, -40), (-60, 40), (-60, -40) and (110, 0) mm from the centre, x towards the swallow. Exact to 0.5 mm |
| Light | 0.35 A each, steady; all off for 0.1 s in every second, so that the drone can tell them from reflections of the sun |
| When | Whenever no drone stands on the deck. No radio order is needed |
| Sensor in Nano, Micro, Mini and Plus | PixArt PAJ7025R3 on a board of 12 x 12 mm, SPI to Ave: D2 chip select, D3 clock, D9 MISO, D10 MOSI, 3.3 V |
| It gives | Up to 16 points, field of 141 degrees (seller). Design values: 50 Hz, 40 ms with Ave, 0.3 degree of noise |
| Place in the drone, from its centre | Nano: 27 mm forward. Micro: 6 mm forward. Mini: 78 mm left, in the left wing. Plus: 126 mm back and 24 mm left |
| Range, calculated | 8 m over concrete in full sun, with 5 points as one; the points separate under about 2.5 m |
| Height | From the distance between the points under 2.5 m; above, from the lidar of the flow sensor: 6 m Nano and Micro, 12 m Mini |
| To ArduPilot | `LANDING_TARGET`, `PLND_TYPE` 1. Lost target: climb and retry, three times, then the safe place |

### Strip switch board of the Nests S and M

**The board is drawn, never built: [how it works](boards/nest-strips/README.md).** This is what it must do. It joins the charger to the right strips and to no other. It is made for 13 strips and 13.5 A, so that both sizes use the same board: Nest M all 13, Nest S 12.

| | |
|---|---|
| Outputs | 13 strips, each +, - or off. M3 ring terminals in two rows on the long edges, wires bent down, 1.5 mm2 (S) or 2.5 mm2 (M). Strips 1 to 7 on one long edge; 8 to 13, charger + and charger - on the other |
| Voltage | 25.2 V normal. It opens over 25.9 to 29.2 V. Parts of 40 V or more, a surge diode at each strip |
| Current of a strip | 13.5 A without end. 5 milliohm or less for each transistor |
| Inputs | Charger + and -. 12 V for logic, fan and beacon, 1.1 A or more, **isolated from the charger**: both minuses join only on this board. **Charger wires changed over are not protected**: rings of two colours, and measure before you screw them |
| To the controller | 2x7 box header of 2.54 mm, with a key but no lock: tie the cable down |
| Size | 100 x 80 x 20 mm at most, in the controller box, coated. 4 x M3 at 46 mm and 18 mm from its centre |
| Also on it | Fan switch 12 V 0.6 A; beacon driver 0.35 A for five LED in series, 10.5 V at most, with a fault signal if one is open; 4 thermistors of 10 k glued under the strips; a voltage reading on every strip |

**Safety in hardware, not only in the program**

1. All outputs are off without supply, in reset, and if the beat of the enable line stops for 100 ms. The beat comes from the safety loop of the program, never from a timer. A restart erases the old orders.
2. A strip can never be + and - at once.
3. **If a strip is +, a gate blocks - on it and on its two neighbours, and the other way round.** So one strip at least is always off between + and -, and a foot over a gap can only join two strips of the same sign.
4. One switch in the common + line, apart from the strips. It limits the current (Nest S 9.7 to 12.3 A, M 16.2 to 20.5 A, calculated) and opens; a hard short opens it in about 1 microsecond. **It also opens when the charger falls under 9.2 to 9.7 V**: a charger that limits its current never reaches the trip in a short.
5. The controller opens the 36 V line of the **charger**, in case the common switch stays closed: two transistors in series, each with its own watchdog. [Controller](boards/nest-controller/README.md).
6. 115 k from each strip to -, so that nothing floats.

**Before a charge, in this order**

1. **Test of the switches.** Each transistor alone, with 12 V through 10 k: does it open and close? The gates forbid + and - on neighbours: put one strip to + and look at the one beside it. One that stays closed: no charge, tell the server.
2. **Scan.** 12 V through 10 k, 1.2 mA at most, to one strip, one other strip to -, read, all pairs and both directions, under 200 ms. Strips under feet of the same side read near zero to each other. Between the sides one direction reads the resistor of the drone, within 10 %; the other reads the surge diode of its charge board, about 0.6 V. **That shows which side is +.** Every charge board must have that diode.
3. **Leak.** Between strips without a foot, only the 115 k of the board may draw current, and a strip between them must stay at 0 V. If not, the deck is wet. Clean rain may charge, sea water and metal never: the tests of [rain](../spec/NEST.md#rain) decide. If they say no: no charge, fan for 5 minutes, scan again; after three times, tell the server.
4. **Neighbours.** If the two sides do not leave one strip free between them, the drone stands too much across: no charge, tell the drone to land again.
5. **Answer.** The drone must say by radio that it stands on this Nest, with its motors off **and no pilot in command**: a drone armed by hand also says mode 0. Wait 5 s, and 10 s more if a message is lost.
6. **Polarity.** With 50 mA at most, the strips must rise over 5 V in 100 ms. If they stay under 2 V, the drone is reversed or something is shorted: off. The drone must say the voltage at its feet, and it must be positive.
7. **Leak at full voltage**, in the second before the drone closes its board: its resistor, and 30 mA of leak at most for the whole deck.
8. Then the full current, rising over 2 s.

**While it charges**

* Dark within 10 ms if the current falls under 20 mA or jumps by 2 A, a strip passes 60 C, or **a strip that must be off is over 2 V**. That finds a broken transistor and water. With clean rain it compares with the volts measured before the charge: a sudden change is dark.
* Every 5 minutes about 0.12 s of pause and a new scan. With rain, every 2 minutes and 0.5 s.
* Voltage of the Nest less voltage at the drone, divided by the current: over 100 milliohm it asks for cleaning, over 200 it lowers the current to a quarter.
* No answer from the drone for 30 s: 0.2C, as before. It never **starts** without an answer.
* A charger that stays at 25.2 V would harm a Nano or a Micro, and nothing in the Nest can know it. **The charge board of each must cut at its own limit**: 13.05 V the Nano, 17.4 V the Micro.

**Leak, calculated.** The strip that is off is metal, so water only has to cross two gaps of 3 mm. At 25.2 V and a film of 0.3 mm: clean rain 6 mA, rain on salt dust 60 mA, sea water 3 A.

**Radio.** The Nest has its own Pluma, 6-pin JST-SH, straight to the controller.

**Controller.** Drawn, never built: [the board](boards/nest-controller/README.md), 134 x 90 mm. Pins, charger and rules: [spec/NEST.md](../spec/NEST.md). With the strip switch board, the radio and the room for the plugs its box is 200 x 200 x 34 mm. **The charger module is 42 mm high and makes 21 W (S) or 28 W (M) of heat: it stands outside that box, in the air of the fan, on a drawer in its own cover.** [Under the deck](nest/README.md#under-the-deck-sizes-s-and-m).

**Network and supply of a Nest.** One outdoor shielded Cat6 cable, 100 m at most, or fibre with a converter if it is longer. A small switch in the Nest splits it: controller, and video module with PoE of 15 W. It all runs from the Nest's 36 V supply (the charger module needs 29.9 V or more to give 25.2 V): about 280 W of mains while a Mini charges, 350 W a Plus, with the video module. Antennas of video and ARIS stand on a post, 1.5 m or more from the edge of the deck and 1 m from each other. Estimates.

### Charge board, one in each drone

It takes the current of the four feet to the battery, keeps the cells equal and says which drone it is.

| | Nano | Micro | Mini | Plus | Pro |
|---|---|---|---|---|---|
| Space, x, y, z | 10 x 14 x 3 mm | 14 x 24 x 3 mm | 32 x 20 x 5 mm | 20 x 32 x 7 mm | 22 x 45 x 10 mm |
| Where | In the tail, under the battery | In the board rack under the hood | Right wing | Tray in the tail | On the plate, right side, behind the first fan |
| Mass, with foot wires | 2 g | 3 g | 8 g | 12 g | 25 g |
| Cells | 3S LiHV | 4S LiHV | 6S | 6S3P | 2 x 6S in series |
| Full voltage | 13.05 V | 17.4 V | 25.2 V | 25.2 V | 2 x 25.2 V |
| Charging current | 1.7 A | 1.7 A | 7.5 A | 10 A, the limit of the charger; the board is made for 13.5 A | 22 A |
| From 20 to 90 %, shade, 20 C | 28 min | 28 min | 34 min | 66 min | 47 min |
| The same at 35 C | 28 min | 28 min | 35 min | 66 min | 65 min |
| Full current up to, zero at (pack) | 40, 45 C | 40, 45 C | 50, 60 C | 50, 60 C | 40, 45 C |
| Balancing current, each cell | 30 mA | 30 mA | 40 mA | 40 mA | 90 mA |
| Resistor | 1.0 k | 2.2 k | 4.7 k | 10 k | 22 k |
| Foot wires | 26 AWG | 26 AWG | 18 AWG | 14 AWG | 12 AWG |
| To the battery | Solder pads | Solder pads | XT30 | XT30 | XT60 |
| Balance wires | JST-XH 4 | JST-XH 5 | 7 pads | 7 pads | 2 x JST-XH 7 |

* **No voltage on the feet in flight.** The ideal diode blocks the battery. Touching the feet with a wet hand or landing on metal must do nothing.
* The resistor sits between the feet, before the diode, so that the Nest can read it with the drone off.
* A 10 k thermistor on the battery. Do not charge under 0 C. **The board can only open or close.** It opens at the upper limit of the table. Before that, it tells Ave the temperature of the pack and the allowed current in percent. Ave passes it to the Nest by radio, and the Nest lowers the current.
* **If the Nest hears nothing from the drone for 30 s, it falls to 0.2C by itself.**
* The charge of every day stops at 90 %. The balancer works only near 4.20 V in each cell, so once a day the Nest charges to 100 % and holds the full voltage for **one hour**. Without that hour the cells are not balanced.
* The first charge board 6S (32 x 20 mm, in design) serves the Mini at 7.5 A. For the Plus it is calculated for 13.5 A, with 90 C on the board beside a pack at 50 C. A board of its own, 20 x 35 mm, comes later.
* It says *charging*, *full* or *fault*, the temperature and the allowed current to Ave by one open-drain wire of 3.3 V, 9600 baud, used in both directions (its pin PA9, Ave's D8), and GND.
* The Nest never charges a drone with its motors armed: Ave opens the board first.

## Sensors and cameras

| | Camera | Sees | Plug |
|---|---|---|---|
| Nano, Micro | OV3660 on the XIAO | Forward, about 66 degrees | On the board |
| Nano, Micro, Mini, Plus | Infrared landing sensor, only points of light | Down, 141 degrees (seller) | SPI to Ave |
| Mini | Visible and 256 x 192 thermal | Forward | MIPI 22 pins, USB 2.0 |
| Plus | 2 fisheyes of 220 degrees, top and bottom; camera of 90 degrees and thermal in front | All around | 2 x MIPI, USB |
| Pro | The same, and a gimbal with 10x zoom | All around and far | Ethernet for the gimbal |
| Centinela | One 360 camera, looking down | All around, except about 15 degrees behind its own mast | PoE |

The Pro's gimbal sits under the chin on its own upper plate: 4 x M2.5 at 60 mm across and 22.8 mm along, from the drawing in the maker's manual of the SIYI ZR10. The second figure is measured on the drawing: check it on the part. The lidar hangs on a printed wedge under the tail. The computer reads it by Ethernet and sends distances to the autopilot by MAVLink: support in ArduPilot is not confirmed.

## Power

| | Battery | Plug | Rails |
|---|---|---|---|
| Nano | 3S LiHV 850 mAh | XT30 | 5 V 2 A from the autopilot |
| Micro | 4S LiHV 850 mAh | XT30 | 5 V 2 A from the autopilot |
| Mini | 6S1P 21700, 5 Ah | XT60 | 5 V 2 A autopilot, 5 V 3 A computer |
| Plus | 6S3P 21700, 15 Ah | XT90 | 5.2 V for the autopilot, 19 V for the computer, 12 V 2 A |
| Pro | 2 x 6S 22 Ah in series | XT90S anti-spark | 5.2 V 6 A, 12 V 5 A |

The computer never shares a rail with the autopilot.

## Centinela

| | |
|---|---|
| Mast | Steel tube 76.1 mm outside, 5 mm wall, 5 m |
| Joint at both ends | Sleeve 88.9 x 4 mm, six M10 set screws at 25 Nm and one M10 bolt through |
| Base plate | 300 x 300 x 12 mm, 4 x M20 on 210 x 210 mm |
| Head plate | 150 x 150 x 8 mm, 4 x M10 on 110 x 110 mm |
| Supply | PoE++ type 4 (802.3bt, 90 W at the source, 71 W at the tower) on one cable, or 24 V DC, 100 W. A 60 W port is not enough: tower and lamp take 51 W, and nothing would be left to charge the battery |
| Computer | NVIDIA Jetson Orin Nano 8 GB, 18 W, on its own 19 V converter |
| ARIS | ARIS Classic, 76 x 50 mm, 4 x M2.5, radio 1 backbone, radio 2 (SX1276 in the slot) flock |
| Coaxial | 2 x N male, LMR-400, with a gas arrester at the box |
| Earth | 16 mm2 copper, by an electrician |

## Marking plate

The radio cannot be seen, so its marking is on the case. The rules are those of [ARIS compliance](https://github.com/aris-radio/documentation) and [our brand page](../brand/README.md).

| | Plate | Place |
|---|---|---|
| Nano | 27 x 18 mm | Belly |
| Micro | 28 x 18 mm | Belly |
| Mini | 36 x 22 mm | Belly |
| Plus | 44 x 28 mm | Belly |
| Pro | 56 x 34 mm | Belly |
| Centinela | 72 x 44 mm | Shield of the equipment box, riveted |

From left to right: **place for the seal of the ARIS Alliance** (12 mm or more), then model and revision (`QN060 rev A`), `ARIS v3`, band, maker and serial number. The drones have a recess 0.6 mm deep for it.

**The seal's place is empty today.** The seal means *verified*, and none of our models is. Artwork for prototypes: `marking/`.
