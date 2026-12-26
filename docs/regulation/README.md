# Regulation: what it takes to fly and to sell

Checked on 24 December 2026. **This is not legal advice.** An aviation lawyer reviews it, and we ask the authority in writing, before we sign a contract or fly in a port.

Every figure is one of three things: **fact** (linked), **calculation** (ours, shown) or **estimate** (ours, with no quote behind it yet).

The launch market is the European Union. Spain is the worked example, because we are there. [Other markets](#other-countries) are at the end.

## The short version

1. **We can test now in open country**: drone in sight, below 120 m, more than 150 m from homes, shops, industry and leisure areas.
2. **We cannot do that in a port.** A home-built drone there needs an authorisation from the aviation authority, and permission from the port.
3. **One pilot with several drones needs an authorisation.** There is no shortcut.
4. **The Spanish authority has six months to answer. No answer means no.**
5. **A licensed security guard does the watching**, not Oroneta.
6. **5 GHz Wi-Fi between a drone and a fixed tower is not legal in the EU.** We start with 2.4 GHz, on a module that can be replaced.
7. **The United States is closed** to a new drone built abroad, unless it gets an exemption.

## Words you need

| Word | Meaning |
|---|---|
| **EASA / AESA** | The European agency that writes the technical rules / the Spanish agency that authorises flights |
| **UAS** | The drone and everything that controls it |
| **VLOS / BVLOS** | The pilot sees the drone with their own eyes / does not |
| **SORA** | The method that works out how risky a flight is and what must be proven |
| **SAIL** | The result of a SORA, from I to VI. Higher means more proof |
| **Class mark** | Label C0 to C6. The maker puts it on a drone that meets a list of requirements |

## Flying: open or specific

There is a third category, *certified*, for carrying people or very dangerous goods. It is not ours.

| | Open | Specific |
|---|---|---|
| Permission first | No | Declaration or authorisation |
| In the pilot's sight | Always | Can be BVLOS |
| Height | Up to 120 m | What the permission says |
| One pilot, several drones | No | Yes, with an authorisation |
| Good for | Tests in the field | The product |

Sources: [Regulation 2019/947](https://eur-lex.europa.eu/eli/reg_impl/2019/947/2025-05-01) and [AESA's authorisation guide, ed. 13](https://www.seguridadaerea.gob.es/sites/default/files/UAS-OPR-P01-GU04_Ed.13_Guia.presentacion.autorizacion.pdf).

### Three doors into the specific category

| Door | How it works | For us? |
|---|---|---|
| **Standard scenario STS-02** | You declare it and fly. BVLOS up to 1 km from the pilot, or 2 km with observers | Only in sparsely populated places, over ground we control, **one drone per pilot**, with a **C6** drone. It may fit a solar plant. Not a port |
| **Pre-studied case (PDRA)** | The authority has already analysed some typical flights | Check each site against the list |
| **Authorisation with a SORA** | Full analysis of the flight | **Our way** in a port and for the swarm |

Sources: [2019/947, appendix 1](https://eur-lex.europa.eu/eli/reg_impl/2019/947/2025-05-01) and [AESA, specific category](https://www.seguridadaerea.gob.es/es/ambitos/drones/operaciones-uas-drones/operaciones-con-uas-drones---categoria-especifica).

**The SORA version in force is 2.5**, [adopted by EASA in 2025](https://www.easa.europa.eu/en/document-library/agency-decisions/ed-decision-2025018r). [AESA](https://www.seguridadaerea.gob.es/en/content/aplicacion-de-la-metodologia-sora-25) stopped taking 2.0 applications in November 2025. Do not use old templates.

### BVLOS and the swarm

- AESA calls several drones under one pilot a swarm. It asks for **test flights first**, and those test flights need their own authorisation ([guide, ed. 13](https://www.seguridadaerea.gob.es/sites/default/files/UAS-OPR-P01-GU04_Ed.13_Guia.presentacion.autorizacion.pdf)).
- The application states how many drones each pilot has, for example 1:3. AESA approves that number.
- **Automatic is not autonomous.** In the law, autonomous means the pilot *cannot* step in. Oroneta is automatic: a named pilot can always hold, return or land a drone.
- Time: **up to 6 months (fact)**. Silence means **refused** ([Royal Decree 517/2024, art. 64](https://www.boe.es/buscar/act.php?id=BOE-A-2024-11377)).
- It is rare, not impossible. In a 2026 presentation, [AESA](https://www.seguridadaerea.gob.es/sites/default/files/04_Aeronaves_no_tripuladas.pdf) counts 500 authorised operators, 39 of them for BVLOS (fact).

## A port has four layers of permission

All from [Royal Decree 517/2024](https://www.boe.es/buscar/act.php?id=BOE-A-2024-11377).

| Layer | What it asks |
|---|---|
| **The port** (art. 39) | It is a protected zone: the site, 10 m around it, and at least 50 m above its highest point. The owner must give express permission. This ban does not apply when the port itself flies, directly or indirectly, to do its job |
| **Urban area** (art. 40) | An industrial area with road access, pavements, drains and street lights counts as urban. Tell the Interior Ministry 5 calendar days before. Each notice covers 5 days |
| **Airport or heliport nearby** (art. 41) | From the ground up: 6 km from the runway ends and 5 km to each side. Above 45 m it grows to 10 and 7.5 km. Heliports: 2.5 km. **Look for a heliport inside the port** |
| **Controlled airspace** (arts. 42-43) | In sight and up to 60 m, no coordination if no aerodrome zone applies. BVLOS: agree it with air traffic control, which has one month to reply |

The Spanish ports body published a [guide to drones in ports](https://www.puertos.es/en/comunication/puertos-del-estado-launches-guide-support-safe-integration-drones-ports) in July 2026. Read it before the first meeting with a port.

## Which path each drone takes

Mass and speed are targets from [`spec/fleet.json`](../../spec/fleet.json).

| Model | Mass | Test today | To sell with a class mark | In the port |
|---|---|---|---|---|
| **Nano** QN020 | 160 g | Inside an empty building | If it is **only for indoors**, it is outside [Regulation 2019/945](https://eur-lex.europa.eu/eli/reg_del/2019/945/2025-05-01) and needs none | Indoors: owner's permission and workplace safety. Outdoors: specific |
| **Micro** QN035 | 245 g | Open A1, while under 250 g **and under 19 m/s** | C0 or C1 | Specific. Lowest ground risk while it weighs 250 g or less |
| **Mini** QN060 | **989 g, calculated from the [parts list](../../hardware/qn060/BOM.csv)** | Open A3, open country | C1 needs under 900 g and 19 m/s, so it does not fit. **C6 does** | Specific, SORA |
| **Plus** QN100 | **2.92 kg, calculated from the [parts list](../../hardware/qn100/BOM.csv)** | Open A3 | C2 (under 4 kg) and C6 | Specific, SORA |
| **Pro** QN210 | 9.5 kg | Open A3, with more space | C6 (under 25 kg) | Specific, SORA. One step more ground risk, for its size |

**The Micro has 5 g to spare.** One heavier antenna and it loses its best advantage: up to 250 g and 25 m/s, SORA gives it the lowest ground risk however many people live below, except over crowds.

**Home-built means for our own use.** The A1 and A3 rows above stop applying to a drone that we sell without a class mark.

### SAIL, worked out

This is **our calculation**, not an answer from AESA. Tables from [SORA 2.5](https://www.easa.europa.eu/sites/default/files/dfu/annex_to_ed_decision_2025-018-r_1_2.pdf). It assumes fewer than 500 people per km² (estimate, to be measured at each port).

| | Ground risk at start | After measures | SAIL in quiet air (ARC-b) | SAIL in ordinary air (ARC-c) |
|---|---|---|---|---|
| Micro | 1 | 1 | II | IV |
| Mini | 4 | 3, flying when few people are out | II | IV |
| Plus | 4 | 3, the same | II | IV |
| Pro | 5 | 3, the same plus a proven parachute | II | IV |

**The air decides, not the ground.** SAIL II is within reach of a small company. SAIL IV asks for a design verification report from EASA and a safety management system. The plan depends on showing that few aircraft fly low over the port, or on keeping them apart.

### What the drones must carry

| Part | Why |
|---|---|
| **Direct remote identification**: the drone broadcasts who it is | Mandatory in the specific category below 120 m since 2024 ([UAS.SPEC.050](https://eur-lex.europa.eu/eli/reg_impl/2019/947/2025-05-01)). In our design, every outdoor drone has a separate module for it |
| **Flight termination**, independent of the autopilot | Required for C6 ([2019/945, part 17](https://eur-lex.europa.eu/eli/reg_del/2019/945/2025-05-01)), and useful in a SORA. Our design has it on Plus and Pro. **Mini needs it too if we want its C6 mark** |
| **Programmable limits** that the drone cannot cross | Required for C6. Matches our safety rule 7 |

### What is coming

EASA has proposed ([Opinion 06/2026](https://www.easa.europa.eu/en/document-library/opinions/opinion-no-062026), [summary](https://www.unmannedairspace.info/uncategorized/easa-proposes-wide-range-of-amended-rules-to-tighten-security-of-drone-operations-in-the-eu/)) lowering the limit for registration and remote identification from 250 g to **100 g**, and blocking take-off if no operator number is loaded. It is a proposal. Design for it now: it touches Nano and Micro.

## Operator, pilots, insurance

| What | Detail |
|---|---|
| **Operator registration** | Before the first outdoor flight. The number goes on every drone |
| **Pilots** | Online A1/A3 exam to start. For BVLOS, the training named in the authorisation |
| **Insurance** | In Spain, under 20 kg: mandatory in A2 and in the whole specific category ([art. 8](https://www.boe.es/buscar/act.php?id=BOE-A-2024-11377)). Not for our A1/A3 tests. **We buy it anyway** |

The operator answers to the authority. **Our choice:** Oroneta during the tests; the customer or its security company once in service.

## Private security: who may watch

[Law 5/2014](https://www.boe.es/buscar/act.php?id=BOE-A-2014-3649), Spain. Other countries have their own version.

| Article | What it says |
|---|---|
| 42 | Watching cameras, *fixed or mobile*, to prevent offences or keep people out **must be done by security guards** |
| 5.2 | Only authorised security companies provide that service |
| 5.1.f | **Installing and maintaining** systems connected to a control centre is private security too |
| 18, 19 | A company that only installs and maintains can start with a declaration, but these activities, and compatible ones, must be its **only** business |
| 6 | Making and selling the equipment is outside the law |
| 42.2 | Filming public roads for private security needs prior authorisation |

Checking the state of an installation is not video surveillance. Other staff can do it.

| Task | Who |
|---|---|
| Make and sell drones, Nests and Mirador (the control panel) | Oroneta |
| Install and maintain what connects to the control centre | A partner security company, or a subsidiary that does only this |
| Watch the screen and decide | A guard from the contracted company, or the port police in their own role |
| Remote pilot | A person trained for it. Whether the same guard can do both is **to be confirmed**: art. 32.2 does not let guards combine unrelated tasks |

**Oroneta does not sell surveillance. It sells the tool.**

## Cameras, people and AI

### Data protection

| Rule | What we do |
|---|---|
| Delete within **one month**, unless it proves an offence ([Organic Law 3/2018, art. 22](https://www.boe.es/buscar/act.php?id=BOE-A-2018-16673)) | Automatic deletion. Shorter by default |
| Public roads only when essential, with more room for transport infrastructure. **Never** the inside of a home (same article) | Fixed mask on the 360 image over everything outside the site |
| Tell people with signs (same article) | A sign at each entrance and on each Centinela (our tower) |
| Impact assessment before starting, if the risk is high. The Spanish regulator [says so for video with AI](https://www.aepd.es/prensa-y-comunicacion/notas-de-prensa/aepd-sennala-garantias-para-incorporar-ia-a-sistemas-videovigilancia) and has a [drone guide](https://www.aepd.es/guias/guia-drones.pdf) | Always done. Without it the pilot project does not start |

The customer is responsible for the data. Oroneta processes it for them, under contract.

### EU AI Act

[Regulation 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) lists high-risk uses in Annex III. In our reading, detecting *a person*, *a boat* or *fire*, without saying who it is, **is not on that list**. These are, or may be banned outright, so we never build them:

- recognising faces, or identifying people at a distance;
- sorting people by sensitive traits;
- reading emotions;
- judging the performance of port workers.

High-risk duties under Annex III apply from **2 December 2027**, after [Regulation 2026/1744](https://eur-lex.europa.eu/eli/reg/2026/1744/oj). If a customer is ever the police, we study it again.

## Radio in the EU

### Command link: 868 and 869 MHz

No licence needed, and we found no ban on carrying it on a drone. [CEPT Recommendation 70-03](https://docdb.cept.org/document/845) says its conditions also apply on board aircraft unless another rule restricts it. Spain: [frequency table 2026, note UN-39](https://www.boe.es/boe/dias/2026/07/17/pdfs/BOE-A-2026-15661.pdf).

| Layer | Band | Most power (fact) | Time on air (fact) |
|---|---|---|---|
| Flock | 868.0-868.6 MHz | 25 mW | 1 % |
| Backbone | 869.4-869.65 MHz | 500 mW | 10 % |

- **1 % is 36 seconds per hour for each node.** Calculation: a status of about 90 bytes takes some 17 ms in FSK50. A drone that keeps half its time for other tasks can send **one every 3.5 s**. If it also repeats for others, far fewer.
- **Nobody protects this band.** If somebody interferes, there is no one to complain to. The SORA must say what happens then.
- ARIS has [no boards built, no measured range and no CE declaration](https://github.com/aris-radio/documentation) today.

### Video: why not 5 GHz

[Decision 2022/179](https://eur-lex.europa.eu/eli/dec_impl/2022/179/2022-11-25), and Spain's [table, note UN-128](https://www.boe.es/boe/dias/2026/07/17/pdfs/BOE-A-2026-15661.pdf):

| Band | Drone | Fixed outdoor tower |
|---|---|---|
| 5150-5250 MHz | Yes, only 5170-5250, 200 mW | **No.** Outdoors the equipment may not be attached to a fixed antenna or fixed infrastructure |
| 5250-5350 MHz | No | No |
| 5470-5725 MHz | **No** | Yes |

**No 5 GHz Wi-Fi band is legal at both ends.** So the video radio is a replaceable module, and [the design](../../spec/ARCHITECTURE.md) starts with 2.4 GHz. The options:

| Option | Power or permission | Use it for | Catch |
|---|---|---|---|
| **2.4 GHz** (UN-85) | 100 mW, no licence | **First version: prototypes and pilot project** | Crowded. About −64 dBm at 500 m with a 10 dBi receiving antenna (calculation, clear view) |
| **2392.5-2400.5 MHz** (UN-50, Spain) | Authorisation. Set aside for drones | Video from drone to tower | Only 8 MHz, shared with others |
| **Private 5G, 4020-4120 MHz** (UN-169, Spain) | Local authorisation | A finished system in a port | Costs more. Use on a flying drone is **to be confirmed** |
| **The port's or an operator's 5G** | Contract | What [Barcelona already does](https://www.portdebarcelona.cat/es/media/8499/download) | Depends on somebody else. Orders still go by ARIS |

### CE mark for the radio

- [Directive 2014/53/EU](https://eur-lex.europa.eu/eli/dir/2014/53/oj): safety, interference, use of the spectrum.
- **Cybersecurity is mandatory since 1 August 2025** for equipment that connects to the internet, with the [EN 18031 standards](https://digital.gob.es/content/dam/portal-mtdfp/avance-digital/telecomunicacion-e-infraestructuras-digitales/areas_interes/equipos-telecomunicacion/documents/Guia-aplicacion-EN-18031.pdf).
- A module with CE does not give CE to the whole product, but it saves tests. **Pluma**, our own board, needs its own.
- *ARIS Certified* is only a proposal: nobody can certify yet. We say "ARIS compatible" once we have tested it. It never replaces CE.

## Selling in the EU

| Rule | What it asks of us | When |
|---|---|---|
| [2019/945](https://eur-lex.europa.eu/eli/reg_del/2019/945/2025-05-01), class marks | Needed for the open category and for STS. **Not** to fly under a SORA authorisation. For C6 the maker can self-declare only by applying harmonised standards wherever they exist. If not, a notified body | Now |
| [Machinery 2023/1230](https://eur-lex.europa.eu/eli/reg/2023/1230) | The **Nest** is a machine: a moving lid can trap fingers. Aviation products are left out only where aviation law covers the same risk | January 2027 |
| [Cyber Resilience Act 2024/2847](https://eur-lex.europa.eu/eli/reg/2024/2847/oj) | Report exploited flaws. Updates for at least 5 years, or the product's life if shorter. It leaves out only products *certified* under aviation law, and ours are not | Reporting since 11 Sep 2026. All of it, 11 Dec 2027 |
| [Batteries 2023/1542](https://eur-lex.europa.eu/eli/reg/2023/1542/oj) | Marking, collection and a QR code. Portable ones must be replaceable by the user | QR from 18 Feb 2027 |
| [Data Act 2023/2854](https://eur-lex.europa.eu/eli/reg/2023/2854/oj) | Customers can take out the data that their equipment generates | Now |
| NIS2 | Spain [has not adopted it yet](https://www.cuatrecasas.com/es/spain/propiedad-intelectual/art/ciberataques-sectores-criticos-espera-nis2). A port may be bound by it and pass duties on to us | Pending |

## Ordered checklist

Costs and times are **estimates**, except AESA's six months. We have no quotes yet.

### Can be done now

| # | What | Who | Time | Cost |
|---|---|---|---|---|
| 1 | Test two ARIS nodes on the ground | Radio | 2 weeks | €100-300 |
| 2 | Register as operator, pass A1/A3 | Each pilot | 1 week | €0-100 |
| 3 | Liability insurance | Management | 1 week | €300-1,500 a year |
| 4 | Remote identification on every outdoor drone | Hardware | 2 weeks | €50-150 each |
| 5 | Fly a Mini in sight, below 120 m, over 150 m from built-up or industrial areas, after checking the official map ([ENAIRE Drones](https://drones.enaire.es)) | Flight | 4 weeks | See the [roadmap](../business/roadmap.md) |
| 6 | Three drones with **three pilots**, one each. First ask AESA whether a shared order changes anything | Flight | 4 weeks | See the roadmap |
| 7 | Nano inside an empty building | Flight | 2 weeks | Rent |

### Before a pilot project in a port

| # | What | Who | Time | Cost |
|---|---|---|---|---|
| 8 | Early meeting with AESA: concept, SAIL, drones per pilot | Management, consultant | 1-2 months | €1,000-3,000 |
| 9 | Agreement with an authorised security company | Management | 2-3 months | €1,000-4,000 |
| 10 | Video on a legal band, measured | Radio | 1 month | €500-3,000 |
| 11 | SORA 2.5 and operations manual | Consultant, flight | 3-5 months | €15,000-40,000 |
| 12 | Authorisation for swarm test flights, then the flights | AESA, flight | Up to 6 months | Fee to be checked |
| 13 | Authorisation for the operation | AESA | **Up to 6 months (fact)** | Fee to be checked |
| 14 | Port permission and air traffic coordination | Port, air traffic control | 1-3 months | — |
| 15 | Data impact assessment and contract | Customer, Oroneta | 1 month | €3,000-8,000 |

### Before selling

| # | What | Who | Time | Cost |
|---|---|---|---|---|
| 16 | Our own block of ARIS message types (see [Trino](../../spec/TRINO.md)) | Radio | Weeks | €0 |
| 17 | CE for radio and cybersecurity: Pluma, Centinela, drones | Laboratory | 3-6 months | €20,000-60,000 |
| 18 | CE for the Nest as a machine | Hardware, consultant | 3 months | €5,000-20,000 |
| 19 | C6 mark for Mini and Plus | Hardware, notified body | 6-12 months | €40,000-120,000 |
| 20 | Process for updates and flaw reports | Software | 2 months | Own work |

## Other countries

The rules do not travel. Neither does the radio.

| | EU (launch) | United Kingdom | United States |
|---|---|---|---|
| **Authority** | EASA and national agencies | CAA | FAA for flight, FCC for radio |
| **Beyond sight** | SORA 2.5 | UK SORA. SAIL II costs **£3,806** for the first application, lasts 12 months ([CAA, 2026/27](https://www.caa.co.uk/drones/specific-category/uk-sora-based-operational-authorisations/charges-for-a-uk-sora-based-operational-authorisation/)) | Waiver to [Part 107](https://www.law.cornell.edu/cfr/text/14/107.205). The new BVLOS rule, Part 108, [had not been published on 7 December 2026](https://dronexl.co/2026/12/07/faa-misses-part-108-deadline-white-house-review-150-days/) |
| **One pilot, several drones** | Authorisation | Authorisation | [Banned by default](https://www.law.cornell.edu/cfr/text/14/107.35), but the FAA [can waive the rule](https://www.law.cornell.edu/cfr/text/14/107.205) |
| **Command radio** | 868/869 MHz | 868/869 MHz on the ground. **In the air, only if [IR 2030](https://www.ofcom.org.uk/spectrum/radio-equipment/short-range-devices?language=en) says so for that band** ([regulations](https://www.legislation.gov.uk/uksi/2021/493/body)). To be confirmed with Ofcom before anything else | 902-928 MHz, up to 1 W, with a [500 kHz signal or frequency hopping](https://www.law.cornell.edu/cfr/text/47/15.247) |
| **What that does to ARIS** | Both layers work | Unknown until Ofcom answers | LoRa at 500 kHz works. **FSK50, our flock layer, is refused by ARIS in this region.** The flock needs another profile |
| **Where it is made** | No general ban | No general ban found | **New drones and critical parts made abroad cannot get radio approval**, unless exempt |
| **Verdict** | Launch | Second, after Ofcom's answer | Not before local assembly and an exemption |

### Where the parts come from is a design constraint

**United States.** Since 22 December 2025, the FCC's Covered List includes [every drone and critical component produced abroad](https://docs.fcc.gov/public/attachments/DA-25-1086A1.txt). It names data transmission devices, communications systems, flight controllers, ground stations, navigation, sensors and cameras, batteries and motors ([definition](https://docs.fcc.gov/public/attachments/DA-26-22A1.txt)). This is about *any* foreign country, Spain included. **A Pluma made in Europe is a foreign critical component.**

The ways out, as [updated in July 2026](https://docs.fcc.gov/public/attachments/DA-26-761A1.txt):

- the Blue UAS list, until 1 January 2028;
- made in the US with more than 65 % domestic cost, until 1 January 2028;
- a Conditional Approval for one product, with a plan to move production to the US. Some have been granted, for example to Air6 System GmbH.

**European Union.** There is no general ban on Chinese drones or parts that we could find. But the Commission's [2026 action plan](https://digital-strategy.ec.europa.eu/en/policies/drone-security) announces risk assessments to avoid *high-risk suppliers*, and a voluntary label for trusted drones is being prepared. Public customers may ask for it.

**So, from the first parts list:**

1. Record the country of manufacture of every part, and of the software in it.
2. For the flight controller, radio, cameras, on-board computer, battery and motors, name a second source outside China.
   **Today the Mini's [draft list](../../hardware/qn060/BOM.csv) names iFlight motors, a MicoAir autopilot, an InfiRay thermal camera and a Radxa computer.** To our knowledge all four are Chinese brands. Country of manufacture is still to be confirmed with each supplier.
3. Never let one part block a country: put radio, camera and computer on swappable boards.
4. Keep customer data in the customer's region.

### What must be a setting, not code

| Setting | Why |
|---|---|
| Radio region, profile, power, time on air, for each layer | 868, 869 or 915 MHz |
| Video band and technology | See the table above |
| Remote identification format | EU, UK and US differ |
| Highest altitude, distance to people, speed | 120 m in the EU; 400 ft in the US |
| **Most drones per pilot** | Set by each authorisation. The server enforces it (`maxDronesPerPilot`) |
| Zone map source | Each country publishes its own |
| How long images are kept, and masks | One month in Spain |
| Who may see live video | A guard in Spain |
| Units, language, time zone | People |

Each country is a **profile**, signed and loaded on the drone. With no valid profile, it does not take off.

## What we could not confirm

- The amount of AESA's fees.
- Whether a guard can also be the remote pilot during a shift.
- Whether 4020-4120 MHz private 5G may be used on a flying drone.
- Whether the UK allows 868/869 MHz short-range devices in the air. Ofcom's site refused our automated reading.
- How AESA will classify the air above a real port below 60 m.
