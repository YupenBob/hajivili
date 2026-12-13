// 枚举区域合并代价。输入是 h1_bench 导出的桌面 RGB565 字节流。
#include "stream/encode.hpp"
#include <cstdio>
#include <fstream>
using namespace hos::stream;
int main(int argc, char **argv) {
    if (argc != 2)
        return 2;
    puts("rgb,cost_px,frames,mean_pixels,mean_packets,mean_video_B,mean_cobs_B,spi40_over,uart921600_over");
    for (bool small : {false, true}) {
        for (unsigned cost : {0, 96, 192, 320, 480, 640, 960, 1280, 1920, 4096}) {
            std::ifstream f(argv[1], std::ios::binary);
            Screen prev{}, now;
            int count = 0, spi = 0, serial = 0;
            double px = 0, packets = 0, bytes = 0, framed = 0;
            while (f.read(reinterpret_cast<char *>(now.data()), sizeof now)) {
                auto result = encode(now, count ? &prev : nullptr, 1234567, count + 2, small, cost);
                int wire = 0;
                uint8_t data[Framed];
                for (auto &p : result.packets)
                    wire += frame(p, data);
                px += result.pixels;
                bytes += result.bytes;
                packets += result.packets.size();
                framed += wire;
                spi += result.pixels * 16 * 30 > 40000000;
                serial += wire * 10 * 30 > 921600;
                prev = now;
                ++count;
            }
            if (!count || f.gcount() || !f.eof())
                return 1;
            printf("%d,%u,%d,%.3f,%.3f,%.3f,%.3f,%d,%d\n", small ? 332 : 565, cost, count, px / count,
                   packets / count, bytes / count, framed / count, spi, serial);
        }
    }
}
