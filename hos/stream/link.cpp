#include "stream/link.hpp"
#include <algorithm>
#include <arpa/inet.h>
#include <chrono>
#include <fcntl.h>
#include <poll.h>
#include <pty.h>
#include <random>
#include <stdexcept>
#include <system_error>
#include <termios.h>
#include <unistd.h>
namespace hos::stream {
int64_t micros() {
    using namespace std::chrono;
    return duration_cast<microseconds>(steady_clock::now().time_since_epoch()).count();
}
namespace {
void check(bool ok, const char *name) {
    if (!ok)
        throw std::system_error(errno, std::generic_category(), name);
}
void configure(int fd, int baud) {
    termios t{};
    check(tcgetattr(fd, &t) == 0, "tcgetattr");
    cfmakeraw(&t);
    speed_t speed;
    switch (baud) {
    case 115200:
        speed = B115200;
        break;
    case 460800:
        speed = B460800;
        break;
    case 921600:
        speed = B921600;
        break;
    case 1500000:
        speed = B1500000;
        break;
    case 2000000:
        speed = B2000000;
        break;
    default:
        throw std::invalid_argument("unsupported baud");
    }
    cfsetspeed(&t, speed);
    t.c_cflag = (t.c_cflag & ~(CSTOPB | CRTSCTS)) | CLOCAL | CREAD;
    check(tcsetattr(fd, TCSANOW, &t) == 0, "tcsetattr");
    check(fcntl(fd, F_SETFL, O_NONBLOCK) == 0, "fcntl");
}
int datagram() {
    int fd = socket(AF_INET, SOCK_DGRAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0);
    check(fd >= 0, "socket");
    return fd;
}
bool ready(int fd, short events, int64_t deadline) {
    pollfd p{fd, events, 0};
    while (true) {
        int64_t us = deadline - micros();
        if (us <= 0)
            return false;
        timespec ts{us / 1000000, (us % 1000000) * 1000};
        int n = ppoll(&p, 1, &ts, nullptr);
        if (n < 0 && errno == EINTR)
            continue;
        check(n >= 0, "ppoll");
        if (p.revents & (POLLNVAL | POLLHUP))
            throw std::runtime_error("link closed");
        return n > 0;
    }
}
} // namespace
int serial(const char *path, int baud) {
    int fd = open(path, O_RDWR | O_NOCTTY | O_NONBLOCK | O_CLOEXEC);
    check(fd >= 0, "open serial");
    try {
        configure(fd, baud);
    } catch (...) {
        close(fd);
        throw;
    }
    return fd;
}
int udp(const char *address, unsigned port) {
    sockaddr_in a{};
    a.sin_family = AF_INET;
    a.sin_port = htons(port);
    if (!port || port > 65535 || inet_pton(AF_INET, address, &a.sin_addr) != 1)
        throw std::invalid_argument("expected IPv4 and valid port");
    auto ip = ntohl(a.sin_addr.s_addr);
    if ((ip >> 24) != 127 && (ip >> 24) != 10 && (ip >> 20) != 0xac1 && (ip >> 16) != 0xc0a8)
        throw std::invalid_argument("use loopback or private LAN");
    int fd = datagram();
    check(connect(fd, reinterpret_cast<sockaddr *>(&a), sizeof a) == 0, "connect");
    return fd;
}
void localPair(bool uart, int &pc, int &peer, std::string &name) {
    if (uart) {
        int slave;
        char path[128];
        check(openpty(&peer, &slave, path, nullptr, nullptr) == 0, "openpty");
        name = path;
        configure(peer, 921600);
        pc = serial(path, 921600);
        close(slave);
    } else {
        peer = datagram();
        sockaddr_in a{};
        a.sin_family = AF_INET;
        a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        socklen_t len = sizeof a;
        check(bind(peer, reinterpret_cast<sockaddr *>(&a), len) == 0, "bind");
        check(getsockname(peer, reinterpret_cast<sockaddr *>(&a), &len) == 0, "getsockname");
        name = "127.0.0.1:" + std::to_string(ntohs(a.sin_port));
        pc = udp("127.0.0.1", ntohs(a.sin_port));
        check(getsockname(pc, reinterpret_cast<sockaddr *>(&a), &len) == 0, "getsockname");
        check(connect(peer, reinterpret_cast<sockaddr *>(&a), len) == 0, "connect");
    }
}
Link::~Link() {
    close(fd);
}
bool Link::send(const Packet &p) {
    uint8_t bytes[Framed];
    int n = uart ? frame(p, bytes) : p.size;
    auto data = uart ? bytes : p.b;
    int64_t until = micros() + 200000;
    while (n) {
        auto k = write(fd, data, n);
        if (k < 0 && (errno == EINTR || errno == EAGAIN)) {
            if (ready(fd, POLLOUT, until))
                continue;
            return false;
        }
        if (k <= 0)
            return false;
        n -= k;
        data += k;
        sent += k;
    }
    return true;
}
bool Link::receive(Packet &p, int64_t deadline) {
    while (micros() < deadline) {
        while (start < end) {
            if (parser.push(buffer[start++], incoming)) {
                if (incoming.valid()) {
                    p = incoming;
                    return true;
                }
                ++invalid;
            }
        }
        if (!ready(fd, POLLIN, deadline))
            return false;
        int n = read(fd, buffer, sizeof buffer);
        if (n < 0 && (errno == EAGAIN || errno == EINTR || errno == ECONNREFUSED))
            continue;
        check(n > 0, "read");
        received += n;
        if (uart) {
            start = 0;
            end = n;
        } else if (n <= Max) {
            std::memcpy(p.b, buffer, n);
            p.size = n;
            if (p.valid())
                return true;
            ++invalid;
        } else
            ++invalid;
    }
    return false;
}
Sender::Sender(Link &l, bool compact, int baud, std::function<void(const Raw &, uint32_t)> fn)
    : link(l), window(baud ? 3 : 6), retryUs(baud ? 30000 + int(Framed * 10LL * 4000000 / baud) : 30000),
      small(compact), controls(std::move(fn)) {
}
void Sender::release() {
    if (lastInput)
        controls({}, 0);
    lastInput = 0;
}
bool Sender::receive(int64_t until, Packet &p) {
    do {
        if (lastInput && micros() - lastInput >= 150000)
            release();
        auto end = lastInput ? std::min(until, lastInput + 150000) : until;
        if (!link.receive(p, end) || p.session() != session)
            continue;
        if (p.kind() == Ack && !p.bytes() && p.seq() == seq)
            return true;
        Raw r;
        if (p.readInput(r) && newer(p.seq(), padSeq)) {
            gaps += p.seq() - padSeq - 1;
            padSeq = p.seq();
            lastInput = micros();
            controls(r, padSeq);
            ++inputs;
        }
    } while (micros() < until);
    return false;
}
void Sender::wait(int64_t deadline) {
    Packet p;
    while (receive(deadline, p)) {
    }
}
bool Sender::control(Kind kind) {
    Packet p, reply;
    p.start(kind, session, ++seq);
    p.finish();
    for (int i = 0; i < 3; ++i) {
        if (!link.send(p))
            break;
        auto until = micros() + 50000;
        while (receive(until, reply))
            if (!reply.count())
                return true;
    }
    ++timeouts;
    return false;
}
bool Sender::connect() {
    release();
    session = std::random_device{}() | 1u;
    synced = false;
    seq = padSeq = 0;
    return control(Hello);
}
bool Sender::transmit(const Screen &now) {
    deviceUs = 0;
    auto begin = micros();
    auto video = encode(now, synced ? &base : nullptr, session, ++seq, small);
    encodeUs = micros() - begin;
    pixels = video.pixels;
    packets = video.packets.size();
    if (!packets)
        return control(Ping);
    synced = false;
    struct Pending {
        int64_t deadline = 0;
        int tries = 0;
        bool ack = false;
    };
    std::array<Pending, Tiles> state{};
    unsigned first = 0;
    bool complete = false;
    while (first < packets) {
        int64_t until = micros() + retryUs;
        for (unsigned i = first; i < std::min(packets, first + window); ++i) {
            auto &s = state[i];
            if (s.ack)
                continue;
            if (s.deadline <= micros()) {
                if (s.tries >= 4) {
                    ++timeouts;
                    return false;
                }
                if (s.tries++)
                    ++retries;
                ++attempts;
                if (!link.send(video.packets[i]))
                    return false;
                s.deadline = micros() + retryUs;
            }
            until = std::min(until, s.deadline);
        }
        Packet reply;
        if (receive(until, reply) && reply.count() == packets && reply.index() < packets &&
            state[reply.index()].tries) {
            state[reply.index()].ack = true;
            if (reply.complete()) {
                complete = true;
                if (reply.b[19] == 1)
                    deviceUs = get32(reply.b + 20);
            }
            while (first < packets && state[first].ack)
                ++first;
        }
    }
    if (!complete)
        return false;
    base = now;
    synced = true;
    return true;
}
} // namespace hos::stream
