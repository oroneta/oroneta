/* SPDX-License-Identifier: MIT */
#include "nest.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

#define SINCE(n, t)   ((n)->in.now - (t))
#define STAND_MV      12000u            /* the charger while it only looks. Lower, the 12 V of the scan would flow back into it. Higher, the board of a Micro would wake up */
#define STAND_MA      300u
#define FIRST_A       .5f               /* until the drone takes it, and to look for a leak */
#define SCAN_MS       2000u
#define SAME_MS       300u              /* a new thing is looked at again so soon */
#define AGAIN_MS      300000u           /* pause and new scan while it charges */
#define AGAIN_WET_MS  120000u           /* and with rain: only in the pause can it measure the leak */
#define LOOK_WET_MS   10000u            /* the scan through water takes 0.4 s with 43 mA: not so often */
#define LEAK_A        .030f             /* of the whole deck. What limits it is the plating of the + strips: spec/NEST.md, Rain */
#define ZERO_MS       150000u           /* a drone in a nest that does not charge speaks once a minute. One message may be lost */
#define ANSWER_MS     30000u
#define SILENT_MS     30000u
#define HOUR_MS       3600000u
#define DAY_MS        86400000u
#define ALONE_MS      20000u            /* so long without the server, the shell opens: nobody could ask for it. The Centinelas send drones by themselves after 30 s */
#define MAINS_MV      30000u
#define RAW_60C       955               /* 10 k, B 3380, with 10 k to 5 V */
#define BAD           3                 /* turns, 1 ms each, that something wrong has to last. The promise is 10 ms */

typedef struct { const char *code; uint16_t mv, ma, quiet_ma; float low_v; int pack; } model_t;
/* quiet: 0.2C. low: under this, nobody has a battery of that model there. pack: milliohm of the battery, its board and wires. ASSUMED, only for the measure of the contact */
static const model_t M[NEST_MODELS] = {
    { "QN020", 13050, 1700, 170, 8.1f, 75 }, { "QN035", 17400, 1700, 170, 10.8f, 95 }, { "QN060", 25200, 7500, 1000, 16.2f, 45 }, { "QN100", 25200, 10000, 3000, 16.2f, 25 }, { "QN210", 0, 0, 0, 0, 0 },
};
const char *nest_model(int m) { return M[m].code; }

/* EMPTY, FULL and WAIT have only LOOK. The others, in order */
enum { LOOK, DRAIN, ONLY_A, NONE, ONLY_B, FEED, WATCHDOG, WATCHDOG_BACK, WHO, ZERO, TEST, ANSWER, PAUSE, CLOSE, LEAK, RAMP, STEADY, AGAIN, LOST };

static void say(nest_t *n, const char *t) { if (n->ops.log) n->ops.log(n->ctx, t); }
static const model_t *model(const nest_t *n) { return &M[n->there.model]; }
static bool charging(const nest_t *n) { return n->out.orders & NEST_MAIN; }

static void dark(nest_t *n)
{
    n->out.orders &= NEST_FAN | NEST_BEACON;
    n->scanning = n->stop_beat = false;
    n->flowed = n->ramped = false;
    n->slow = 0;
    memset(n->bad, 0, sizeof n->bad);
}
static void phase(nest_t *n, uint8_t p) { n->phase = p; n->phase_at = n->in.now; }
static void enter(nest_t *n, uint8_t state, uint8_t reason, uint8_t p)
{
    n->state = state;
    n->reason = reason;
    n->seen = 0;
    phase(n, p);
}
static void stand(nest_t *n) { n->out.mv = STAND_MV; n->out.ma = STAND_MA; }
static void check(nest_t *n) { dark(n); stand(n); n->contact = -1; n->swapped = false; n->tried = 0; enter(n, NEST_CHECK, 0, DRAIN); }
static void empty(nest_t *n)
{
    dark(n);
    stand(n);
    n->who = n->contact = -1;
    n->tries = n->lost = n->before = 0;
    n->wait_ms = 0;
    n->fanning = false;
    enter(n, NEST_EMPTY, 0, LOOK);
}
static void fault(nest_t *n, uint8_t reason)
{
    if (n->state == NEST_FAULT) return;
    dark(n);
    n->feeding = false;
    n->out.ma = 0;
    say(n, "nest: fault. A person has to look");
    enter(n, NEST_FAULT, reason, LOOK);
}
/* Dark, and again after a minute; if it is the same, after longer and longer */
static void wait(nest_t *n, uint8_t reason)
{
    dark(n);
    stand(n);
    n->wait_ms = n->before == reason && n->wait_ms ? n->wait_ms * 2 : 60000;
    if (reason == NEST_WET && n->wait_ms < 300000) n->wait_ms = 300000;
    if (n->wait_ms > 900000) n->wait_ms = 900000;
    if (reason == NEST_WET || reason == NEST_HOT) { n->fanning = true; n->fan_until = n->in.now + 300000; }
    n->before = reason;
    n->rest_at = n->in.now;
    enter(n, NEST_WAIT, reason, LOOK);
}
/* Water or a transistor, all of a sudden: dark, and look what it is. The rain that begins is found, and it goes on */
static void splash(nest_t *n)
{
    if (SINCE(n, n->splash_at) > 600000) n->splashes = 0;
    n->splash_at = n->in.now;
    if (++n->splashes > 3) wait(n, NEST_WET);
    else check(n);
}
static void full(nest_t *n) { dark(n); stand(n); n->rest_at = n->in.now; n->lost = 0; enter(n, NEST_FULL, 0, LOOK); }
/* Something sudden: dark, and look again from the beginning. Three in ten minutes are enough */
static void trip(nest_t *n, const char *why)
{
    say(n, why);
    if (SINCE(n, n->trip_at) > 600000) n->trips = 0;
    n->trip_at = n->in.now;
    if (++n->trips >= 3) fault(n, NEST_JUMPS);
    else check(n);
}

