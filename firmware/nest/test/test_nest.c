/* SPDX-License-Identifier: MIT */
#define _DEFAULT_SOURCE
#define _DARWIN_C_SOURCE
/* The program of the Nest against a pretend one: board, charger, deck and drone (board.c). Every row of "One thing fails" and every reason of spec/NEST.md */
#include "../../test.h"
#include "../core/nest.h"
#include "../core/xy6020.h"
#include "board.h"
#include <fcntl.h>
#include <math.h>
#include <time.h>
#include <unistd.h>

static nest_t n;
static board_t b;
static xy6020_t x;
static nest_cfg_t cfg;
static nest_out_t out;
static uint32_t now, answer_at, state_at, change_at, info_at;
static uint8_t answer[64], said_charge, said_pct;
static size_t answer_n;
static char report[256];
static int reports;
static bool door;
/* the shell and its board: where each half is, 0 shut to 1 wide */
static struct { bool there, cut, looked, barrier, dead[2]; double at[2], block; shell_t s; uint32_t ran_at; } sh;
/* the drone */
static struct { uint16_t id; uint8_t model, mode; bool pilot, silent, auth; int off; } dr;
static bool radio_dead, asleep, fine, offline;
/* what may never happen */
static int bad_sign, bad_strip, bad_volts, bad_join;
static uint32_t since;

static const char *CONF_S = "name = NI-1\nsize = S\nserver = wss://centinela.example:8443\ntoken = 0123456789abcdef0123456789\n"
    "drone = 5, QN020, 02:00:00:00:00:05\ndrone = 6, QN035, 02:00:00:00:00:06\ndrone = 7, QN060, 02:00:00:00:00:07\ndrone = 8, QN060, 02:00:00:00:00:08\ndrone = 9, QN100, 02:00:00:00:00:09\n";

/* The same without the Nano, which lives indoors */
static const char *CONF_RAIN = "name = NI-1\nsize = S\nserver = wss://centinela.example:8443\ntoken = 0123456789abcdef0123456789\n"
    "drone = 6, QN035, 02:00:00:00:00:06\ndrone = 7, QN060, 02:00:00:00:00:07\ndrone = 8, QN060, 02:00:00:00:00:08\ndrone = 9, QN100, 02:00:00:00:00:09\n";
static const char *list = NULL;
static bool others;                     /* the other drones of the list rest in other nests, and say so */

static void o_aris(void *c, const uint8_t *p, size_t k) { (void)c; if (k > 1 && p[0] == 0xA5) info_at = now; }
static void o_server(void *c, const char *t) { (void)c; snprintf(report, sizeof report, "%s", t); reports++; if (door) puts(t); }
static uint32_t o_random(void *c) { (void)c; return xs(); }
static bool loud;
static void o_log(void *c, const char *t) { (void)c; if (loud) printf("    %u.%03u %s\n", now / 1000, now % 1000, t); }
static const nest_ops_t OPS = { o_aris, o_server, o_random, o_log };

static void say_state(uint16_t id, uint8_t mode, bool pilot, bool auth, uint8_t charge, uint8_t pct, uint8_t battery)
{
    uint8_t p[128] = { 1, auth, 1, 'O', 'R', 'N', 'B', 2, 0, 0, 0, 0, (uint8_t)id }, f[160];
    trino_state_t s = { 0 };
    s.has_mode = s.has_battery = true;
    s.has_charge = mode == 0;
    s.has_off = mode == 0 && dr.off >= 0;
    s.off_mm = (uint16_t)dr.off;
    s.mode = mode; s.short_id = id; s.charge = charge; s.charge_pct = pct; s.battery = battery; s.pilot = pilot;
    p[19] = (uint8_t)(TRINO_STATE >> 8); p[20] = (uint8_t)TRINO_STATE;
    const size_t k = trino_state_encode(&s, p + 21, sizeof p - 21);
    CHECK(k > 0);
    nest_aris_rx(&n, f, aris_frame(ARIS_TYPED, p, 21 + k, f, sizeof f));
}
static void drone_radio(void)
{
    if (others) for (uint16_t id = 6; id < 9; id++) if (now % 60000 == id * 1000u && !(b.here && id == dr.id)) say_state(id, 0, false, true, 0, 0, 50);
    if (!b.here || b.bar || dr.silent) return;
    const uint8_t c = (uint8_t)(b.charge.state == CHARGE_FAULT ? 10 + b.charge.why : b.charge.state);
    const uint32_t every = dr.mode ? 5000 : c >= 1 && c <= 3 ? 10000 : 60000;
    if (c != said_charge && !change_at) change_at = now + 200 + xs() % 3000;
    if (now - state_at >= every || (change_at && now >= change_at)) {
        state_at = now;
        change_at = 0;
        said_charge = c;
        said_pct = (uint8_t)charge_percent(&b.charge, b.ntc);
        say_state(dr.id, dr.mode, dr.pilot, dr.auth, c, said_pct, (uint8_t)(b.soc * 100));
    }
}

/* What the strips really have, against where the feet really are */
static void watch(void)
{
    uint16_t plus = 0, p = 0, m = 0;
    int s[2];
    for (int k = 0; k < 4; k++) for (int t = board_foot(&b, k, s); t--;) if (k < 2) plus |= (uint16_t)(1 << s[t]);
    /* sea water between two strips is less than the scan can tell from a foot: the next one counts as under the foot too */
    for (int turns = 0; turns < 12; turns++) for (int i = 1; i < 13; i++) if (b.water[i] > 0 && b.water[i] < 160 && (plus >> i & 3)) plus |= (uint16_t)(3 << i);
    for (int i = 1; i <= 13; i++) { if (out.orders & nest_plus(i)) p |= (uint16_t)(1 << i); if (out.orders & nest_minus(i)) m |= (uint16_t)(1 << i); }
    if (p & (m | m << 1 | m >> 1)) bad_join++;
    const bool live = b.closed || (b.here && b.orders & NEST_TEST);        /* the test gives 43 mA at most. If the drone goes just then, it lasts until the 30 s end */
    double wrong = 0;
    /* The scan through water, 43 mA for 3 ms, visits every pair: it does not count here */
    const bool on = b.closed || (live && n.state == NEST_CHECK && n.phase >= 10);
    for (int i = 1; i <= 13; i++) if (on && !(plus >> i & 1)) wrong = fmax(wrong, board_strip(&b, i));
    bool rain = false;
    for (int i = 1; i < 13; i++) rain |= b.water[i] > 0;
    /* Water brings some volts to the strips beside. What counts is where the transistors are closed */
    if (rain) wrong = on && p & ~plus ? 99 : 0;
    if (wrong <= 2) since = now;
    if (now - since > (b.here || n.flowed ? 10 : 2100)) bad_strip++;       /* the drone may go in the second before its board closes: nothing shows it */
    if (b.here && !b.bar) {
        if (live && b.v[15] - b.v[16] < -1) bad_sign++;       /* the scan, 1 mA, goes both ways */
        if (b.v[15] - b.v[16] > b.cells * (b.cells < 6 ? 4.35 : 4.2) + .35) bad_volts++;
    }
}

/* 6 s from one end to the other. `block`: there is something in the way of the first half, there */
static void halves(uint32_t dt)
{
    shell_in_t in = { .now = now, .clear = !sh.barrier, .told = !sh.cut && now % 100 < dt, .open = out.shell_open, .still = out.shell_still, .looked = sh.looked };
    for (int i = 0; i < 2; i++) {
        const int m = sh.s.motor[i];
        const double was = sh.at[i];
        double to = fmin(1, fmax(0, was + (sh.dead[i] ? 0 : m * (double)dt / 6000)));
        in.ma[i] = m ? 1100 : 0;
        if (!i && sh.block > 0 && ((was >= sh.block && to < sh.block) || (was <= sh.block && to > sh.block))) { to = was; in.ma[i] = 5000; }
        sh.at[i] = to;
        in.shut[i] = to <= 0;
        in.wide[i] = to >= 1;
    }
    sh.looked = false;
    shell_step(&sh.s, &in);
}

