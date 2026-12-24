# Interfaces

Where one part meets another: sizes, plugs, voltages and rules. If you change a part and keep this page true, the rest still fits.

> Design, not proof. This page gives the limits for Halt, its switch, Pluma Duo, the charge board and the Nest controller. None of them has been built. Pluma is drawn and has never been built.

New names on this page: **Pluma** is our small ARIS radio board. **Ave** is the program on board that obeys orders. **Halt** is the board that ends a flight without the autopilot. **Nest** is the pad where a drone lands and charges. **Centinela** is the tower.

## Axes and motor order

* +X is the nose, +Y is left, +Z is up. Origin: centre of the four motors, top of the ducts' base or underside of the main plate.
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

| | Pluma: Nano, Mini, Micro | Pluma Duo: Plus, Pro (not drawn yet) |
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

### Antennas

| | Left tail tip | Right tail tip | Below the tail |
|---|---|---|---|
| Nano, Mini, Micro | 868 MHz quarter-wave whip, 82 mm | 2.4 GHz video, 32 mm | - |
| Plus | 868 MHz backbone | 868 MHz flock | 2 x 2.4 GHz video |
| Pro | 868 MHz backbone | 868 MHz flock | 2 x 2.4 GHz video |

* The tail is **never** printed in a material with carbon. Carbon blocks radio.
* Quarter-wave whips need a counterpoise: 82 mm of thin wire, soldered to the braid, laid along the tail. Measure the match on the finished drone with a network analyser: aim for -10 dB or better.
* For 915 MHz countries change the module and the antenna (78 mm), and mark the band on the plate.
* Never power a radio without its antenna.

## Video module

A module, not part of the design. Another band or private 5G can replace it without a new body.

| | Bay | Electrical | First version |
|---|---|---|---|
| Nano, Mini | 21 x 18 x 15 mm, two rows of 7 pins, 2.54 mm | 5 V, serial | XIAO ESP32S3 Sense: camera, Ave and 2.4 GHz Wi-Fi in one board |
| Micro | 35 x 25 x 8 mm, 2 x M2 | USB 2.0 and 5 V 0.5 A, JST-GH 5 pins | 2.4 GHz Wi-Fi |
| Plus | 45 x 40 x 11 mm, 4 x M2.5 | USB 3 and 5 V 1.5 A | 2.4 GHz Wi-Fi |
| Pro | 60 x 45 x 12 mm, 4 x M2.5 | USB 3 and 5 V 2 A, 12 V 1 A spare | 2.4 GHz Wi-Fi |
| Centinela | 150 x 100 x 35 mm on the spine plate | Ethernet with PoE, 15 W | 2.4 GHz access point |

**Limit in the EU: 100 mW EIRP.** That is module power plus antenna gain minus cable loss. With a 5 dBi antenna, set the module to 15 dBm.

### Three users of 2.4 GHz

Video, remote identification and the safety pilot's ELRS receiver share the band on one small body.

1. Fix the video channel. Use channel 1 or 11, never automatic. Remote ID over Wi-Fi uses channel 6; over Bluetooth it hops.
2. ELRS hops over the whole band and is made for noise. Set its failsafe to RETURN, and check its range with video on.
3. Keep 40 mm between any two 2.4 GHz antennas. In the Mini this is only met between tail and nose: test it.
4. Bench test before flight: all three on, 100 m away, five minutes, no failsafe and all identification messages received.

## Remote identification

| | |
|---|---|
| Module | Dronetag BS or equal. Up to 30 x 14 x 6 mm, 5 V, serial MAVLink (OpenDroneID) at 57600 baud |
| Independence | Own supply branch with its own fuse. It broadcasts even if Ave or the computer stops |
| On | Mini, Micro, Plus, Pro |
| Nano | Place kept: 20 x 14 x 5 mm above the autopilot, pads for 5 V, GND, TX, RX. Not fitted: the Nano is for indoors. The EU has proposed lowering the threshold to 100 g |

## Halt: the end of the flight

Halt cuts the power of the motors when a person decides it. It shares nothing with the autopilot: own controller, own receiver, own 1S battery.

Sizes are the **whole space available**, with parts and plugs, along x, y and z of the drone. They are the boxes drawn in the models.

| Halt board | Micro | Plus | Pro |
|---|---|---|---|
| Space, x, y, z | 21 x 30 x 6 mm | 28 x 30 x 7 mm | 34 x 30 x 9 mm |
| Mass, with its cell | 14 g | 16 g | 20 g |
| Own cell | 1S 150 mAh | 1S 200 mAh | 1S 300 mAh |
| Fixing | Foam tape and one strap | 2 x M2 | 4 x M2 |

