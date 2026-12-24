"""Hands alerts to the program that has the radio on this same computer: Ave on a drone, centinela.py on a tower.

One line of text per UDP datagram: alert CLASS CONFIDENCE LATITUDE LONGITUDE SENSOR ERROR_M
That program adds its own short id, alert id and time.
"""
import socket
import sys

from . import trino


def line(record) -> str:
    f = trino.decode_alert(bytes.fromhex(record["hex"]))
    return f"alert {f['class']} {f['confidence']} {f['lat_e7'] / 1e7:.7f} {f['lon_e7'] / 1e7:.7f} {f['sensor']} {f['error_m']}\n"


class Link:
    """Only to this computer: the line has no password, so it must not cross a network."""

    def __init__(self, port: int):
        if not 1 <= port <= 65535:
            raise ValueError("the port must be between 1 and 65535")
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.connect(("127.0.0.1", port))

    def send(self, record):
        try:
            self.socket.send(line(record).encode())
        except OSError as e:  # nobody listens there: keep looking, but say it
            print(f"Alert {record['alertId']} may not have left: {e.strerror}. Is the radio program running?", file=sys.stderr)
