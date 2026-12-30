/* SPDX-License-Identifier: MIT */
#include "shell.h"
#include <stddef.h>
#include <string.h>

#define SILENT_MS  2000u                /* without a word of the controller */
#define REST_MS    30000u               /* nobody has needed it open for so long */
#define LONG_MS    600000u              /* after three touches, one after the other */
#define MOST_MS    12000u               /* twice what it takes */
#define PAUSE_MS   500u                 /* after a touch, both motors off */
#define START_MS   200u                 /* a motor that starts takes more */
#define TOUCH_MS   100u
#define TOUCH_MA   2500u                /* an estimate: more than wind of 20 m/s asks of a motor, and half of what it can. To be measured with the first one */

const char *shell_name(int state)
{
    static const char *const NAME[] = { NULL, "closed", "opening", "open", "closing", "stuck" };
    return state > SHELL_NONE && state <= SHELL_STUCK ? NAME[state] : NULL;
}

static void go(shell_t *s, uint8_t state)
{
    s->state = state;
    s->moved = s->ran = 0;
    s->paused = false;
}

void shell_init(shell_t *s, uint32_t now)
{
    memset(s, 0, sizeof *s);
    s->open = true;
    s->told_at = s->need_at = s->last = s->touch_at = now;
    s->wait_ms = REST_MS;
    go(s, SHELL_OPENING);               /* it does not know where it is. Open is never wrong for a drone */
}

void shell_step(shell_t *s, const shell_in_t *in)
{
    const uint32_t dt = in->now - s->last;
    s->last = in->now;
    if (in->told) { s->open = in->open; s->still = in->still; s->told_at = in->now; }
    if (in->now - s->told_at > SILENT_MS) { s->open = true; s->still = false; s->told_at = in->now - SILENT_MS - 1; }
    if (s->open) s->need_at = in->now;
    const bool wide = in->wide[0] && in->wide[1], shut = in->shut[0] && in->shut[1];
    /* Too much current for 0.1 s: it touches something */
    if (in->ma[0] <= TOUCH_MA && in->ma[1] <= TOUCH_MA) s->touch_at = in->now;
    const bool touch = in->now - s->touch_at >= TOUCH_MS && s->ran > START_MS;
    /* At both ends at once: a switch is broken, and nobody knows where that half is */
    if ((in->wide[0] && in->shut[0]) || (in->wide[1] && in->shut[1])) go(s, SHELL_STUCK);

    switch (s->state) {
    case SHELL_CLOSED:
        if (s->open || !shut) go(s, SHELL_OPENING);
        break;
    case SHELL_OPENING:
        if (wide) { go(s, SHELL_OPEN); s->need_at = in->now; }
        else if (s->moved > MOST_MS) go(s, SHELL_STUCK);
        break;
    case SHELL_OPEN:
        if (!wide) go(s, SHELL_OPENING);
        else if (!s->open && !s->still && in->clear && in->now - s->need_at >= s->wait_ms) go(s, SHELL_CLOSING);
        break;
    case SHELL_CLOSING:
        if (shut) { go(s, SHELL_CLOSED); s->touches = 0; s->wait_ms = REST_MS; }
        else if (s->open) go(s, SHELL_OPENING);
        else if (touch || !in->clear || s->moved > MOST_MS) {
            if (++s->touches >= 3) { s->touches = 0; s->wait_ms = LONG_MS; } else s->wait_ms = REST_MS;
            go(s, SHELL_OPENING);
            s->paused = true;
            s->pause_at = in->now;
        }
        break;
    default:
        if (in->looked) go(s, SHELL_OPENING);
        break;
    }
    if (s->state == SHELL_OPENING && touch && !s->paused) { s->paused = true; s->pause_at = in->now; }     /* ice, or a branch: again and again until MOST_MS */
    if (s->paused && in->now - s->pause_at >= PAUSE_MS) { s->paused = false; s->ran = 0; }

    /* Once it moves it finishes, also in the wind: half open is the worst place */
    const int way = s->state == SHELL_OPENING ? 1 : s->state == SHELL_CLOSING ? -1 : 0;
    const bool run = way && !(s->still && (way > 0 ? shut : wide));
    for (int i = 0; i < 2; i++) s->motor[i] = (int8_t)(run && !s->paused && !(way > 0 ? in->wide[i] : in->shut[i]) ? way : 0);
    if (run) { s->moved += dt; if (!s->paused) s->ran += dt; }
}
