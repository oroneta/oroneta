# Oroneta product manual

For whoever installs and operates a site. **Draft for prototypes: nothing here has flown, no product is certified or verified, and every figure is calculated.**

## The products

| Model | Name | For | Radios | Weight | Hover, 20 % of battery kept | Nest |
|---|---|---|---|---|---|---|
| QN020 | Nano | Indoors | 1 | 153 g | 8 min | S |
| QN035 | Micro | A fast first look | 1 | 227 g | 12 min | S |
| QN060 | Mini | Rounds and alarm checks | 2 | 990 g | 24 min | S |
| QN100 | Plus | 360° patrol. Can repeat orders | 2 | 2924 g | 26 min | M |
| QN210 | Pro | Long watch. Can repeat orders | 2 | 8416 g | 46 min | L |
| Centinela | - | The tower. Joins the drones to the site's network | 2 | - | - | - |

Calculated, with errors of 20 % expected: [how](../hardware/CALCULATIONS.md). Wind and cold make them shorter.
The plate on each unit says model, revision, band, maker and serial number. The number is the year and week when it was made, a dash, and four digits: `2601-0007`.

## The radio

Orders, position and alerts go by ARIS radio, protocol version 3. Video goes by another link.
The radio module needs the ARIS firmware 2.4.2 or later. The installer refuses an older one.

| Network | Who is in it | Profile |
|---|---|---|
| Flock | Every drone and every Centinela | FSK50: 50 kbit/s, near |
| Backbone | Centinelas, Mini, Plus and Pro | LoRa, SF7: slower, farther |

No node forwards the messages of others by itself.
A drone with two radios goes on by the backbone if the flock does not work or somebody jams it. A Nano or a Micro then comes home by itself.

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

* **Planned for Europe:** `EU868` for the flock and `EU869` for the backbone, at 14 and 17 dBm. The number of drones has only been simulated there.
* The antennas and the radio module are for one band. A unit marked 868 MHz does not work in a region of 433 or 915 MHz.
* An antenna with gain: say its gain to the installer (`--antenna-dbi`), and both radios lower their power to the limit of the strictest region, less that gain.
* The installer has no setting for the frequency. Do not set one with other tools: it can be against the law.

### Consumption