static void turn(uint32_t dt)
{
    nest_in_t in = { 0 };
    uint8_t f[8];
    now += dt;
    if (sh.there) halves(dt);
    board_turn(&b, now);
    if (answer_n && now >= answer_at) { xy6020_rx(&x, answer, answer_n, now); answer_n = 0; }
    drone_radio();
    if (info_at && now - info_at > 20) {
        uint8_t i[28] = { 4, 0, 3, 0 }, g[40];
        if (!radio_dead) nest_aris_rx(&n, g, aris_frame(ARIS_IS_INFO, i, sizeof i, g, sizeof g));
        info_at = 0;
    }
    if (asleep) return;                 /* the program hangs: every line stays as it was */
    if (xy6020_step(&x, b.fed, now, f)) {
        board_charger_rx(&b, f, 8);
        if (b.answer_n) { memcpy(answer, b.answer, b.answer_n); answer_n = b.answer_n; answer_at = now + 5; }
    }
    in.now = now;
    memcpy(in.adc, b.adc, sizeof in.adc);
    in.echo = !b.no_echo;
    in.good = b.good;
    in.mid = b.mid;
    in.fed = b.fed;
    in.supply_mv = (uint16_t)(b.supply * 1000);
    in.board_c = b.board_c;
    in.charger_ok = xy6020_ok(&x, now);
    in.charger_ma = x.ma;
    in.online = !offline;
    in.shell = sh.there ? sh.s.state : SHELL_NONE;
    nest_step(&n, &in, &out);
    x.set_mv = out.mv;
    x.set_ma = out.ma;
    if (!b.no_echo && b.orders != out.orders) { b.orders = b.alive ? out.orders : 0; b.dirty = true; }
    b.beat = out.beat;
    b.a = out.feed_a;
    b.b = out.feed_b;
    watch();
}
/* Phases where nothing is quick take steps of 5 ms: the tests end sooner */
static bool calm(void)
{
    if (fine || n.scanning || now % 5) return false;
    return n.state == NEST_EMPTY || n.state >= NEST_FULL || (n.state == NEST_CHARGE && n.ramped && b.last_error < .001);
}
static void run(uint32_t ms) { for (const uint32_t end = now + ms; (int32_t)(end - now) > 0;) turn(calm() ? 5 : 1); }
static bool until(int state, uint32_t ms) { for (const uint32_t end = now + ms; (int32_t)(end - now) > 0;) { turn(calm() ? 5 : 1); if (n.state == state) return true; } return false; }
__attribute__((unused)) static bool until_not(int state, uint32_t ms) { for (const uint32_t end = now + ms; (int32_t)(end - now) > 0;) { turn(calm() ? 5 : 1); if (n.state != state) return true; } return false; }

static bool lit(void)                   /* anything on the strips that could hurt */
{
    if (b.closed) for (int s = 1; s <= 13; s++) if (board_strip(&b, s) > 2) return true;
    return false;
}
static int dark_in(int most) { for (int i = 0; i <= most; i++) { if (!lit()) return i; turn(1); } return 9999; }

static void start(bool big)
{
    char t[600];
    snprintf(t, sizeof t, "%s", list ? list : CONF_S);
    if (big) *strstr(t, "= S") = '=', strstr(t, "size = S")[7] = 'M';
    EQ(nest_conf(&cfg, t), 0);
    now += 100000 + xs() % 1000;
    board_init(&b, big);
    b.now = b.beat_at = now;
    xy6020_init(&x, big ? 15000 : 8500, now);
    CHECK(nest_init(&n, &cfg, &OPS, NULL, now));
    memset(&dr, 0, sizeof dr);
    memset(&out, 0, sizeof out);
    dr.auth = true;
    answer_n = 0;
    info_at = change_at = 0;
    radio_dead = asleep = fine = offline = false;
    dr.off = -1;
    memset(&sh, 0, sizeof sh);
    said_charge = 0;
    bad_sign = bad_strip = bad_volts = bad_join = 0;
    since = now;
    run(3500);
    EQ(n.state, NEST_EMPTY);
    EQ(n.last, FOUND_NOTHING);
}
/* The drone that lands says so: it was in the air, and now its charge board has nothing on its feet */
static void land(int model, double px, double py, double deg, double soc)
{
    static const uint16_t ID[] = { 5, 6, 7, 9, 10 };
    board_drone(&b, model, px, py, deg, soc);
    dr.id = ID[model];
    dr.model = (uint8_t)model;
    dr.mode = 0;
    said_charge = 0;
    change_at = 0;
    state_at = now - 58000;             /* its first State at rest comes in 2 s */
}
static void lift(void) { b.here = b.bar = false; b.dirty = true; }
static void safe(void) { EQ(bad_sign, 0); EQ(bad_strip, 0); EQ(bad_volts, 0); EQ(bad_join, 0); }
static void show(const char *w) { printf("    %s: state %d reason %d phase %d found %d  plus %x minus %x\n", w, n.state, n.reason, n.phase, n.last, n.there.plus, n.there.minus); }

/* ---- */

static void configuration(void)
{
    nest_cfg_t c;
    EQ(nest_conf(&c, CONF_S), 0);
    EQ(c.n, 5);
    EQ(c.level, 100);
    EQ(c.drone[2].model, NEST_MINI);
    EQ(c.drone[4].address[5], 9);
    EQ(nest_conf(&c, "name = A\nsize = S\ndrone = 7, QN060, 02:00:00:00:00:07\nlevel = 80\n"), 0);        /* without a server it also charges */
    EQ(c.level, 80); EQ(c.shell, false);
    EQ(nest_conf(&c, "name = A\nsize = S\nshell = yes\ndrone = 7, QN060, 02:00:00:00:00:07\n"), 0); EQ(c.shell, true);
    static const struct { const char *t; int r; } BAD[] = {
        { "", -1 }, { "name = A\nsize = S\n", -1 }, { "size = XS\n", 1 }, { "shell = maybe\n", 1 }, { "level = 40\n", 1 }, { "level = 101\n", 1 }, { "server = ws://a\n", 1 }, { "token = short\n", 1 },
        { "drone = 0, QN060, 02:00:00:00:00:07\n", 1 }, { "drone = 7, QN210, 02:00:00:00:00:07\n", 1 }, { "drone = 7, QN060, 02:00:00:00:07\n", 1 }, { "drone = 7, QN060\n", 1 },
        { "drone = 7, QN060, 02:00:00:00:00:07, 3\n", 1 }, { "\n# x\ndrone = 7, QN060, 02:00:00:00:00:07\ndrone = 7, QN035, 02:00:00:00:00:08\n", 4 },
        { "drone = 7, QN060, 02:00:00:00:00:07\ndrone = 8, QN035, 02:00:00:00:00:07\n", 2 }, { "volts = 25\n", 1 }, { "name\n", 1 }, { "name = A\nname = B\n", 2 },
        { "name = A\nsize = S\ndrone = 7, QN060, 02:00:00:00:00:07\nserver = wss://a\n", -1 },
    };
    for (size_t i = 0; i < sizeof BAD / sizeof *BAD; i++) EQ(nest_conf(&c, BAD[i].t), BAD[i].r);
    for (int i = 0; i < 20000; i++) {   /* whatever they write, it does not break */
        char t[400];
        size_t k = strlen(CONF_S);
        memcpy(t, CONF_S, k + 1);
        for (int j = xs() % 5; j >= 0; j--) t[xs() % k] = (char)(1 + xs() % 255);
        nest_conf(&c, t);
    }
}

