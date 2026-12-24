# SPDX-License-Identifier: MIT
"""The little of pyserial that arisr uses, so that the tests need nothing installed. Only for the tests."""
import os, select, tty


class _Port:
    def __init__(self, name, timeout):
        self.name, self.timeout, self.fd = name, timeout, -1

    def open(self):
        self.fd = os.open(self.name, os.O_RDWR | os.O_NOCTTY)
        tty.setraw(self.fd)

    def read(self, n):
        return os.read(self.fd, n) if select.select([self.fd], [], [], self.timeout)[0] else b""

    @property
    def in_waiting(self):
        return 4096 if select.select([self.fd], [], [], 0)[0] else 0

    def write(self, b):
        return os.write(self.fd, b)

    def close(self):
        os.close(self.fd)


def serial_for_url(url, baudrate, timeout, do_not_open):
    return _Port(url, timeout)