/* ---- readings ---- */

static float volts(const nest_t *n, int k) { return n->in.adc[k] * (5.f / 4096 * 115 / 15); }

static void read_all(nest_t *n)
{
    int cold = 4096, lost = 0;
    n->strip[0] = 0;
    for (int s = 1; s <= NEST_STRIPS; s++) n->strip[s] = volts(n, nest_adc(s));
    n->rail = volts(n, ADC_RAIL);
    n->vin = volts(n, ADC_CHARGER);
    n->v12 = n->in.adc[ADC_12V] * (5.f / 4096 * 147 / 47);
    n->amps = n->in.adc[ADC_AMPS] * (5.f / 4096 / 50 / (n->cfg.big ? .003f : .005f)) - n->offset;
    for (int k = 0; k < 4; k++) {
        const int v = n->in.adc[k];
        if (v < 60 || v > 4000) lost++;
        else if (v < cold) cold = v;
    }
    n->lost_c = (uint8_t)lost;
    if (n->in.now % 100 == 0 || n->strip_c == INT16_MIN) {
        const float r = (float)cold / (4096.f - (float)(cold < 4096 ? cold : 4095));
        n->strip_c = lost == 4 ? INT16_MIN : (int16_t)lroundf(1 / (1 / 298.15f + logf(r) / 3380) - 273.15f);
    }
}

static bool lasts(nest_t *n, int k, bool wrong) { n->bad[k] = wrong ? (uint8_t)(n->bad[k] + 1) : 0; return n->bad[k] >= BAD; }
static bool over(nest_t *n, uint32_t *since, bool wrong, uint32_t ms) { if (!wrong) *since = n->in.now; return SINCE(n, *since) > ms; }

/* The charger is on and stands at its volts. After it is fed, it needs a second to wake up */
static bool charger_ready(nest_t *n) { return n->feeding && n->out.feed_a && n->in.charger_ok && n->vin > n->out.mv / 1000.f * .97f - .1f && n->vin < n->out.mv / 1000.f + .3f; }

/* What is wrong whatever it does. True: it has gone dark */
static bool supplies(nest_t *n)
{
    const float alive = n->in.adc[ADC_ALIVE] * (5.f / 4096), set = n->out.mv / 1000.f;
    n->no_echo = n->in.echo ? 0 : (uint8_t)(n->no_echo < 255 ? n->no_echo + 1 : 255);
    if (n->no_echo >= BAD && charging(n)) { dark(n); check(n); return true; }
    if (n->no_echo > 200 || over(n, &n->alive_since, alive < 3 && !n->stop_beat, 200)) { fault(n, NEST_NO_BOARD); return true; }
    if (over(n, &n->supply_since, n->in.supply_mv < 33000 || n->in.supply_mv > 39000 || n->v12 < 10.8f || n->v12 > 13.2f, 500)) { fault(n, NEST_BAD_SUPPLY); return true; }
    if (over(n, &n->charger_since, n->feeding && !n->in.charger_ok, SINCE(n, n->feed_at) < 6000 ? 6000 : 1500)) { say(n, "nest: the charger does not answer"); fault(n, NEST_BAD_CHARGER); return true; }
    if (charging(n)) {                  /* the battery holds its volts down, so only too many are strange */
        if (lasts(n, 0, n->rail > set + .6f)) { fault(n, NEST_BAD_CHARGER); return true; }
        const float says = n->in.charger_ma / 1000.f;
        if (over(n, &n->differ_since, n->ramped && n->amps > .3f && fabsf(says - n->amps) > .2f * n->amps + .1f, 5000)) { say(n, "nest: the charger and the strip board read another current"); fault(n, NEST_BAD_CHARGER); return true; }
        n->volts_since = n->in.now;
    } else {
        n->differ_since = n->in.now;
        /* Down to a lower voltage it only falls by what the boards take: a minute, with the capacitors of the charger */
        if (over(n, &n->volts_since, n->phase != TEST && n->phase != ANSWER && n->feeding && n->in.charger_ok && (n->vin < set * .97f - .1f || n->vin > set + .3f), 120000)) { fault(n, NEST_BAD_CHARGER); return true; }
    }
    return false;
}

static float limit(const nest_t *n) { return (SINCE(n, n->less_at) < 500 ? fmaxf(n->gave, n->give) : n->give) * 1.15f + 1; }

/* While there is voltage on the strips. True: it has gone dark */
static bool strips_wrong(nest_t *n)
{
    bool off = false, wrong = false, hot = false;
    const bool on = charging(n);
    for (int s = 1; s <= (n->cfg.big ? 13 : 12); s++) {
        const bool p = n->there.plus >> s & 1, m = n->there.minus >> s & 1;
        if (!p && !m && !n->there.wet) off |= n->strip[s] > 2;
        if (!p && !m && n->there.wet && n->ramped && n->rail > 5) {            /* with rain it has some volts. They may not change of a sudden */
            const float part = n->strip[s] / n->rail;
            off |= fabsf(part - n->base[s]) > .12f;
            n->base[s] += (part - n->base[s]) * .0005f;
        }
        wrong |= (p && n->strip[s] < n->rail - 1) || (m && n->strip[s] > 1);
    }
    for (int k = 0; k < 4; k++) hot |= n->in.adc[k] >= 60 && n->in.adc[k] < RAW_60C;
    if (lasts(n, 1, off)) { say(n, "nest: volts on a strip that must be off"); splash(n); return true; }
    if (lasts(n, 2, hot)) { wait(n, NEST_HOT); return true; }
    if (!on) return false;
    if (SINCE(n, n->main_at) > 300 && lasts(n, 3, !n->in.good)) { trip(n, "nest: the common switch opened by itself"); return true; }
    if (!n->in.good) return false;
    if (lasts(n, 4, wrong || n->amps > n->slow + 2 || n->amps > limit(n) || (n->flowed && n->rail < model(n)->low_v))) { trip(n, "nest: the current jumped"); return true; }
    n->slow += (n->amps - n->slow) * .05f;
    if (lasts(n, 5, n->flowed && n->amps < .02f + 1.5f * n->leak)) { dark(n); phase(n, LOST); return true; }
    return false;
}