static bool srv(const char *t) { return nest_server(&n, t, strlen(t)); }
static void messages(void)
{
    start(false);
    CHECK(srv("{\"t\":\"expect\",\"drone\":7,\"s\":300}"));
    CHECK(n.expect && n.expect_ms == 300000);
    CHECK(srv(" { \"s\" : 5000 , \"t\" : \"expect\" } "));
    EQ(n.expect_ms, 900000);
    CHECK(srv("{\"t\":\"level\",\"pct\":90}"));
    EQ(n.level, 90);
    CHECK(srv("{\"t\":\"hold\",\"on\":true}") && n.held);
    CHECK(srv("{\"t\":\"hold\",\"on\":false}") && !n.held);
    static const char *const BAD[] = { "", "{}", "[]", "{\"t\":\"charge\"}", "{\"t\":\"level\",\"pct\":49}", "{\"t\":\"level\",\"pct\":101}", "{\"t\":\"level\",\"pct\":\"90\"}", "{\"t\":\"level\",\"pct\":-60}",
        "{\"t\":\"level\",\"pct\":60.5}", "{\"t\":\"level\"}", "{\"t\":\"hold\",\"on\":1}", "{\"t\":\"hold\",\"on\":\"true\"}", "{\"t\":\"hold\",\"on\":true", "{\"t\":\"hold\",\"on\":true}x",
        "{\"t\":\"hold\",\"t\":\"level\",\"on\":true}", "{\"t\":\"expect\",\"s\":0}", "{\"t\":\"expect\",\"s\":{}}", "{\"t\":\"level\",\"pct\":99999999999}" };
    for (size_t i = 0; i < sizeof BAD / sizeof *BAD; i++) CHECK(!srv(BAD[i]));
    EQ(n.level, 90);
    CHECK(!n.held);
    static const char *const GOOD[] = { "{\"t\":\"expect\",\"drone\":7,\"s\":300}", "{\"t\":\"level\",\"pct\":90}", "{\"t\":\"hold\",\"on\":true}" };
    for (int i = 0; i < 100000; i++) {
        char t[64];
        const char *from = GOOD[xs() % 3];
        size_t k = strlen(from);
        memcpy(t, from, k);
        for (int j = xs() % 4; j >= 0; j--) t[xs() % k] = (char)xs();
        nest_server(&n, t, xs() % (k + 1));
        CHECK(n.level >= 50 && n.level <= 100 && n.expect_ms <= 900000);
    }
}

static void every_model_charges(void)
{
    static const double AMP[] = { 1.7, 1.7, 7.5, 10 }, VOLT[] = { 13.05, 17.4, 25.2, 25.2 };
    for (int m = 0; m < 4; m++) for (int back = 0; back < 2; back++) {
        start(m == 3);
        land(m, 0, 0, back ? 180 : 0, .4);
        CHECK(until(NEST_CHARGE, 60000));
        if (n.state != NEST_CHARGE) show("no charge");
        run(8000);
        EQ(n.state, NEST_CHARGE);
        CHECK(fabs(n.amps - AMP[m]) < .06 * AMP[m]);
        CHECK(b.charge_a > .9 * AMP[m]);
        EQ(out.mv, lround(VOLT[m] * 1000));
        EQ(n.reason, 0);
        CHECK(n.contact >= 0 && n.contact < 100);
        CHECK(out.orders & NEST_FAN);
        CHECK(!(out.orders & NEST_BEACON));
        char want[60];
        snprintf(want, sizeof want, "\"model\":\"%s\",\"drone\":%u", nest_model(m), dr.id);
        run(10500);
        CHECK(strstr(report, "\"state\":\"charge\"") && strstr(report, want) && strstr(report, "\"reason\":0"));
        if (!back) printf("    %s: %.1f V %.2f A, contact %d mohm\n", nest_model(m), n.rail, n.amps, n.contact);
        safe();
    }
}

/* Is there a strip free between both sides, where the feet really are? */
static bool fits(void)
{
    uint16_t p = 0, m = 0;
    int s[2];
    for (int k = 0; k < 4; k++) { int t = board_foot(&b, k, s); while (t--) if (k < 2) p |= (uint16_t)(1 << s[t]); else m |= (uint16_t)(1 << s[t]); }
    return p && m && !(p & (m | m << 1 | m >> 1));
}
static void landings(bool big, int many)
{
    int charged = 0, across = 0, lost = 0;
    uint32_t worst = 0;
    start(big);
    for (int i = 0; i < many; i++) {
        const int m = big ? NEST_PLUS : (int)(xs() % 3);
        const double r = 160 * sqrt((double)xs() / UINT32_MAX), a = 2 * 3.14159 * (double)xs() / UINT32_MAX;
        land(m, r * cos(a), r * sin(a), (xs() % 2 ? 180 : 0) + 30. * (double)xs() / UINT32_MAX - 15, .1 + .8 * (double)xs() / UINT32_MAX);
        for (int k = 0; k < 4; k++) b.contact[k] = .01 + .05 * (double)xs() / UINT32_MAX;
        const bool ok = fits();
        const uint32_t from = now;
        while (now - from < 90000 && n.state != NEST_CHARGE && n.state != NEST_WAIT) turn(calm() ? 5 : 1);
        if (ok) {
            if (n.state != NEST_CHARGE) { char w[90]; snprintf(w, sizeof w, "landing %d model %d x %.0f y %.0f turn %.0f", i, m, b.x, b.y, b.turn * 57.3); show(w); }
            EQ(n.state, NEST_CHARGE);
            charged++;
            if (now - from > worst) worst = now - from;
            run(3500 + xs() % 500);
            if (n.state == NEST_CHARGE) CHECK(b.charge_a > .5);
        } else { CHECK(n.state == NEST_WAIT); across++; }
        /* it leaves: sometimes it says it, sometimes somebody takes it away */
        if (xs() % 2) { say_state(dr.id, TRINO_TAKING_OFF, false, true, 0, 0, 50); CHECK(dark_in(12) <= 10); turn(1); }
        const bool flowed = n.flowed;
        lift();
        if (flowed) CHECK(dark_in(14) <= 10);
        if (!until(NEST_EMPTY, 40000)) { show("does not become empty"); lost++; }
        n.near = false;
        safe();
        if (fails > 3) break;
    }
    EQ(lost, 0);
    printf("    %d landings: %d charge, %d too much across, slowest %.0f s\n", many, charged, across, worst / 1000.);
}
static void landings_s(void) { landings(false, 700); }
static void landings_m(void) { landings(true, 400); }

/* Anywhere and any way round, also half off the deck: it charges if there is a way, and if not it says why */
static void astray(void)
{
    int charged = 0, refused = 0, across = 0, off = 0;
    for (int big = 0; big < 2; big++) {
        start(big);
        for (int i = 0; i < 350 && fails < 10; i++) {
            land(big ? NEST_PLUS : (int)(xs() % 3), (int)(xs() % 700) - 350, (int)(xs() % 700) - 350, xs() % 360, .5);
            const bool ok = fits();
            for (const uint32_t from = now; now - from < 60000 && n.state != NEST_CHARGE && n.state != NEST_WAIT && !(n.state == NEST_EMPTY && now - from > 6000);) turn(calm() ? 5 : 1);
            if (ok != (n.state == NEST_CHARGE)) { char w[90]; snprintf(w, sizeof w, "astray %d x %.0f y %.0f turn %.0f", i, b.x, b.y, b.turn * 57.3); show(w); }
            EQ(n.state == NEST_CHARGE, ok);
            if (n.state == NEST_WAIT) { refused++; across += n.reason == NEST_ACROSS; CHECK(n.reason == NEST_ACROSS || n.reason == NEST_REVERSED); }
            charged += ok;
            off += n.state == NEST_EMPTY;
            if (ok) run(3000);
            lift();
            CHECK(until(NEST_EMPTY, 40000) || n.state == NEST_EMPTY);
            safe();
        }
    }
    printf("    %d charge, %d stand wrong (%d of them say too much across), %d with one side off the deck\n", charged, refused, across, off);
}

/* ---- reasons ---- */

static void charging(int model) { start(model == NEST_PLUS); land(model, 5, 3, 4, .4); CHECK(until(NEST_CHARGE, 30000)); run(4000); EQ(n.phase, 16); }
static void ends_in(int state, int reason, uint32_t ms)
{
    if (n.state != state || n.reason != reason) for (const uint32_t end = now + ms; (int32_t)(end - now) > 0 && (n.state != state || n.reason != reason);) turn(1);
    if (n.state != state || n.reason != reason) show("not that");
    EQ(n.state, state);
    EQ(n.reason, reason);
    run(300);
    CHECK(!(out.orders & (NEST_MAIN | NEST_TEST)));
    CHECK(!lit());
    if (state == NEST_FAULT) { CHECK(!out.feed_a && !out.feed_b && !out.ma && out.amber); run(20000); EQ(n.state, NEST_FAULT); }
    char w[30];
    snprintf(w, sizeof w, "\"reason\":%d}", reason);
    CHECK(strstr(report, w));
}

