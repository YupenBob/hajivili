// 同机两个端点，走真实 UDP 回环或 PTY。无速率模拟，无硬件计时。
#include "stream/link.hpp"
#include "stream/memory.hpp"
#include "tests/bench_hal.hpp"
#include "core/runtime.hpp"
#include "stream/window.hpp"
#include <X11/Xutil.h>
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <mutex>
#include <random>
#include <stdexcept>
#include <sys/resource.h>
#include <thread>
using namespace hos;
using namespace hos::stream;
namespace {
void require(bool b, const char *msg) {
    if (!b) {
        fprintf(stderr, "FAIL: %s\n", msg);
        std::abort();
    }
}
int64_t nanos() {
    using namespace std::chrono;
    return duration_cast<nanoseconds>(steady_clock::now().time_since_epoch()).count();
}
struct Source {
    Display *d = XOpenDisplay(nullptr);
    Window w;
    XImage *img;
    Bench original;
    Runtime game{original};
    Renderer renderer;
    std::mt19937 rng{1979};
    Source() {
        require(d, "run inside Xvfb");
        int s = DefaultScreen(d);
        w = XCreateSimpleWindow(d, RootWindow(d, s), 0, 0, W, H, 0, 0, 0);
        XSelectInput(d, w, KeyPressMask | KeyReleaseMask);
        XMapWindow(d, w);
        XSetInputFocus(d, w, RevertToParent, CurrentTime);
        XSync(d, False);
        img = XCreateImage(d, DefaultVisual(d, s), DefaultDepth(d, s), ZPixmap, 0,
                           static_cast<char *>(calloc(W * H, 4)), W, H, 32, 0);
        require(img && img->bits_per_pixel == 32 && img->byte_order == LSBFirst, "X11 format");
        game.tick({A, A, A});
    }
    ~Source() {
        XDestroyImage(img);
        XDestroyWindow(d, w);
        XCloseDisplay(d);
    }
    void draw(int i, bool dense) {
        if (dense) {
            for (auto &p : original.frame)
                p = rng();
        } else {
            unsigned jump = i == 17 || i == 38 || i == 108 || i == 137 || i == 168 ? A : 0u;
            game.tick({Right | B | jump, jump, jump});
            require(game.view.scene == Play, "game replay length");
            renderer.render(original, game.view);
        }
        auto dst = reinterpret_cast<uint8_t *>(img->data);
        for (auto c : original.frame) {
            put32(dst, ((c & 0xf800) << 8) | ((c & 0x7e0) << 5) | ((c & 31) << 3));
            dst += 4;
        }
        XPutImage(d, w, DefaultGC(d, DefaultScreen(d)), img, 0, 0, 0, 0, W, H);
        XSync(d, False);
    }
    void checkKey(bool down) {
        XEvent event;
        auto end = micros() + 100000;
        while (!XCheckWindowEvent(d, w, KeyPressMask | KeyReleaseMask, &event)) {
            require(micros() < end, "return key never reached X11");
            std::this_thread::yield();
        }
        require(event.type == (down ? KeyPress : KeyRelease) && XLookupKeysym(&event.xkey, 0) == XK_z,
                "wrong X11 key");
    }
};
struct Peer {
    Memory lcd;
    Receiver receiver;
    std::mutex guard;
    std::atomic<bool> done{false};
    std::atomic<int64_t> sampled{0};
    int64_t decodeNs = 0;
    uint64_t packets = 0;
    void run(Link &link) {
        Packet p, reply;
        unsigned last = 0;
        while (!done) {
            if (!link.receive(p, micros() + 3000))
                continue;
            std::lock_guard<std::mutex> hold(guard);
            int64_t t = nanos();
            require(receiver.accept(p, reply, lcd), "invalid test packet");
            if (p.kind() == Video) {
                decodeNs += nanos() - t;
                ++packets;
            }
            if (lcd.updates != last) {
                last = lcd.updates;
                Packet keys;
                sampled = micros();
                keys.input(p.session(), last, {last & 1 ? A : 0u, {}});
                require(link.send(keys), "return input failed");
            }
            require(link.send(reply), "ACK failed");
        }
    }
};
} // namespace

