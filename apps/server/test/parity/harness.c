/* SPDX-License-Identifier: MIT */
/* The firmware's Ave on its own test bench, driven by lines from stdin. It prints what the drone answers and how it is. See parity.test.ts. */
#define main firmware_tests
#include "../../../../firmware/ave/test/test_ave.c"
#undef main
#include <stdio.h>

int main(void)
{
    char what[16], hex[512];
    long v;
    int told = 0;
    (void)firmware_tests;
    world();
    base.short_id = 7;
    base.n_groups = 0;
    base.fence[0] = at(-1000, -1000); base.fence[1] = at(-1000, 1000); base.fence[2] = at(1000, 1000); base.fence[3] = at(1000, -1000);
    base.zones[0] = (ave_zone_t){ NEST, 3 };
    /* The zone of the bench in parity.test.ts, with the 10 m of margin that the simulator puts around it. */
    base.no_fly[0] = at(-50, 450); base.no_fly[1] = at(-50, 550); base.no_fly[2] = at(50, 550); base.no_fly[3] = at(50, 450);
    base.no_fly_end[0] = 4; base.n_no_fly = 1; base.no_fly_version = 12;
    base.max_alt_m = 120;
    base.cruise_dms = 120;
    start();
    nS = 0;
    while (scanf("%15s", what) == 1) {
        if (!strcmp(what, "time")) { printf("time %u\n", unix_now()); }
        else if (!strcmp(what, "run")) {
            if (scanf("%ld", &v) != 1) return 2;
            /* Where it is, once a second: to see on which lines it flies. */
            for (; v > 0; v -= 1000) { run(v < 1000 ? (uint32_t)v : 1000); if (C.alt > 0.5f) printf("at %ld %ld\n", (long)C.pos.lat, (long)C.pos.lon); }
            for (; told < nS; told++) if (S[told].type == TRINO_REPLY) printf("reply %u %d %d\n", get_u32(S[told].data + 3), S[told].data[7], S[told].data[8]);
            nS = told = 0;
            printf("mode %d\n", (int)ave_mode(&A));
        } else if (!strcmp(what, "link")) { if (scanf("%ld", &v) != 1) return 2; link_up = v != 0; if (v) next_beacon = now; }
        else if (!strcmp(what, "battery")) { if (scanf("%ld", &v) != 1) return 2; C.battery = (float)v; }
        else if (!strcmp(what, "tell")) {                               /* tell <type> <authenticated> <to all> <hex> */
            long type, auth, all;
            uint8_t b[256];
            size_t n = 0;
            if (scanf("%ld %ld %ld %511s", &type, &auth, &all, hex) != 4) return 2;
            for (const char *p = hex; p[0] && p[1]; p += 2) { unsigned x; if (sscanf(p, "%2x", &x) != 1) return 2; b[n++] = (uint8_t)x; }
            tell(0, T1, all ? ARIS_ALL : ME, auth != 0, (uint16_t)type, b, n);
        } else return 3;
        fflush(stdout);
    }
    return 0;
}
