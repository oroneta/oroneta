/* SPDX-License-Identifier: MIT */
/* The configuration, and the messages with the server */
#include "nest.h"
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

/* A whole number, with nothing else around it. No sign: none of ours is negative */
static bool number(const char *s, size_t n, uint32_t *v)
{
    if (!n || n > 9) return false;
    for (*v = 0; n; n--, s++) { if (*s < '0' || *s > '9') return false; *v = *v * 10 + (uint32_t)(*s - '0'); }
    return true;
}
static bool copy(char *to, size_t cap, const char *s, size_t n)
{
    if (!n || n >= cap || to[0]) return false;          /* twice the same key is a mistake */
    for (size_t i = 0; i < n; i++) if (s[i] <= ' ' || s[i] > '~') return false;
    memcpy(to, s, n);
    to[n] = 0;
    return true;
}
static int hex(char c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; }

/* "7, QN060, 02:00:00:00:00:07" */
static bool drone(nest_cfg_t *c, const char *s, size_t n)
{
    const char *part[3];
    size_t len[3];
    uint32_t id;
    if (c->n >= NEST_DRONES) return false;
    nest_drone_t *d = &c->drone[c->n];
    for (int k = 0; k < 3; k++) {
        while (n && *s == ' ') { s++; n--; }
        const char *e = memchr(s, ',', n);
        if (!e != (k == 2)) return false;
        part[k] = s;
        len[k] = e ? (size_t)(e - s) : n;
        n -= len[k] + (e != NULL);
        s += len[k] + (e != NULL);
        while (len[k] && part[k][len[k] - 1] == ' ') len[k]--;
    }
    if (!number(part[0], len[0], &id) || !id || id > 65535 || len[1] != 5 || len[2] != 17) return false;
    for (d->model = 0; d->model < NEST_PRO && memcmp(nest_model(d->model), part[1], 5); d->model++) { }
    if (d->model == NEST_PRO) return false;
    for (int i = 0; i < 6; i++) {
        const int a = hex(part[2][3 * i]), b = hex(part[2][3 * i + 1]);
        if (a < 0 || b < 0 || (i < 5 && part[2][3 * i + 2] != ':')) return false;
        d->address[i] = (uint8_t)(a << 4 | b);
    }
    for (int i = 0; i < c->n; i++) if (c->drone[i].id == id || !memcmp(c->drone[i].address, d->address, 6)) return false;
    d->id = (uint16_t)id;
    c->n++;
    return true;
}

int nest_conf(nest_cfg_t *c, const char *t)
{
    bool size = false;
    memset(c, 0, sizeof *c);
    c->level = 100;
    for (int line = 1; *t; line++) {
        const char *end = strchr(t, '\n'), *s = t, *k, *v;
        size_t n, kn;
        uint32_t x;
        if (!end) end = t + strlen(t);
        t = *end ? end + 1 : end;
        while (s < end && (*s == ' ' || *s == '\t')) s++;
        while (end > s && (end[-1] == ' ' || end[-1] == '\r' || end[-1] == '\t')) end--;
        if (s == end || *s == '#') continue;
        k = s;
        while (s < end && *s != '=') s++;
        if (s == end) return line;
        v = s + 1;
        while (s > k && s[-1] == ' ') s--;
        kn = (size_t)(s - k);
        while (v < end && *v == ' ') v++;
        n = (size_t)(end - v);
#define KEY(w) (kn == sizeof w - 1 && !memcmp(k, w, kn))
        bool ok = false;
        if (KEY("name")) ok = copy(c->name, sizeof c->name, v, n);
        else if (KEY("size")) { ok = !size && n == 1 && (*v == 'S' || *v == 'M'); size = true; c->big = ok && *v == 'M'; }
        else if (KEY("shell")) { c->shell = n == 3 && !memcmp(v, "yes", 3); ok = c->shell || (n == 2 && !memcmp(v, "no", 2)); }
        else if (KEY("level")) { ok = number(v, n, &x) && x >= 50 && x <= 100; c->level = ok ? (uint8_t)x : 0; }
        else if (KEY("server")) ok = copy(c->server, sizeof c->server, v, n) && !strncmp(c->server, "wss://", 6) && c->server[6];
        else if (KEY("token")) ok = copy(c->token, sizeof c->token, v, n) && n >= 24;
        else if (KEY("drone")) ok = drone(c, v, n);
        else if (KEY("ca")) ok = n > 0;
        if (!ok) return line;
    }
    return size && c->name[0] && c->n && !c->server[0] == !c->token[0] ? 0 : -1;     /* without a server it also charges */
}

