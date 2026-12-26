/* SPDX-License-Identifier: MIT */
/**
 * Ave on a computer: a Linux board on the drone, or this desk against the ArduPilot simulator (SITL).
 *
 *   ave --conf drone.conf --aris /dev/ttyUSB0 --mav udp:14551
 *   ave --conf drone.conf --aris tcp:127.0.0.1:7001 --mav tcp:127.0.0.1:5760
 *
 *   ave --check drone.conf       says if Ave would start with that configuration, and nothing else
 *
 * Each link is a serial port (--aris at 115200, --mav at --baud), udp:PORT (listens and answers to whoever spoke last)
 * or tcp:HOST:PORT. The camera program says what it sees by stdin, one per line, or with --alerts PORT in UDP datagrams to
 * 127.0.0.1, one per datagram:
 *
 *   alert CLASS CONFIDENCE LATITUDE LONGITUDE SENSOR ERROR_M        (as in ALERT of TRINO.md; 65535: only the direction is known)
 *   eyes STATE FPS TEMP_C                                           (every second. STATE: starting, ready, standby, hot or fault. -1: unknown)
 *
 * With --pose PORT Ave tells it where the drone is, 10 times a second, to 127.0.0.1. Nobody listening changes nothing:
 *
 *   pose T_MS LAT LON ALT_M YAW PITCH ROLL ARMED                    (ALT above take-off, YAW from the true north, PITCH up and ROLL right side down are +)
 */
#define _DEFAULT_SOURCE
#define _DARWIN_C_SOURCE
#include "../../core/ave.h"
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netdb.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

typedef struct { const char *where; int fd, baud; bool udp; struct sockaddr_storage peer; socklen_t peer_len; uint32_t retry; } port_t;
static port_t aris = { .fd = -1, .baud = 115200 }, mav = { .fd = -1, .baud = 921600 };

static uint32_t now_ms(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (uint32_t)((uint64_t)t.tv_sec * 1000u + (uint64_t)t.tv_nsec / 1000000u); }

static speed_t speed(int baud)
{
    switch (baud) {
    case 57600: return B57600;
    case 115200: return B115200;
#ifdef B460800
    case 460800: return B460800;
#endif
#ifdef B921600
    case 921600: return B921600;
#endif
    default: return 0;
    }
}

