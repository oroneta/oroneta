# SPDX-License-Identifier: MIT
"""Power to come home against the wind limit, against the power to hover, with the method of hardware/calc/calc.py. Needs numpy"""
import json, math, pathlib, sys

sys.dont_write_bytecode = True
root = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root / "hardware/calc"), str(root / "tools/provision")]
import calc, provision

out = {}
for code, m in provision.FLEET.items():
    r, d, v = calc.drone(code), calc.DR[code], provision.home_speed(m) + m["wind_ms"]
    W, A, base = r["m"] * calc.G, math.pi * (d["n_in"] * 0.0254) ** 2 / 4, r["hover"]
    vh = math.sqrt(W / 4 / (2 * calc.RHO * A))
    drag = 0.5 * calc.RHO * v * v * d["cda"]
    T = math.hypot(W, drag)
    fly = base * (0.7 * T * calc.induced(T / 4, A, v) / (W * vh) + 0.3 * (1 + 3 * (v / r["tip"]) ** 2)) + drag * v / max(W * vh / base, 0.3) * 0.9
    out[code] = round((fly + d["avi"]) / (base + d["avi"]), 3)
print(json.dumps(out))