/* ---- the drone ---- */

static const nest_heard_t *drone(const nest_t *n) { return n->who < 0 ? NULL : &n->heard[n->who]; }

static void hears(nest_t *n, const aris_msg_t *m)
{
    trino_state_t s;
    if (!m->authenticated || !m->typed || m->type != TRINO_STATE || trino_state_decode(&s, m->data, m->len) != TRINO_OK || !s.has_mode) return;
    for (int i = 0; i < n->cfg.n; i++) {
        nest_heard_t *h = &n->heard[i];
        if (n->cfg.drone[i].id != s.short_id || memcmp(n->cfg.drone[i].address, m->origin, 6)) continue;
        h->heard = true;
        h->at = n->in.now;
        h->mode = s.mode;
        h->pilot = s.pilot;
        h->off_mm = s.has_off ? s.off_mm : UINT16_MAX;
        if (s.has_battery) h->battery = s.battery;
        if (s.has_charge) {
            h->charge = s.charge;
            if (s.charge) h->pct = s.charge_pct;                        /* off its feet it says 0 */
            if (!s.charge) { h->zero = true; h->zero_at = h->at; h->on = false; }
            else if (!h->on) { h->on = true; h->on_at = h->at; }
        }
        if (s.mode != TRINO_IN_NEST) { n->near = true; n->near_at = n->in.now; }
        if (s.mode == TRINO_RETURNING || s.mode == TRINO_LANDING || s.mode == TRINO_NO_LINK) { n->coming = true; n->coming_at = n->in.now; }
        if (i == n->mine && (s.mode != TRINO_IN_NEST || s.pilot)) n->rests = false;
        if (i == n->mine && (s.mode == TRINO_EN_ROUTE || s.mode == TRINO_HOLDING || s.mode == TRINO_OBSERVING)) n->gone = true;
        /* It is going to fly, or somebody has it: dark at once */
        if (i == n->who && (s.mode != TRINO_IN_NEST || s.pilot) && (n->state == NEST_CHARGE || n->phase >= PAUSE)) { say(n, "nest: the drone is not at rest"); check(n); }
    }
}
static void on_frame(void *ctx, uint8_t type, const uint8_t *p, size_t len)
{
    nest_t *n = ctx;
    aris_msg_t m;
    if (type == ARIS_IS_INFO) { n->radio_ok = true; n->radio_at = n->in.now; }
    else if (aris_message(type, p, len, &m)) hears(n, &m);
}
void nest_aris_rx(nest_t *n, const uint8_t *p, size_t len) { aris_rx(&n->radio, p, len, n->in.now); }

static bool rests(const nest_t *n, int i) { const nest_heard_t *h = &n->heard[i]; return n->cfg.drone[i].model == n->there.model && h->heard && h->mode == TRINO_IN_NEST && !h->pilot; }
/* Drones of this model at rest whose charge board said not long ago that it had nothing on its feet */
static int at_zero(const nest_t *n) { int k = 0; for (int i = 0; i < n->cfg.n; i++) k += rests(n, i) && n->heard[i].zero && !n->heard[i].on && SINCE(n, n->heard[i].zero_at) < ZERO_MS; return k; }
/* Those whose charge changed from 0 just when the strips got voltage */
static int answered(const nest_t *n, int *who)
{
    int k = 0;
    for (int i = 0; i < n->cfg.n; i++) {
        const nest_heard_t *h = &n->heard[i];
        if (rests(n, i) && h->zero && h->on && n->in.now - n->test_at >= n->in.now - h->on_at && (int32_t)(n->test_at - h->zero_at) < (int32_t)ZERO_MS) { k++; *who = i; }
    }
    return k;
}

/* Those that charge in the rain. A Nano lives indoors */
static bool in_rain(const nest_t *n, int m) { return n->cfg.big ? m == NEST_PLUS : m == NEST_MICRO || m == NEST_MINI; }
static float ohm_of(int m) { static const float K[NEST_MODELS] = { 1000, 2200, 4700, 10000, 22000 }; return K[m]; }
static int cells(int m) { static const int C[NEST_MODELS] = { 3, 4, 6, 6, 12 }; return C[m]; }
/* No hour at full volts with a wet deck */
static bool balance_now(const nest_t *n) { return !n->there.wet && (!n->balanced || SINCE(n, n->balanced_at) > DAY_MS); }
static int level(const nest_t *n) { return n->topping ? 100 : n->level && n->level < n->cfg.level ? n->level : n->cfg.level; }