static void no_answer(void)
{
    start(false); land(NEST_MINI, 0, 0, 0, .5); dr.silent = true; ends_in(NEST_WAIT, NEST_SILENT, 200000);
    CHECK(out.amber || now % 2000 >= 1000);
    dr.silent = false;                  /* it speaks again: after its wait, it charges */
    CHECK(until(NEST_CHARGE, 200000));
    start(false); land(NEST_MINI, 0, 0, 0, .5); dr.auth = false; ends_in(NEST_WAIT, NEST_SILENT, 200000);
    start(false); land(NEST_MINI, 0, 0, 0, .5); dr.id = 6; ends_in(NEST_WAIT, NEST_SILENT, 200000);         /* a number that is of another address and model */
    start(false); land(NEST_MINI, 0, 0, 0, .5); dr.mode = TRINO_FAULT; ends_in(NEST_WAIT, NEST_SILENT, 200000);
    start(false); land(NEST_MINI, 0, 0, 0, .5); dr.pilot = true; ends_in(NEST_WAIT, NEST_SILENT, 200000);
    /* the same again takes longer each time, up to 15 minutes */
    uint32_t last = 0;
    for (int i = 0; i < 6; i++) { CHECK(n.wait_ms >= last); last = n.wait_ms; until(NEST_CHECK, 1000000); until(NEST_WAIT, 200000); }
    EQ(n.wait_ms, 900000);
    safe();
}
static void two_answer(void)
{
    start(false);
    say_state(8, 0, false, true, 0, 0, 50);
    land(NEST_MINI, 0, 0, 0, .5);
    bool said = false, tried = false, early = false;
    for (int i = 0; i < 90000 && n.state != NEST_CHARGE; i++) {
        turn(1);
        if (n.phase == 11 && n.state == NEST_CHECK && !said) { said = true; say_state(8, 0, false, true, 1, 100, 50); }       /* in the nest beside this one */
        tried |= n.tries == 1;
        early |= out.orders & NEST_MAIN && !tried;
    }
    CHECK(said && tried && !early);
    EQ(n.state, NEST_CHARGE);
    EQ(cfg.drone[n.who].id, 7);
    safe();
}
/* A film of water of so many millimetres. INTERFACES.md: at 0.3 mm and 25.2 V, over two gaps, 6 mA of clean rain, 60 mA of rain on salt dust, 3 A of sea water */
enum { CLEAN, SALT, SEA };
static void film(int water, double mm, bool even)
{
    static const double GAP[] = { 2100, 210, 4.2 };
    for (int s = 1; s < (b.big ? 13 : 12); s++) {
        const double here = even ? 1 : xs() % 5 ? pow(3, 2. * xs() / UINT32_MAX - 1) : 0;      /* a third to three times, and one gap of five is dry */
        b.water[s] = here ? GAP[water] * (b.big ? .8 : 1) * .3 / mm / here : 0;
    }
    b.dirty = true;
}
static void somewhere(int m)
{
    do land(m, (int)(xs() % 220) - 110, (int)(xs() % 220) - 110, (xs() % 2 ? 180 : 0) + (int)(xs() % 30) - 15, .1 + .8 * xs() / UINT32_MAX); while (!fits());
}
/* Milliamperes from the feet of + to those of -, at 25.2 V, through the water that is really there */
static double true_leak(void)
{
    int side[14] = { 0 }, s[2];
    double sum = 0;
    for (int k = 0; k < 4; k++) for (int t = board_foot(&b, k, s); t--;) side[s[t]] = k < 2 ? 1 : 2;
    for (int i = 1; i < 13; i++) for (int j = i + 1; j <= 13 && side[i]; j++) if (side[j]) {
        double ohm = 0;
        for (int g = i; g < j; g++) ohm += b.water[g] > 0 ? b.water[g] : 1e9;
        if (side[i] != side[j]) sum += 25200 / ohm;
        break;
    }
    return sum;
}
static void rain(void)
{
    static const double MM[] = { .05, .1, .2, .3, .5, 1 };
    static const char *const WATER[] = { "clean rain", "rain on salt", "sea water" };
    int went = 0;
    double leak = 0, real = 0;
    list = CONF_RAIN;
    others = true;
    printf("    charges, of 24 (Micro, Mini and Plus, 8 each; an even film 12 / uneven and with dry gaps 12)\n    film, mm          0.05    0.1    0.2    0.3    0.5      1\n");
    for (int w = CLEAN; w <= SEA; w++) {
        printf("    %-14s", WATER[w]);
        for (int f = 0; f < 6; f++) {
            int yes = 0, flat = 0;
            for (int i = 0; i < 24 && fails < 10; i++) {
                const int m = NEST_MICRO + i % 3;
                start(m == NEST_PLUS);
                film(w, MM[f], i < 12);
                run(5000);
                somewhere(m);
                for (const uint32_t from = now; now - from < 170000 && n.state != NEST_CHARGE && n.state != NEST_WAIT;) turn(calm() ? 5 : 1);
                if (w == SEA && i < 12) CHECK(n.state != NEST_CHARGE);
                if (n.state == NEST_CHARGE) {
                    CHECK(true_leak() < 45);
                    real = fmax(real, true_leak());
                    yes++;
                    flat += i < 12;
                    EQ(n.there.model, m);
                    EQ(cfg.drone[n.who].id, dr.id);
                    leak = fmax(leak, n.leak);
                    run(i % 4 ? 5000 : 260000);         /* two pauses with their scans */
                    if (n.state == NEST_CHECK) until(NEST_CHARGE, 60000);
                    CHECK(n.state == NEST_CHARGE || n.state == NEST_FULL);
                    if (n.state == NEST_CHARGE && n.flowed) { CHECK(out.orders & NEST_FAN); CHECK(b.charge_a > .3); lift(); CHECK(dark_in(14) <= 10); went++; if (!until(NEST_EMPTY, 60000)) { show("stays"); fails++; } }
                }
                else if (w == CLEAN) { const double ma = true_leak(); if (ma < 25) show("clean rain"); CHECK(ma >= 25); }      /* a pond of some millimetres leaks too much */
                safe();
            }
            if (w == CLEAN) CHECK(flat == 12 && yes >= 20);
            printf("  %2d/%-2d", flat, yes - flat);
        }
        printf("\n");
    }
    printf("    worst leak that it accepted: it reads %.0f mA, really %.0f at 25.2 V. %d left while they charged: dark in 10 ms\n", leak * 1000, real, went);
    others = false;
    list = CONF_S;
}
/* Water hides the resistor. What must never happen: more volts than the drone takes, or the volts of another. With radios that are silent, any water */
static void rain_and_silence(void)
{
    int charged = 0;
    for (int i = 0; i < 120 && fails < 10; i++) {
        list = xs() % 2 ? CONF_RAIN : CONF_S;
        others = xs() % 2;
        const int m = xs() % 5 || list == CONF_RAIN ? NEST_MICRO + (int)(xs() % 2) : NEST_NANO;      /* always one of the list */
        start(false);
        film((int)(xs() % 3), .05 * pow(20, (double)xs() / UINT32_MAX), xs() % 2);
        somewhere(m);
        dr.silent = xs() % 2;
        if (xs() % 2) say_state(7, 0, false, true, 0, 0, 50);
        for (const uint32_t from = now; now - from < 200000 && n.state != NEST_CHARGE;) turn(calm() ? 5 : 1);
        if (n.state == NEST_CHARGE) { charged++; EQ(n.there.model, m); EQ(cfg.drone[n.who].id, dr.id); CHECK(!dr.silent); run(4000); }
        safe();
    }
    printf("    120 with silent radios: %d charge, never the volts of another\n", charged);
    others = false;
    list = CONF_S;
}
/* It begins while a drone charges */
static void rain_begins(void)
{
    int on = 0, off = 0, waves = 0, slow = 0;
    list = CONF_RAIN;
    others = true;
    for (int i = 0; i < 60 && fails < 10; i++) {
        const int w = i % 3;
        start(false);
        run(70000);
        land(NEST_MINI, 5, 3, 4, .4);
        CHECK(until(NEST_CHARGE, 60000));
        run(4000);
        fine = true;
        film(w, w == SEA ? .3 : .05 + .25 * xs() / UINT32_MAX, xs() % 2);
        if (true_leak() > 500) { waves++; const int d = dark_in(3000); if (d > slow) slow = d; }
        fine = false;
        run(400000);
        if (n.state == NEST_CHARGE && true_leak() > 45) { printf("    sea: leak %.0f mA\n", (double)n.leak * 1000); fails++; }
        if (w == CLEAN) { if (n.state != NEST_CHARGE) show("rain begins"); EQ(n.state, NEST_CHARGE); }
        if (n.state == NEST_CHARGE) on++; else off++;
        safe();
    }
    printf("    it begins to rain on a Mini: %d go on, %d go dark. %d waves of sea water: dark in %d ms at most\n", on, off, waves, slow);
    CHECK(waves > 5 && slow <= 10);
    others = false;
    list = CONF_S;
}
/* Metal on a wet deck */
static void rain_and_metal(void)
{
    list = CONF_RAIN;
    others = true;
    for (int i = 0; i < 30 && fails < 10; i++) {
        start(false);
        film(i % 3, .05 + .3 * xs() / UINT32_MAX, i % 2);
        somewhere(NEST_MINI);
        b.bar = true;
        for (const uint32_t from = now; now - from < 200000;) { turn(calm() ? 5 : 1); CHECK(n.state != NEST_CHARGE && !b.closed); if (n.state == NEST_CHARGE) break; }
        safe();
    }
    others = false;
    list = CONF_S;
}
static void dirty(void)
{
    start(false); land(NEST_MINI, 0, 0, 0, .4); for (int k = 0; k < 4; k++) b.contact[k] = .15;
    CHECK(until(NEST_CHARGE, 30000)); run(8000);
    EQ(n.reason, NEST_DIRTY); EQ(n.state, NEST_CHARGE); CHECK(n.contact > 100 && n.contact < 200); CHECK(b.charge_a > 6);
    start(false); land(NEST_MINI, 0, 0, 0, .4); for (int k = 0; k < 4; k++) b.contact[k] = .3;
    CHECK(until(NEST_CHARGE, 30000)); run(8000);
    printf("    contacts of 300 mohm: it reads %d\n", n.contact);
    EQ(n.reason, NEST_DIRTY); CHECK(n.contact > 200); CHECK(b.charge_a < 2.1 && b.charge_a > 1);
    safe();
}
static void hot(void)
{
    charging(NEST_MINI);
    b.therm[2] = 55; run(3000); EQ(n.state, NEST_CHARGE); EQ(n.reason, NEST_HOT); CHECK(n.amps < 5.3);
    b.therm[2] = 30; run(20000); EQ(n.reason, 0); CHECK(n.amps > 7);
    b.therm[1] = INT16_MAX; run(1000); EQ(n.reason, NEST_HOT); CHECK(n.amps < 2.2);
    b.therm[3] = INT16_MAX; ends_in(NEST_WAIT, NEST_HOT, 100);
    CHECK(out.orders & NEST_FAN);
    charging(NEST_MINI);
    fine = true; b.therm[0] = 62; CHECK(dark_in(14) <= 10); ends_in(NEST_WAIT, NEST_HOT, 10);
    b.therm[0] = 40; CHECK(until(NEST_CHARGE, 200000));
    charging(NEST_MINI);
    b.board_c = 75; run(2000); CHECK(n.amps < 4); b.board_c = 90; ends_in(NEST_WAIT, NEST_HOT, 100);
}
static void refused(void)
{
    start(false); land(NEST_MINI, 0, 0, 0, .5); b.ntc = 790; ends_in(NEST_WAIT, NEST_REFUSED, 60000);        /* -5 C */
    start(false); land(NEST_MICRO, 0, 0, 0, .5); b.ntc = 306; ends_in(NEST_WAIT, NEST_REFUSED, 60000);       /* 48 C: too much for a Micro */
    b.ntc = 383; CHECK(until(NEST_CHARGE, 400000));                                                          /* 38 C */
    charging(NEST_MINI); b.ntc = 259; run(20000); EQ(n.state, NEST_CHARGE); CHECK(n.amps < 4.2 && n.amps > 3.3);        /* 55 C: half */
    b.ntc = 220; ends_in(NEST_WAIT, NEST_REFUSED, 20000);
    safe();
}
static void other_model(void)
{
    start(true); land(NEST_MINI, 0, 0, 0, .5); ends_in(NEST_WAIT, NEST_OTHER_MODEL, 30000);
    start(false); land(NEST_PLUS, 0, 0, 0, .5); ends_in(NEST_WAIT, NEST_OTHER_MODEL, 30000);
    start(true); land(NEST_PRO, 0, 0, 0, .5); ends_in(NEST_WAIT, NEST_OTHER_MODEL, 30000);
    safe();
}
static void held(void)
{
    charging(NEST_MINI); CHECK(srv("{\"t\":\"hold\",\"on\":true}")); ends_in(NEST_WAIT, NEST_HELD, 10);
    run(1000000); EQ(n.state, NEST_WAIT);
    CHECK(srv("{\"t\":\"hold\",\"on\":false}")); CHECK(until(NEST_CHARGE, 30000));
    srv("{\"t\":\"hold\",\"on\":true}"); run(1000);
    n.held_at -= 86400000u - 5000;      /* and it ends by itself after a day */
    run(10000); CHECK(!n.held); CHECK(until(NEST_CHARGE, 30000));
    safe();
}
static void reversed(void)
{
    start(false); land(NEST_MINI, 0, 0, 0, .5); b.bar = true; ends_in(NEST_WAIT, NEST_REVERSED, 30000);      /* a tool on the deck */
    for (int m = 0; m < 3; m++) { start(false); land(m, 0, 0, 0, .5); b.diode_gone = true; ends_in(NEST_WAIT, NEST_REVERSED, 60000); CHECK(bad_sign <= (m ? 0 : 20)); if (m) safe(); }
    start(false); land(NEST_MINI, 0, 0, 0, .5); b.rid = 1e7; ends_in(NEST_WAIT, NEST_REVERSED, 30000);       /* its resistor is gone */
}

