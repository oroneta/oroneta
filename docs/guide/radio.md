# The radio

Orders, positions and alerts travel by [ARIS](https://github.com/aris-radio), an open radio protocol. No internet and no telephone network in between.

| Layer | Who | For |
|---|---|---|
| **Flock** | All the drones and all the towers | Many short messages, near |
| **Backbone** | Towers, Mini, Plus and Pro | Fewer messages, farther, from tower to tower |

* **Two ways to arrive.** A Mini, a Plus or a Pro goes on by the backbone if the flock does not answer. A Nano or a Micro goes home alone.
* **Signed and encrypted.** Each site has its own keys. A drone obeys only the towers of its site.
* **Orders, not a joystick.** A message says where to go, how high and until when. The drone flies by itself.
* **Video goes by another link.** ARIS messages are small. If the video is lost, orders and alerts still arrive.
* **Europe first.** It is planned for 868 MHz in Europe, and the region is a setting.

**Pluma** is our own radio board, 30 by 30 mm, for the drones where the boards of ARIS do not fit.

The protocol is explained in the [documentation of ARIS](https://github.com/aris-radio/documentation).