/* Amperes that everybody allows. The reason, if it is less than the model takes because something is not well */
static float allowed(nest_t *n, uint8_t *reason)
{
    const nest_heard_t *h = drone(n);
    float a = model(n)->ma / 1000.f, most = a;
    *reason = 0;
    if (n->contact > 100) *reason = NEST_DIRTY;
    if (n->contact > 200) a = most / 4;
    if (n->strip_c > 50 || n->in.board_c > 70 || n->lost_c) {
        float part = n->strip_c > 50 ? 1 - .075f * (float)(n->strip_c - 50) : 1;
        if (n->in.board_c > 70 && part > .5f) part = .5f;
        if (n->lost_c || part < .25f) part = .25f;
        a = fminf(a, most * part);
        *reason = NEST_HOT;
    }
    if (h) a = fminf(a, most * h->pct / 100.f);
    if (!h || SINCE(n, h->at) > SILENT_MS) a = fminf(a, model(n)->quiet_ma / 1000.f);
    return a;
}
static void give(nest_t *n, float a)
{
    if (a < n->give) { if (SINCE(n, n->less_at) >= 500 || n->give > n->gave) n->gave = n->give; n->less_at = n->in.now; }
    n->give = a;
    n->out.ma = (uint16_t)lroundf(a * 1000);
    n->give_at = n->in.now;
}

/* Volts between the strips of + and those of -, with what the drone takes */
static float between(const nest_t *n)
{
    float p = 0, m = 0;
    int a = 0, b = 0;
    for (int s = 1; s <= NEST_STRIPS; s++) { if (n->there.plus >> s & 1) { p += n->strip[s]; a++; } if (n->there.minus >> s & 1) { m += n->strip[s]; b++; } }
    return p / (float)(a ? a : 1) - m / (float)(b ? b : 1);
}

/* ---- what it does ---- */

static bool same(const nest_t *n)
{
    if (n->found.wet) return n->found.plus == n->there.plus && n->found.minus == n->there.minus && n->found.ohm < ohm_of(n->there.model) * 1.1f;
    return n->found.model == n->there.model && ((n->found.plus == n->there.plus && n->found.minus == n->there.minus) || (!n->found.sure && n->found.plus == n->there.minus && n->found.minus == n->there.plus));
}
static uint8_t reason_of(uint8_t found) { static const uint8_t r[] = { 0, 0, NEST_WET, NEST_ACROSS, NEST_REVERSED, NEST_OTHER_MODEL, NEST_BAD_STRIP, NEST_BAD_SWITCH }; return r[found]; }

/* The scans of empty, full and wait. 0 while there is no new thing: two that say the same */
static bool looks(nest_t *n)
{
    if (!n->scanning) {
        if (!charger_ready(n)) return false;
        if ((int32_t)(n->in.now - n->scan_next) < 0) return false;
        nest_scan_begin(n);
        n->scanning = true;
    }
    if (!nest_scan(n)) return false;
    n->scanning = false;
    n->seen = n->found.result == n->last ? (uint8_t)(n->seen < 9 ? n->seen + 1 : 9) : 1;
    n->scan_next = n->in.now + (n->found.result == n->last && n->seen > 2 ? n->through_water ? LOOK_WET_MS * (n->state == NEST_FULL ? 3 : 1) : SCAN_MS : SAME_MS);
    n->last = n->found.result;
    return n->seen >= 2;
}

static void state_look(nest_t *n)
{
    const bool done = looks(n);
    if (n->state == NEST_WAIT) {
        if (n->reason == NEST_HELD ? !n->held : SINCE(n, n->phase_at) > n->wait_ms) { if (n->last == FOUND_NOTHING && n->seen > 1) empty(n); else check(n); return; }
        if (done && n->found.result == FOUND_NOTHING) empty(n);
        return;
    }
    if (n->state == NEST_FULL && !n->scanning) {
        const nest_heard_t *h = drone(n);
        const bool fresh = h && (int32_t)(h->at - n->rest_at) > 0 && SINCE(n, h->at) < ZERO_MS;
        n->topping = balance_now(n);
        if (n->held) { wait(n, NEST_HELD); return; }
        if ((fresh && h->battery + 5 < level(n)) || (n->balanced && n->topping)) { check(n); return; }
    }
    if (!done) return;
    if (n->found.result == FOUND_NOTHING) { if (n->state == NEST_FULL) empty(n); }
    else if (n->found.result >= FOUND_BAD_STRIP) { if (n->seen >= 3) fault(n, reason_of(n->found.result)); }
    else if (n->state == NEST_FULL) { if (n->found.result == FOUND_DRONE && !same(n)) empty(n); }
    else if (n->found.result == FOUND_DRONE) { if (n->held) wait(n, NEST_HELD); else check(n); }
    else wait(n, reason_of(n->found.result));
}

static void close_main(nest_t *n)
{
    const uint32_t j = nest_join(n->there.plus, n->there.minus);
    dark(n);
    if (!j) { wait(n, NEST_ACROSS); return; }
    n->out.orders |= j | NEST_MAIN;
    n->main_at = n->in.now;
    n->ramped = false;
    n->low_a = n->sum = n->leak = 0;
    n->sums = 0;
    give(n, fminf(FIRST_A, model(n)->ma / 1000.f));
    phase(n, CLOSE);
}

/* With the board of the drone still open: only its resistor, ours and the water. 0: not yet, 1: good, -1: dark */
static int leak(nest_t *n)
{
    const uint32_t t = SINCE(n, n->phase_at);
    if (t > 150) { n->sum += n->amps; n->sums++; }
    if (t < 450) return 0;
    int plus = 0;
    for (int s = 1; s <= NEST_STRIPS; s++) plus += n->there.plus >> s & 1;
    const float a = n->sum / (float)n->sums - n->rail / 1000 * (1000 / ohm_of(n->there.model) + 1 / 33.f + (float)plus * .06f);
    for (int s = 1; s <= NEST_STRIPS; s++) n->base[s] = n->strip[s] / n->rail;
    n->leak = n->there.wet ? fmaxf(a, 0) : 0;
    if (a < LEAK_A) return 1;
    say(n, "nest: a leak at full voltage");
    wait(n, NEST_WET);
    return -1;
}
/* Water can hide a resistor but not raise it. So a drone of the list with fewer volts and a resistor that is not under this one could be here, if we do not know where it is:
 * it flies, it charges in another nest, or it had its own volts a moment ago and said, after that, that it has nothing on its feet */
