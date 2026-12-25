/* route.c   Routes a small board: the two outer layers and, if asked, one inner one on a grid. CERN-OHL-S-2.0, Oroneta.
 * Every net takes its shortest path; where two nets want the same copper, the place gets dearer at every turn until one of them goes round
 * (negotiated congestion, McMurchie and Ebeling 1995). Reads the text that tools/oro/router.py writes, writes corners of tracks and vias. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAXN 400
#define VIA_R .225
typedef struct { int net, layers, kind, group, n; double p[256][2]; } item_t;
typedef struct { int k, i, j; } node_t;
typedef struct { int cls, rail, groups, n, cap; node_t *path; char *brk; } net_t;      /* brk: a new piece starts here */
static int L = 2, nx, ny, N, nets, nitems; static double G, clr, width[2], hw, hh;
static item_t *it; static net_t net[MAXN];
static short *own[2][3], *vown; static unsigned char *use[2][3], *vuse, *slow[3]; static float *hist[3], *vhist; static int *stamp, mark;
#define AT(i, j) ((i) * ny + (j))

static double dist(const item_t *t, double x, double y) {           /* to a polygon, 0 inside */
    double best = 1e9; int in = 0;
    for (int a = 0, b = t->n - 1; a < t->n; b = a++) {
        double ax = t->p[a][0], ay = t->p[a][1], bx = t->p[b][0], by = t->p[b][1], dx = bx - ax, dy = by - ay, l = dx * dx + dy * dy, u = l ? ((x - ax) * dx + (y - ay) * dy) / l : 0;
        u = u < 0 ? 0 : u > 1 ? 1 : u; double d = hypot(x - ax - u * dx, y - ay - u * dy); if (d < best) best = d;
        if ((ay > y) != (by > y) && x < (bx - ax) * (y - ay) / (by - ay) + ax) in = !in;
    }
    return in ? 0 : best;
}
static int deep(const item_t *t, double x, double y) {                /* well inside: the corners of a pad are round */
    if (dist(t, x, y) > 0) return 0;
    double lo = 1e9; for (int a = 0, b = t->n - 1; a < t->n; b = a++) { double dx = t->p[b][0] - t->p[a][0], dy = t->p[b][1] - t->p[a][1], l = hypot(dx, dy); if (l > 1e-6) lo = fmin(lo, fabs((x - t->p[a][0]) * dy - (y - t->p[a][1]) * dx) / l); }
    return t->kind != 1 || lo > .09;
}
static void claim(short *m, int id) { *m = *m == 0 || *m == id ? (short)id : -1; }
#define AROUND(t, m) double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (int z_ = 0; z_ < (t)->n; z_++) { x0 = fmin(x0, (t)->p[z_][0]); x1 = fmax(x1, (t)->p[z_][0]); y0 = fmin(y0, (t)->p[z_][1]); y1 = fmax(y1, (t)->p[z_][1]); } \
    for (int i = (int)fmax(0, (x0 - (m)) / G); i < nx && i * G <= x1 + (m); i++) for (int j = (int)fmax(0, (y0 - (m)) / G); j < ny && j * G <= y1 + (m); j++)

/* ---- what a routed net takes from the others ---- */
static void disc(int i, int j, double r, unsigned char *m, int d, int *st, int tag) {
    int R = (int)(r / G) + 1; double r2 = (r / G - 1e-6) * (r / G - 1e-6);
    for (int a = -R; a <= R; a++) for (int b = -R; b <= R; b++) if (a * a + b * b < r2 && i + a >= 0 && i + a < nx && j + b >= 0 && j + b < ny) { int c = AT(i + a, j + b); if (st[c] != tag) { st[c] = tag; m[c] = (unsigned char)(m[c] + d); } }
}
static void take(net_t *t, int d) {
    double w = width[t->cls] / 2;
    for (int pass = 0; pass <= 2 * L; pass++) {
        int tag = ++mark;
        for (int q = 0; q < t->n; q++) {
            node_t a = t->path[q]; int via = q + 1 < t->n && !t->brk[q + 1] && t->path[q + 1].k != a.k;
            if (pass < 2 * L) { int l = pass % L, c = pass / L; if (a.k == l) disc(a.i, a.j, w + clr + width[c] / 2, use[c][l], d, stamp, tag); if (via) disc(a.i, a.j, VIA_R + clr + width[c] / 2, use[c][l], d, stamp, tag); }
            else { disc(a.i, a.j, w + clr + VIA_R, vuse, d, stamp, tag); if (via) disc(a.i, a.j, 2 * VIA_R + clr, vuse, d, stamp, tag); }
        }
    }
}