static int open_port(port_t *p)
{
    int fd = -1;
    if (!strncmp(p->where, "udp:", 4)) {
        struct sockaddr_in a = { .sin_family = AF_INET, .sin_port = htons((uint16_t)atoi(p->where + 4)), .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
        p->udp = true;
        if ((fd = socket(AF_INET, SOCK_DGRAM, 0)) >= 0 && bind(fd, (struct sockaddr *)&a, sizeof a) < 0) { close(fd); fd = -1; }
    } else if (!strncmp(p->where, "tcp:", 4)) {
        char host[128];
        const char *colon = strrchr(p->where, ':');
        size_t n = (size_t)(colon - p->where) - 4;
        struct addrinfo hint = { .ai_socktype = SOCK_STREAM }, *r = NULL;
        if (colon == p->where + 3 || n >= sizeof host) return -1;
        memcpy(host, p->where + 4, n);
        host[n] = 0;
        if (getaddrinfo(host, colon + 1, &hint, &r)) return -1;
        if ((fd = socket(r->ai_family, r->ai_socktype, 0)) >= 0 && connect(fd, r->ai_addr, r->ai_addrlen) < 0) { close(fd); fd = -1; }
        freeaddrinfo(r);
    } else {
        struct termios t;
        if ((fd = open(p->where, O_RDWR | O_NOCTTY | O_NONBLOCK)) >= 0) {
            if (!speed(p->baud) || tcgetattr(fd, &t)) { close(fd); return -1; }
            cfmakeraw(&t);
            t.c_cflag |= CLOCAL | CREAD;
            t.c_cflag &= ~(tcflag_t)(CSTOPB | PARENB | HUPCL);                  /* HUPCL: closing would restart many USB modules, and they forget the airtime that they spent */
            cfsetispeed(&t, speed(p->baud));
            cfsetospeed(&t, speed(p->baud));
            if (tcsetattr(fd, TCSANOW, &t)) { close(fd); return -1; }
        }
    }
    if (fd >= 0) fcntl(fd, F_SETFL, fcntl(fd, F_GETFL) | O_NONBLOCK);
    return fd;
}

static void lost(port_t *p)
{
    fprintf(stderr, "%s: lost\n", p->where);
    close(p->fd);
    p->fd = -1;
}

/* The whole frame or nothing: half a frame would also spoil the next one. If the port cannot take it, it is lost, as in the air */
static void send_all(port_t *p, const uint8_t *b, size_t n)
{
    if (p->fd < 0) return;
    if (p->udp) { if (p->peer_len) sendto(p->fd, b, n, 0, (struct sockaddr *)&p->peer, p->peer_len); return; }
    for (int tries = 0; n && tries < 20;) {
        ssize_t k = write(p->fd, b, n);
        if (k > 0) { b += k; n -= (size_t)k; continue; }
        if (k < 0 && errno != EAGAIN && errno != EINTR) { lost(p); return; }
        struct pollfd w = { .fd = p->fd, .events = POLLOUT };
        poll(&w, 1, 5);
        tries++;
    }
}

static void w_aris(void *c, const uint8_t *b, size_t n) { (void)c; send_all(&aris, b, n); }
static void w_mav(void *c, const uint8_t *b, size_t n) { (void)c; send_all(&mav, b, n); }
static uint32_t w_random(void *c)
{
    static int fd = -1;
    uint32_t v = 0;
    (void)c;
    if (fd < 0) fd = open("/dev/urandom", O_RDONLY);
    if (fd < 0 || read(fd, &v, sizeof v) != sizeof v) v = (uint32_t)rand();
    return v;
}
static void w_signal(void *c, uint8_t bits, uint8_t m) { (void)c; printf("signal light=%d speaker=%d message=%d\n", bits & 1, bits >> 1 & 1, m); fflush(stdout); }
static void w_log(void *c, const char *t) { (void)c; fprintf(stderr, "ave: %s\n", t); }

static int pose_fd = -1;
static struct sockaddr_in pose_to;
static void w_pose(void *c, const char *t) { (void)c; if (pose_fd >= 0) sendto(pose_fd, t, strlen(t), 0, (struct sockaddr *)&pose_to, sizeof pose_to); }

/* What is not understood is not written: it can be anything, and as much as the other side wants */
static void w_rest(void *c, bool sleeps) { (void)c; (void)sleeps; }     /* a computer has no switch: the log says it */

static void on_line(ave_t *a, const char *l)
{
    static uint32_t bad, said;
    if (ave_alert_line(a, l) || ave_eyes_line(a, l) || ave_target_line(a, l)) return;
    if (!bad++ || now_ms() - said > 10000) { said = now_ms(); fprintf(stderr, "not understood: %u lines of the camera program so far\n", (unsigned)bad); }
}

int main(int argc, char **argv)
{
    static ave_t a;
    static char text[16384], line[256];
    static ave_ops_t ops = { w_aris, w_mav, w_random, w_signal, w_log, NULL, NULL, w_rest };
    const char *conf = NULL;
    port_t eyes = { .fd = -1 };
    char eyes_where[32];
    size_t line_n = 0;
    bool in_open = true;
    ave_cfg_t cfg;
    const bool check = argc == 3 && !strcmp(argv[1], "--check");
    if (check) conf = argv[2];
    else for (int i = 1; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "--conf")) conf = argv[i + 1];
        else if (!strcmp(argv[i], "--aris")) aris.where = argv[i + 1];
        else if (!strcmp(argv[i], "--mav")) mav.where = argv[i + 1];
        else if (!strcmp(argv[i], "--baud")) mav.baud = atoi(argv[i + 1]);
        else if (!strcmp(argv[i], "--alerts") && atoi(argv[i + 1]) > 0) { snprintf(eyes_where, sizeof eyes_where, "udp:%d", atoi(argv[i + 1])); eyes.where = eyes_where; }
        else if (!strcmp(argv[i], "--pose") && atoi(argv[i + 1]) > 0 && atoi(argv[i + 1]) < 65536) {
            pose_to.sin_family = AF_INET;
            pose_to.sin_port = htons((uint16_t)atoi(argv[i + 1]));
            pose_to.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
            if ((pose_fd = socket(AF_INET, SOCK_DGRAM, 0)) >= 0) fcntl(pose_fd, F_SETFL, O_NONBLOCK);
            ops.pose = w_pose;
        }
        else conf = NULL, argc = 0;
    }
    if (!conf || (!check && (!aris.where || !mav.where || argc % 2 == 0))) { fprintf(stderr, "usage: ave --conf FILE --aris PORT --mav PORT [--baud N] [--alerts UDP_PORT] [--pose UDP_PORT]\n       ave --check FILE\nPORT: a serial device, udp:PORT or tcp:HOST:PORT\n"); return 2; }
    FILE *f = fopen(conf, "r");
    size_t n = f ? fread(text, 1, sizeof text - 1, f) : 0;
    if (!f || !feof(f)) { fprintf(stderr, "%s: cannot read it, or it is too long\n", conf); return 1; }
    fclose(f);
    text[n] = 0;
    int bad = ave_conf(&cfg, text);
    if (bad) { fprintf(stderr, "%s:%d: not understood\n", conf, bad); return 1; }
    signal(SIGPIPE, SIG_IGN);
    if (eyes.where && (eyes.fd = open_port(&eyes)) < 0) { fprintf(stderr, "--alerts: that port is taken\n"); return 1; }
    if (!ave_init(&a, &cfg, &ops, NULL, now_ms())) { fprintf(stderr, "%s: not safe to fly with this. It needs id, tower, a fence of 3 or more points without crossings, cruise_ms, max_ms, return_ms, flight_min\n", conf); return 1; }

    if (check) return 0;

    for (;;) {
        port_t *ports[2] = { &aris, &mav };
        for (int i = 0; i < 2; i++) if (ports[i]->fd < 0 && (int32_t)(now_ms() - ports[i]->retry) >= 0) {
            ports[i]->fd = open_port(ports[i]);
            ports[i]->retry = now_ms() + 1000;
            if (ports[i]->fd >= 0) fprintf(stderr, "%s: open\n", ports[i]->where);
        }
        struct pollfd p[4] = { { aris.fd, POLLIN, 0 }, { mav.fd, POLLIN, 0 }, { in_open ? 0 : -1, POLLIN, 0 }, { eyes.fd, POLLIN, 0 } };
        poll(p, 4, 20);
        for (int i = 0; i < 2; i++) {
            uint8_t b[2048];
            ssize_t k;
            if (!(p[i].revents & (POLLIN | POLLHUP | POLLERR)) || ports[i]->fd < 0) continue;
            if (ports[i]->udp) {
                struct sockaddr_storage from;
                socklen_t len = sizeof from;
                k = recvfrom(ports[i]->fd, b, sizeof b, 0, (struct sockaddr *)&from, &len);
                if (k > 0) { ports[i]->peer = from; ports[i]->peer_len = len; }
            } else {
                k = read(ports[i]->fd, b, sizeof b);
                if (k == 0 || (k < 0 && errno != EAGAIN && errno != EINTR)) { lost(ports[i]); continue; }
            }
            if (k <= 0) continue;
            if (i) ave_mav_rx(&a, b, (size_t)k, now_ms()); else ave_aris_rx(&a, b, (size_t)k, now_ms());
        }
        if (p[3].revents) {
            char d[256];
            ssize_t k = recv(eyes.fd, d, sizeof d - 1, 0);
            if (k >= 0) { d[k] = 0; on_line(&a, d); }
        }
        if (in_open && p[2].revents) {
            char c[256];
            ssize_t k = read(0, c, sizeof c);
            if (k <= 0) in_open = false;
            for (ssize_t i = 0; i < k; i++) {
                if (c[i] == '\n') { line[line_n] = 0; if (line_n) on_line(&a, line); line_n = 0; }
                else if (line_n < sizeof line - 1) line[line_n++] = c[i];
            }
        }
        ave_tick(&a, now_ms());
    }
}