static bool lower_here(const nest_t *n, int m)
{
    for (int i = 0; i < n->cfg.n; i++) {
        const nest_heard_t *h = &n->heard[i];
        const int k = n->cfg.drone[i].model;
        if (k >= m || M[k].mv >= M[m].mv || n->there.ohm > ohm_of(k) * 1.1f) continue;
        const bool lately = h->heard && SINCE(n, h->at) < ZERO_MS;
        if (!(lately && (h->mode != TRINO_IN_NEST || h->on || (k != NEST_NANO && k < n->tried && h->zero && (int32_t)(h->zero_at - n->tried_at[k]) > 5000)))) return true;
    }
    return false;
}
/* The next model that may be there: heard at rest, and with a resistor that fits. The lower voltage first. Also those of the other size of nest: if one answers, it is refused */
static int next_in_rain(nest_t *n)
{
    const uint8_t was = n->there.model;
    for (int m = n->tried > NEST_MICRO ? n->tried : NEST_MICRO; m < NEST_PRO; m++) {
        n->there.model = (uint8_t)m;
        if (n->there.ohm < ohm_of(m) * 1.1f && at_zero(n) && !lower_here(n, m)) return m;
    }
    n->there.model = was;
    return -1;
}
/* What only its battery can say: the 43 mA lift the feet to the volts of the charger, and one second later its board closes and they fall to those of its cells.
 * 4 cells and 6 cells have no volts in common. The test gives 3.9 V for each cell: a battery over the half may stand higher,
 * and then nothing falls. The drone says how full it is */
static bool battery_agrees(const nest_t *n, int who)
{
    const float v = between(n), c = (float)cells(n->there.model);
    if (v < c * 2.95f || v > n->out.mv / 1000.f + .2f) return false;
    return n->peak - v > .25f || n->heard[who].battery >= 50;
}

