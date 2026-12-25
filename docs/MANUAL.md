# Oroneta product manual

For whoever installs and operates a site. **Draft for prototypes: nothing here has flown, no product is certified or verified, and every figure is calculated.**

## The products

| Model | Name | For | Radios | Weight | Hover, 20 % of battery kept | Nest |
|---|---|---|---|---|---|---|
| QN020 | Nano | Indoors | 1 | 174 g | 6 min | XS |
| QN035 | Micro | A fast first look | 1 | 244 g | 13 min | S |
| QN050 | Mini | Rounds and alarm checks | 1 | 1053 g | 20 min | S |
| QN100 | Plus | 360° patrol. Can repeat orders | 2 | 2574 g | 25 min | M |
| QN210 | Pro | Long watch. Can repeat orders | 2 | 8942 g | 45 min | L |
| Centinela | - | The tower. Joins the drones to the site's network | 2 | - | - | - |

Calculated, with errors of 20 % expected: [how](../hardware/CALCULATIONS.md). Wind and cold make them shorter.
The plate on each unit says model, revision, band, maker and serial number. The number is the year and week when it was made, a dash, and four digits: `2601-0007`.

## The radio

Orders, position and alerts go by ARIS radio, protocol version 3. Video goes by another link.
The radio module needs the ARIS firmware 2.4.2 or later. The installer refuses an older one.

| Network | Who is in it | Profile |
|---|---|---|
| Flock | Every drone and every Centinela | FSK50: 50 kbit/s, near |
| Backbone | Centinelas, Plus and Pro | LoRa, SF7: slower, farther |

No node forwards the messages of others by itself.

### Regions

The region sets frequency, power and airtime. **The operator checks which one is lawful in the country, on the day of the installation.**

| Region | Frequency | Power limit | Airtime |
|---|---|---|---|
| `EU868` | 868.3 MHz | 14 dBm | 1 % |
| `EU869` | 869.525 MHz | 27 dBm | 10 % |
| `EU433` | 433.575 MHz | 10 dBm | 10 % |
| `US915` | 914.2 MHz | 20 dBm | No limit |
| `AU915` | 921.4 MHz | 20 dBm | No limit |
| `AS923` | 923.2 MHz | 13 dBm | 1 %, and 400 ms for each transmission |
| `IN865` | 865.4 MHz | 20 dBm | No limit |
| `KR920` | 922.1 MHz | 10 dBm | Listens first |

From the [public table of ARIS](https://github.com/aris-radio/documentation/blob/main/src/build/regions.md). It is not legal advice.

* **Planned for Europe:** `EU868` for the flock and `EU869` for the backbone, at 14 dBm. The number of drones has only been simulated there.
* The antennas and the radio module are for one band. A unit marked 868 MHz does not work in a region of 433 or 915 MHz.
* An antenna with gain: say its gain to the installer (`--antenna-dbi`), and the radio lowers its power by the same.
* The installer has no setting for the frequency. Do not set one with other tools: it can be against the law.

### Consumption

| | Figure | |
|---|---|---|
| Radio of a Nano, Micro or Mini, receiving | 41 mA at 5 V | Calculated |
| The same, transmitting at 20 dBm | 151 mA at 5 V | Calculated. The installer sets 14 dBm or less, which needs less |
| Radio with two modules (Plus, Pro, Centinela) | Unknown | To be measured |
| A whole drone | Its battery in the times of the first table | Calculated |
| Centinela without supply | About 7 h with its 256 Wh battery. 5 h with the lamp on | Calculated at 20 °C |

## Join a network

A new unit has no key, and does nothing by radio. It joins by cable, at the site. You need a computer with Python, `arisr` (the [public tool of ARIS](https://github.com/aris-radio/lib-arisr-c), folder `python`) and this repository.

| Step | Command, in `tools/provision` |
|---|---|
| 1. The no-fly zones of the site | `pnpm --filter @oroneta/server --silent no-fly > no-fly.txt` |
| 2. The site, once. It creates the keys | `./provision.py init ../../spec/port-llevant.json --no-fly no-fly.txt` |
| 3. Rehearse, with a pretend module | `./provision.py unit CN-01 --serial 2601-0001 --dry-run` |
| 4. First the Centinelas | `./provision.py unit CN-01 --serial 2601-0001 --port /dev/ttyUSB0` |
| 5. Then the drones, one by one | `./provision.py unit mini-1 --serial 2601-0007 --port /dev/ttyUSB0` |
| 6. Load the file of each drone in Ave | `private/SITE/conf/mini-1.conf` |
| 7. In ArduPilot: `private/SITE/conf/mini-1.parm`, the fence and the zones | [Why, and the other parameters](../firmware/SITL.md#parameters) |
| 8. Check each unit | One signed message, cut the power, and another one |

* After adding a Centinela, load the files again in every drone. A drone obeys only the Centinelas of its list.
* `--repeats`: a Plus or a Pro that repeats orders for others. As few as possible.
* **The keys** are in `private/`, on that computer. The program never shows them. Keep a copy in a safe place: without it, every unit has to be set by cable again.
* There are two keys, one for each network. A lost Nano, Micro or Mini does not give away the backbone.

## Leave a network

A unit that has the key can listen and speak until the key changes. So to leave means **a new key for the others**.

| When | Do |
|---|---|
| Lost, stolen or sold | **The same day:** `./provision.py rekey --lost mini-1 --port /dev/ttyUSB0`, with the module of any other unit. If the lost one is a Plus, a Pro or a Centinela, with that of a Centinela |
| Some unit does not answer | The key has not changed. Switch it on and repeat. Or `--leave-out`: that one will need the cable |
| Goes to repair | The same. It comes back as a new unit, and `--replace` writes over its old network |
| Before giving it to anybody | Erase its radio module. See the next section |

Then load the new files in every drone: the lists have changed.

## Key and updates

* **Read protection.** The radio module of ARIS leaves the maker without it. With the unit open and a cable, somebody could read the key. The factory has to turn it on (level 1), and today this is not tried on any real module.
* With the protection on, a module has to be erased whole before a new firmware. That also erases the key: join again.
* Ave and the Centinela are updated by cable. There is no update by radio.
* To say that you found a weakness: there is no address yet. It has to exist before the first sale.

## Before each flight

1. The law of the place, and the authorisation of the operation. [What each country asks for](regulation/README.md).
2. The drone in its nest says the same version of the no-fly zones as the server. If not, it does not take off.
3. Propellers, battery and the space over the nest.
4. A person is responsible. The drone proposes, that person decides.

**If the radio is lost**, the drone holds for about a minute and then comes home alone. If its battery is low, it comes home at once.
**Do not fly two real drones at the same height yet.** The [reserved way home](../spec/HOME.md) keeps them apart in simulation. If the program on board stops, the autopilot first climbs to a height of its own and then comes home. That makes a crossing less likely, not impossible.
