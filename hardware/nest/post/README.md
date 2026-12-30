# Nest S on a post

The Nest S outdoors stands on a post, like a street lamp, 4.6 m over the ground. A white shell keeps the drone dry and shaded. When the drone has to leave, the shell opens in two halves, like wings, and the sky above is free.

> **Design, checked by computer.** Everything here is calculated or drawn, nothing is measured.

![The shell closed](render/closed.png)

![The shell open](render/open.png)

| | |
|---|---|
| Deck | The one of the [Nest S](../README.md), without its feet |
| For | Micro and Mini |
| Height of the deck | 4.6 m |
| Shell, closed | 664 x 648 mm, 340 mm high |
| Shell, open | 664 mm x 1.95 m. Nothing is higher than the rim of the deck |
| Post | Steel tube 114.3 x 4 mm, galvanised, with a hinged base |
| Head, all included | 22.2 kg |
| Parts, on top of the 924 EUR of the Nest S | about 1202 EUR, without the concrete |

`python nest/post.py all` makes the drawings, the parts list and the figures again.

## Why up high

* The drone leaves and arrives above vehicles, fences and goods, not between them. The ground below stays free of people while it does.
* Its antennas see further. A Nest on the ground needed another post for them.
* Water, sand and hands stay away from the contacts.
* One lamp more for the site, with the same look as the [Centinela](../../centinela/README.md).

## The shell

* **Two halves of glass fibre, 3 mm, white.** Radio and GNSS go through it. Each one turns 178 degrees on its long side and hangs beside the deck.
* **One worm gear motor for each half.** It holds its place without power. Weight and wind of 15 m/s need 8.6 Nm, and the motor gives 40.
* **It opens in 6 seconds.** It moves in wind up to 20 m/s.
* **Its own board**: the [shell board](../../boards/nest-shell/README.md) moves the motors, reads the switches and looks after the battery. Its program is [tested](../../../firmware/nest/core/shell.c) on a pretend shell, with the rules of [spec/NEST.md](../../../spec/NEST.md#the-shell-on-a-post).
* **Its own battery**: about 10 hours of shell, landing lights and radio in a power cut.

## Rules of the shell

1. **Doubt means open while a drone is in the air.** The shell opens when a drone is on its way and stays open until that drone stands on the deck with its motors off.
2. **The landing lights have power only if both halves are fully open.** Two switches in their wire do it, not a program. Without lights the drone does not come down: it goes to its safe place, as it does today.
3. **No take-off without both switches.** The drone gets its order when the two halves are fully open.
4. **It closes only over a drone that stands well.** Within 80 mm of the middle, and with both light barriers free. A Mini is then clear of the shell with its propellers in any position. If not, it stays open, charges the drone, and tells the panel.
5. **It stops when it touches something**, by the current of its motors, and goes back.
6. **Before a storm it closes**, with the drone inside. Over 20 m/s it does not move.

In the [simulated landings](../../../firmware/SITL.md#landing-on-the-nest) the furthest one was 45 mm from the middle.

| Closed over | Free around it, in the middle | 80 mm off | Fits up to |
|---|---|---|---|
| Nano | 241 mm | 161 mm | 160 mm |
| Micro | 192 mm | 112 mm | 160 mm |
| Mini | 103 mm | 22 mm | 90 mm |

## Heat

With the shell closed the drone is in the shade, and the fan of the Nest brings in air from below. In full sun the air inside is about 6 °C warmer than outside, with these assumptions: white takes 30 % of the sun, a light breeze, 31 W of losses. Measure it on the first one, with a full charge at noon.

## Wind

| | |
|---|---|
| Wind of 150 km/h, shell closed | 860 N, and 2467 Nm at the base |
| Stress in the post | 67 MPa. The steel bears 235 |
| Pull on each of two anchor bolts, factored | 8.4 kN |
| The deck moves, at 12 m/s with the shell open | 2.6 mm |
| Natural frequency | 3.2 Hz |

**An engineer must sign post and foundation for each site**, as with the Centinela.

## Install and service

1. Concrete block, four M20 anchors and the hinged base, with the post lying down.
2. On two trestles: the cross on the post, the deck on the cross, bowl, band and the two halves. Shims under the deck give it its fall of 3 degrees to the tail; the bowl drains round the post.
3. The 36 V supply, breaker and surge protection go in the cabinet at the foot. Only 36 V and the network cable climb.
4. Antennas on two short arms, 1 m and 2 m below the deck.
5. Raise it with the winch. Nobody below, wind under 8 m/s.
6. Nothing taller than the deck within 1.5 m. Keep people from standing under it while a drone lands.

**To clean the strips or change a part, lay the post down** with the winch: two people, about half an hour (estimate). The strips stay cleaner under the shell, so ask the Nest: it says when a contact gets worse.

## First test

1. 5000 openings with sandbags of 0.5 kg on each half. Current of the motors at the start and at the end.
2. A foam drone at 80 mm from the middle: the shell must not touch it. At 120 mm: it must not close.
3. Cut the power with the shell half open. It must finish opening.
4. Take the wire off one switch: the landing lights must stay dark.
5. An arm of foam between the halves: it must stop and go back.
6. Ten minutes of water from a hose with the shell closed: the deck must stay dry. Then a night at -5 °C, wet: it must open.

## Still to draw

* The same head for the Nest M, larger. Until then the Plus uses the low Nest M.
* The bracket of the hinges, with the maker of the shell.
* The feed of the lamp ring, 10 W. It is not on the shell board: the lamp goes out in a power cut, and the battery is for the shell.

The full list of parts is in [BOM.csv](BOM.csv).