static void state_check(nest_t *n)
{
    const uint32_t t = SINCE(n, n->phase_at);
    int who = -1, k;
    if (n->held) { wait(n, NEST_HELD); return; }
    switch (n->phase) {
    /* The switch of the charger: two transistors, each one has to open alone */
    case DRAIN:
        n->feeding = false;
        n->out.ma = 0;
        if (t < 30) break;
        if (!n->in.fed && !n->in.mid) phase(n, ONLY_A);
        else if (t > 10000) { say(n, "nest: the switch of the charger does not open"); fault(n, NEST_BAD_CHARGER); }
        break;
    case ONLY_A:
        n->out.feed_a = true;
        if (t < 40) break;
        n->out.feed_a = false;
        if (n->in.fed || !n->in.mid) { say(n, "nest: a transistor of the charger does not obey"); fault(n, NEST_BAD_CHARGER); }
        else phase(n, NONE);
        break;
    case NONE:
        if (t < 30) break;
        if (!n->in.mid) phase(n, ONLY_B);
        else if (t > 10000) fault(n, NEST_BAD_CHARGER);
        break;
    case ONLY_B:
        n->out.feed_b = true;
        if (t < 40) break;
        if (n->in.fed || n->in.mid) { n->out.feed_b = false; say(n, "nest: a transistor of the charger does not open"); fault(n, NEST_BAD_CHARGER); }
        else { stand(n); phase(n, FEED); }
        break;
    case FEED:
        if (charger_ready(n)) phase(n, WATCHDOG);           /* if it never is, supplies() says it */
        break;
    /* Test 0. The charger is on and the common switch open */
    case WATCHDOG:
        n->stop_beat = true;
        if (n->rail > 1 && t > 5) { fault(n, NEST_BAD_SWITCH); break; }
        if (t < 100) break;
        n->stop_beat = false;
        n->alive_since = n->in.now;
        if (n->in.adc[ADC_ALIVE] > 410) fault(n, NEST_BAD_WATCHDOG);
        else phase(n, WATCHDOG_BACK);
        break;
    case WATCHDOG_BACK:
        if (t > 30) { nest_scan_begin(n); phase(n, WHO); }          /* if it does not come back, supplies() says it */
        break;
    case WHO:
        if (!nest_scan(n)) break;
        n->seen = n->found.result == n->last ? (uint8_t)(n->seen + 1) : 1;
        n->last = n->found.result;
        if (n->seen < (n->found.result >= FOUND_BAD_STRIP ? 3 : 2)) { nest_scan_begin(n); break; }
        if (n->found.result == FOUND_NOTHING) { empty(n); break; }
        if (n->found.result >= FOUND_BAD_STRIP) { fault(n, reason_of(n->found.result)); break; }
        if (n->found.result != FOUND_DRONE) { wait(n, reason_of(n->found.result)); break; }
        n->there = n->found;
        n->who = -1;
        n->pause_ms = 0;
        n->out.mv = model(n)->mv;
        phase(n, ZERO);
        break;
    case ZERO:
        if (t < n->pause_ms) break;
        if (n->there.wet && !n->pause_ms) {
            const int m = next_in_rain(n);
            if (m < 0) {
                bool any = false;
                for (int i = 0; i < n->cfg.n; i++) any |= in_rain(n, n->cfg.drone[i].model);
                if (t > ZERO_MS || !any) wait(n, any ? NEST_SILENT : NEST_WET);
                break;
            }
            n->there.model = (uint8_t)m;
            n->out.mv = model(n)->mv;
        }
        if (n->lost_c > 1 || n->strip_c > 55 || n->in.board_c > 85) { wait(n, NEST_HOT); break; }
        if ((n->swapped || at_zero(n)) && charger_ready(n)) {      /* between the short tests of a Nano it may already have answered */
            const uint32_t j = nest_join(n->there.plus, n->there.minus);
            if (!j) { wait(n, NEST_ACROSS); break; }
            n->out.orders |= j | NEST_TEST;
            if (!n->swapped) n->test_at = n->in.now;
            phase(n, TEST);
        } else if (t > n->pause_ms + ZERO_MS) wait(n, NEST_SILENT);
        break;
    /* 43 mA at most, from the charger. Which side is +, and which drone */
    case TEST:
        if (strips_wrong(n)) break;
        if (!n->there.sure) {           /* a Nano: 8 ms each way, and its diode has to show in one of them and only in one */
            if (t < 8) break;
            const float v = between(n);
            const uint16_t p = n->there.plus;
            dark(n);
            if (!n->swapped) { n->swapped = true; n->one_way = v; }
            else if ((n->one_way > 5) == (v > 5) || fminf(n->one_way, v) > 2) { wait(n, NEST_REVERSED); break; }
            else { n->there.sure = true; if (v > 5) { n->pause_ms = 100; phase(n, ZERO); break; } }
            n->there.plus = n->there.minus;
            n->there.minus = p;
            n->pause_ms = 100;
            phase(n, ZERO);
            break;
        }
        if (t < 100 && between(n) < 5) break;               /* the strips and not the rail: the transistor of + holds that one over 3 V */
        if (n->there.wet && between(n) < model(n)->mv * .0009f) { if (t > 150) { say(n, "nest: more than rain"); wait(n, NEST_WET); } break; }
        if (between(n) < 2) wait(n, NEST_REVERSED);
        else if (between(n) < 5) wait(n, NEST_WET);
        else { n->fit_at = 0; n->peak = between(n); phase(n, ANSWER); }
        break;
    case ANSWER:
        if (strips_wrong(n)) break;
        if (lasts(n, 0, between(n) < 2)) { check(n); break; }                  /* it has gone */
        k = answered(n, &who);
        if (t < 700) n->peak = fmaxf(n->peak, between(n));
        if (!k && n->there.wet && t > 12000) {              /* not that model. The next one */
            dark(n);
            n->tried = (uint8_t)(n->there.model + 1);
            n->tried_at[n->there.model] = n->test_at;
            n->pause_ms = 0;
            phase(n, ZERO);
            break;
        }
        if (!k) { if (t > ANSWER_MS) wait(n, NEST_SILENT); break; }
        if (!n->fit_at) n->fit_at = n->in.now | 1;
        if (SINCE(n, n->fit_at) < 2000 || t < 6000) break;  /* another one may say the same: each has up to 5 s */
        if (k > 1) {
            say(n, "nest: two drones answer");
            dark(n);
            n->swapped = false;
            if (++n->tries > 4) { wait(n, NEST_SILENT); n->tries = 0; break; }
            n->pause_ms = 5000 + n->ops.random(n->ctx) % 25000;
            phase(n, ZERO);
            break;
        }
        if (n->there.wet && !in_rain(n, n->there.model)) { wait(n, NEST_OTHER_MODEL); break; }
        n->who = who;
        if (n->heard[who].charge >= TRINO_OPENED || !n->heard[who].pct) { wait(n, NEST_REFUSED); break; }
        if (n->there.wet && !battery_agrees(n, who)) {
            if (t < 20000) break;
            say(n, "nest: the battery is not that of the drone that answers");
            n->who = -1;
            wait(n, NEST_SILENT);
            break;
        }
        dark(n);                                            /* the drone opens its board, so that the next second shows only a leak */
        phase(n, PAUSE);
        break;
    case PAUSE:
        if (t > 300 && charger_ready(n)) close_main(n);
        break;
    case CLOSE:
        if (strips_wrong(n)) break;
        if (n->in.good && t > 20) phase(n, LEAK);
        break;
    case LEAK:
        if (strips_wrong(n) || leak(n) <= 0) break;
        n->topping = balance_now(n);
        n->was_full = false;
        n->contact = -1;
        enter(n, NEST_CHARGE, 0, RAMP);
        break;
    default: check(n);
    }
}

