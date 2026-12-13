#include "nes/identity.h"
#include "tests/fc_roms.hpp"
#include "third_party/agnes/agnes.h"
#include "upload/protocol.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

using namespace hos::upload;
namespace {
#define CHECK(x)                                                                                         \
    do {                                                                                                 \
        if (!(x)) {                                                                                      \
            std::fprintf(stderr, "FAIL line %d %s\n", __LINE__, #x);                                     \
            std::abort();                                                                                \
        }                                                                                                \
    } while (0)
using Bytes = std::vector<uint8_t>;
struct Memory final : Flash {
    Bytes bytes = Bytes(Banks * Partition, 255);
    unsigned operations = 0, fail = 0, erases = 0, writes = 0;
    bool silent = false;
    uint8_t *at(unsigned b, unsigned pos, size_t count) {
        CHECK(b < Banks && pos <= Partition && count <= Partition - pos);
        return bytes.data() + b * Partition + pos;
    }
    bool read(unsigned b, unsigned pos, void *dst, size_t n) override {
        auto p = at(b, pos, n);
        if (++operations == fail)
            return false;
        std::memcpy(dst, p, n);
        return true;
    }
    bool eraseSector(unsigned b, unsigned pos) override {
        CHECK(!(pos % Sector));
        ++erases;
        bool ok = ++operations != fail;
        auto p = at(b, pos, Sector);
        std::memset(p, 255, ok ? Sector : Sector / 2);
        return ok || silent;
    }
    bool write(unsigned b, unsigned pos, const void *src, size_t n) override {
        auto p = at(b, pos, n);
        ++writes;
        bool ok = ++operations != fail;
        for (unsigned i = 0; i < (ok ? n : n / 2); ++i) {
            auto v = static_cast<const uint8_t *>(src)[i];
            CHECK((p[i] & v) == v);
            p[i] = v;
        }
        return ok || silent;
    }
};
Image id(const Bytes &v, unsigned slot = 1) {
    return {slot, unsigned(v.size()), hos_crc32(v.data(), v.size())};
}
Result chunk(Store &s, const Bytes &v, Image image, unsigned offset) {
    return s.data(image, offset, &v[offset], std::min(Sector, image.size - offset));
}
Result send(Store &s, const Bytes &v, Image image) {
    auto r = s.begin(image, v.data());
    while (r == Result::Ok && s.offset() < image.size)
        r = chunk(s, v, image, s.offset());
    return r == Result::Ok ? s.commit(image) : r;
}
unsigned check(Memory &f, const Bytes &v, unsigned slot = 1) {
    Location loc;
    CHECK(Store(f).find(slot, loc) == Result::Ok && loc.image == id(v, slot));
    CHECK(!std::memcmp(f.at(loc.bank, Sector, v.size()), v.data(), v.size()));
    return loc.bank;
}

void powerLoss() {
    auto v = fc_test::generate(fc_test::Grid), edited = v;
    edited.back() ^= 127;
    Memory baseline;
    Store original(baseline);
    CHECK(send(original, v, id(v)) == Result::Done);
    unsigned old = check(baseline, v);
    baseline.operations = 0;
    Memory ref = baseline;
    Store s(ref);
    CHECK(send(s, edited, id(edited)) == Result::Done);
    // Fail every single read, erase, body, metadata and publication operation in turn.
    unsigned cases = ref.operations;
    for (unsigned i = 1; i <= ref.operations; ++i) {
        Memory f = baseline;
        f.fail = i;
        Store interrupted(f);
        CHECK(send(interrupted, edited, id(edited)) == Result::Io);
        CHECK(!std::memcmp(f.at(old, 0, Partition), baseline.at(old, 0, Partition), Partition));
        Store reboot(f);
        Location loc;
        CHECK(reboot.find(1, loc) == Result::Ok);
        check(f, loc.bank == old ? v : edited); // final read-back may have failed after publish
        CHECK(send(reboot, edited, id(edited)) == Result::Done);
        check(f, edited);
    }
    auto newest = check(ref, edited);
    *ref.at(newest, Sector + 100, 1) ^= 1;
    check(ref, v);
    std::printf("PASS flash failures and reboot at %u API boundaries, fallback after corruption\n",
                cases);
}
void storage() {
    Memory f;
    auto v = fc_test::generate(fc_test::Split);
    auto i = id(v);
    Store s(f);
    Location loc;
    CHECK(s.find(1, loc) == Result::Missing);
    CHECK(s.begin({0, i.size, i.crc}, v.data()) == Result::BadImage);
    CHECK(s.begin({1, MaxSize + 1, i.crc}, v.data()) == Result::BadImage);
    CHECK(s.begin({1, i.size - 1, i.crc}, v.data()) == Result::BadImage);
    CHECK(s.begin(i, v.data() + 1) == Result::BadImage && f.erases == 0);
    CHECK(s.begin(i, v.data()) == Result::Ok);
    CHECK(s.commit(i) == Result::WrongOffset);
    CHECK(chunk(s, v, i, Sector) == Result::WrongOffset);
    CHECK(chunk(s, v, id(v, 2), 0) == Result::BadRequest);
    CHECK(s.data(i, 0, v.data(), 1) == Result::BadRequest);
    CHECK(s.data(i, 1, v.data(), Sector) == Result::BadRequest);
    CHECK(chunk(s, v, i, 0) == Result::Ok);
    unsigned count = f.erases;
    CHECK(chunk(s, v, i, 0) == Result::Ok && f.erases == count);
    v[77] ^= 1;
    CHECK(chunk(s, v, i, 0) == Result::WrongOffset);
    v[77] ^= 1;
    Store reboot(f);
    CHECK(reboot.begin(i, v.data()) == Result::Ok && reboot.offset() == Sector);
    CHECK(reboot.begin(i, v.data(), true) == Result::Ok && reboot.offset() == 0);
    CHECK(chunk(reboot, v, i, 0) == Result::Ok);
    *f.at(0, Sector + 20, 1) ^= 1;
    CHECK(s.begin(i, v.data()) == Result::Ok && s.offset() == 0);
    auto bad = i;
    bad.crc ^= 1;
    CHECK(send(s, v, bad) == Result::Checksum && s.find(1, loc) == Result::Missing);
    CHECK(send(s, v, i) == Result::Done);
    count = f.erases;
    CHECK(send(s, v, i) == Result::Done && f.erases == count);
    for (unsigned k = 2; k <= 4; ++k)
        CHECK(send(s, v, id(v, k)) == Result::Done);
    auto replacement = fc_test::generate(fc_test::Banks);
    for (unsigned k = 1; k <= 4; ++k) {
        CHECK(send(s, replacement, id(replacement, k)) == Result::Done);
        for (unsigned j = 1; j <= 4; ++j)
            check(f, j <= k ? replacement : v, j);
    }
    Memory torn;
    for (unsigned b = 1; b <= 4; ++b)
        std::memcpy(torn.at(b, 0, v.size()), v.data(), v.size());
    Store legacy(torn);
    CHECK(legacy.find(1, loc) == Result::Missing);
    CHECK(legacy.begin(i, v.data()) == Result::Ok);
    // Simulate a device which returns success after clearing only half the sector.
    *torn.at(0, Sector * 2 - 1, 1) = 0;
    unsigned writes = torn.writes;
    torn.fail = torn.operations + 1;
    torn.silent = true;
    CHECK(chunk(legacy, v, i, 0) == Result::Io && torn.writes == writes);
    CHECK(legacy.begin(i, v.data()) == Result::Ok);
    torn.fail = torn.operations + 2 + Sector / 512;
    torn.silent = true;
    CHECK(chunk(legacy, v, i, 0) == Result::Io);
    CHECK(send(legacy, v, i) == Result::Done && check(torn, v) == 0);
    for (unsigned b = 1; b <= 4; ++b)
        CHECK(!std::memcmp(torn.at(b, 0, v.size()), v.data(), v.size()));
    *torn.at(0, Sector + 16, 1) ^= 1;
    CHECK(legacy.find(1, loc) == Result::Checksum);
    CHECK(send(legacy, v, i) == Result::Done);
    check(torn, v);
    puts("PASS four slots, raw bank protection, chunk replay, invalid length/CRC, silent partial "
         "erase/write, "
         "forced restart");
}

int serve() {
    Memory f;
    Store s(f);
    Protocol receiver(s);
    uint8_t answer[Protocol::Reply];
    unsigned responses = 0;
    bool lostCommit = false;
    int c;
    while ((c = std::getchar()) != EOF) {
        auto n = receiver.feed(uint8_t(c), answer);
        if (!n)
            continue;
        // PTY: lose the first DATA ACK and simulate reboot after the next one.
        if (++responses == 2)
            continue;
        if (responses == 4)
            receiver.reset();
        if (responses == 6)
            f.fail = f.operations + 1; // first erase after resuming fails
        if (answer[5] == 0x83 && !lostCommit) {
            CHECK(answer[7] == uint8_t(Result::Done));
            lostCommit = true;
            receiver.reset(); // power cut between publication and ACK
            continue;
        }
        std::fputs("console log\n", stdout);
        CHECK(std::fwrite(answer, 1, n, stdout) == n);
        std::fflush(stdout);
    }
    CHECK(lostCommit && f.fail && f.operations > f.fail);
    Location loc;
    CHECK(Store(f).find(2, loc) == Result::Ok && loc.generation == 1);
    auto core = agnes_make();
    CHECK(core && agnes_load_ines_data(core, f.at(loc.bank, Sector, loc.image.size), loc.image.size));
    CHECK(agnes_digest(core) == loc.image.crc);
    for (int i = 0; i < 12; ++i)
        CHECK(agnes_next_frame(core));
    CHECK(agnes_ram(core, 0) == 9 && agnes_ram(core, 1) == 9 && agnes_ram(core, 5) == 0x5a);
    agnes_destroy(core);
    return 0;
}
} // namespace
int main(int argc, char **argv) {
    if (argc == 2 && !std::strcmp(argv[1], "--server"))
        return serve();
    storage();
    powerLoss();
}
