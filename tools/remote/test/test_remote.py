#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""The keys, and the proxy: the real Caddy in a container, against a pretend server and against the real one. All of it only on this computer.

The image caddy:2-alpine has to be here already: this test downloads nothing. The tunnel itself is NOT tested: there is no WireGuard here.
"""
import base64, contextlib, hashlib, hmac, http.client, http.server, io, json, os, pathlib, re, secrets, shutil, socket, ssl, stat, struct, subprocess, sys, tempfile, threading, time, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True
import remote

IMAGE, NAME = "caddy:2-alpine", "oroneta-remote-test"


class Keys(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir, self.said = pathlib.Path(self.tmp.name, "private"), ""

    def tearDown(self):
        self.tmp.cleanup()

    def run_(self, *args, ok=True):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = remote.main(["--private", str(self.dir), *args])
        self.assertEqual(code, 0 if ok else 1, out.getvalue())
        self.assertIsNone(re.search(r"[A-Za-z0-9+/]{43}=", out.getvalue()))                       # no key on the screen
        return out.getvalue()

    def test_public_key(self):
        """RFC 7748: 5.2, one iteration, and Bob in 6.1"""
        b = lambda h: base64.b64encode(bytes.fromhex(h)).decode()
        for private, public in (("09" + "00" * 31, "422c8e7a6227d7bca1350b3e2bb7279f7897b87bb6854b783c60e80311ae3079"), ("5dab087e624a8a4b79e17f8b83800ee66f3bb1292618b6fd1c2f8b27ff88e0eb", "de9edb7d7b7dc1b4d35b61c2ece435373f8343c85b78674dadfc7e146f882b4f")):
            self.assertEqual(remote.public(b(private)), b(public))

    def test_devices(self):
        self.run_("add", "a-phone", "--for", "a@port.example", ok=False)
        self.run_("init", "--endpoint", "port.example", ok=False)
        self.run_("init", "--endpoint", "port.example:51820")
        self.run_("init", "--endpoint", "port.example:51820", ok=False)
        self.run_("add", "a-phone", "--for", "a@port.example")
        self.run_("add", "b-laptop", "--for", "b@port.example")
        self.run_("add", "a-phone", "--for", "a@port.example", ok=False)
        self.run_("add", "../x", "--for", "a@port.example", ok=False)
        self.run_("add", "c", "--for", "a@port.example\n[Peer]", ok=False)
        site, phone = (self.dir / "oroneta.conf").read_text(), (self.dir / "devices/a-phone.conf").read_text()
        get = lambda t, k: re.findall(rf"^{k} = (.+)$", t, re.M)
        self.assertEqual(get(site, "AllowedIPs"), ["10.77.0.2/32", "10.77.0.3/32"])
        self.assertEqual(get(phone, "AllowedIPs"), ["10.77.0.1/32"])                              # it reaches that machine and nothing else
        self.assertEqual(remote.public(get(phone, "PrivateKey")[0]), get(site, "PublicKey")[0])
        self.assertEqual(remote.public(get(site, "PrivateKey")[0]), get(phone, "PublicKey")[0])
        self.assertEqual(get(phone, "PresharedKey")[0], get(site, "PresharedKey")[0])
        self.assertNotIn(get(phone, "PrivateKey")[0], site + (self.dir / "devices.json").read_text())       # the site does not keep the key of a device
        for p in self.dir.rglob("*"):
            self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o700 if p.is_dir() else 0o600, p)
        self.run_("revoke", "a-phone")
        site = (self.dir / "oroneta.conf").read_text()
        self.assertEqual(get(site, "AllowedIPs"), ["10.77.0.3/32"])
        self.assertFalse((self.dir / "devices/a-phone.conf").exists())
        self.run_("add", "c-phone", "--for", "c@port.example")
        self.assertIn("AllowedIPs = 10.77.0.4/32", (self.dir / "oroneta.conf").read_text())      # the address of a-phone is not given again
        self.assertIn("OUT", self.run_("list"))
        self.assertIn("tools/remote/private", (HERE.parents[2] / ".gitignore").read_text().split())


class Pretend(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    seen = []

    def do_GET(self):
        n = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(n)
        Pretend.seen.append((self.path, {k.lower(): v for k, v in self.headers.items()}, len(body)))
        if self.headers.get("upgrade") == "websocket":
            self.send_response(101)
            self.send_header("Upgrade", "websocket"), self.send_header("Connection", "Upgrade")
            self.end_headers()
            self.wfile.write(b"live:" + self.rfile.read(4))
            self.close_connection = True
            return
        self.send_response(200)
        self.send_header("content-length", "2")
        self.send_header("connection", "close")
        self.end_headers()
        self.wfile.write(b"ok")
    do_POST = do_DELETE = do_GET

    def log_message(self, *a):
        pass


def docker(*args):
    return subprocess.run(["docker", *args], capture_output=True, text=True)


def image():
    try:
        return docker("image", "inspect", IMAGE).returncode == 0
    except FileNotFoundError:
        return False


@unittest.skipUnless(image(), f"the image {IMAGE} is not here, and this test does not download it")
class Proxy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.up = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pretend)
        threading.Thread(target=cls.up.serve_forever, daemon=True).start()
        cls.door(cls.up.server_port)

    @classmethod
    def door(cls, server_port):
        docker("rm", "-f", NAME)
        r = docker("run", "-d", "--pull", "never", "--name", NAME, "-m", "128m", "--read-only", "--tmpfs", "/data", "--tmpfs", "/config", "-p", "127.0.0.1::443", "-v", f"{HERE.parent / 'Caddyfile'}:/etc/caddy/Caddyfile:ro",
                   "-e", "OP_BIND=0.0.0.0", "-e", "OP_ADDRESS=127.0.0.1", "-e", f"OP_UPSTREAM=host.docker.internal:{server_port}", IMAGE)
        assert r.returncode == 0, r.stderr
        cls.port = int(docker("port", NAME, "443").stdout.split(":")[-1])
        for _ in range(60):
            ca = docker("exec", NAME, "cat", "/data/caddy/pki/authorities/local/root.crt").stdout
            if ca.startswith("-----BEGIN"):
                break
            time.sleep(0.5)
        cls.ctx = ssl.create_default_context(cadata=ca)                                           # it is the certificate of the site, checked, not "accept anything"
        for _ in range(60):
            with contextlib.suppress(OSError):
                cls.raw(b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
                break
            time.sleep(0.5)

    @classmethod
    def tearDownClass(cls):
        docker("rm", "-f", NAME)
        cls.up.shutdown()
        cls.up.server_close()

    @classmethod
    def raw(cls, data, ctx=None):
        with socket.create_connection(("127.0.0.1", cls.port), 10) as c, (ctx or cls.ctx).wrap_socket(c, server_hostname="127.0.0.1") as s:
            s.sendall(data)
            out = b""
            while b := s.recv(4096):
                out += b
            return out

    def ask(self, path, method="GET", headers="", body=b""):
        Pretend.seen.clear()
        return self.raw(f"{method} {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\nContent-Length: {len(body)}\r\n{headers}\r\n".encode() + body)

    def test_says_who_it_is(self):
        """The device cannot choose its own address, nor look like somebody on site"""
        r = self.ask("/api/snapshot", headers="X-Oroneta-Remote: 127.0.0.1\r\nx-oroneta-remote: 1.2.3.4\r\nX-Forwarded-For: 127.0.0.1\r\nForwarded: for=127.0.0.1\r\nX-Forwarded-Host: a\r\n")
        self.assertIn(b" 200 ", r.split(b"\r\n")[0])
        h = Pretend.seen[0][1]
        self.assertRegex(h["x-oroneta-remote"], r"^\d+\.\d+\.\d+\.\d+$")
        self.assertNotIn(h["x-oroneta-remote"], ("127.0.0.1", "1.2.3.4"))
        self.assertEqual([k for k in h if "forward" in k], [])
        self.assertEqual(h["host"], "127.0.0.1")
        self.assertNotIn(b"\r\nServer:", r)

    def test_closed(self):
        for p in ("/api/sim", "/api/centinela", "/api/centinela/x", "/API/Sim", "//api/sim", "/api//sim", "/api/x/../sim", "/api/%73im"):
            r = self.ask(p, "POST")
            self.assertTrue(b" 404 " in r.split(b"\r\n")[0] and not Pretend.seen, (p, r[:60], Pretend.seen))

    def test_too_much(self):
        self.assertIn(b" 200 ", self.ask("/api/orders", "POST", body=b"x" * 60000).split(b"\r\n")[0])
        self.assertNotIn(b" 200 ", self.ask("/api/orders", "POST", body=b"x" * 70000).split(b"\r\n")[0])

    def test_live(self):
        r = self.raw(b"GET /api/live?ticket=SECRETTICKET HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: AAAAAAAAAAAAAAAAAAAAAA==\r\n\r\nabcd")
        self.assertIn(b" 101 ", r.split(b"\r\n")[0])
        self.assertTrue(r.endswith(b"live:abcd"), r)

    def test_only_tls_1_3(self):
        old = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        old.check_hostname, old.verify_mode, old.maximum_version = False, ssl.CERT_NONE, ssl.TLSVersion.TLSv1_2
        with self.assertRaises(ssl.SSLError):
            self.raw(b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n", old)
        with self.assertRaises(ssl.SSLCertVerificationError):                                     # somebody else's certificate would be noticed too
            self.raw(b"", ssl.create_default_context())

    def test_z_the_server_is_down(self):
        """It says so, and its log keeps no ticket and no header"""
        self.up.shutdown()
        self.up.server_close()
        r = self.ask("/api/live?ticket=SECRETTICKET", headers="Authorization: Bearer SECRETBEARER\r\n")
        self.assertIn(b" 502 ", r.split(b"\r\n")[0])
        log = docker("logs", NAME)
        self.assertIn("server running", log.stdout + log.stderr)
        self.assertNotIn("SECRET", log.stdout + log.stderr)


def free_port():
    with socket.socket() as c:
        c.bind(("127.0.0.1", 0))
        return c.getsockname()[1]


def code_at(secret, counter):
    """The code that the app of the person shows: RFC 6238"""
    h = hmac.new(base64.b32decode(secret), struct.pack(">Q", counter), hashlib.sha1).digest()
    return f"{(struct.unpack('>I', h[h[19] & 15:][:4])[0] & 0x7FFFFFFF) % 1000000:06}"


@unittest.skipUnless(image() and shutil.which("node"), f"it needs the image {IMAGE} and node")
class RealServer(unittest.TestCase):
    """The real server behind the real door, with a database and passwords of its own that disappear at the end"""
    raw, door = Proxy.__dict__["raw"], Proxy.__dict__["door"]

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.site_port, remote_port, cls.words = free_port(), free_port(), {r: secrets.token_hex(12) for r in ("admin", "operator", "viewer")}
        env = {**{k: v for k, v in os.environ.items() if not k.startswith("ORONETA_")}, "ORONETA_ENV": f"{cls.tmp.name}/env", "ORONETA_DB": f"{cls.tmp.name}/db", "ORONETA_PORT": str(cls.site_port), "ORONETA_REMOTE_PORT": str(remote_port),
               "ORONETA_RADIO": "model", **{f"ORONETA_{r.upper()}_PASSWORD": w for r, w in cls.words.items()}}
        cls.server = subprocess.Popen(["node", "--disable-warning=ExperimentalWarning", "src/main.ts"], cwd=HERE.parents[2] / "apps/server", env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            lines = [cls.server.stdout.readline() for _ in range(2)]
            assert "door for the remote proxy" in lines[1], lines
            threading.Thread(target=cls.server.stdout.read, daemon=True).start()
            cls.door(remote_port)
        except BaseException:
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        docker("rm", "-f", NAME)
        cls.server.terminate()
        cls.server.wait(20)
        cls.tmp.cleanup()

    def call(self, method, path, body=None, token=None, site=False, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.site_port, timeout=10) if site else http.client.HTTPSConnection("127.0.0.1", self.port, context=self.ctx, timeout=10)
        try:
            c.request(method, path, None if body is None else body if isinstance(body, bytes) else json.dumps(body), {**({"content-type": "application/json"} if body is not None else {}), **({"authorization": f"Bearer {token}"} if token else {}), **(headers or {})})
            r = c.getresponse()
            t = r.read()
            return r.status, json.loads(t) if t.startswith((b"{", b"[")) else t
        finally:
            c.close()

    def test_a_person_outside(self):
        me = {"email": "operator@llevant.example", "password": self.words["operator"]}
        self.assertEqual(self.call("GET", "/api/health"), (200, {"ok": True, "radio": "model", "remote": True}))
        self.assertEqual(self.call("GET", "/api/health", site=True)[1]["remote"], False)
        self.assertEqual(self.call("GET", "/api/snapshot")[0], 401)
        self.assertEqual(self.call("POST", "/api/session", me)[0], 401)                           # the password alone is not enough from outside
        status, here = self.call("POST", "/api/session", me, site=True)
        self.assertEqual(status, 200)
        self.assertEqual(self.call("GET", "/api/snapshot", token=here["token"])[0], 401)          # a session of the site is worth nothing outside
        status, factor = self.call("POST", "/api/totp", {"password": me["password"]}, here["token"], site=True)
        self.assertEqual(status, 200)
        now = int(time.time()) // 30
        status, ready = self.call("POST", "/api/totp/confirm", {"code": code_at(factor["secret"], now)}, here["token"], site=True)
        self.assertEqual(status, 200)
        self.assertEqual(self.call("POST", "/api/session", {**me, "code": code_at(factor["secret"], now)})[0], 401)      # that one is used
        status, out = self.call("POST", "/api/session", {**me, "code": ready["recovery"][0]})
        self.assertEqual((status, out["remote"]), (200, True))
        token = out["token"]
        self.assertEqual(self.call("GET", "/api/snapshot", token=token)[0], 200)
        self.assertEqual(self.call("GET", "/api/snapshot", token=token, site=True)[0], 401)       # nor the other way round
        # the live picture, with a ticket of one use
        ticket = self.call("POST", "/api/live-ticket", {}, token)[1]["ticket"]
        ask = f"GET /api/live?ticket={ticket} HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: AAAAAAAAAAAAAAAAAAAAAA==\r\n\r\n".encode()
        with socket.create_connection(("127.0.0.1", self.port), 10) as c, self.ctx.wrap_socket(c, server_hostname="127.0.0.1") as s:
            s.sendall(ask)
            got = b""
            while len(got) < 2000:
                got += s.recv(4096)
            self.assertIn(b" 101 ", got.split(b"\r\n")[0])
            self.assertIn(b'{"t":"snapshot"', got)
        with socket.create_connection(("127.0.0.1", self.port), 10) as c, self.ctx.wrap_socket(c, server_hostname="127.0.0.1") as s:
            s.sendall(ask)
            self.assertIn(b" 401 ", s.recv(4096).split(b"\r\n")[0])                              # and no second one
        # what never works from outside
        self.assertEqual(self.call("POST", "/api/totp", {"password": me["password"]}, token)[0], 403)
        self.assertEqual(self.call("POST", "/api/sim", {}, token)[0], 404)
        self.assertIn(self.call("POST", "/api/orders", b"x" * 60000, token)[0], (400, 401))
        self.assertGreaterEqual(self.call("POST", "/api/orders", b"x" * 70000, token)[0], 400)
        self.assertEqual(self.call("DELETE", "/api/session", token=token)[0], 204)
        self.assertEqual(self.call("GET", "/api/snapshot", token=token)[0], 401)

    def test_the_door_of_the_site(self):
        """Somebody who sends the proxy to the wrong port gets nothing"""
        self.assertEqual(self.call("GET", "/api/health", site=True, headers={"X-Oroneta-Remote": "10.77.0.2"})[0], 400)

    def test_guessing(self):
        seen = [self.call("POST", "/api/session", {"email": "viewer@llevant.example", "password": f"guess-{i}", "code": "000000"})[0] for i in range(30)]
        self.assertEqual((seen[0], seen[-1]), (401, 429))


if __name__ == "__main__":
    unittest.main()