static void state_charge(nest_t *n)
{
    const uint32_t t = SINCE(n, n->phase_at);
    const nest_heard_t *h = drone(n);
    uint8_t reason = 0;
    float most;
    if (n->held) { wait(n, NEST_HELD); return; }
    if (n->phase == LOST) {                                 /* the current went to nothing. The drone says why within some seconds */
        if (h && h->charge >= TRINO_COLD && (int32_t)(h->at - n->phase_at) > 0) { wait(n, NEST_REFUSED); return; }
        if (n->was_full) { if (n->topping) { n->balanced = true; n->balanced_at = n->in.now; } full(n); return; }
        if (t < 6000) return;
        if (++n->lost >= 4) { n->lost = 0; wait(n, NEST_REFUSED); } else check(n);
        return;
    }
    if (n->phase == AGAIN) {
        if (t < 60) { n->scan_at = n->in.now; return; }     /* the rail and the feet go down first */
        if (!nest_scan(n)) return;
        if (n->found.result == FOUND_DRONE && same(n) && h && SINCE(n, h->at) < SILENT_MS) {
            n->there.wet = n->found.wet;
            if (n->there.wet) n->topping = false;
            close_main(n);
            return;
        }
        if (n->found.result == FOUND_NOTHING) empty(n); else check(n);
        return;
    }
    if (strips_wrong(n)) return;
    if (n->phase == CLOSE) { if (n->in.good && t > 20) phase(n, LEAK); return; }
    if (n->phase == LEAK) { if (leak(n) > 0) phase(n, RAMP); return; }
    if (n->lost_c > 1 || n->in.board_c > 85) { wait(n, NEST_HOT); return; }
    if (h && (int32_t)(h->at - n->main_at) > 0) {
        if (h->charge >= TRINO_OPENED) { wait(n, NEST_REFUSED); return; }
        if (h->charge == TRINO_FULL) { if (!n->was_full) n->full_at = n->in.now; n->was_full = true; }
        if (h->charge == TRINO_OFF_FEET && SINCE(n, n->main_at) > 20000 && n->flowed && SINCE(n, h->zero_at) < 1000) { say(n, "nest: that drone is not here"); check(n); return; }
    }
    most = allowed(n, &reason);
    if (most < .05f) { wait(n, NEST_REFUSED); return; }
    if (n->phase == RAMP) {
        if (!n->flowed) {                                   /* its board closes one second after the voltage comes */
            if (n->amps > .06f + n->leak) { n->flowed = true; n->phase_at = n->in.now; }
            else if (t > 1600) n->flowed = true;            /* and if it does not, strips_wrong() sees that nothing flows */
            return;
        }
        if (n->in.now % 20 == 0) {
            const float first = fminf(FIRST_A, most);
            give(n, first + (most - first) * fminf(1, (float)t / 2000));
        }
        if (!n->low_a && t > 300 && n->amps > .8f * n->give) { n->low_a = n->amps; n->low_v = between(n); }
        if (t < 2500) return;
        /* What the volts rise for each ampere: the contacts, the wires and the battery. Of the battery we only have a guess */
        if (n->low_a && n->amps > n->low_a + .5f && n->amps > .8f * n->give) {
            const int all = (int)lroundf(1000 * (between(n) - n->low_v) / (n->amps - n->low_a)) - model(n)->pack;
            n->contact = all < 0 ? 0 : all;
        }
        n->ramped = true;
        n->calm_v = between(n);
        n->sag_at = n->in.now;
        for (int s = 1; s <= NEST_STRIPS; s++) n->base[s] = n->strip[s] / n->rail;
        n->trips = SINCE(n, n->trip_at) > 600000 ? 0 : n->trips;
        n->lost = n->before = n->tries = 0;
        n->wait_ms = 0;
        phase(n, STEADY);
        return;
    }
    n->reason = reason;
    if (most < n->give - .02f || (most > n->give + .1f && SINCE(n, n->give_at) > 1000)) give(n, most > n->give + .5f ? n->give + .5f : most);
    /* Enough */
    if (!n->topping && level(n) < 100 && h && (int32_t)(h->at - n->main_at) > 0 && h->battery >= level(n)) { full(n); return; }
    if (n->was_full && n->there.wet) { full(n); return; }
    if (n->was_full && (n->amps < .05f * model(n)->ma / 1000 || SINCE(n, n->full_at) > HOUR_MS / 2)) {
        if (!n->topping) { full(n); return; }
        if (SINCE(n, n->full_at) > HOUR_MS) { n->balanced = true; n->balanced_at = n->in.now; full(n); return; }
    }
    /* The charger holds the current, so a new leak only shows as less for the drone: its volts fall. Then the pause comes now. Its own computers do the same, so not too often */
    if (SINCE(n, n->give_at) < 1500) n->calm_v = between(n);
    const bool sag = n->there.wet && n->calm_v - between(n) > .05f;
    n->calm_v += (between(n) - n->calm_v) * .002f;
    if (!sag) n->sag_at = n->in.now;
    if (SINCE(n, n->main_at) > (n->there.wet ? AGAIN_WET_MS : AGAIN_MS) || (SINCE(n, n->sag_at) > 100 && SINCE(n, n->main_at) > 20000)) { dark(n); nest_scan_begin(n); phase(n, AGAIN); }
}

/* Five points of light, off for 0.1 s in every second. For a drone that comes, or always if we could not hear it come */
static void beacon(nest_t *n)
{
    if (n->expect && SINCE(n, n->expect_at) > n->expect_ms) n->expect = false;
    if (n->near && SINCE(n, n->near_at) > 60000) n->near = false;
    if (n->radio_ok && SINCE(n, n->radio_at) > 25000) n->radio_ok = false;
    const bool nobody = n->state == NEST_EMPTY || (n->state == NEST_FAULT && n->reason != NEST_NO_BOARD && n->reason != NEST_BAD_SUPPLY);
    const bool open = n->in.shell == SHELL_NONE || n->in.shell == SHELL_OPEN;     /* the two switches of the shell cut the light anyway */
    const bool on = open && nobody && (n->expect || n->near || !n->radio_ok) && n->in.now % 1000 < 900;
    if (on && !n->lit) n->lit_at = n->in.now;
    if (!on && n->lit && SINCE(n, n->lit_at) > 500) {
        const bool none = n->in.adc[ADC_BEACON] * (5.f / 4096 * 147 / 47) < .3f;
        n->dark_leds = none ? (uint8_t)(n->dark_leds < 9 ? n->dark_leds + 1 : 9) : 0;
        n->bad_beacon = n->dark_leds >= 3;
    }
    n->lit = on;
    n->out.orders = (n->out.orders & ~NEST_BEACON) | (on ? NEST_BEACON : 0);
}

