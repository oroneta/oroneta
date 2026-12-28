# The panel, for guards

Mirador is the control panel. It runs in the browser, on a computer or a phone. Oroneta watches and sends the drones; **you decide what each alarm was**.

You can practise all of this in [the demo](https://oroneta.github.io/oroneta/), without signing in and without moving a real drone.

![Operations: the map, the open incidents and the drones that are out](../images/operations.jpg)

## Starting a shift

1. Sign in with your own name. Decisions are kept with the name of who took them.
2. Press **Sound off** once, so that alarms can be heard. The browser needs that one click.
3. Look at **Dashboard**: open incidents, patrols kept, and drones that need care.
4. Open **Operations** and leave it on screen.

## When an alarm arrives

![An incident, with the picture from the tower and the decision](../images/incident.jpg)

1. Press **See details**. The map goes to the place and the picture opens.
2. Look at the picture. It comes from the tower first, and from the drone when it arrives.
3. Decide:

| Button | When | What happens |
|---|---|---|
| **Confirm** | It is real | The drone stays above. The incident stays open until somebody closes it |
| **False alarm** | It is nothing | Alerts of that kind, in that place, stay quiet for 10 minutes. Fire is different: if it is still seen after 2 minutes, a new incident opens |
| **Choose a drone** | You want another look | Oroneta offers the best drones for that place |

You have 5 seconds to press **Undo**. A false alarm can also be opened again later, from **Incidents**.

If Oroneta suggests an answer, it is only a suggestion.

## After confirming

- The drone stays above for 2 minutes. **Keep it there** adds 5 more.
- **Open the camera** shows the picture large.
- When it is over, write what happened in one line and press **Close incident**.

## Giving orders to a drone

Choose it on the map or in the list, and then choose the order.

| Order | The drone |
|---|---|
| **Go** | Flies to the place you mark on the map |
| **Look** | Goes and points its camera there |
| **Orbit** | Circles around a place |
| **Hold** | Stops where it is, at once |
| **Return** | Goes back to its Nest |

Before you send it, **Rehearsal** shows the path, the time and the battery it uses. If the drone cannot do it, the panel offers something close that works.

**Move by steps** moves one drone a little at a time: forward, back, left, right, up, down or turning. One press, one step. The drone still avoids no-fly zones, and goes back to its work if you stop.

**Return all** brings every drone home. It asks first.

## Keys

| Key | Does |
|---|---|
| `N` | Next incident |
| `C` | Camera of what is chosen |
| `H` | Hold |
| `R` | Return |
| `Shift` + `R` | Return all |
| `T` | Take over one drone |
| `M` | Move by steps |
| `0` | See the whole site |
| `?` | All the keys |

## What the marks mean

| You see | It means |
|---|---|
| Amber dashes on the map | No live picture arrives from there. The drone records it, and its alerts still arrive |
| **No link** on a drone | It has not been heard for a while. It goes home by itself |
| **Radio only** on a tower | It is off the site network. The towers next to it pass its orders by radio |
| **Offline** | The panel lost the server. The drones go on with their work |

If you see danger to people, call the emergency services first.
