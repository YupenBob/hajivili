#pragma once
#include "stream/encode.hpp"
#include <functional>
#include <string>

namespace hos::stream {
int64_t micros();
int serial(const char *path, int baud);
int udp(const char *address, unsigned port);
void localPair(bool uart, int &pc, int &peer, std::string &name);

class Link {
    int fd;
    bool uart;
    Parser parser;
    Packet incoming{};
    uint8_t buffer[4096];
    int start = 0, end = 0;

  public:
    uint64_t sent = 0, received = 0, invalid = 0;
    Link(int fd, bool uart) : fd(fd), uart(uart) {}
    ~Link();
    Link(const Link &) = delete;
    bool send(const Packet &p);
    bool receive(Packet &p, int64_t deadline);
};

class Sender {
    Link &link;
    uint32_t session = 0, seq = 0, padSeq = 0;
    int64_t lastInput = 0;
    int window, retryUs;
    bool small, synced = false;
    Screen base{};
    std::function<void(const Raw &, uint32_t)> controls;
    bool receive(int64_t deadline, Packet &reply);
    bool control(Kind kind);

  public:
    uint64_t attempts = 0, retries = 0, timeouts = 0, inputs = 0, gaps = 0;
    int64_t encodeUs = 0;
    uint32_t deviceUs = 0;
    unsigned pixels = 0, packets = 0;
    Sender(Link &, bool small, int baud, std::function<void(const Raw &, uint32_t)>);
    bool connect();
    bool transmit(const Screen &);
    void wait(int64_t deadline);
    void release();
};
} // namespace hos::stream
