#!/usr/bin/env python3
"""Impedance of the antenna line: coplanar line with ground below (conformal mapping, Wadell 3.5.1.1; Ghione and Naldi 1987),
and a check with the microstrip formula of Hammerstad and Jensen (1980). No solder mask, so the real line is 1 to 2 ohm lower."""
import math


def K(k):                                                # complete elliptic integral, by the arithmetic-geometric mean
    a, b = 1.0, math.sqrt(1 - k * k)
    while abs(a - b) > 1e-14: a, b = (a + b) / 2, math.sqrt(a * b)
    return math.pi / (2 * a)


ratio = lambda k: K(k) / K(math.sqrt(1 - k * k))


def cpwg(w, s, h, er):
    k, k3 = w / (w + 2 * s), math.tanh(math.pi * w / 4 / h) / math.tanh(math.pi * (w + 2 * s) / 4 / h)
    q = ratio(k3) / ratio(k); ee = (1 + er * q) / (1 + q)
    return 60 * math.pi / math.sqrt(ee) / (ratio(k) + ratio(k3)), ee


def microstrip(w, h, t, er):
    u = w / h; T = t / h
    du = T / math.pi * math.log(1 + 4 * math.e / (T / math.tanh(math.sqrt(6.517 * u)) ** 2)); du = (1 + 1 / math.cosh(math.sqrt(er - 1))) / 2 * du; u += du
    f = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** .7528); z = 376.73 / 2 / math.pi * math.log(f / u + math.sqrt(1 + 4 / u / u))
    a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + .432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7; b = .564 * ((er - .9) / (er + 3)) ** .053
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b); return z / math.sqrt(ee), ee


W, S, H, T, ER = .38, .2, .21, .035, 4.4
z, ee = cpwg(W, S, H, ER); m, _ = microstrip(W, H, T, ER)
print("nominal  w %.2f  gap %.2f  h %.3f  er %.1f:  coplanar %.1f ohm (er_eff %.2f), microstrip %.1f ohm" % (W, S, H, ER, z, ee, m))
for name, a in (("line 10 % wider", (W * 1.1, S - .019, H, ER)), ("line 10 % narrower", (W * .9, S + .019, H, ER)), ("prepreg 10 % thinner", (W, S, H * .9, ER)), ("prepreg 10 % thicker", (W, S, H * 1.1, ER)),
                ("er 4.2", (W, S, H, 4.2)), ("er 4.6", (W, S, H, 4.6)), ("worst low", (W * 1.1, S - .019, H * .9, 4.6)), ("worst high", (W * .9, S + .019, H * 1.1, 4.2))):
    z1, _ = cpwg(*a); g = abs((z1 - 50) / (z1 + 50)); print("%-22s %.1f ohm   return loss of the step %.0f dB" % (name, z1, -20 * math.log10(g + 1e-9)))
import design
L = sum(math.dist(a, b) for a, b in zip(design.RF, design.RF[1:]))
for f in (868e6, 915e6): print("%d MHz: length %.1f mm = %.3f of the wavelength in the line" % (f / 1e6, L, L / (3e11 / f / math.sqrt(ee))))
