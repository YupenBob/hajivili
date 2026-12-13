#include "host/desktop.hpp"
#include "stream/link.hpp"
#include <arpa/inet.h>
#include <cstdio>
#include <stdexcept>
#include <unistd.h>
using namespace hos;
using namespace hos::stream;
namespace {
int loopback(int port) {
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    sockaddr_in address{};
    address.sin_family = AF_INET;
    address.sin_port = htons(port);
    address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    if (fd < 0 || port < 1 || port > 65535 || bind(fd, (sockaddr *)&address, sizeof address))
        throw std::runtime_error("loopback bind failed");
    return fd;
}
} // namespace
int main(int argc, char **argv) try {
    if (argc < 2)
        throw std::invalid_argument("h1_sim uart|PORT [--shot FILE.bmp]");
    std::string name;
    bool uart = std::string(argv[1]) == "uart";
    int pc = -1, fd;
    if (uart)
        localPair(true, pc, fd, name);
    else {
        fd = loopback(std::stoi(argv[1]));
        name = "127.0.0.1:" + std::string(argv[1]);
    }
    Link link(fd, uart);
    Desktop screen(".", {}, 1);
    Receiver receiver;
    Packet p, reply;
    int64_t last = 0, next = 0;
    unsigned sample = 0, updates = 0;
    uint32_t lastCompleted = 0;
    printf("sim=%s\n", name.c_str());
    fflush(stdout);
    while (screen.events()) {
        auto now = micros();
        if (now - last > 1200000 && receiver.active()) {
            receiver.reset();
            if (!uart) {
                sockaddr unspec{};
                unspec.sa_family = AF_UNSPEC;
                if (connect(fd, &unspec, sizeof unspec))
                    throw std::runtime_error("disconnect failed");
                sockaddr_in local{};
                socklen_t size = sizeof local;
                if (getsockname(fd, (sockaddr *)&local, &size))
                    throw std::runtime_error("getsockname");
                if (!local.sin_port) {
                    local.sin_family = AF_INET;
                    local.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
                    local.sin_port = htons(std::stoi(argv[1]));
                    if (bind(fd, (sockaddr *)&local, size))
                        throw std::runtime_error("rebind failed");
                }
            }
        }
        if (!uart && !receiver.active()) {
            sockaddr_in from{};
            socklen_t len = sizeof from;
            p.size = recvfrom(fd, p.b, Max, MSG_PEEK | MSG_DONTWAIT | MSG_TRUNC, (sockaddr *)&from, &len);
            if (p.size < 0) {
                SDL_Delay(2);
                continue;
            }
            if (!p.valid() || p.kind() != Hello || p.bytes()) {
                recv(fd, p.b, Max, MSG_DONTWAIT);
                continue;
            }
            if (connect(fd, (sockaddr *)&from, len))
                throw std::runtime_error("connect failed");
        }
        if (link.receive(p, micros() + 3000) && receiver.accept(p, reply, screen)) {
            link.send(reply);
            last = micros();
            if (reply.complete() && p.seq() != lastCompleted) {
                ++updates;
                lastCompleted = p.seq();
            }
            if (p.kind() == Hello) {
                sample = 0;
                lastCompleted = p.seq();
            }
        }
        if (receiver.active() && now >= next) {
            reply.input(receiver.active(), ++sample, screen.sample());
            link.send(reply);
            next = now + 8000;
        }
    }
    if (argc == 4 && std::string(argv[2]) == "--shot")
        screen.screenshot(argv[3]);
    if (pc >= 0)
        close(pc);
    printf("sim completed_updates=%u rx_B=%llu\n", updates, (unsigned long long)link.received);
    return 0;
} catch (const std::exception &e) {
    fprintf(stderr, "h1_sim: %s\n", e.what());
    return 1;
}
