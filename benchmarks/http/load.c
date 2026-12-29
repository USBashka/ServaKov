// Single-threaded closed-loop HTTP/1.1 driver, IPv4 loopback only.
// One request at a time per socket. No reconnects, redirects or pipelining.
// Expects Content-Length and no compression, as sent by these three servers.
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failed line %d: %s\n", __LINE__, #x); exit(1); } } while (0)
#define SLOTS 16
#define MAX_SIZE 32768
#define MAX_REQUESTS 2000000

typedef struct {
    double sent;
    size_t size, head, body;
    char data[MAX_SIZE + 1];
} Slot;

static struct pollfd sockets[SLOTS];
static Slot slot[SLOTS];
static char request[512], expected[MAX_SIZE + 1];
static size_t request_len, length;
static long initial;
static int api, post, count;
static unsigned char seen[MAX_REQUESTS + 1];
static double times[MAX_REQUESTS];

static double seconds(clockid_t clock) {
    struct timespec t;
    CHECK(clock_gettime(clock, &t) == 0);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static void send_request(int i) {
    Slot *s = slot + i;
    s->size = s->head = s->body = 0;
    s->sent = seconds(CLOCK_MONOTONIC);
    CHECK(send(sockets[i].fd, request, request_len, MSG_NOSIGNAL) == (ssize_t)request_len);
    sockets[i].events = POLLIN;
}

static int receive(int i) {
    Slot *s = slot + i;
    ssize_t n = recv(sockets[i].fd, s->data + s->size, MAX_SIZE - s->size, 0);
    CHECK(n > 0);
    s->size += n;
    s->data[s->size] = 0;
    if (!s->head) {
        char *end = strstr(s->data, "\r\n\r\n");
        if (!end) return 0;
        CHECK(strncmp(s->data, "HTTP/1.1 200 ", 13) == 0);
        const char *field = "\r\ncontent-length:";
        char *at = strcasestr(s->data, field);
        CHECK(at && at < end);
        s->head = end + 4 - s->data;
        s->body = strtoul(at + strlen(field), NULL, 10);
        CHECK(s->body > 0 && s->body <= MAX_SIZE - s->head);
    }
    CHECK(s->size <= s->head + s->body);
    return s->size == s->head + s->body;
}

static void validate(Slot *s) {
    char *data = s->data + s->head;
    if (!api) {
        CHECK(length == s->body && memcmp(expected, data, length) == 0);
    } else {
        long value;
        int pos = 0;
        CHECK(sscanf(data, "{\"views\":%ld}%n", &value, &pos) == 1);
        CHECK(pos == (int)s->body);
        if (post) {
            long delta = value - initial;
            CHECK(delta > 0 && delta <= MAX_REQUESTS && !seen[delta]);
            seen[delta] = 1;
        } else {
            CHECK(value == initial);
        }
    }
}

static int compare(const void *x, const void *y) {
    double a = *(const double*)x, b = *(const double*)y;
    return (a > b) - (a < b);
}

int main(int argc, char **argv) {
    CHECK(argc == 7);
    int port = atoi(argv[1]), concurrency = atoi(argv[3]);
    const char *test = argv[2];
    double warmup = atof(argv[4]), duration = atof(argv[5]);
    initial = atol(argv[6]);
    CHECK(port > 0 && port < 65536 && concurrency > 0 && concurrency <= SLOTS);
    CHECK(warmup > 0 && duration > 0);
    post = !strcmp(test, "write");
    api = post || !strcmp(test, "read");
    int html = !strcmp(test, "html");
    CHECK(api || html || !strcmp(test, "md"));
    if (!api) {
        FILE *file = fopen(html ? "public/index.html" : "public/index.md", "rb");
        CHECK(file);
        length = fread(expected, 1, sizeof(expected), file);
        CHECK(length && length < sizeof(expected) && !ferror(file));
        fclose(file);
    }
    const char *path = api ? "/api/views?id=16" : html ? "/" : "/index.md";
    request_len = snprintf(request, sizeof request,
        "%s %s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nAccept: */*\r\n%s\r\n",
        post ? "POST" : "GET", path, port, post ? "Content-Length: 0\r\n" : "");
    CHECK(request_len < sizeof request);
    struct sockaddr_in addr = { .sin_family = AF_INET, .sin_port = htons(port),
                                .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
    for (int i = 0; i < concurrency; i++) {
        int fd = sockets[i].fd = socket(AF_INET, SOCK_STREAM, 0);
        int yes = 1;
        CHECK(fd >= 0);
        CHECK(setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &yes, sizeof yes) == 0);
        CHECK(connect(fd, (struct sockaddr*)&addr, sizeof addr) == 0);
    }

    // Stop sending at the deadline, then drain all outstanding responses.
    for (int phase = 0; phase < 2; phase++) {
        int base = count, active = concurrency;
        double cpu = seconds(CLOCK_PROCESS_CPUTIME_ID);
        double start = seconds(CLOCK_MONOTONIC);
        double end = start + (phase ? duration : warmup);
        for (int i = 0; i < concurrency; i++) send_request(i);
        while (active) {
            CHECK(poll(sockets, concurrency, 6000) > 0);
            for (int i = 0; i < concurrency; i++) {
                if (!sockets[i].revents) continue;
                CHECK(sockets[i].revents == POLLIN && sockets[i].events == POLLIN);
                if (!receive(i)) continue;
                double now = seconds(CLOCK_MONOTONIC);
                CHECK(count < MAX_REQUESTS);
                times[count++ - base] = (now - slot[i].sent) * 1e6;
                validate(slot + i);
                if (now < end) send_request(i);
                else {
                    sockets[i].events = 0;
                    active--;
                }
            }
        }
        double elapsed = seconds(CLOCK_MONOTONIC) - start;
        cpu = seconds(CLOCK_PROCESS_CPUTIME_ID) - cpu;
        if (phase) {
            int n = count - base;
            CHECK(n > 0);
            if (post) for (int i = 1; i <= count; i++) CHECK(seen[i]);
            qsort(times, n, sizeof *times, compare);
            double p50 = (times[(n - 1) / 2] + times[n / 2]) / 2.0;
            printf("{\"n\":%d,\"warmup\":%d,\"seconds\":%.6f,\"rps\":%.2f,"
                   "\"p50_us\":%.3f,\"p95_us\":%.3f,\"client_cpu\":%.4f}\n",
                   n, base, elapsed, n / elapsed, p50, times[(95 * n - 1) / 100],
                   cpu / elapsed);
        }
    }
    for (int i = 0; i < concurrency; i++) close(sockets[i].fd);
    return 0;
}
