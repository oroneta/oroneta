#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Runs the experiment of RESULTS.md. Writes build/results.json and prints its tables. About 20 minutes on 4 cores. JOBS=2 for fewer cores."""
import concurrent.futures as cf, json, os, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent.parent / "build"
SEEDS = (1, 2, 3)
BEST = "-m b -r 0 -q b"
PERIODS = (1, 2, 3, 5, 10)
TABLES = {
    "swarm": ("Swarm size, recommended settings, state every 5 s", [(f"{n} drones", "bench", f"-n {n} {BEST}") for n in (10, 30, 60, 100)]),
    "period": ("State period", [(f"{n} drones, every {p} s", "bench", f"-n {n} -p {p} {BEST}") for n in (10, 30, 60, 100) for p in PERIODS]),
    "relay": ("Who relays, 30 and 100 drones", [(f"{n} drones, {t}", "bench", f"-n {n} -q {'b' if m == 'b' else 'u'} -m {m} -r {r}") for n in (30, 100) for t, m, r in (
        ("state to all, nobody relays", "b", "0"), ("state to the best tower, nobody relays", "u", "0"), ("to the best tower, towers relay", "u", "t"),
        ("to the best tower, towers, Plus and Pro relay", "u", "d"), ("to the best tower, everybody relays", "u", "a"))]),
    "peers": ("Peer table of the module", [(f"{n} drones, table of {t}", b, f"-n {n} {BEST}") for n in (60, 100) for t, b in ((64, "bench64"), (128, "bench"))]),
    "hello": ("Seconds between HELLOs, 100 drones", [(f"HELLO every {h} s", "bench", f"-n 100 -H {h} {BEST}") for h in (10, 15, 30, 60)]),
    "entry": ("Only one Centinela has internet: the order crosses the backbone", [(f"{n} drones", "bench", f"-n {n} -i 1 {BEST}") for n in (10, 30, 60, 100)]),
    "kill": ("One Centinela of six dies in the middle", [(f"{n} drones, state {t}", "bench", f"-n {n} -k 1 -r 0 -m {m} -q b") for n in (30, 100) for t, m in (("to all", "b"), ("to the best tower", "u"))]),
    "reply": ("Replies to an order for all, 100 drones", [(t, "bench", f"-n 100 -m b -r 0 {a}") for t, a in (("to one tower, 0-3 s", "-q u"), ("to all, 0-3 s", "-q b"), ("to all, 0-10 s", "-q b -w 10000"), ("no reply", "-w 0"))]),
    "single": ("An order for one drone, 100 drones", [("to it, with acknowledgement", "bench", f"-n 100 {BEST}"), ("to all, 3 times, by every tower", "bench", f"-n 100 -u 1 {BEST}")]),
    "loss": ("How obstructed the port is, 30 drones", [(f"exponent {l}, {t} towers", "bench", f"-n 30 -L {l} -t {t} {BEST}") for l in (2.7, 3.0, 3.3, 3.5) for t in (6, 12)]),
    "beyond": ("Beyond the target, state every 10 s, table of 240", [(f"{n} drones", "bench240", f"-n {n} -p 10 -H 30 {BEST}") for n in (100, 150, 200)]),
    "duty": ("The law: worst hour of the worst node. Two hours from power on, the second with 4 times more orders and a dead tower", [(f"{n} drones, {t}", "bench", f"-T 7200 -B -n {n} {a} {BEST}") for n in (18, 60, 100) for t, a in (("normal", ""), ("busy, one tower dead", "-b 4 -k 1"))]),
    "restart": ("The same busy hour, and every module restarts in it", [(f"{n} drones, {r} restarts", "bench", f"-T 7200 -B -n {n} -b 4 -k 1 -R {r} {BEST}") for n in (18, 100) for r in (1, 6)]),
    "two": ("Two radios in Mini, Plus and Pro. Orders to a Mini every 5 s, 11 of each 18 drones with two radios", [(f"{n} drones, {t}", "two", f"-n {n} {a}") for n in (18, 60) for t, a in (
        ("backbone only for orders to all, Mini with one radio", "-d 0"), ("two radios", ""), ("flock jammed", "-j 1"), ("flock jammed, Mini with one radio", "-d 0 -j 1"), ("one tower dead", "-k 1"), ("HELLO every 30 s", "-H 30"), ("obstructed, 3.5", "-L 3.5"), ("obstructed, 3.5, Mini with one radio", "-d 0 -L 3.5"))]),
    "two-size": ("Two radios: how many drones fit", [(f"{n} drones, table of {k}, {t}", b, f"-n {n} {a}") for n in (60, 70, 80, 100) for k, b in ((128, "two"), (240, "two240")) for t, a in (("all is well", ""), ("flock jammed", "-j 1"))]),
}
TWO = [("order to one %", "one_pct", ".1f"), ("p50 ms", "one_p50", ".0f"), ("p95 ms", "one_p95", ".0f"), ("times sent", "copies", ".2f"), ("order to all: Nano, Micro %", "all_small", ".1f"), ("Mini %", "all_mini", ".1f"), ("Plus, Pro %", "all_big", ".1f"),
       ("longest silence s: Nano, Micro", "gap_small_max", ".0f"), ("Mini", "gap_mini_max", ".0f"), ("Plus, Pro", "gap_big_max", ".0f"), ("flock channel %", "flock_pct", ".0f"), ("backbone channel %", "backbone_pct", ".0f"),
       ("busiest drone, flock %", "air_drone_max", ".2f"), ("busiest tower, flock %", "air_tower_max", ".2f"), ("busiest drone, backbone %", "far_drone_max", ".2f"), ("busiest tower, backbone %", "far_tower_max", ".2f")]