/* One flat object of at most six members. NULL if it is anything else */
typedef struct { const char *key, *val; size_t kn, vn; bool text; } member_t;
static int object(const char *s, size_t n, member_t *m)
{
    const char *e = s + n;
    int k = 0;
#define SPACE() while (s < e && (*s == ' ' || *s == '\t' || *s == '\r' || *s == '\n')) s++
#define IS(c)   (s < e && *s == (c))
    SPACE();
    if (!IS('{')) return -1;
    do {
        if (k == 6) return -1;
        s++;
        SPACE();
        if (!IS('"')) return -1;
        m[k].key = ++s;
        while (s < e && *s != '"' && *s != '\\') s++;
        if (!IS('"')) return -1;
        m[k].kn = (size_t)(s++ - m[k].key);
        SPACE();
        if (!IS(':')) return -1;
        s++;
        SPACE();
        m[k].text = IS('"');
        if (m[k].text) s++;
        m[k].val = s;
        if (m[k].text) while (s < e && *s != '"' && *s != '\\') s++;
        else while (s < e && ((*s >= 'a' && *s <= 'z') || (*s >= '0' && *s <= '9'))) s++;
        m[k].vn = (size_t)(s - m[k].val);
        if (m[k].text) { if (!IS('"')) return -1; s++; }
        for (int i = 0; i < k; i++) if (m[i].kn == m[k].kn && !memcmp(m[i].key, m[k].key, m[k].kn)) return -1;
        k++;
        SPACE();
    } while (IS(','));
    if (!IS('}')) return -1;
    s++;
    SPACE();
    return s == e ? k : -1;
}
static const member_t *get(const member_t *m, int k, const char *key)
{
    for (; k-- > 0; m++) if (m->kn == strlen(key) && !memcmp(m->key, key, m->kn)) return m;
    return NULL;
}
static bool is(const member_t *m, bool text, const char *v) { return m && m->text == text && m->vn == strlen(v) && !memcmp(m->val, v, m->vn); }

/* It can only ask for less: a light, an open shell, a lower level, no charge */
bool nest_server(nest_t *n, const char *text, size_t len)
{
    member_t m[6];
    const int k = object(text, len, m);
    const member_t *t = get(m, k, "t"), *v;
    uint32_t x;
    if (is(t, true, "expect")) {
        if (!(v = get(m, k, "s")) || v->text || !number(v->val, v->vn, &x) || !x) return false;
        n->expect_ms = (x > 900 ? 900 : x) * 1000;
        n->expect_at = n->in.now;
        n->expect = true;
        return true;
    }
    if (is(t, true, "leave")) {                             /* a drone is going to take off from here */
        if (!(v = get(m, k, "s")) || v->text || !number(v->val, v->vn, &x) || !x) return false;
        n->leave_ms = (x > 900 ? 900 : x) * 1000;
        n->leave_at = n->in.now;
        n->leave = true;
        return true;
    }
    if (is(t, true, "wind")) {
        if (!(v = get(m, k, "ms")) || v->text || !number(v->val, v->vn, &x)) return false;
        n->windy = x > SHELL_WIND_MS;
        n->windy_at = n->in.now;
        return true;
    }
    if (is(t, true, "level")) {
        if (!(v = get(m, k, "pct")) || v->text || !number(v->val, v->vn, &x) || x < 50 || x > 100) return false;
        n->level = (uint8_t)x;
        return true;
    }
    if (is(t, true, "hold")) {
        v = get(m, k, "on");
        if (is(v, false, "true")) { n->held = true; n->held_at = n->in.now; }
        else if (is(v, false, "false")) n->held = false;
        else return false;
        return true;
    }
    return false;
}

static void add(char *b, size_t cap, size_t *n, const char *f, ...)
{
    va_list a;
    if (*n >= cap) return;
    va_start(a, f);
    const int k = vsnprintf(b + *n, cap - *n, f, a);
    va_end(a);
    *n = k < 0 ? cap : *n + (size_t)k;
}
size_t nest_report(const nest_t *n, char *b, size_t cap)
{
    static const char *const STATE[] = { "empty", "check", "charge", "full", "wait", "fault" };
    size_t k = 0;
    const bool on = n->out.orders & NEST_MAIN;
    add(b, cap, &k, "{\"t\":\"nest\",\"state\":\"%s\"", STATE[n->state]);
    if ((n->state == NEST_CHARGE || n->state == NEST_FULL || n->who >= 0) && n->there.plus) add(b, cap, &k, ",\"model\":\"%s\"", nest_model(n->there.model));
    if (n->who >= 0) add(b, cap, &k, ",\"drone\":%u", n->cfg.drone[n->who].id);
    if (on) add(b, cap, &k, ",\"volts\":%.1f,\"amps\":%.1f", (double)n->rail, (double)fmaxf(n->amps, 0));
    if (n->contact >= 0) add(b, cap, &k, ",\"contactMohm\":%d", n->contact);
    if (n->strip_c != INT16_MIN) add(b, cap, &k, ",\"stripC\":%d", n->strip_c);
    if (n->in.shell != SHELL_NONE) add(b, cap, &k, ",\"shell\":\"%s\"", shell_name(n->in.shell));
    add(b, cap, &k, ",\"boardC\":%d,\"reason\":%u}", n->in.board_c, n->reason ? n->reason : n->bad_beacon ? NEST_BAD_BEACON : 0);
    return k < cap ? k : 0;
}
