# The panel from outside the site

> [!IMPORTANT]
> **Prepared, not in service. Nothing is open to the internet.** The door, the server behind it and the keys are tested together on one computer. **The tunnel and the firewall have never run.**
> Do not open the port before [the last section](#before-you-open-it) is complete.

## What we recommend

**A private network, WireGuard.** Each phone or laptop has its own key. Without a key, the site does not even answer.

| | Private network (recommended) | Panel on a public address |
|---|---|---|
| What a stranger sees | Nothing. Its port does not answer | The sign-in page, day and night |
| A weakness in the panel | Only people with a key can reach it | Anybody can use it |
| Care that it needs | A key for each device. Little to update | Domain, certificates, and updates the same day |
| A lost phone | Out with one command | Its password still works from anywhere |
| The cost | An app on each device | No app |

A port without its own IT team cannot watch a public page every day. That is the reason.
**It does not work if** the site has no public address, as in most 4G contracts. Ask the operator for a fixed one. A relay of a third party is another decision, and it is not here.

## How it works

```
phone or laptop  --- WireGuard, one UDP port --->  site computer
                                                    10.77.0.1:443    the door (Caddy, TLS 1.3)
                                                    127.0.0.1:4101   the server, for outside
                                                    127.0.0.1:4100   the server, for the site
```

* The server only listens on its own computer, as today.
* The door listens only inside the private network. If the tunnel is not up, the door does not start.
* A device reaches the panel and nothing else: not the cameras, not the Centinelas, not other devices.

## What protects it

| Barrier | Who does it | State |
|---|---|---|
| A key for each device, and an extra one shared with the site | [`remote.py`](../tools/remote/remote.py) | Keys tested. Tunnel not tried |
| Only one UDP port from outside, and only the panel from the private network | [`firewall.nft`](../tools/remote/firewall.nft) | Written, not tried |
| Encryption also inside, with the site's own certificate | [`Caddyfile`](../tools/remote/Caddyfile) | Tested |
| A device cannot say that it is another one, or that it is on site | `Caddyfile` | Tested |
| The simulator and the way of the Centinelas are closed from outside | `Caddyfile`, and the server | Tested |
| No session or password in the logs of the door | `Caddyfile` | Tested |
| **Second factor for everybody from outside**, also to look. A code from an app, used once | Server | Tested through the door |
| Enrolment in the second factor, only on site | Server | Tested through the door |
| A session of the site is worth nothing outside, nor the other way round | Server | Tested through the door |
| The session ends after 30 minutes without use, and after 8 hours | Server | Tested in the server |
| Limits of attempts by account and by device, and of requests by device | Server | Attempts: tested through the door. The rest: in the server |
| Who connects, from which device, and who is refused, in the black box | Server | Tested in the server |

From outside, a person can do what the account allows, and the same rules stop a wrong order. **There are no sticks**, here or on site.

## If it falls

| What falls | What still works |
|---|---|
| Internet, the tunnel or the door | Everything on site: panel, patrols, alerts, orders. Outside, nothing |
| The server | Centinelas keep their patrol, and drones [come home](../firmware/README.md#when-it-hears-no-centinela). No panel, anywhere |
| The phone of the person | Another person with an account. **Never have only one, and never only outside** |

**Remote access is a convenience, not a way to operate.** Somebody on site has to be able to take over.

## Steps

You need: a Linux computer at the site with WireGuard and Caddy, a fixed public address, and the router's password. Ask the port for permission first.

| Step | What |
|---|---|
| 1. The keys of the site, once | `tools/remote/remote.py init --endpoint port.example:51820` |
| 2. Each device | `./remote.py add laura-phone --for laura@port.example` |
| 3. The site end | Copy `private/oroneta.conf` to `/etc/wireguard/`, only for root. `systemctl enable --now wg-quick@oroneta` |
| 4. The firewall | Put your network card in `firewall.nft`, and load it |
| 5. The door | Copy `Caddyfile` to `/etc/caddy/`. It must start after the tunnel |
| 6. The device, **in person** | Load its file in the WireGuard app and the site's certificate, `root.crt` of Caddy. Delete the file |
| 7. The server | Start it with `ORONETA_REMOTE_PORT=4101`. Without it, the server has no way in for the door |
| 8. The second factor | On site, each person enrols in the panel |
| 9. The router, last | Send UDP 51820 to the site computer. **No other port** |
| 10. From outside | `https://10.77.0.1`. If the browser warns about the certificate, stop: do not accept it |

**A lost phone, or somebody leaves:** `./remote.py revoke laura-phone`, load `oroneta.conf` again, and in the panel, **Disable** the account. An administrator can do that also from outside. The same day.
**The keys** are in `tools/remote/private/`, on that computer. They are not in the repository.

## What it cannot do yet

* The Docker setup of the server does not carry the way in for the door.

## Before you open it

1. The tunnel and the firewall tried on a real Linux computer, with a scan from outside: only silence.
2. Somebody who updates that computer every month, by name.
3. The data protection papers: outside the site, cameras are still personal data. [Regulation](regulation/README.md).
4. An outside review. Nobody independent has looked at this.

## Tests

```bash
python3 tools/remote/test/test_remote.py     # needs Docker, the image caddy:2-alpine and node. It downloads nothing
```
