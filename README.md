# Oroneta demo

The control panel of Oroneta, with a simulated port, running in your browser: **<https://oroneta.github.io/oroneta/>**

There is nothing to sign in to. Press **Send an intruder**: a camera on a tower sees somebody, a drone goes to look, and you decide. Then start a fire, switch off a tower, cut the network, or give an order and read it byte by byte on its way from tower to tower.

It is the same panel that a port uses, with the same engine and the same radio code. The radio is [ARIS](https://github.com/aris-radio), open and created for this project. The port, the flights and the radio waves are simulated, the people are examples, and the pictures of the drones are renders of the design. Nothing is kept or sent: opened again, it starts from zero.

**Read about it:** [the documentation](https://oroneta.github.io/oroneta/docs/) explains how it works, the drones, the towers and the radio.

This branch only holds the built page, with the documentation in `docs`. The source is in the branch [main](https://github.com/oroneta/oroneta), in `apps/live`.

- `aris-air.wasm` is GPL-2.0-or-later and links the library of ARIS. Its source is in [`aris-air-source`](aris-air-source) and in [lib-protoarisr-c](https://github.com/aris-radio/lib-protoarisr-c/tree/2c6c58f3103f1f522c7d13da1ce5fa882c1a2438), at the commit `2c6c58f`, the library of the ARIS firmware 2.4.2.
- Everything else: (c) Oroneta, all rights reserved.