/* ---- one thing fails ---- */

static void strip_broken_before(void)
{
    for (int s = 1; s <= 12; s++) for (int k = 0; k < 5; k++) {
        start(false);
        if (k < 2) b.p[s] = k ? STUCK_OFF : STUCK_ON; else if (k == 2) b.n[s] = STUCK_ON; else if (k == 3) b.gate_p[s] = 1; else b.n[s] = STUCK_OFF;
        b.dirty = true;
        if (k < 4) { ends_in(NEST_FAULT, NEST_BAD_STRIP, 10000); land(NEST_MINI, 0, 0, 0, .5); run(5000); EQ(n.state, NEST_FAULT); }
        else {                          /* one that never closes to - only shows if a foot of - stands there. Nobody is hurt */
            land(NEST_MINI, 0, (s - 6.5) * 40 + (s < 7 ? 62 : -62), s < 7 ? 0 : 180, .5);
            run(20000);
            if (n.state != NEST_CHARGE && n.state != NEST_FAULT) { printf("%d ", s); show("strip"); }
            if (n.there.plus) CHECK(n.state == NEST_CHARGE); else CHECK(n.state == NEST_FAULT && n.reason == NEST_BAD_STRIP);
        }
        safe();
    }
}
static void strip_breaks_while_charging(void)
{
    int dark = 0, goes_on = 0;
    for (int m = NEST_MINI; m <= NEST_PLUS; m++) for (int s = 1; s <= (m == NEST_PLUS ? 13 : 12); s++) for (int k = 0; k < 4; k++) {
        charging(m);
        fine = true;
        if (k < 2) b.p[s] = k ? STUCK_OFF : STUCK_ON; else b.n[s] = k == 2 ? STUCK_ON : STUCK_OFF;
        b.dirty = true;
        const bool used = (n.there.plus | n.there.minus) >> s & 1;
        run(12);
        if (!used && k == 0) { CHECK(!lit()); EQ(n.state, NEST_CHECK); }            /* a strip that must be off */
        if (lit()) goes_on++; else dark++;
        fine = false;
        run(20000);
        CHECK(bad_sign <= 5);           /* a + transistor that shorts under a foot of -: some milliseconds, and the surge diode of the drone takes them */
        bad_sign = 0;
        safe();
        if (!used && k == 0) { run(400000); EQ(n.state, NEST_FAULT); }              /* and the test before the next charge says what it is */
    }
    printf("    %d times dark in 12 ms, %d times the break does not touch the charge\n", dark, goes_on);
}
static void wires_break(void)
{
    charging(NEST_MINI);
    fine = true;
    for (int s = 1; s <= 13; s++) if (n.there.plus >> s & 1) b.wire_cut[s] = true;
    b.dirty = true;
    CHECK(dark_in(14) <= 10);
    fine = false;
    run(60000);
    EQ(n.state, NEST_EMPTY);            /* it does not find it any more */
    charging(NEST_MINI);
    b.no_echo = true;                   /* the cable of the controller: orders do not arrive */
    CHECK(dark_in(130) <= 120);
    ends_in(NEST_FAULT, NEST_NO_BOARD, 2000);
    CHECK(!(out.orders & NEST_BEACON));
    charging(NEST_MINI);
    asleep = true;                      /* the program hangs with everything on */
    CHECK(dark_in(100) <= 82);
    run(100);
    CHECK(!b.alive && b.cap_mid < 30);
    safe();
}
static void common_switch(void)
{
    start(false); b.main = STUCK_ON; b.dirty = true; ends_in(NEST_FAULT, NEST_BAD_SWITCH, 10000);
    start(false); b.watchdog_stuck = true; run(20000); EQ(n.state, NEST_EMPTY); land(NEST_MINI, 0, 0, 0, .5); ends_in(NEST_FAULT, NEST_BAD_WATCHDOG, 30000);
    charging(NEST_MINI); fine = true; b.main = STUCK_OFF; CHECK(dark_in(14) <= 10); fine = false; ends_in(NEST_FAULT, NEST_JUMPS, 100000);
    charging(NEST_MINI); b.main = STUCK_ON; dr.mode = 1; say_state(7, 1, false, true, 0, 0, 50); CHECK(dark_in(10) <= 10);      /* it does not open: the strips do */
    ends_in(NEST_FAULT, NEST_BAD_SWITCH, 60000);
    safe();
}
static void charger_broken(void)
{
    charging(NEST_MINI); b.charger_dead = true; ends_in(NEST_FAULT, NEST_BAD_CHARGER, 20000); safe();
    start(false); b.charger_dead = true; ends_in(NEST_FAULT, NEST_BAD_CHARGER, 20000);
    start(false); b.charger_stays = true; land(NEST_MINI, 0, 0, 0, .5); ends_in(NEST_FAULT, NEST_BAD_CHARGER, 60000);     /* it answers and does not obey */
    start(false); b.charger_v = 27; b.dirty = true; land(NEST_MINI, 0, 0, 0, .5); ends_in(NEST_FAULT, NEST_BAD_CHARGER, 200000);     /* more volts than it says */
    start(false); b.charger_scale = true; land(NEST_MINI, 0, 0, 0, .5); ends_in(NEST_FAULT, NEST_BAD_CHARGER, 60000);     /* the doubt of the factor of ten */
    start(false); b.feed_a = STUCK_ON; land(NEST_MINI, 0, 0, 0, .5); ends_in(NEST_FAULT, NEST_BAD_CHARGER, 60000); safe();
    start(false); b.feed_b = STUCK_ON; land(NEST_MINI, 0, 0, 0, .5); ends_in(NEST_FAULT, NEST_BAD_CHARGER, 60000); safe();
}
static void supplies_fail(void)
{
    charging(NEST_MINI); b.supply = 31; ends_in(NEST_FAULT, NEST_BAD_SUPPLY, 1000);
    charging(NEST_MINI); fine = true; b.no_12v = true; b.dirty = true; CHECK(dark_in(14) <= 10); ends_in(NEST_FAULT, NEST_BAD_SUPPLY, 1000); safe();
}
static void beacon(void)
{
    start(false);
    run(5000); CHECK(!n.lit);
    srv("{\"t\":\"expect\",\"drone\":7,\"s\":60}");
    int on = 0;
    fine = true;
    for (int i = 0; i < 10000; i++) { turn(1); on += (out.orders & NEST_BEACON) != 0; }
    CHECK(on > 8900 && on < 9100);
    fine = false;
    run(55000); CHECK(!n.lit);
    say_state(7, TRINO_RETURNING, false, true, 0, 0, 40); run(1500); CHECK(n.near); run(70000); CHECK(!n.near);
    radio_dead = true; run(60000); CHECK(!n.radio_ok); on = 0; for (int i = 0; i < 2000; i++) { turn(1); on += (out.orders & NEST_BEACON) != 0; } CHECK(on > 1700);       /* deaf: always on */
    radio_dead = false; b.no_beacon = true; run(15000);
    srv("{\"t\":\"expect\",\"drone\":7,\"s\":60}"); run(6000);
    CHECK(strstr(report, "\"reason\":24"));
    land(NEST_MINI, 0, 0, 0, .5); CHECK(until(NEST_CHARGE, 40000)); run(12000); CHECK(!n.lit);      /* and it charges */
    CHECK(strstr(report, "\"state\":\"charge\"") && strstr(report, "\"reason\":24"));
}
static bool shell_is(int state, uint32_t ms) { for (const uint32_t end = now + ms; (int32_t)(end - now) > 0;) { if (sh.s.state == state) return true; turn(calm() ? 5 : 1); } return sh.s.state == state; }
static void with_shell(void)
{
    start(false);
    sh.there = true;
    sh.at[0] = sh.at[1] = 0;
    shell_init(&sh.s, now);
    CHECK(shell_is(SHELL_OPEN, 7000));                      /* it starts open */
    CHECK(shell_is(SHELL_CLOSED, 40000));                   /* nobody is on the way: closed */
    run(11000);
    CHECK(strstr(report, "\"shell\":\"closed\""));
}
static void shell_comes_home(void)
{
    with_shell();
    run(100000); EQ(sh.s.state, SHELL_CLOSED);
    /* its drone flies its round near here: nothing. It comes home: open, and only then the landing light */
    say_state(7, TRINO_EN_ROUTE, false, true, 0, 0, 80); run(9000); EQ(sh.s.state, SHELL_CLOSED); CHECK(!n.lit);
    CHECK(srv("{\"t\":\"expect\",\"drone\":7,\"s\":60}"));
    uint32_t t = now;
    while (sh.s.state != SHELL_OPEN && now - t < 9000) { turn(5); CHECK(!(out.orders & NEST_BEACON) || sh.s.state == SHELL_OPEN); }
    CHECK(now - t > 5500 && now - t < 6500);
    bool light = false;
    for (int i = 0; i < 1500; i++) { turn(1); light |= n.lit; }
    CHECK(light && !n.bad_beacon);
    CHECK(strstr(report, "\"shell\":\"open\""));
    /* it stands well: 30 s after it says so, closed, and it goes on charging */
    dr.off = 45;
    land(NEST_MINI, 0, 0, 0, .5);
    CHECK(until(NEST_CHARGE, 40000)); EQ(sh.s.state, SHELL_OPEN);
    CHECK(shell_is(SHELL_CLOSED, 60000)); EQ(n.state, NEST_CHARGE);
        /* and it stays so while it looks at it again and again */
    for (int i = 0; i < 700; i++) { run(1000); if (sh.s.state != SHELL_CLOSED) break; }
    EQ(sh.s.state, SHELL_CLOSED);
    /* it has to leave */
    CHECK(srv("{\"t\":\"leave\",\"drone\":7,\"s\":60}"));
    CHECK(shell_is(SHELL_OPEN, 6500));
    dr.mode = TRINO_TAKING_OFF; run(5200); lift(); run(3000);
    say_state(7, TRINO_EN_ROUTE, false, true, 0, 0, 80); run(20000); EQ(sh.s.state, SHELL_OPEN);    /* a minute from the word of the server, and 30 s more */
    CHECK(shell_is(SHELL_CLOSED, 75000));
    CHECK(!srv("{\"t\":\"leave\",\"drone\":7}") && !srv("{\"t\":\"wind\"}") && !srv("{\"t\":\"open\",\"s\":60}"));
    /* it hears it come, without a word of the server */
    say_state(7, TRINO_RETURNING, false, true, 0, 0, 40);
    CHECK(shell_is(SHELL_OPEN, 7000));
    safe();
}
/* Over what does it never close */
static void shell_stays_open(void)
{
    static const int off[] = { -1, 81, 1000 };
    for (int k = 0; k < 3; k++) {
        with_shell(); srv("{\"t\":\"expect\",\"drone\":7,\"s\":60}"); CHECK(shell_is(SHELL_OPEN, 7000));
        dr.off = off[k]; land(NEST_MINI, 0, 0, 0, .5); CHECK(until(NEST_CHARGE, 40000));
        run(200000); EQ(sh.s.state, SHELL_OPEN); EQ(n.state, NEST_CHARGE);
    }
    /* something in a light barrier, and then not */
    with_shell(); srv("{\"t\":\"expect\",\"drone\":7,\"s\":60}"); CHECK(shell_is(SHELL_OPEN, 7000));
    dr.off = 0; sh.barrier = true; land(NEST_MINI, 0, 0, 0, .5); CHECK(until(NEST_CHARGE, 40000));
    run(100000); EQ(sh.s.state, SHELL_OPEN);
    sh.barrier = false; CHECK(shell_is(SHELL_CLOSED, 10000));
    /* a person takes the drone with a hand controller */
    dr.pilot = true; run(11000); CHECK(shell_is(SHELL_OPEN, 7000)); run(60000); EQ(sh.s.state, SHELL_OPEN);
    /* no radio, no server, no mains, no word of the controller */
    with_shell(); radio_dead = true; run(40000); EQ(sh.s.state, SHELL_OPEN); run(100000); EQ(sh.s.state, SHELL_OPEN);
    with_shell(); offline = true; run(18000); EQ(sh.s.state, SHELL_CLOSED); run(9000); EQ(sh.s.state, SHELL_OPEN); run(100000); EQ(sh.s.state, SHELL_OPEN);
    offline = false; CHECK(shell_is(SHELL_CLOSED, 40000));
    with_shell(); b.supply = 0; b.dirty = true; run(20000); EQ(sh.s.state, SHELL_OPEN);
    with_shell(); sh.cut = true; run(8500); EQ(sh.s.state, SHELL_OPEN); run(100000); EQ(sh.s.state, SHELL_OPEN);
}
static void shell_touches(void)
{
    /* it closes on something: stop, back, and again 30 s later. After three, it waits ten minutes */
    with_shell(); srv("{\"t\":\"expect\",\"drone\":7,\"s\":5}"); CHECK(shell_is(SHELL_OPEN, 7000));
    sh.block = .5;
    for (int k = 0; k < 3; k++) {
        CHECK(shell_is(SHELL_CLOSING, 41000));
        const uint32_t t = now;
        CHECK(shell_is(SHELL_OPENING, 4000)); CHECK(now - t > 2900 && now - t < 3300); EQ(sh.s.motor[0], 0);
        CHECK(sh.at[0] >= .5);
        CHECK(shell_is(SHELL_OPEN, 5000));
    }
    run(500000); EQ(sh.s.state, SHELL_OPEN);
    sh.block = 0; CHECK(shell_is(SHELL_CLOSED, 120000));
    /* a drone comes while it closes */
    srv("{\"t\":\"expect\",\"drone\":7,\"s\":5}"); CHECK(shell_is(SHELL_OPEN, 7000)); CHECK(shell_is(SHELL_CLOSING, 41000)); run(3000);
    srv("{\"t\":\"expect\",\"drone\":7,\"s\":60}"); run(200); EQ(sh.s.state, SHELL_OPENING); CHECK(shell_is(SHELL_OPEN, 3500));
    /* ice: it pushes for 12 s and says so. Without light nobody lands. A person looks at it */
    with_shell(); sh.block = .1; srv("{\"t\":\"expect\",\"drone\":7,\"s\":600}");
    CHECK(shell_is(SHELL_STUCK, 13000)); run(20000);
    EQ(sh.s.state, SHELL_STUCK); CHECK(!sh.s.motor[0] && !sh.s.motor[1] && !n.lit && strstr(report, "\"shell\":\"stuck\""));
    sh.block = 0; run(5000); EQ(sh.s.state, SHELL_STUCK);
    sh.looked = true; CHECK(shell_is(SHELL_OPEN, 7000));
    /* a motor does not turn */
    with_shell(); sh.dead[1] = true; srv("{\"t\":\"leave\",\"drone\":7,\"s\":60}"); CHECK(shell_is(SHELL_STUCK, 13000));
    /* a switch that is always closed */
    shell_t s; shell_in_t in = { .now = 5, .clear = true, .shut = { true, true }, .wide = { true, false } };
    shell_init(&s, 0); shell_step(&s, &in); EQ(s.state, SHELL_STUCK); CHECK(!s.motor[0] && !s.motor[1]);
}
/* Over 20 m/s it does not begin to move. If it was moving, it finishes */
static void shell_in_the_wind(void)
{
    with_shell(); CHECK(srv("{\"t\":\"wind\",\"ms\":21}")); run(200);
    srv("{\"t\":\"expect\",\"drone\":7,\"s\":600}"); run(60000); EQ(sh.s.state, SHELL_OPENING); CHECK(sh.at[0] == 0 && sh.at[1] == 0 && !n.lit);
    CHECK(srv("{\"t\":\"wind\",\"ms\":20}")); CHECK(shell_is(SHELL_OPEN, 7000));
    srv("{\"t\":\"wind\",\"ms\":30}"); srv("{\"t\":\"expect\",\"drone\":7,\"s\":1}"); run(100000); EQ(sh.s.state, SHELL_OPEN);
    run(90000); EQ(sh.s.state, SHELL_CLOSED);               /* what the server said 3 minutes ago is not known any more */
    srv("{\"t\":\"leave\",\"drone\":7,\"s\":60}"); run(3000); srv("{\"t\":\"wind\",\"ms\":30}"); CHECK(shell_is(SHELL_OPEN, 4000));
}
static void leaves(void)
{
    charging(NEST_MINI); fine = true; say_state(7, TRINO_TAKING_OFF, false, true, 0, 0, 50); CHECK(dark_in(5) <= 2);
    charging(NEST_MINI); fine = true; say_state(7, TRINO_IN_NEST, true, true, 2, 100, 50); CHECK(dark_in(5) <= 2);
    charging(NEST_MINI); fine = true; charge_command(&b.charge, 'O'); CHECK(dark_in(25) <= 20);         /* its board opens before the motors turn */
    for (int i = 0; i < 3000; i++) { turn(1); if (lit()) { CHECK(!"dark"); break; } }
    charging(NEST_MINI); fine = true; lift(); CHECK(dark_in(14) <= 10); fine = false; CHECK(until(NEST_EMPTY, 30000)); safe();
    /* the radio of the drone goes silent: a fifth, and with the next scan dark */
    charging(NEST_MINI); dr.silent = true; run(25000); CHECK(n.amps > 7); run(17000); EQ(n.state, NEST_CHARGE); CHECK(n.amps < 1.1);
    ends_in(NEST_WAIT, NEST_SILENT, 600000); safe();
}
static void again_and_again(void)
{
    charging(NEST_MINI);
    b.soc = .3;
    uint32_t pause = 0, longest = 0;
    int pauses = 0;
    fine = true;
    for (int i = 0; i < 640000; i++) { turn(n.phase == 16 && b.now % 5 == 0 ? 5 : 1); if (n.phase == 17) pause++; else { if (pause) pauses++; if (pause > longest) longest = pause; pause = 0; } if (now % 100000 == 0) CHECK(n.state == NEST_CHARGE); if (pauses == 2 && n.phase == 16) break; }
    EQ(pauses, 2);
    printf("    pause for the scan: %u ms\n", longest);
    CHECK(longest < 250);
    EQ(n.state, NEST_CHARGE);
    safe();
}
static void until_full(void)
{
    /* the first time to the end, and one hour more for the balance */
    charging(NEST_NANO);
    b.soc = .985;
    const uint32_t from = now;
    CHECK(until(NEST_FULL, 3 * 3600000));
    printf("    full after %u min\n", (now - from) / 60000);
    CHECK(now - from > 3600000 && now - from < 3 * 3600000);
    run(20);
    CHECK(n.balanced && out.green && !lit());
    EQ(n.reason, 0);
    run(100000); EQ(n.state, NEST_FULL);
    /* now with a level */
    srv("{\"t\":\"level\",\"pct\":80}");
    b.soc = .7;
    CHECK(until(NEST_CHARGE, 200000));
    run(5000);
    b.soc = .795;
    CHECK(until(NEST_FULL, 400000));
    CHECK(b.soc < .84);
    run(200000); EQ(n.state, NEST_FULL);
    n.balanced_at -= 86400000u;         /* the next day, to the end */
    CHECK(until(NEST_CHARGE, 60000)); run(5000); CHECK(n.topping);
    lift(); CHECK(until(NEST_EMPTY, 30000));
    safe();
}
/* Readings without sense: whatever comes in, it never asks for something that the gates must stop, nor for more than a model may take */
static void noise(void)
{
    static nest_in_t in;
    start(false);
    for (int i = 0; i < 1500000; i++) {
        now += 1 + xs() % 3;
        in.now = now;
        if (xs() % 20 == 0) in.adc[xs() % NEST_ADC] = (uint16_t)(xs() % 4096);
        if (xs() % 50 == 0) { in.adc[ADC_12V] = 3140; in.adc[ADC_ALIVE] = 4000; in.adc[ADC_CHARGER] = (uint16_t)(out.mv * 15 / 115 * 4096 / 5000); in.supply_mv = 36000; in.charger_ok = in.echo = true; }
        if (xs() % 100 == 0) { in.good = xs() & 1; in.mid = xs() & 1; in.fed = xs() & 1; in.charger_ma = (uint16_t)xs(); in.board_c = (int16_t)(xs() % 60); in.echo = xs() % 9 != 0; }
        if (xs() % 5000 == 0) say_state((uint16_t)(5 + xs() % 5), xs() % 4 ? 0 : (uint8_t)(xs() % 9), xs() % 9 == 0, true, (uint8_t)(xs() % 5), (uint8_t)(xs() % 101), (uint8_t)(xs() % 101));
        nest_step(&n, &in, &out);
        uint16_t p = 0, m = 0;
        for (int s = 1; s <= 13; s++) { if (out.orders & nest_plus(s)) p |= (uint16_t)(1 << s); if (out.orders & nest_minus(s)) m |= (uint16_t)(1 << s); }
        const uint32_t src = out.orders & (NEST_MAIN | NEST_TEST | NEST_SCAN);
        if (p & (m | m << 1 | m >> 1) || (src & (src - 1)) || out.mv > 25200 || out.ma > 7500 || ((src & NEST_MAIN) && n.state != NEST_CHARGE && n.state != NEST_CHECK)) { CHECK(!"asks for what may not be"); break; }
        if (n.state == NEST_FAULT) { CHECK(!src && !out.feed_a && !out.feed_b); const uint32_t k = now; start(false); (void)k; }
    }
    checks++;
}
/* The bytes of the charger, cut and changed */
static void modbus(void)
{
    static const uint8_t ASK[] = { 1, 3, 0, 0, 0, 0x0A };
    EQ(xy6020_crc(ASK, 6), 0xCDC5);      /* the example of every Modbus document: C5 CD */
    xy6020_t y;
    uint8_t f[8], r[64];
    xy6020_init(&y, 8500, 0);
    y.set_mv = 25200; y.set_ma = 7500;
    for (uint32_t t = 1; t < 400000; t++) {
        if (xy6020_step(&y, t % 5000 > 10, t, f)) { CHECK(f[0] == 1 && (f[1] == 3 || f[1] == 6)); if (f[1] == 6 && f[3] == 0) CHECK((f[4] << 8 | f[5]) <= 2520); }
        for (size_t i = 0; i < sizeof r; i++) r[i] = (uint8_t)(xs() % 3 ? xs() % 7 : xs());
        r[0] = 1;
        if (xs() % 4 == 0) xy6020_rx(&y, r, xs() % sizeof r, t);
        CHECK(!xy6020_ok(&y, t));
    }
}