/* ---- shortest path ---- */
typedef struct { float d; int u; } heap_t;
static heap_t *hp; static int hn, hcap;
static void push(float d, int u) { if (hn == hcap) hp = realloc(hp, sizeof *hp * (size_t)(hcap = hcap * 2 + 1024)); int i = hn++; while (i && hp[(i - 1) / 2].d > d) { hp[i] = hp[(i - 1) / 2]; i = (i - 1) / 2; } hp[i] = (heap_t){ d, u }; }
static heap_t pop(void) { heap_t r = hp[0], x = hp[--hn]; int i = 0; for (;;) { int c = 2 * i + 1; if (c >= hn) break; if (c + 1 < hn && hp[c + 1].d < hp[c].d) c++; if (hp[c].d >= x.d) break; hp[i] = hp[c]; i = c; } hp[i] = x; return r; }
static float *cost, *ahead; static int *from; static unsigned char *goal, *src;

static void cells(int id, int group, unsigned char *m) {            /* cells inside the copper of a group */
    int c = net[id].cls;
    for (int q = 0; q < nitems; q++) if (it[q].net == id && it[q].group == group) { AROUND(&it[q], 0) if (deep(&it[q], i * G, j * G)) for (int l = 0; l < L; l++) if (it[q].layers >> l & 1) { short o = own[c][l][AT(i, j)]; if (o == id || o == 0) m[l * N + AT(i, j)] = 1; } }
}
static void add(net_t *t, int u, int brk) { if (t->n == t->cap) { t->cap = t->cap * 2 + 256; t->path = realloc(t->path, sizeof(node_t) * (size_t)t->cap); t->brk = realloc(t->brk, (size_t)t->cap); } int c = u % N; t->path[t->n] = (node_t){ u / N, c / ny, c % ny }; t->brk[t->n++] = (char)brk; }