/* Does the shell have to be open? In doubt, yes: a drone may be in the air. It closes when a drone stands well, or when nobody is on the way and there is a server to say so */
static void shell(nest_t *n)
{
    if (n->leave && SINCE(n, n->leave_at) > n->leave_ms) n->leave = false;
    if (n->coming && SINCE(n, n->coming_at) > 60000) n->coming = false;
    if (n->windy && SINCE(n, n->windy_at) > 180000) n->windy = false;
    if (n->in.online) n->online_at = n->in.now;
    else if (SINCE(n, n->online_at) > DAY_MS) n->online_at = n->in.now - DAY_MS;
    const bool alone = SINCE(n, n->online_at) > ALONE_MS;
    if (n->who >= 0) { n->mine = n->who; if (n->heard[n->who].mode == TRINO_IN_NEST) n->gone = false; }
    if (n->state == NEST_EMPTY) n->rests = n->gone = false;
    if ((n->state == NEST_CHARGE || n->state == NEST_FULL || n->state == NEST_WAIT) && n->who >= 0) {
        const nest_heard_t *h = &n->heard[n->who];
        if (h->heard && SINCE(n, h->at) < ZERO_MS && h->mode == TRINO_IN_NEST && !h->pilot && h->off_mm <= SHELL_SAFE_MM) n->rests = true;
    }
    const bool nobody = (n->state == NEST_EMPTY || n->gone) && !n->expect && !n->coming && n->radio_ok && n->in.supply_mv > MAINS_MV;
    n->out.shell_open = alone || n->leave || !(n->rests || nobody);
    n->out.shell_still = n->windy;
    n->out.mains = n->in.supply_mv > MAINS_MV;
}

static void outside(nest_t *n)
{
    const uint8_t reason = n->reason ? n->reason : n->bad_beacon ? NEST_BAD_BEACON : 0;
    const uint32_t now_is = (uint32_t)n->state | (uint32_t)reason << 4 | (uint32_t)(n->who + 1) << 12 | (uint32_t)n->in.shell << 20;
    if (n->held && SINCE(n, n->held_at) > DAY_MS) n->held = false;
    aris_rx_idle(&n->radio, n->in.now);
    if (SINCE(n, n->ask_at) > 10000) {
        uint8_t b[8];
        n->ask_at = n->in.now;
        n->ops.aris(n->ctx, b, aris_frame(ARIS_INFO, NULL, 0, b, sizeof b));
    }
    if (n->told != now_is || SINCE(n, n->told_at) > 10000) {
        char b[256];
        n->told = now_is;
        n->told_at = n->in.now;
        if (nest_report(n, b, sizeof b)) n->ops.server(n->ctx, b);
    }
    const bool blink = n->in.now % 2000 < 1000;
    n->out.green = n->state == NEST_FULL || (n->state == NEST_CHARGE && blink);
    n->out.amber = n->state == NEST_FAULT || (n->state == NEST_WAIT && blink);
}

bool nest_init(nest_t *n, const nest_cfg_t *c, const nest_ops_t *ops, void *ctx, uint32_t now)
{
    if (!c->n || !c->name[0] || c->level < 50 || c->level > 100 || !ops->aris || !ops->server || !ops->random) return false;
    memset(n, 0, sizeof *n);
    n->cfg = *c;
    n->ops = *ops;
    n->ctx = ctx;
    aris_rx_init(&n->radio, on_frame, n);
    n->in.now = now;
    n->in.echo = true;
    n->strip_c = INT16_MIN;
    n->last = 255;
    n->told = UINT32_MAX;
    n->beat_at = n->scan_next = n->charger_since = n->volts_since = n->supply_since = n->alive_since = n->differ_since = n->feed_at = now;
    n->ask_at = now - 10001;
    n->online_at = now;
    n->mine = -1;
    n->feeding = true;
    empty(n);
    return true;
}

void nest_step(nest_t *n, const nest_in_t *in, nest_out_t *out)
{
    n->in = *in;
    read_all(n);
    if (n->state != NEST_FAULT && !supplies(n)) {
        if (n->state == NEST_CHECK) state_check(n);
        else if (n->state == NEST_CHARGE) state_charge(n);
        else state_look(n);
    }
    if (n->state == NEST_CHECK && n->phase == FEED) n->feeding = true;
    /* B first, 20 ms, and then A. The tests move them alone */
    if (n->state != NEST_CHECK || n->phase == DRAIN || n->phase >= FEED) {
        if (!n->feeding) { n->out.feed_a = n->out.feed_b = false; n->feed_at = n->in.now; }
        else { n->out.feed_b = true; if (SINCE(n, n->feed_at) > 20) n->out.feed_a = true; }
    } else n->feed_at = n->in.now;
    if (n->state != NEST_FAULT && !charging(n) && SINCE(n, n->main_at) > 100 && n->rail < .5f) n->offset += (n->in.adc[ADC_AMPS] * (5.f / 4096 / 50 / (n->cfg.big ? .003f : .005f)) - n->offset) * .01f;
    if (n->found.wet) { n->rained = true; n->wet_at = n->in.now; }
    if (n->rained && SINCE(n, n->wet_at) > 120000) n->rained = false;
    const bool fan = n->state == NEST_CHARGE || n->rained || (n->fanning && (int32_t)(n->fan_until - n->in.now) > 0);
    n->out.orders = (n->out.orders & ~NEST_FAN) | (fan ? NEST_FAN : 0);
    beacon(n);
    shell(n);
    outside(n);
    /* The beat is here and nowhere else. A cable that does not bring our orders back does not get it */
    if (!n->stop_beat && n->no_echo < 20 && SINCE(n, n->beat_at) >= 5) { n->out.beat = !n->out.beat; n->beat_at = n->in.now; }
    *out = n->out;
}