/* With the door of the real server (door.mts): each line that comes is a message of the server or `!` and an order for the deck; each one that goes is what the Nest says.
 * Ten times faster than the clock */
static void at_the_door(void)
{
    char l[300];
    size_t k = 0;
    door = true;
    setvbuf(stdout, NULL, _IOLBF, 0);
    start(false);
    fcntl(0, F_SETFL, O_NONBLOCK);
    for (bool lit_was = false;;) {
        const struct timespec t = { 0, 1000000 };
        char ch;
        ssize_t r;
        while ((r = read(0, &ch, 1)) == 1) {
            if (ch != '\n') { if (k < sizeof l - 1) l[k++] = ch; continue; }
            l[k] = 0;
            if (!strcmp(l, "!land")) land(NEST_MINI, 0, 0, 0, .5);
            else if (!strcmp(l, "!break")) { b.p[3] = STUCK_ON; b.dirty = true; }
            else if (!strcmp(l, "!shell")) { sh.there = true; shell_init(&sh.s, now); }
            else if (!strcmp(l, "!middle")) dr.off = 20;
            else printf("!%s\n", nest_server(&n, l, k) ? "taken" : "dropped");
            k = 0;
        }
        if (!r) return;
        run(10);
        if (n.expect != lit_was) { lit_was = n.expect; puts(lit_was ? "!light" : "!no light"); }
        nanosleep(&t, NULL);
    }
}