static void guess(int zero) {                                       /* free distance to the nearest goal: the search looks that way first */
    if (zero) { memset(ahead, 0, 4 * (size_t)N); return; }
    for (int q = 0; q < N; q++) { ahead[q] = 1e9f; for (int l = 0; l < L; l++) if (goal[l * N + q]) ahead[q] = 0; }
    const float s = 1.41421f;
#define NEAR(a, b, w) if (i + (a) >= 0 && i + (a) < nx && j + (b) >= 0 && j + (b) < ny && ahead[AT(i + (a), j + (b))] + (w) < ahead[AT(i, j)]) ahead[AT(i, j)] = ahead[AT(i + (a), j + (b))] + (w)
    for (int i = 0; i < nx; i++) for (int j = 0; j < ny; j++) { NEAR(-1, 0, 1); NEAR(0, -1, 1); NEAR(-1, -1, s); NEAR(-1, 1, s); }
    for (int i = nx - 1; i >= 0; i--) for (int j = ny - 1; j >= 0; j--) { NEAR(1, 0, 1); NEAR(0, 1, 1); NEAR(1, 1, s); NEAR(1, -1, s); }
}
static int route(int id, double pf) {
    net_t *t = &net[id]; int c = t->cls, left = t->groups, bad = 0; char *joined = calloc((size_t)t->groups + 1, 1);
    t->n = 0; memset(src, 0, (size_t)(L * N)); cells(id, 0, src); joined[0] = 1; left--;
    while (left > 0) {
        if (t->rail) { memset(src, 0, (size_t)(L * N)); int g = 1; while (joined[g]) g++; cells(id, g, src); joined[g] = 1; }       /* a pad of a plane: from it to the plane */
        memset(goal, 0, (size_t)(L * N)); for (int g = 0; g < t->groups; g++) if (t->rail ? g == 0 : !joined[g]) cells(id, g, goal);
        for (int u = 0; u < L * N; u++) { cost[u] = 1e18f; from[u] = -1; }
        guess(t->rail); hn = 0; for (int u = 0; u < L * N; u++) if (src[u]) { cost[u] = 0; push(ahead[u % N], u); }
        int end = -1;
        while (hn) {
            heap_t h = pop(); int u = h.u; if (h.d > cost[u] + ahead[u % N]) continue;
            if (goal[u]) { end = u; break; }
            int l = u / N, q = u % N, i = q / ny, j = q % ny;
            if (t->rail && from[u] >= 0 && from[u] / N != l) { end = u; break; }                       /* a via reaches the plane */
            for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) {
                if ((!a && !b) || i + a < 0 || i + a >= nx || j + b < 0 || j + b >= ny) continue;
                int v = AT(i + a, j + b); short o = own[c][l][v]; if (o && o != id) continue;
                float d = cost[u] + (a && b ? 1.41421f : 1.f) * (float)((1 + slow[l][v] + hist[l][v]) * (1 + pf * use[c][l][v])); v += l * N;
                if (d < cost[v]) { cost[v] = d; from[v] = u; push(d + ahead[v % N], v); }
            }
            for (int m = 0; m < L; m++) {
                if (m == l) continue;
                short o = vown[q], f = own[c][m][q];
                if ((o && o != id) || (f && f != id)) continue;
                for (int k = 0; k < t->n; k++) if (k + 1 < t->n && !t->brk[k + 1] && t->path[k + 1].k != t->path[k].k && hypot(t->path[k].i - i, t->path[k].j - j) * G < .55 && (t->path[k].i != i || t->path[k].j != j)) o = -1;       /* drills of the same net too close */
                if (o != -1) { float d = cost[u] + (float)((14 + 6 * vhist[q]) * (1 + pf * vuse[q])); int v = m * N + q; if (d < cost[v]) { cost[v] = d; from[v] = u; push(d + ahead[v % N], v); } }
            }
        }
        if (end < 0) { bad++; if (t->rail) { left--; continue; } break; }
        int first = 1; for (int u = end; u >= 0; u = from[u]) { add(t, u, first); src[u] = 1; first = 0; }
        if (!t->rail) for (int g = 0; g < t->groups; g++) if (!joined[g]) { static unsigned char *m; if (!m) m = malloc((size_t)(L * N)); memset(m, 0, (size_t)(L * N)); cells(id, g, m); if (m[end]) { joined[g] = 1; left--; for (int u = 0; u < L * N; u++) src[u] |= m[u]; } }
        if (t->rail) left--;
    }
    free(joined); return bad;
}