int main(int argc, char **argv) {
    if (argc < 6) {
        puts("h1_bench uart|udp star|dense 565|332 count pace_hz [dump.rgb565]");
        return 2;
    }
    bool uart = std::string(argv[1]) == "uart", dense = std::string(argv[2]) == "dense";
    bool small = std::string(argv[3]) == "332";
    int count = std::stoi(argv[4]), pace = std::stoi(argv[5]);
    require(count > 0 && (dense || count <= 200) && pace >= 0, "invalid run");
    std::ofstream dump;
    if (argc > 6)
        dump.open(argv[6], std::ios::binary);
    int a, b;
    std::string name;
    localPair(uart, a, b, name);
    Link pc(a, uart), handheld(b, uart);
    Source source;
    Capture capture(source.w, true);
    Peer peer;
    std::thread worker([&] { peer.run(handheld); });
    int64_t inputUs = 0;
    Sender sender(pc, small, uart ? 921600 : 0, [&](auto &raw, unsigned seq) {
        if (!seq)
            return;
        capture.apply(raw);
        source.checkKey(seq & 1);
        inputUs = micros() - peer.sampled;
    });
    require(sender.connect(), "handshake failed");
    hos::stream::Screen screen;
    puts("frame,elapsed_us,capture_us,encode_us,decode_ns,ack_us,input_x11_us,pixels,packets,forward_B,"
         "reverse_B,retries");
    auto startCpu = clock();
    auto start = micros();
    for (int i = 0; i < count; ++i) {
        if (pace)
            sender.wait(start + int64_t(i) * 1000000 / pace);
        source.draw(i, dense);
        auto before = pc.sent, reverse = pc.received, retries = sender.retries;
        inputUs = -1;
        auto t = micros();
        capture.grab(screen);
        auto grabbed = micros();
        require(sender.transmit(screen), "frame transfer failed");
        auto ack = micros();
        require(screen == source.original.frame, "source vs X11 mismatch");
        if (argc > 6) {
            dump.write(reinterpret_cast<const char *>(screen.data()), screen.size() * 2);
            require(dump.good(), "fixture write");
        }
        std::lock_guard<std::mutex> hold(peer.guard);
        if (small)
            for (auto &p : screen)
                p = expand(pack(p));
        require(screen == peer.lcd.image, "stream pixel mismatch");
        require(!sender.packets || inputUs >= 0, "missing return sample");
        printf("%d,%lld,%lld,%lld,%lld,%lld,%lld,%u,%u,%llu,%llu,%llu\n", i, (long long)(ack - start),
               (long long)(grabbed - t), (long long)sender.encodeUs, (long long)peer.decodeNs,
               (long long)(ack - t), (long long)inputUs, sender.pixels, sender.packets,
               (unsigned long long)(pc.sent - before), (unsigned long long)(pc.received - reverse),
               (unsigned long long)(sender.retries - retries));
        peer.decodeNs = 0;
    }
    if (pace)
        sender.wait(start + int64_t(count) * 1000000 / pace);
    auto wall = micros() - start;
    double cpu = 100.0 * (clock() - startCpu) * 1e6 / CLOCKS_PER_SEC / wall;
    peer.done = true;
    worker.join();
    rusage usage{};
    getrusage(RUSAGE_SELF, &usage);
    fprintf(stderr,
            "endpoint=%s scene=%s rgb=%s pace=%d captured=%d updates=%u elapsed_us=%lld "
            "cpu_pct=%.3f rss_KiB=%ld video_attempts=%llu video_received=%llu input=%llu "
            "input_gaps=%llu crc_or_length_errors=%llu timeouts=%llu validated_pixels=%lld\n",
            name.c_str(), argv[2], argv[3], pace, count, peer.lcd.updates, (long long)wall, cpu,
            usage.ru_maxrss, (unsigned long long)sender.attempts, (unsigned long long)peer.packets,
            (unsigned long long)sender.inputs, (unsigned long long)sender.gaps,
            (unsigned long long)(pc.invalid + handheld.invalid), (unsigned long long)sender.timeouts,
            (long long)count * W * H);
}
