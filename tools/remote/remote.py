#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Who may reach the panel from outside: the keys of the private network (WireGuard), one device at a time.

    remote.py init --endpoint port.example:51820     once: the key of the site
    remote.py add laura-phone --for laura@port.example       a device: writes the file to load in its WireGuard app
    remote.py revoke laura-phone                     lost, or its owner leaves: it stops working when the site loads the new file
    remote.py list

It opens nothing and installs nothing: it writes files in private/, which git ignores and only you can read. No key is ever shown.
Steps: docs/REMOTE-ACCESS.md
"""
import argparse, base64, datetime, ipaddress, json, os, pathlib, re, secrets, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "provision"))
from provision import Stop, private_file

NET = ipaddress.ip_network("10.77.0.0/24")
SITE = str(NET[1])
DER = bytes.fromhex("302e020100300506032b656e04220420")          # an X25519 private key, without its 32 bytes


def openssl(der, *args):
    try:
        p = subprocess.run(["openssl", "pkey", "-inform", "DER", *args], input=der, capture_output=True)
    except FileNotFoundError:
        raise Stop("this needs the program openssl") from None
    if p.returncode:
        raise Stop("openssl does not know X25519 keys: use OpenSSL 1.1.1 or later")
    return p.stdout


def public(private):
    return base64.b64encode(openssl(DER + base64.b64decode(private), "-pubout", "-outform", "DER")[-32:]).decode()


def new_key():
    return base64.b64encode(secrets.token_bytes(32)).decode()


class Site:
    def __init__(self, folder):
        self.folder, self.file = folder, folder / "devices.json"
        self.d = json.loads(self.file.read_text()) if self.file.exists() else None

    def need(self):
        if not self.d:
            raise Stop("there is nothing yet: run init")
        return self.d

    def key(self, name):
        path = self.folder / name
        if path.stat().st_mode & 0o077:
            raise Stop(f"{path} can be read by others. Somebody may have the key")
        return path.read_text().strip()

    def save(self):
        private_file(self.file, json.dumps(self.d, indent=1) + "\n")
        out = ["# Site end of the private network. Written by tools/remote: do not edit it", "[Interface]", f"Address = {SITE}/{NET.prefixlen}", f"ListenPort = {self.d['port']}", f"PrivateKey = {self.key('site.key')}"]
        for x in self.d["devices"]:
            if not x.get("out"):
                out += ["", f"# {x['name']}, {x['who']}", "[Peer]", f"PublicKey = {x['public']}", f"PresharedKey = {self.key('psk/' + x['name'])}", f"AllowedIPs = {x['address']}/32"]
        private_file(self.folder / "oroneta.conf", "\n".join(out) + "\n")


def init(a, s):
    if s.d:
        raise Stop("the site already has its key. Another one would leave every device out")
    m = re.fullmatch(r"([A-Za-z0-9.-]{1,253}):(\d{1,5})", a.endpoint)
    if not m or not 1 <= int(m[2]) <= 65535:
        raise Stop("--endpoint: the public name or address of the site, and a UDP port: port.example:51820")
    key = new_key()
    s.d = {"endpoint": a.endpoint, "port": int(m[2]), "public": public(key), "devices": []}
    private_file(s.folder / "site.key", key + "\n")
    s.save()
    print(f"{s.folder / 'oroneta.conf'}: for the site computer. Nothing is open yet")


def add(a, s):
    d = s.need()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,30}", a.name):
        raise Stop("a name of small letters, numbers and dashes: laura-phone")
    if not re.fullmatch(r"[^\s@]{1,80}@[^\s@]{1,120}", a.who):
        raise Stop("--for: the account of the person in the panel")
    if any(x["name"] == a.name for x in d["devices"]):
        raise Stop(f"{a.name} exists, or existed. Use another name: the black box remembers the old one")
    used = len(d["devices"]) + 2                        # an address is never given twice: it says who it was
    if used >= NET.num_addresses - 1:
        raise Stop("no addresses are left")
    key, psk, address = new_key(), new_key(), str(NET[used])
    private_file(s.folder / "psk" / a.name, psk + "\n")
    d["devices"].append({"name": a.name, "who": a.who, "address": address, "public": public(key), "since": datetime.date.today().isoformat()})
    s.save()
    out = s.folder / "devices" / f"{a.name}.conf"
    private_file(out, f"# {a.name}. Load it in WireGuard, and delete this file\n[Interface]\nAddress = {address}/32\nPrivateKey = {key}\n\n[Peer]\nPublicKey = {d['public']}\nPresharedKey = {psk}\n"
                      f"Endpoint = {d['endpoint']}\nAllowedIPs = {SITE}/32\nPersistentKeepalive = 25\n")
    print(f"{a.name} is {address}, of {a.who}\nLoad {out} in its WireGuard app, by cable or in person, never by mail. Then delete it: it is its only copy\nAnd load oroneta.conf again in the site computer")


def revoke(a, s):
    x = next((x for x in s.need()["devices"] if x["name"] == a.name and not x.get("out")), None)
    if not x:
        raise Stop(f"no device is {a.name}")
    x["out"] = datetime.date.today().isoformat()
    s.save()
    for f in (s.folder / "psk" / a.name, s.folder / "devices" / f"{a.name}.conf"):
        f.unlink(missing_ok=True)
    print(f"{a.name} is out as soon as you load oroneta.conf again in the site computer. End also the sessions of {x['who']} in the panel")


def show(a, s):
    for x in s.need()["devices"]:
        print(f"{x['address']:<13}{x['name']:<32}{x['who']}  since {x['since']}" + (f"  OUT since {x['out']}" if x.get("out") else ""))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--private", type=pathlib.Path, default=HERE / "private", help=argparse.SUPPRESS)
    sub = p.add_subparsers(required=True, metavar="COMMAND")
    for name, do, text in (("init", init, "the key of the site, once"), ("add", add, "a new device"), ("revoke", revoke, "a device that must not enter any more"), ("list", show, "every device")):
        c = sub.add_parser(name, help=text)
        c.set_defaults(do=do)
        if name == "init":
            c.add_argument("--endpoint", required=True, metavar="NAME:PORT")
        if name in ("add", "revoke"):
            c.add_argument("name")
        if name == "add":
            c.add_argument("--for", dest="who", required=True, metavar="ACCOUNT")
    a = p.parse_args(argv)
    try:
        a.do(a, Site(a.private))
        return 0
    except Stop as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