| Halt switch | Micro | Plus | Pro |
|---|---|---|---|
| Space, x, y, z | 21 x 24 x 3.6 mm | 26 x 24 x 6 mm | 50 x 40 x 12 mm |
| Mass | 8 g | 15 g | 35 g |
| Battery | 6S, 18 to 25.2 V | 6S, 18 to 25.2 V | 12S, 36 to 52.2 V |
| Rating of the transistors | 40 V | 40 V | 80 V |
| Current in hover, calculated | 11 A | 18 A | 22 A |
| **Continuous, without extra cooling** | 30 A | 60 A | 60 A |
| **Peak, 10 s** | 60 A | 120 A | 150 A |
| Loss allowed in hover | 0.3 W | 0.5 W | 0.8 W |
| Power connection | Solder pads 5 x 6 mm, 14 AWG | Solder pads 7 x 8 mm, 12 AWG | M4 studs or pads 10 x 12 mm, 10 AWG |
| Where it cuts | Between battery and autopilot-ESC board. **It also cuts the autopilot**: they are one board | Between battery and ESC. The autopilot stays alive | Between battery and the four ESC. The autopilot stays alive |
| Also | - | - | Fires the parachute 0.3 s after the cut |

The space of the Micro switch is thin: 3.6 mm in all. If it cannot be done, tell the mechanics before making it thicker.

| Connector | Type | Pins |
|---|---|---|
| Halt to switch | JST-SH, 4 pins | 1 SET (on), 2 RESET (off), 3 SENSE (voltage after the switch, divided to 3.3 V), 4 GND of the switch |
| Halt to autopilot, one way | JST-SH, 3 pins, after the opto-coupler | 1 READY (open collector), 2 GND of the autopilot, 3 not used |
| Halt to parachute, Pro | JST-GH, 2 pins, locks | 1 FIRE, 2 return. The maker of the parachute gives the pulse |
| Charging the cell | Taken from the main battery by a small charger, only while the switch is on and the drone is on the ground | No plug |
| Antenna | U.FL, own whip of 2.4 GHz | At 40 mm from the others |

The switch must survive the current of a stop: the motors give energy back when they are cut. Put the surge diodes in the switch, not in Halt.

Proposed behaviour. A safety study must confirm it:

1. The switch keeps its last state. **If Halt loses its supply in flight, the motors go on**, and an alarm is sent. A dead cell must not bring down a healthy drone.
2. To take off, Halt must be alive, paired, over 3.7 V, and its self-test done. The autopilot checks one signal line and refuses to arm without it.
3. Two different messages are needed to fire: ARM HALT and then HALT within 3 s. Both are signed and carry a counter.
4. The one connection to the autopilot is that signal line, through an opto-coupler, and it goes only one way.
5. Nothing in Mirador fires Halt. It is a separate control in the hands of the flight observer.
6. Open question: the range of the Halt link beyond sight. It must be solved before any flight beyond sight.

On a Micro and a Plus, Halt makes the drone **fall**. Fly only where nobody is underneath.

## Nest and feet

The feet are the charging contacts: gold-plated brass domes.

| Nest | Drones | Feet, half distance from the centre (x, y) | Dome radius | Capture radius | Voltage, current limit |
|---|---|---|---|---|---|
| XS | Nano | 31.0, 79.8 mm | 3.1 mm | 22 mm | 13.05 V, 2 A |
| S | Mini, Micro | 50.0, 62.0 mm | 2.7 and 4.2 mm | 31 mm | 17.4 or 25.2 V, 6 A |
| M | Plus | 105.1, 130.0 mm | 6.2 mm | 63 mm | 25.2 V, 10 A |
| L | Pro | 165.0, 190.0 mm | 9.0 mm | 85 mm | 51.0 V, 12 A |

* Left feet are +, right feet are -. Front and rear of a side are joined inside the drone.
* **The contacts are dead until the Nest knows who landed.** It measures the identification resistor between + and - with 3.3 V through 10 kilo-ohm: Nano 1.0 k, Mini 2.2 k, Micro 4.7 k, Plus 10 k, Pro 22 k. Then it sets voltage and current. Any other value: nothing happens.
* It cuts in 10 ms if the current jumps, if a contact passes 60 C, or if the drone reports a problem.
* 51 V is close to the limit of what is considered safe to touch when wet. The L size needs an electrical safety review.
* To land inside the capture radius the drone needs to see the tag. Nano, Plus and Pro look down (the Nano only with its flow sensor: it must be helped by hand at first). **Mini and Micro have no camera that looks down**: until they get one, a person puts them on the Nest.

### Charge board, one in each drone

It takes the current of the four feet to the battery, keeps the cells equal and says which drone it is.