DUTY = [("drone, flock %", "hour_drone_flock_max", ".3f"), ("tower, flock %", "hour_tower_flock_max", ".3f"), ("drone, backbone %", "hour_drone_backbone_max", ".3f"), ("tower, backbone %", "hour_tower_backbone_max", ".3f"),
        ("state %", "state_pct", ".1f"), ("order to all %", "bcast_pct", ".2f"), ("order to one %", "uni_pct", ".1f"), ("p95 ms", "uni_p95", ".0f"), ("replies %", "reply_pct", ".0f")]
COLS = [("state %", "state_pct", ".1f"), ("state gap p95 s", "gap_p95_s", ".1f"), ("longest gap s", "gap_max_s", ".0f"), ("order to all %", "bcast_pct", ".2f"),
        ("p50 ms", "bcast_p50", ".0f"), ("p95 ms", "bcast_p95", ".0f"), ("order to one %", "uni_pct", ".1f"), ("p50 ms", "uni_p50", ".0f"), ("p95 ms", "uni_p95", ".0f"),
        ("replies %", "reply_pct", ".0f"), ("flock channel %", "channel_pct", ".0f"), ("backbone channel %", "troncal_pct", ".0f"), ("busiest drone %", "air_drone_max", ".2f"), ("busiest tower %", "air_tower_max", ".2f"), ("towers silent, max s", "silence_max_s", ".0f")]
KILL = [("gap after death p50 s", "kill_gap_p50_s", ".1f"), ("p95 s", "kill_gap_p95_s", ".1f"), ("max s", "kill_gap_max_s", ".0f")]


def run(job):
    prog, args, seed = job
    r = subprocess.run([str(HERE / prog), "-T", "1200", "-s", str(seed), *args.split()], capture_output=True, text=True, check=True)
    return job, json.loads(r.stdout)


def main():
    only = sys.argv[1:] or list(TABLES)
    jobs = {(prog, args, s) for t in only for _, prog, args in TABLES[t][1] for s in SEEDS}
    with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", 4))) as ex:
        done = dict(ex.map(run, sorted(jobs)))
    out = {}
    for t in only:
        title, rows = TABLES[t]
        cols = DUTY if t in ("duty", "restart") else TWO if t.startswith("two") else COLS + (KILL if t == "kill" else [])
        print(f"\n### {title}\n\n| | " + " | ".join(c[0] for c in cols) + " |\n|---" * 1 + "|---" * len(cols) + "|")
        out[t] = []
        for name, prog, args in rows:
            rs = [done[prog, args, s] for s in SEEDS]
            # percentiles of each run are averaged; the longest gap is the longest of all
            m = {k: (max if "max" in k else lambda v: sum(v) / len(v))([r[k] for r in rs]) for _, k, _ in cols}
            out[t].append({"name": name, "program": prog, "args": args, **m})
            print(f"| {name} | " + " | ".join(format(m[k], f) for _, k, f in cols) + " |")
    old = json.loads((HERE / "results.json").read_text()) if (HERE / "results.json").exists() else {}
    (HERE / "results.json").write_text(json.dumps(old | out, indent=1))


main()
