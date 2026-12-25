# Charge boards that are not designed yet

Only the [6S board](../charge-6s) is drawn, for the Mini and the Plus. The others are missing for a reason, and a schematic now would only look finished.

| Drone | Why there is none | What unblocks it |
|---|---|---|
| **Pro**, 12S, 50.4 V, 22 A | 50 V on bare feet, outdoors and in the rain, needs a decision on touch safety, not only parts. The limits of its battery are not confirmed. 22 A needs two transistors in parallel at each place and several watts of balance | A safety engineer, and the battery chosen with its data sheet |
| **Micro**, 4S high voltage, 17.4 V, 1.7 A | Its cells go up to 4.35 V. We found no balancer and no over-voltage protection for 4.35 V in stock. With the parts of the 6S board the cells would never be full, or would have no protection of their own | A part for 4.35 V in stock, or a battery of 4.2 V |
| **Nano**, 3S high voltage, 13.05 V, 1.1 A | The same, and there is almost no room. A battery with its own protection inside may be better | The same |

The Plus will also get a board of its own, 20 x 35 mm with two transistors at each place, for 15 A. First measure the 6S board.