| | Nano | Mini | Micro | Plus | Pro |
|---|---|---|---|---|---|
| Space, x, y, z | 14 x 10 x 3 mm | 18 x 12 x 3 mm | 25 x 20 x 5 mm | 20 x 35 x 6 mm | 22 x 45 x 10 mm |
| Where | Over Pluma | Over the battery | Under the autopilot board | Upper plate, between autopilot and GNSS | Upper plate, between autopilot and parachute |
| Mass, with foot wires | 2 g | 3 g | 8 g | 12 g | 25 g |
| Cells | 3S LiHV | 4S LiHV | 6S | 6S2P | 2 x 6S in series |
| Full voltage | 13.05 V | 17.4 V | 25.2 V | 25.2 V | 2 x 26.1 V at most: **ask the battery maker**; we limit it to 51.0 V |
| Charging current | 0.55 A | 0.85 A | 5 A | 10 A | 12 A |
| Time from 20 % to 100 %, about | 70 min | 70 min | 70 min | 70 min | 100 min |
| Balancing current, each cell | 30 mA | 30 mA | 100 mA | 200 mA | 300 mA |
| Resistor | 1.0 k | 2.2 k | 4.7 k | 10 k | 22 k |
| Foot wires | 26 AWG | 26 AWG | 20 AWG | 18 AWG | 16 AWG |
| To the battery | Solder pads | Solder pads | XT30 | XT30 | XT60 |
| Balance plug | JST-XH 4 | JST-XH 5 | JST-XH 7 | JST-XH 7 | 2 x JST-XH 7 |

* **No voltage on the feet in flight.** The ideal diode blocks the battery. Touching the feet with a wet hand or landing on metal must do nothing.
* The resistor sits between the feet, before the diode, so that the Nest can read it with the drone off.
* A 10 k thermistor on the battery. Charge only from 0 to 45 C.
* It says *charging*, *full* or *fault* to Ave by one serial line of 3.3 V, 9600 baud: JST-SH, 3 pins (TX, GND, 3.3 V in). On the Nano and Mini, two pads.
* The Nest never charges a drone with its motors armed: Ave opens the board first.

## Sensors and cameras

| | Camera | Sees | Plug |
|---|---|---|---|
| Nano, Mini | OV3660 on the XIAO | Forward, about 66 degrees | On the board |
| Micro | Visible and 256 x 192 thermal | Forward | MIPI 22 pins, USB 2.0 |
| Plus | 2 fisheyes of 220 degrees, top and bottom, and thermal | All around | 2 x MIPI, USB 2.0 |
| Pro | The same, and a gimbal with 10x zoom | All around and far | Ethernet for the gimbal |
| Centinela | One 360 camera, looking down | All around, except about 15 degrees behind its own mast | PoE |

The Pro's gimbal rail: 40 x 40 mm, 4 x M3, up to 900 g. The lidar below: 30 x 30 mm, 4 x M2.5.

## Power

| | Battery | Plug | Rails |
|---|---|---|---|
| Nano | 3S LiHV 550 mAh | XT30 | 5 V 2 A from the autopilot |
| Mini | 4S LiHV 850 mAh | XT30 | 5 V 2 A from the autopilot |
| Micro | 6S1P 21700, 5 Ah | XT60 | 5 V 2 A autopilot, 5 V 3 A computer |
| Plus | 6S2P 21700, 10 Ah | XT60 | 5.2 V 6 A, 12 V 2 A |
| Pro | 2 x 6S 22 Ah in series | XT90S anti-spark | 5.2 V 6 A, 12 V 5 A |

The computer never shares a rail with the autopilot.

## Centinela

| | |
|---|---|
| Mast | Steel tube 76.1 mm outside, 5 mm wall, 5 m |
| Joint at both ends | Sleeve 88.9 x 4 mm, six M10 set screws at 25 Nm and one M10 bolt through |
| Base plate | 300 x 300 x 12 mm, 4 x M20 on 210 x 210 mm |
| Head plate | 150 x 150 x 8 mm, 4 x M10 on 110 x 110 mm |
| Supply | PoE++ (802.3bt, 60 W) on one cable, or 24 V DC |
| ARIS | ARIS Classic, 76 x 50 mm, 4 x M2.5, radio 1 backbone, radio 2 (SX1276 in the slot) flock |
| Coaxial | 2 x N male, LMR-400, with a gas arrester at the box |
| Earth | 16 mm2 copper, by an electrician |

## Marking plate

The radio cannot be seen, so its marking is on the case. The rules are those of [ARIS compliance](https://github.com/aris-radio/documentation) and [our brand page](../brand/README.md).

| | Plate | Place |
|---|---|---|
| Nano | 27 x 18 mm | Under the battery cradle |
| Mini | 28 x 18 mm | Belly |
| Micro | 36 x 22 mm | Belly |
| Plus | 44 x 28 mm | Belly |
| Pro | 56 x 34 mm | Belly |
| Centinela | 72 x 44 mm | Shield of the equipment box, riveted |

From left to right: **place for the seal of the ARIS Alliance** (12 mm or more), then model and revision (`QN050 rev A`), `ARIS v3`, band, maker and serial number. The drones have a recess 0.6 mm deep for it.

**The seal's place is empty today.** The seal means *verified*, and none of our models is. Artwork for prototypes: `marking/`.