int main(int argc, char **argv) {
    double W, H; int turns = argc > 1 ? atoi(argv[1]) : 150; if (argc > 2) L = atoi(argv[2]);
    if (scanf("%lf %lf %lf %lf %lf %lf %d %d", &W, &H, &G, &clr, &width[0], &width[1], &nets, &nitems) != 8 || nets >= MAXN) return 2;
    nx = (int)(W / G + .5) + 1; ny = (int)(H / G + .5) + 1; N = nx * ny; hw = W; hh = H; it = calloc((size_t)nitems, sizeof *it);
    for (int n = 1; n <= nets; n++) if (scanf("%d %d %d", &net[n].cls, &net[n].rail, &net[n].groups) != 3) return 2;
    for (int l = 0; l < L; l++) { for (int c = 0; c < 2; c++) { own[c][l] = calloc((size_t)N, 2); use[c][l] = calloc((size_t)N, 1); } hist[l] = calloc((size_t)N, 4); slow[l] = calloc((size_t)N, 1); }
    vown = calloc((size_t)N, 2); vuse = calloc((size_t)N, 1); vhist = calloc((size_t)N, 4); stamp = calloc((size_t)N, 4); cost = malloc(4 * (size_t)(L * N)); ahead = malloc(4 * (size_t)N); from = malloc(4 * (size_t)(L * N)); goal = malloc((size_t)(L * N)); src = malloc((size_t)(L * N));
    /* items: net (0: none), layers, kind (0 track, 1 pad, 2 via, 3 no tracks, 4 no vias, 5 heavy copper: dear), group, extra clearance, points */
    for (int q = 0; q < nitems; q++) {
        item_t *t = &it[q]; int kind; double extra;
        if (scanf("%d %d %d %d %lf %d", &t->net, &t->layers, &kind, &t->group, &extra, &t->n) != 6 || t->n > 256) return 2;
        for (int k = 0; k < t->n; k++) if (scanf("%lf %lf", &t->p[k][0], &t->p[k][1]) != 2) return 2;
        double c0 = fmax(clr, extra), ct = c0; int id = t->net ? t->net : -1;
        AROUND(t, .8) {
            double d = dist(t, i * G, j * G); int c = AT(i, j);
            for (int l = 0; l < L; l++) if (t->layers >> l & 1) for (int k = 0; k < 2; k++) {
                if (kind == 3 ? d < width[k] / 2 + .01 : kind < 3 && d < ct + width[k] / 2 + .004) claim(&own[k][l][c], kind == 3 ? -1 : id);
                if (kind == 5 && d <= 0 && !k) slow[l][c] = 40;
            }
            if (kind == 4 && d < VIA_R + .01) claim(&vown[c], -1);
            if (kind < 3) { if (d < c0 + VIA_R + .004) claim(&vown[c], id); if (kind && d < VIA_R + .05) claim(&vown[c], -1); if (kind == 2 && d < .29) claim(&vown[c], -1); }
        }
        t->kind = kind; if (kind > 2) t->net = 0;
    }
    for (int i = 0; i < nx; i++) for (int j = 0; j < ny; j++) {      /* edge; the round corners take 0.45 mm more */
        double x = fmin(i * G, W - i * G), y = fmin(j * G, H - j * G), m = fmin(x, y), r = 1.5; if (x < r && y < r) m = r - hypot(r - x, r - y);
        for (int c = 0; c < 2; c++) if (m < .31 + width[c] / 2) for (int l = 0; l < L; l++) own[c][l][AT(i, j)] = -1;
        if (m < .6) vown[AT(i, j)] = -1;
    }
    if (getenv("MAP")) for (int j = 0; j < ny; j += 5) { for (int i = 0; i < nx; i += 3) { int f = 0; for (int a = 0; a < 3 && i + a < nx; a++) for (int b = 0; b < 5 && j + b < ny; b++) f |= vown[AT(i + a, j + b)] == 0; fputc(f ? '.' : '#', stderr); } fputc('\n', stderr); }       /* where a via fits */
    double grow = 1.03, top = 30, more = .5;                         /* slow is what works: every net again at every turn, a little dearer */
    double pf = .5; int clash = 0, turn;
    for (turn = 0; turn < turns; turn++) {
        clash = 0;
        for (int m = 1; m <= nets; m++) {
            int n = m;
            net_t *t = &net[n]; if (t->groups < 2) continue;
            if (turn) take(t, -1);
            int b = route(n, pf); if (b && !turn) printf("# net %d: %d ends without a way\n", n, b);
            take(t, 1);
        }
        for (int n = 1; n <= nets; n++) {                            /* where it still clashes, dearer from now on */
            net_t *t = &net[n]; if (t->groups < 2) continue; take(t, -1); int hit = 0;
            for (int q = 0; q < t->n; q++) { node_t a = t->path[q]; int c = AT(a.i, a.j); if (use[t->cls][a.k][c]) { hist[a.k][c] += (float)more; if ((turn == turns - 1 || turn % 100 == 99) && !(hit & 1)) fprintf(turn == turns - 1 ? stdout : stderr, "# clash: net %d, layer %d, at %.2f %.2f\n", n, a.k, a.i * G, a.j * G); hit |= 1; } if (q + 1 < t->n && !t->brk[q + 1] && t->path[q + 1].k != a.k && vuse[c]) { vhist[c] += (float)more; if (turn == turns - 1 || turn % 100 == 99) fprintf(turn == turns - 1 ? stdout : stderr, "# clash: net %d, via at %.2f %.2f\n", n, a.i * G, a.j * G); hit |= 2; } }
            clash += hit > 0; take(t, 1);
        }
        fprintf(stderr, "turn %d: %d nets clash\n", turn, clash); fflush(stderr);
        if (!clash) break;
        if (pf < top) pf *= grow;
    }
    printf("# turns %d clashes %d\n", turn + 1, clash);
    for (int n = 1; n <= nets; n++) for (int q = 0; q < net[n].n; q++) printf("%d %d %d %.3f %.3f\n", n, net[n].brk[q], net[n].path[q].k, net[n].path[q].i * G, net[n].path[q].j * G);
    return 0;
}
