#include "stream/link.hpp"
#include "stream/window.hpp"
#include <csignal>
#include <fstream>
#include <cstdio>
#include <stdexcept>
#include <thread>
using namespace hos::stream;
namespace {
volatile sig_atomic_t stopped = 0;
void stop(int) {
    stopped = 1;
}
} // namespace
int main(int argc, char **argv) try {
    std::string ip, path, trace;
    int baud = 921600, port = 48032, fps = 30, frames = 0;
    bool keys = false, small = false;
    Window id = 0;
    for (int i = 1; i < argc; ++i) {
        std::string option = argv[i];
        if (option == "--help") {
            puts("h1_stream --window XID (--udp PRIVATE_IPV4 [--port 48032] | --uart PATH [--baud 921600])"
                 " [--keys] [--rgb332] [--fps 1..60] [--frames N] [--trace FILE.csv]");
            return 0;
        }
        if (option == "--keys") {
            keys = true;
            continue;
        }
        if (option == "--rgb332") {
            small = true;
            continue;
        }
        if (++i == argc)
            throw std::invalid_argument("missing argument");
        if (option == "--window")
            id = std::stoul(argv[i], nullptr, 0);
        else if (option == "--udp")
            ip = argv[i];
        else if (option == "--trace")
            trace = argv[i];
        else if (option == "--uart")
            path = argv[i];
        else if (option == "--port")
            port = std::stoi(argv[i]);
        else if (option == "--baud")
            baud = std::stoi(argv[i]);
        else if (option == "--fps")
            fps = std::stoi(argv[i]);
        else if (option == "--frames")
            frames = std::stoi(argv[i]);
        else
            throw std::invalid_argument("unknown option");
    }
    if (ip.empty() == path.empty() || !id || fps < 1 || fps > 60 || frames < 0)
        throw std::invalid_argument("check --help");
    Capture capture(id, keys);
    std::ofstream output;
    if (!trace.empty()) {
        output.exceptions(std::ios::badbit | std::ios::failbit);
        output.open(trace);
        output << "capture,session,elapsed_us,capture_us,encode_us,ack_us,device_us,ok,pixels,packets,tx_B,"
                  "retries,input_gaps\n";
    }
    Link link(path.empty() ? udp(ip.c_str(), port) : serial(path.c_str(), baud), !path.empty());
    Sender sender(link, small, path.empty() ? 0 : baud, [&](auto &r, auto) { capture.apply(r); });
    std::signal(SIGINT, stop);
    std::signal(SIGTERM, stop);
    hos::stream::Screen screen;
    bool connected = false;
    int updates = 0, skipped = 0, captures = 0, sessions = 0;
    auto begin = micros(), next = begin;
    while (!stopped && (!frames || captures < frames)) {
        if (!connected) {
            if (!sender.connect()) {
                if (frames && micros() - next > 5000000)
                    throw std::runtime_error("no handshake");
                std::this_thread::sleep_for(std::chrono::milliseconds(100));
                continue;
            }
            connected = true;
            ++sessions;
            next = micros();
        }
        sender.wait(next);
        auto t = micros();
        capture.grab(screen);
        auto grabbed = micros();
        auto bytes = link.sent, retries = sender.retries;
        ++captures;
        bool ok = sender.transmit(screen);
        auto end = micros();
        if (output.is_open()) {
            output << captures << ',' << sessions << ',' << end - begin << ',' << grabbed - t << ','
                   << sender.encodeUs << ',';
            if (ok)
                output << end - t;
            output << ',';
            if (sender.deviceUs)
                output << sender.deviceUs;
            output << ',' << ok << ',' << sender.pixels << ',' << sender.packets << ',' << link.sent - bytes
                   << ',' << sender.retries - retries << ',' << sender.gaps << '\n';
        }
        if (!ok) {
            sender.release();
            connected = false;
            continue;
        }
        updates += sender.packets != 0;
        next += 1000000 / fps;
        auto now = micros();
        if (now > next) {
            skipped += (now - next) * fps / 1000000 + 1;
            next = now;
        }
    }
    sender.release();
    printf("captures=%d completed_updates=%d elapsed_us=%lld skipped=%d sessions=%d sent_B=%llu "
           "inputs=%llu retries=%llu timeouts=%llu\n",
           captures, updates, (long long)(micros() - begin), skipped, sessions, (unsigned long long)link.sent,
           (unsigned long long)sender.inputs, (unsigned long long)sender.retries,
           (unsigned long long)sender.timeouts);
    return !connected || !updates;
} catch (const std::exception &e) {
    fprintf(stderr, "h1_stream: %s\n", e.what());
    return 1;
}