int main(int c, char **v)
{
    if (c > 1 && !strcmp(v[1], "door")) { at_the_door(); return fails != 0; }
    const char *part = c > 1 ? v[1] : "all";
    if (c > 2) test_seed = (uint32_t)strtoul(v[2], NULL, 0) | 1;       /* other landings, other water */
    loud = c > 3;
#define PART(p) if (!strcmp(part, "all") || !strcmp(part, p))
    PART("land") { RUN(every_model_charges); RUN(landings_s); RUN(landings_m); RUN(astray); }
    PART("why") { RUN(configuration); RUN(messages); RUN(no_answer); RUN(two_answer); RUN(dirty); RUN(hot); RUN(refused); RUN(other_model); RUN(held); RUN(reversed); RUN(beacon); RUN(leaves); }
    PART("shell") { RUN(shell_comes_home); RUN(shell_stays_open); RUN(shell_touches); RUN(shell_in_the_wind); }
    PART("rain") { RUN(rain); RUN(rain_and_silence); RUN(rain_begins); RUN(rain_and_metal); }
    PART("break") { RUN(strip_broken_before); RUN(strip_breaks_while_charging); RUN(wires_break); RUN(common_switch); RUN(charger_broken); RUN(supplies_fail); }
    PART("long") { RUN(again_and_again); RUN(until_full); RUN(noise); RUN(modbus); }
    DONE();
}
