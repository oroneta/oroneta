# SPDX-License-Identifier: MIT
"""A pretend ARIS module on a pseudo terminal: what provision.py needs of the public page "The host interface, byte by byte". No radio."""
import contextlib, os, pty, select, struct, threading, tty


def crc16(data):
    c = 0xFFFF
    for b in data:
        c ^= b << 8
        for _ in range(8):
            c = (c << 1 ^ 0x1021) & 0xFFFF if c & 0x8000 else c << 1
    return c


def frame(kind, p=b""):
    b = struct.pack(">HB", len(p) + 1, kind) + p
    return b"\xa5" + b + struct.pack(">H", crc16(b))


class Module:
    def __init__(self, mac=b"\x02\x00\x00\x00\x00\x07", radios=1, version="2.4.0", silent=()):
        self.mac, self.radios, self.version, self.silent = mac, radios, version, silent
        self.saved, self.new, self.next, self.given = {}, {}, {}, []
        self.stop = False
        self.master, self.slave = pty.openpty()
        tty.setraw(self.slave)
        self.port = os.ttyname(self.slave)
        self.mac_text = mac.hex(":")
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def _serve(self):
        buf = b""
        while not self.stop:
            if not select.select([self.master], [], [], 0.05)[0]:
                continue
            buf += os.read(self.master, 4096)
            while (i := buf.find(b"\xa5")) >= 0 and len(buf) >= i + 4:
                n = int.from_bytes(buf[i + 1:i + 3], "big")
                if len(buf) < i + n + 5:
                    break
                body = buf[i + 1:i + n + 3]
                good, buf = crc16(body) == int.from_bytes(buf[i + n + 3:i + n + 5], "big"), buf[i + n + 5:]
                if good:
                    os.write(self.master, self._answer(body[2], body[3:]))

    def _answer(self, kind, p):
        done, wrong = frame(0xF0, bytes([kind])), frame(0xF1, bytes([kind, 6]))
        s = self.saved
        if kind == 0x01:
            state = 0 if s.get(10) else 1
            return frame(0x81, struct.pack(">4B6sBBIIBH", 9, state, 3, s.get(1, b"\0")[0], self.mac, s.get(4, b"\0")[0], 0 if s.get(16) == b"\1" else 7, 868300000, 125000, self.radios, 2048) + self.version.encode())
        if kind == 0x02:
            while len(p) > 1:
                i, n = p[0], p[1]
                if len(p) < 2 + n or not 1 <= i <= 19 or (i in (10, 11) and n not in (0, 4, 20)) or (i == 15 and n not in (0, 16)):
                    return wrong
                self.new[i], p = p[2:2 + n], p[2 + n:]
            return done
        if kind == 0x03:
            self.saved = {**s, **self.new}
            return done + frame(0xC4, b"\0")
        if kind == 0x04:
            return frame(0x84, b"".join(bytes([i, len(v)]) + v for i, v in s.items() if i in (13, 17, 18, 19)))
        if kind == 0x12:
            to, admin, net, key = p[:6], p[6:22], p[28], p[29:45]
            if to.hex(":") in self.silent:
                return frame(0x92, b"\0\7") + frame(0xC1, b"\0\7\0")
            self.given.append((to.hex(":"), admin.hex(), net))
            self.next[net] = key
            return frame(0x92, b"\0\7") + frame(0xC5, to + b"\0")
        if kind == 0x13:
            self.saved[10 + p[0]] = s[10 + p[0]][:4] + self.next.pop(p[0])
            return done
        return wrong

    def key(self, net):
        return self.saved.get(10 + net, b"")[4:].hex()

    def close(self):
        self.stop = True
        self.thread.join()
        os.close(self.master)
        os.close(self.slave)


@contextlib.contextmanager
def module(**kw):
    m = Module(**kw)
    try:
        yield m
    finally:
        m.close()
