/* SPDX-License-Identifier: MIT */
/* nest --check FILE: says if a Nest would start with that configuration, and nothing else. The installer asks it. It never prints what is inside */
#include "../../core/nest.h"
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv)
{
    static nest_cfg_t c;
    static char t[4096];
    if (argc != 3 || strcmp(argv[1], "--check")) { fprintf(stderr, "nest --check FILE\n"); return 2; }
    FILE *f = fopen(argv[2], "r");
    if (!f) { perror(argv[2]); return 2; }
    const size_t n = fread(t, 1, sizeof t - 1, f);
    fclose(f);
    if (n > 3900) { fprintf(stderr, "%s: too long for its memory\n", argv[2]); return 1; }
    t[n] = 0;
    const int bad = nest_conf(&c, t);
    if (bad > 0) fprintf(stderr, "%s, line %d: not understood\n", argv[2], bad);
    if (bad < 0) fprintf(stderr, "%s: something is missing\n", argv[2]);
    return bad != 0;
}
