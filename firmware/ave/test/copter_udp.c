/* SPDX-License-Identifier: MIT */
/* The pretend ArduCopter of the tests as a program: fake_copter PORT LATITUDE_E7 LONGITUDE_E7 [SPEED_UP]. Prints where it is. */
#define _DEFAULT_SOURCE
#define _DARWIN_C_SOURCE
#include "fake_copter.h"
#include <arpa/inet.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

static int fd;
static void out(void *c, const uint8_t *p, size_t n) { (void)c; if (send(fd, p, n, 0) < 0) { /* Ave has not started yet */ } }

int main(int argc, char **argv)
{
    static copter_t c;
    if (argc < 4) return 2;
    struct sockaddr_in a = { .sin_family = AF_INET, .sin_port = htons((uint16_t)atoi(argv[1])), .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
    fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0 || connect(fd, (struct sockaddr *)&a, sizeof a)) return 1;
    fcntl(fd, F_SETFL, O_NONBLOCK);
    copter_init(&c, (ave_place_t){ atoi(argv[2]), atoi(argv[3]) }, out, NULL);
    c.unix0 = (uint32_t)time(NULL);
    int fast = argc > 4 ? atoi(argv[4]) : 1;
    c.speed = 10.f * (float)fast;               /* flies faster instead of moving the clock */
    struct timespec t0;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    for (uint32_t t = 0;;) {
        uint8_t b[2048];
        ssize_t n;
        while ((n = recv(fd, b, sizeof b, 0)) > 0) mav_rx(&c.rx, b, (size_t)n);
        c.speed = 10.f * (float)fast;
        struct timespec x;                      /* the real time: its GNSS clock must not fall behind */
        clock_gettime(CLOCK_MONOTONIC, &x);
        uint32_t ms = (uint32_t)((x.tv_sec - t0.tv_sec) * 1000 + (x.tv_nsec - t0.tv_nsec) / 1000000), before = t;
        for (; t + 20 <= ms; t += 20) copter_step(&c, 20);
        if (t / 1000 != before / 1000) { printf("%d %d %.1f %d %d\n", c.pos.lat, c.pos.lon, (double)c.alt, c.armed, c.mode); fflush(stdout); }
        nanosleep(&(struct timespec){ 0, 20000000 }, NULL);
    }
}