| | Figure | |
|---|---|---|
| Radio of a Nano or a Micro, receiving | 41 mA at 5 V | Calculated |
| The same, transmitting at 20 dBm | 151 mA at 5 V | Calculated. These send at 14 dBm or less, which needs less |
| Radio with two modules (Mini, Plus, Pro, Centinela) | Unknown | To be measured |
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
| 8. Only the Nano: `private/SITE/conf/rings.lua` to the folder `APM/scripts` of the card of the autopilot. Its rings are open. Without this program it does not arm | [What it does](../firmware/README.md#open-rings) |
| 9. Only the Pro: calibrate the current sensor against a meter, in ArduPilot (`BATT_AMP_PERVLT`, `BATT_AMP_OFFSET`), before the first flight | `MOT_BAT_CURR_MAX` 60 protects its battery only with a true current: 60 A without end, 90 A for 15 s |
| 10. Only drones with the sensor that looks down | [Measure the nest first](#a-nest-with-a-beacon) |
| 11. The nests, after their drones | [How](#install-a-nest) |
| 12. Check each unit | One signed message, cut the power, and another one |

* **A Mini, a Plus, a Pro and a Centinela need a radio module with two radios.** The installer refuses one with a single radio.
* **All the units of a site have to be set with the same version of the installer.** A site from before 26 December 2026: set every radio again with `--replace`, and load both files again in every drone.
* **No more than 70 drones in one place,** if most of them have two radios. [Simulated](../radio/RESULTS.md#where-it-breaks).
* After adding a Centinela, load the files again in every drone. A drone obeys only the Centinelas of its list.
* `--repeats`: a Plus or a Pro that repeats orders for others. As few as possible.
* **The keys** are in `private/`, on that computer. The program never shows them. Keep a copy in a safe place: without it, every unit has to be set by cable again.
* There are two keys, one for each network. A lost Nano or Micro does not give away the backbone.

## Install a nest

Only Nest S (Nano, Micro, Mini) and Nest M (Plus) have a controller. Each landing place has its own, with its own radio and its own token. **The board does not exist yet: this is how its program works.**

| Step | Do |
|---|---|
| 1. Its number | `./provision.py serial NEST-S`, or `NEST-M` |
| 2. Its radio and its token, after its drones | `./provision.py unit NI-06/2 --serial 2601-0001 --server wss://centinela.example:8443 --port /dev/ttyUSB0`. The number after `/` is the landing place. A nest with one place has none: `NI-04` |
| 3. If the certificate of the server is your own | Also `--ca FILE`, the first time |
| 4. The server | Give it the content of `private/SITE/nests.json` as `ORONETA_NESTS` |
| 5. The nest, by USB | `conf`, then the lines of `private/SITE/conf/NI-06-2.conf`, then a line with only a dot. It says `saved` |
| 6. Check | Empty: no light. A drone on it: green in less than half a minute |

* **`nests.json` and the files of the nests are secret**: they have the tokens. Do not send them by mail.
* A new drone, or a changed radio: load the file of the nests again. A nest only charges the drones of its list.
* It charges without server and without network.

| Light | Meaning |
|---|---|
| None | Empty, or it is testing |
| Green, slow | Charging |
| Green | Full |
| Amber, slow | It waits, and tries again alone. The panel says why |
| Amber | Broken. It stays dark until a person looks at it and switches it off and on |

| The panel says | Do |
|---|---|
| 1. The drone does not answer | Is the drone on, and in the list of this nest? Is a pilot in command? |
| 2. Too much to one side | Lift it and put it in the middle, along the strips |
| 3. Salt water or dirt | Rinse the deck with fresh water. It does not have to be dry: a Micro, a Mini and a Plus charge in clean rain. Look for metal on it |
| 4. Clean its contacts | Clean the strips and the four feet. It goes on, slowly |
| 5. Too hot | Wait. Is the fan turning? |
| 6. The battery does not accept charge | Too cold, too hot or damaged. The drone says which |
| 7. Not for that model | Take it to its own nest |
| 8. On hold | Somebody stopped it from the server. It ends alone after a day |

**The shell of a Nest on a post** opens and closes by itself. The card of the Nest shows it. [Its rules](../spec/NEST.md#the-shell-on-a-post).

| The shell | Do |
|---|---|
| Stays open over a drone that you have put there | Nothing. The drone learns where it stands in its first flight |
| Stays open over a drone that has landed | Look if it stands in the middle, and if a branch or ice is in the way |
| Does not move in strong wind | Nothing. Over 20 m/s it does not begin to move |
| Stuck | Take away what stops it, then press its button. Keep your hands out: it moves at once. Until then its drones do not leave, and others take their work |
| 9. Reversed or shorted | Take the drone away. A tool on the deck? If not, its charge board is damaged |
| 20, 21, 22, 26, 27 | The strip switch board or its cable. **Do not use the nest** |
| 23 | The charger or its switch. **Do not use the nest** |
| 24 | The landing light is broken. It still charges |
| 25 | The 36 V or the 12 V supply |

**Lost or stolen nest:** `./provision.py rekey --lost NI-06/2`, as with a drone, and give `nests.json` to the server again. The same day.

## A nest with a beacon

A Nano, a Micro or a Mini with the infrared sensor lands on Nest S while it sees the beacon. If it does not see it, it lands on the **safe place**. **Leave this off until the program of the sensor exists and you have tried it with a pilot beside you.**

| In the site file, of the nest | Measure |
|---|---|
| `pos` | The centre of the deck |
| `headingDeg` | How the strips lie, in degrees from the north. Either end is good |
| `safePlace` | A flat and free place, 5 to 30 m from the nest, where a drone can wait for a person. Not in a no-fly zone |

Then `"nestSensor": true` in each drone that has the sensor, and `./provision.py conf` again. Load both files of the drone.

## Leave a network

A unit that has the key can listen and speak until the key changes. So to leave means **a new key for the others**.

| When | Do |
|---|---|
| Lost, stolen or sold | **The same day:** `./provision.py rekey --lost micro-1 --port /dev/ttyUSB0`, with the module of any other unit. If the lost one is a Mini, a Plus, a Pro or a Centinela, with that of a Centinela |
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
