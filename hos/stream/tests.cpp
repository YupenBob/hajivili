#include "stream/link.hpp"
#include "stream/memory.hpp"
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <thread>
using namespace hos;
using namespace hos::stream;
#define CHECK(x)                                                                                             \
    do {                                                                                                     \
        if (!(x)) {                                                                                          \
            fprintf(stderr, "failure line %d: %s\n", __LINE__, #x);                                          \
            std::abort();                                                                                    \
        }                                                                                                    \
    } while (0)
namespace {
void framing() {
    CHECK(checksum((const uint8_t *)"123456789", 9) == 0xcbf43926);
    Packet a{}, b{};
    Parser parser;
    uint8_t bytes[Framed];
    std::mt19937 rng(1508);
    for (int n = 1; n <= Max; ++n) {
        a.size = n;
        for (int i = 0; i < n; ++i)
            a.b[i] = n % 3 == 0 ? 0 : n % 3 == 1 ? 255 : rng();
        int size = frame(a, bytes);
        CHECK(size <= Framed);
        for (int i = 0; i < size; ++i)
            CHECK(parser.push(bytes[i], b) == (i == size - 1));
        CHECK(b.size == n && !memcmp(b.b, a.b, n));
    }
    for (int i = 0; i < 2 * Max; ++i)
        CHECK(!parser.push(1, b));
    CHECK(!parser.push(0, b));
    CHECK(!parser.push(200, b));
    CHECK(!parser.push(0, b));
    Raw r{1023, {-32768, -123, 456, 32767}}, got;
    a.input(3, 4, r);
    int n = frame(a, bytes);
    for (int i = 0; i < n; ++i)
        parser.push(bytes[i], b);
    CHECK(b.readInput(got) && got.keys == 1023 && !memcmp(r.axis, got.axis, 8));
    b.b[10] ^= 1;
    CHECK(!b.readInput(got));
    CHECK(newer(0, UINT32_MAX) && !newer(3, 3) && !newer(UINT32_MAX, 0));
    for (unsigned i = 0; i < 256; ++i)
        CHECK(pack(expand(i)) == i);
}
void codec(bool compact) {
    Memory lcd;
    Receiver receiver;
    std::mt19937 rng(123);
    Packet p{}, reply;
    p.start(Hello, 42, UINT32_MAX - 1);
    p.finish();
    CHECK(receiver.accept(p, reply, lcd));
    Screen image{}, base{};
    unsigned types = 0;
    for (unsigned k = 0; k < 12; ++k) {
        if (!k)
            for (auto &c : image)
                c = rng();
        if (k == 1)
            image.fill(0x55aa);
        if (k == 2)
            image.front() = image.back() = 0xffff;
        if (k == 3) {
            for (int y = 0; y < H; ++y)
                for (int x = 0; x < W; ++x)
                    image[y * W + x] = x * 3571;
        }
        if (k > 3)
            for (unsigned j = 0; j < 3000; ++j)
                image[rng() % image.size()] = rng();
        auto video = encode(image, k ? &base : nullptr, 42, k - 1, compact);
        CHECK(!video.packets.empty() && video.packets.size() <= Tiles);
        if (!k)
            CHECK(video.pixels == W * H);
        if (k == 2)
            CHECK(video.pixels == 4);
        std::shuffle(video.packets.begin(), video.packets.end(), rng);
        unsigned before = lcd.submissions;
        for (auto &v : video.packets) {
            types |= 1u << v.format();
            CHECK(receiver.accept(v, reply, lcd) && reply.valid() && reply.index() == v.index());
            CHECK(receiver.accept(v, reply, lcd));
        }
        CHECK(reply.complete() && lcd.updates == k + 1 && lcd.submissions == before + video.packets.size());
        for (size_t i = 0; i < image.size(); ++i)
            CHECK(lcd.image[i] == (compact ? expand(pack(image[i])) : image[i]));
        CHECK(encode(image, &image, 42, k, compact).packets.empty());
        base = image;
    }
    CHECK(types == (compact ? 140u : 35u));
    unsigned before = lcd.submissions;
    image.fill(1);
    auto good = encode(image, nullptr, 42, 30, compact).packets.front();
    for (int i = 0; i < good.size; ++i) {
        p = good;
        p.size = i;
        CHECK(!receiver.accept(p, reply, lcd));
    }
    for (int i : {0, 4, 8, 12, 14, 16, 18, 19, Header}) {
        p = good;
        p.b[i] ^= 128;
        CHECK(!receiver.accept(p, reply, lcd));
    }
    for (int i : {4, 13, 15, 17, 18, 19, 21, 23}) {
        p = good;
        p.b[i] = 255;
        p.finish(p.bytes());
        CHECK(!receiver.accept(p, reply, lcd));
    }
    for (int i = 1; i < good.bytes(); ++i) {
        p = good;
        p.finish(i);
        CHECK(!receiver.accept(p, reply, lcd));
    }
    p = good;
    put32(p.b + 8, 8);
    p.finish(p.bytes());
    CHECK(!receiver.accept(p, reply, lcd));
    CHECK(lcd.submissions == before && receiver.accept(good, reply, lcd));
    receiver.reset();
    CHECK(!receiver.accept(good, reply, lcd));
}
void faults(bool uart) {
    int a, b;
    std::string name;
    localPair(uart, a, b, name);
    Link pc(a, uart), handheld(b, uart);
    Memory lcd;
    std::atomic<bool> stop{false};
    std::thread peer([&] {
        Packet p, reply;
        Receiver r;
        bool drop = true, loseAck = true;
        while (!stop) {
            if (!handheld.receive(p, micros() + 5000))
                continue;
            if (p.kind() == Video && drop) {
                drop = false;
                continue;
            }
            if (!r.accept(p, reply, lcd))
                continue;
            if (p.kind() == Video && loseAck) {
                loseAck = false;
                continue;
            }
            CHECK(handheld.send(reply));
            if (p.kind() == Hello) {
                for (int seq : {1, 3, 2, 3}) {
                    reply.input(r.active(), seq, {seq == 3 ? A : B, {}});
                    CHECK(handheld.send(reply));
                }
            }
            if (p.kind() == Ping)
                r.reset();
        }
    });
    unsigned keys = 0;
    Sender sender(pc, false, uart ? 921600 : 0, [&](auto &raw, auto) { keys = raw.keys; });
    CHECK(sender.connect());
    Screen screen{};
    screen.fill(0xabcd);
    CHECK(sender.transmit(screen));
    CHECK(sender.retries >= 2 && sender.gaps == 1 && sender.inputs == 2 && keys == A);
    CHECK(sender.transmit(screen) && !sender.packets);
    sender.wait(micros() + 165000);
    CHECK(keys == 0);
    screen.back() = 0;
    CHECK(!sender.transmit(screen));
    CHECK(sender.connect() && sender.transmit(screen) && sender.pixels == W * H);
    stop = true;
    peer.join();
    CHECK(lcd.updates == 2 && lcd.image == screen);
    printf("PASS %s: data+ACK loss, stale pad, release, timeout, reconnect, full repair; retries=%llu\n",
           name.c_str(), (unsigned long long)sender.retries);
}
} // namespace
int main() {
    framing();
    codec(false);
    codec(true);
    puts("PASS CRC32, COBS, controls, RGB565/332, raw/RLE, every pixel, partial updates, invalid packets, "
         "reorder, wrap");
    faults(true);
    faults(false);
}
