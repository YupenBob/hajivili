// White-box bus tests compile the same MIT core as HOS, without exporting debug APIs.
#include "third_party/agnes/agnes.c"

#define CHECK(x)                                                                                         \
    do {                                                                                                 \
        if (!(x)) {                                                                                      \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #x);                                      \
            exit(1);                                                                                     \
        }                                                                                                \
    } while (0)
static uint8_t rom[16 + 512 + 8 * 16384 + 4 * 8192];
static agnes_t *a;
static ppu_t *p;

static void board(unsigned mapper, unsigned prg, unsigned chr, unsigned flags, unsigned sub) {
    memset(rom, 0, sizeof rom);
    memcpy(rom, "NES\x1a", 4);
    rom[4] = prg;
    rom[5] = chr;
    rom[6] = mapper * 16 + flags;
    if (sub) {
        rom[7] = 8;
        rom[8] = sub << 4;
        rom[11] = chr ? 0 : 7;
    }
    unsigned start = 16 + (flags & 4 ? 512 : 0);
    if (flags & 4)
        memset(rom + 16, 0x5a, 512);
    for (unsigned i = 0; i < prg * 2; i++)
        memset(rom + start + i * 8192, i, 8192);
    rom[start + 1] = 0xff;
    rom[start + 2] = 2;
    for (unsigned i = 0; i < chr * 8; i++)
        memset(rom + start + prg * 16384 + i * 1024, i, 1024);
    CHECK(agnes_load_ines_data(a, rom, start + prg * 16384 + chr * 8192));
    p = &a->ppu;
}

static void serial(unsigned addr, int value) {
    for (int i = 0; i < 5; ++i)
        cpu_write8(&a->cpu, addr, (value >> i) & 1);
}

static void mapping(void) {
    board(0, 1, 1, 4, 0);
    CHECK(mapper_read(a, 0x7000) == 0x5a && mapper_read(a, 0x71ff) == 0x5a);
    CHECK(mapper_read(a, 0xc002) == 2 && mapper_read(a, 0xffff) == 1);
    mapper_write(a, 0x8001, 3);
    mapper_write(a, 0x400, 4);
    CHECK(mapper_read(a, 0x400) == 1 && mapper_read(a, 0x8001) == 255);
    ppu_write8(p, 0x2000, 31);
    CHECK(ppu_read8(p, 0x2400) == 31 && ppu_read8(p, 0x2800) == 0);
    board(0, 2, 0, 1, 0);
    CHECK(mapper_read(a, 0xffff) == 3);
    ppu_write8(p, 0x2000, 9);
    CHECK(ppu_read8(p, 0x3800) == 9 && ppu_read8(p, 0x2400) == 0);
    ppu_write8(p, 0x1fff, 93);
    CHECK(ppu_read8(p, 0x1fff) == 93);

    board(1, 8, 4, 0, 0);
    CHECK(mapper_read(a, 0xc000) == 14);
    serial(0xe000, 5);
    CHECK(mapper_read(a, 0x8000) == 10);
    serial(0x8000, 2);
    CHECK(mapper_read(a, 0x8000) == 8 && mapper_read(a, 0xffff) == 11);
    serial(0x8000, 0x1b);
    serial(0xa000, 7);
    serial(0xc000, 4);
    CHECK(mapper_read(a, 0) == 28 && mapper_read(a, 0x1000) == 16);
    CHECK(a->mirroring_mode == MIRRORING_MODE_HORIZONTAL);
    CHECK(mapper_read(a, 0x8000) == 0 && mapper_read(a, 0xc000) == 10);
    mapper_write(a, 0x8000, 1);
    mapper_write(a, 0xe000, 0x80);
    CHECK(a->mapper.bits == 0 && mapper_read(a, 0xc000) == 14);
    serial(0x8000, 1);
    CHECK(mapper_read(a, 0) == 24 && mapper_read(a, 0x1000) == 28);
    CHECK(mirror_address(p, 0x2000) == 1024);
    mapper_write(a, 0x7fff, 31);
    serial(0xe000, 16);
    mapper_write(a, 0x7fff, 60);
    CHECK(mapper_read(a, 0x7fff) == 0);
    serial(0xe000, 0);
    CHECK(mapper_read(a, 0x7fff) == 31);
    board(1, 2, 0, 0, 0);
    serial(0x8000, 0x1c);
    serial(0xa000, 1);
    mapper_write(a, 0x45, 23);
    serial(0x8000, 0x0c);
    CHECK(mapper_read(a, 0x1045) == 23 && mapper_read(a, 0x45) == 0);
    op_inc(&a->cpu, 0x8001, ADDR_MODE_ABSOLUTE);
    CHECK(a->mapper.bits == 0); // old value FF resets, second write of 00 is ignored
    board(2, 8, 0, 0, 2);
    mapper_write(a, 0x8002, 7);
    CHECK(mapper_read(a, 0x8000) == 4 && mapper_read(a, 0xe000) == 15);
    mapper_write(a, 0, 44);
    CHECK(mapper_read(a, 0) == 44);
    board(2, 8, 0, 0, 1);
    mapper_write(a, 0x8002, 0xfe);
    CHECK(mapper_read(a, 0x8000) == 12);
    for (int sub = 0; sub <= 2; sub++) {
        board(3, 2, 4, 1, sub);
        mapper_write(a, 0x8002, 3);
        CHECK(mapper_read(a, 0) == (sub == 1 ? 24 : 16));
        CHECK(mapper_read(a, 0xc000) == 2 && a->mirroring_mode == MIRRORING_MODE_VERTICAL);
        mapper_write(a, 0x8001, 255);
        mapper_write(a, 0x1fff, 9);
        CHECK(mapper_read(a, 0x1fff) == 31);
    }
    puts("PASS NROM trainer/mirroring, MMC1 PRG CHR RAM RMW, UxROM/CNROM AND and conflict-free");
}

static void bank(int reg, int val) {
    mapper_write(a, 0x9ffe, reg);
    mapper_write(a, 0x9fff, val);
}

static void mmc3(void) {
    board(4, 8, 4, 0, 0);
    bank(6, 0xc9);
    bank(7, 0xfe);
    CHECK(mapper_read(a, 0x8000) == 9 && mapper_read(a, 0xa000) == 14);
    bank(0x46, 0x83);
    CHECK(mapper_read(a, 0x8000) == 14 && mapper_read(a, 0xc000) == 3 && mapper_read(a, 0xffff) == 15);
    for (int i = 0; i < 6; i++)
        bank(i, 0xf1 + 2 * i);
    int banks[] = {16, 17, 18, 19, 21, 23, 25, 27};
    for (int inv = 0; inv <= 1; inv++) {
        mapper_write(a, 0x8000, inv << 7);
        for (int i = 0; i < 8; i++)
            CHECK(mapper_read(a, (i << 10) + 1023) == banks[i ^ (inv * 4)]);
    }
    mapper_write(a, 0xa000, 1);
    CHECK(mirror_address(p, 0x2400) == 0);
    mapper_write(a, 0xbffe, 0);
    CHECK(mirror_address(p, 0x2400) == 1024);
    mapper_write(a, 0xa001, 0x80);
    mapper_write(a, 0x6000, 33);
    mapper_write(a, 0xbfff, 0xc0);
    mapper_write(a, 0x6000, 45);
    CHECK(mapper_read(a, 0x6000) == 33);
    mapper_write(a, 0xa001, 0);
    mapper_write(a, 0x6000, 1);
    CHECK(mapper_read(a, 0x6000) == 0);
    mapper_write(a, 0xa001, 0x80);
    CHECK(mapper_read(a, 0x6000) == 33);
    board(4, 2, 0, 8, 0);
    bank(2, 0xfe);
    mapper_write(a, 0x1003, 61);
    bank(2, 2);
    CHECK(mapper_read(a, 0x1003) == 0 && mapper_read(a, 0x1803) == 61);
    mapper_write(a, 0xa000, 0);
    for (int i = 0; i < 4; i++)
        CHECK(mirror_address(p, 0x2000 + i * 1024) == i * 1024);

    mapper_t *m = &a->mapper;
    mapper_write(a, 0xc000, 2);
    mapper_write(a, 0xc001, 0);
    mapper_write(a, 0xe001, 0);
    for (int i = 0; i < 4; i++) {
        mapper_ppu_address(p, 0x2000);
        p->m2 += i == 1 ? 2 : 3;
        mapper_ppu_address(p, 0x1000);
        mapper_ppu_address(p, 0x1008);
        CHECK(m->counter == (i < 2 ? 2 : 3 - i));
    }
    CHECK(m->irq_pending && a->cpu.flag_dis_interrupt);
    a->cpu.pc = 0x100;
    a->ram[0x100] = 0x58; // CLI
    CHECK(agnes_tick(a, NULL) && m->irq_pending);
    a->ram[0x101] = 0xea; // CLI delays a pending IRQ through one instruction
    CHECK(agnes_tick(a, NULL) && a->cpu.pc == 0x102);
    cpu_trigger_nmi(&a->cpu);
    CHECK(agnes_tick(a, NULL) && m->irq_pending && a->cpu.sp == 0xfa);
    a->cpu.flag_dis_interrupt = 0;
    CHECK(agnes_tick(a, NULL) && a->cpu.sp == 0xf7);
    mapper_write(a, 0xe000, 0);
    CHECK(!m->irq_pending && !m->irq_enabled);
    mapper_write(a, 0xc000, 0);
    mapper_write(a, 0xe001, 0);
    ppu_write_register(p, 0x2006, 0);
    ppu_write_register(p, 0x2006, 0);
    advance(a, 3, &(bool){false});
    ppu_write_register(p, 0x2006, 16);
    ppu_write_register(p, 0x2006, 0);
    CHECK(!m->irq_pending && p->regs.v == 0);
    advance(a, 1, &(bool){false});
    CHECK(m->irq_pending && p->regs.v == 0x1000);

    for (int mode = 0; mode < 6; ++mode) {
        board(4, 2, 1, 0, 0);
        mapper_write(a, 0xc000, 250);
        int ctrl[] = {8, 16, 0, 24, 32, 8};
        ppu_write_register(p, 0x2000, ctrl[mode]);
        ppu_write_register(p, 0x2001, mode == 5 ? 0 : mode == 1 ? 16 : 8);
        memset(p->oam_data, 255, 256);
        advance(a, 341 * 4, &(bool){false}); // 12 lines, including empty sprite fetches
        CHECK(a->mapper.counter == (mode == 0 || mode == 1 || mode == 4 ? 239 : 0));
    }
    puts("PASS MMC3 PRG/CHR inversion, four-screen, SRAM gates, A12 filtering, IRQ level and 12-line "
         "counts");
}

static void bus_edges(void) {
    bool frame = false;
    // A12 must come from fetches, not fine Y of a mid-line scroll write.
    board(4, 2, 1, 0, 0);
    mapper_write(a, 0xc000, 4);
    mapper_write(a, 0xc001, 0);
    ppu_write_register(p, 0x2001, 8);
    advance(a, 5, &frame);
    ppu_write_register(p, 0x2006, 0x10);
    ppu_write_register(p, 0x2006, 0x01);
    uint16_t old = p->regs.v;
    ppu_tick(p, &frame);
    ppu_tick(p, &frame);
    CHECK(p->regs.v == old + 1); // normal coarse X step at dot 16
    ppu_tick(p, &frame);
    CHECK(p->regs.v == 0x1001 && !a->mapper.a12 && a->mapper.reload);
    ppu_write_register(p, 0x2001, 0);
    CHECK(a->mapper.a12 && a->mapper.counter == 4 && !a->mapper.reload);
    mapper_write(a, 0xc001, 0);
    CHECK(!a->mapper.counter && a->mapper.reload);

    // Four separated sprite table rises on one 8x16 fetch line. Adjacent
    // high-table sprites, on the other hand, do not meet the low-time filter.
    for (int alternate = 0; alternate < 2; ++alternate) {
        board(4, 2, 1, 0, 0);
        mapper_write(a, 0xc000, 10);
        for (int j = 0; j < 8; ++j) {
            p->oam_data[4 * j] = 0;
            p->oam_data[4 * j + 1] = alternate ? (j & 1) : 1;
        }
        ppu_write_register(p, 0x2000, 32);
        ppu_write_register(p, 0x2001, 0x18);
        advance(a, 107, &frame);
        CHECK(p->dot == 321 && a->mapper.counter == (alternate ? 7 : 10));
    }

    // OAM read on an odd dot is stable for the following evaluation dot.
    board(0, 2, 0, 0, 0);
    memset(p->oam_data, 0xff, sizeof p->oam_data);
    p->oam_data[0] = 0;
    ppu_write_register(p, 0x2001, 0x18);
    advance(a, 21, &frame);
    CHECK(ppu_read_register(p, 0x2004) == 0xff);
    ppu_tick(p, &frame);
    ppu_tick(p, &frame);
    CHECK(ppu_read_register(p, 0x2004) == 0);
    p->oam_data[0] = 0xff;
    ppu_tick(p, &frame);
    CHECK(p->eval_m == 1 && p->sprites[0].y_pos == 0);
    ppu_write_register(p, 0x2001, 0);
    ppu_write_register(p, 0x2003, 2);
    CHECK(ppu_read_register(p, 0x2004) == 0xe3);
    p->sprite_line[8] = 0x91;
    p->dot = 256;
    ppu_tick(p, &frame);
    CHECK(!p->sprite_line[8]);

    // Reading status or disabling NMI cancels only a pulse not yet sampled.
    for (int action = 0; action < 3; ++action) {
        board(0, 2, 0, 0, 0);
        ppu_write_register(p, 0x2000, 128);
        p->scanline = 241;
        ppu_tick(p, &frame);
        ppu_tick(p, &frame);
        CHECK(p->nmi_delay == 1 && a->cpu.interrupt == INTERRUPT_NONE);
        if (action == 0)
            CHECK(ppu_read_register(p, 0x2002) & 128);
        if (action == 1)
            ppu_write_register(p, 0x2000, 0);
        ppu_tick(p, &frame);
        ppu_read_register(p, 0x2002);
        CHECK(a->cpu.interrupt == (action == 2 ? INTERRUPT_NMI : INTERRUPT_NONE));
    }
    puts("PASS MMC3 8x16 mixed A12, scroll bus/forced blank, OAM latch and NMI cancellation window");
}

static void pixels(void) {
    board(0, 2, 0, 1, 0);
    ppu_write8(p, 0x3f10, 0xff);
    CHECK(ppu_read8(p, 0x3f00) == 63);
    ppu_write8(p, 0x2f00, 12);
    p->regs.v = 0x7f00;
    ppu_write_register(p, 0x2001, 1);
    CHECK(ppu_read_register(p, 0x2007) == 48 && p->ppudata_buffer == 12);
    p->regs.v = 0x3f04;
    ppu_write8(p, 0x3f04, 0x27);
    advance(a, 1, &(bool){false});
    CHECK(p->screen_buffer[0] == 32);
    ppu_write_register(p, 0x2001, 0x1e);
    p->regs.v = 31 + 29 * 32 + 0x7000;
    increment_data_address(p);
    CHECK(p->regs.v == 0xc00);
    p->regs.v = 0x73e0;
    inc_vert_v(p);
    CHECK(p->regs.v == 0);
    ppu_write_register(p, 0x2005, 255);
    ppu_write_register(p, 0x2005, 15);
    CHECK(p->regs.t == 0x703f && p->regs.x == 7);
    p->scanline = 261;
    p->dot = 256;
    bool frame = false;
    for (int i = 0; i < 48; i++)
        ppu_tick(p, &frame);
    CHECK(p->regs.v == p->regs.t);
    p->status.in_vblank = true;
    ppu_write_register(p, 0x2000, 128);
    CHECK(a->cpu.interrupt == INTERRUPT_NONE);
    ppu_tick(p, &frame);
    ppu_tick(p, &frame);
    CHECK(a->cpu.interrupt == INTERRUPT_NMI);
    a->cpu.interrupt = INTERRUPT_NONE;
    ppu_write_register(p, 0x2000, 128);
    CHECK(a->cpu.interrupt == INTERRUPT_NONE);
    CHECK(ppu_read_register(p, 0x2002) & 128);
    CHECK(!(ppu_read_register(p, 0x2002) & 128));
    p->scanline = 241;
    p->dot = 0;
    ppu_read_register(p, 0x2002);
    ppu_tick(p, &frame);
    CHECK(frame && !p->status.in_vblank && a->cpu.interrupt == INTERRUPT_NONE);
    p->scanline = 261;
    p->dot = 339;
    p->is_odd_frame = true;
    ppu_tick(p, &frame);
    CHECK(p->scanline == 0 && !p->dot && !p->is_odd_frame);
    puts("PASS PPU palette aliases/greyscale, PPUDATA buffer, XY wrap/reload, NMI edge/suppression, odd "
         "frame");
}

static void scroll_boundaries(void) {
    // Different solid tiles on opposite sides of a nametable boundary. Exercise
    // the output shifters, not just the v register increment functions.
    for (int axis = 0; axis < 2; ++axis) {
        board(0, 2, 0, axis == 0, 0);
        for (unsigned i = 0; i < 8; i++) {
            mapper_write(a, i, 0xff);
            mapper_write(a, 24 + i, 0xff);
        }
        p->palette[1] = 8;
        p->palette[2] = 25;
        ppu_write8(p, axis ? 0x2800 : 0x2400, 1);
        ppu_write_register(p, 0x2005, axis ? 0 : 253);
        ppu_write_register(p, 0x2005, axis ? 237 : 0);
        ppu_write_register(p, 0x2001, 10);
        p->scanline = 261;
        advance(a, 341 * 5, &(bool){false});
        int stride = axis ? 256 : 1;
        for (int i = 0; i < 13; i++)
            CHECK(p->screen_buffer[i * stride] == (i >= 3 && i < 11 ? 25 : 8));
    }
    puts("PASS scrolled pixels across horizontal and vertical nametable boundaries");
}

static void sprites(void) {
    for (int test = 0; test < 9; ++test) {
        board(0, 2, 0, 0, 0);
        memset(p->oam_data, 255, 256);
        for (int j = 0; j < 8; ++j)
            mapper_write(a, j, 255); // opaque tile 0
        p->palette[1] = 1;
        p->palette[17] = 22;
        int x = test == 1 ? 255 : test == 2 ? 2 : 100;
        int n = test == 3 ? 9 : test == 4 || test == 5 ? 8 : 1;
        for (int j = 0; j < n; ++j) {
            uint8_t sp[] = {0, 3, test == 6 ? 0xc0 : test == 7 ? 32 : 0, x};
            memcpy(p->oam_data + 4 * j, sp, 4);
        }
        if (test == 5)
            p->oam_data[9 * 4 + 1] = 0; // false positive from diagonal scan
        if (test != 8)
            mapper_write(a, test == 6 ? 0x1037 : 0x1020, test == 6 ? 1 : 128);
        mapper_write(a, 0x1030, 128);
        ppu_write_register(p, 0x2000, 32);
        ppu_write_register(p, 0x2001, test == 2 ? 0x1a : 0x1e);
        p->scanline = 261;
        bool frame = false;
        for (int i = 0; i < 341 * 2 + x; i++)
            ppu_tick(p, &frame);
        CHECK(!p->status.sprite_zero_hit);
        ppu_tick(p, &frame);
        CHECK(p->status.sprite_zero_hit == (test != 1 && test != 2 && test != 8));
        CHECK(p->status.sprite_overflow == (test == 3 || test == 5));
        CHECK(p->screen_buffer[256 + x] == (test == 2 || test == 7 || test == 8 ? 1 : 22));
        if (test == 0) {
            for (int i = 0; i < 341 * 8; ++i)
                ppu_tick(p, &frame);
            CHECK(p->screen_buffer[9 * 256 + x] == 22);
        }
    }
    puts("PASS sprite 0 exact x, x255 exclusion, masking, transparency, priority, 8x16 halves/XY flip, "
         "overflow");
}

static void sound(void) {
    int16_t samples[512];
    for (int i = 0; i < 4; ++i) {
        hos_apu u = {0};
        apu_drain(NULL);
        apu_write(&u, 21, 1 << i);
        apu_write(&u, i * 4, 0xbf);
        apu_write(&u, i * 4 + 2, i == 3 ? 7 : 97);
        apu_write(&u, i * 4 + 3, 8);
        apu_tick(&u, 29830);
        unsigned n = apu_drain(samples);
        CHECK(n == 29830u * 24000 / 1789773);
        int min = 0, max = 0;
        for (unsigned j = 0; j < n; ++j) {
            if (samples[j] < min)
                min = samples[j];
            if (samples[j] > max)
                max = samples[j];
        }
        CHECK(min < -100 && max > 100);
        CHECK(apu_status(&u) == (64 | (1 << i)));
        CHECK(apu_status(&u) == (1 << i));
        apu_write(&u, 21, 0);
        CHECK(apu_status(&u) == 0);
        printf("PASS APU channel=%d n=%u min=%d max=%d\n", i, n, min, max);
    }
    hos_apu u = {0};
    apu_write(&u, 21, 15);
    for (int i = 0; i < 2; ++i) {
        apu_write(&u, i * 4 + 1, 0x89);
        apu_write(&u, i * 4 + 2, 100);
        apu_write(&u, i * 4 + 3, 24);
    }
    apu_tick(&u, 7457);
    CHECK(u.envelope[0] == 15 && u.period[0] == 100);
    apu_tick(&u, 14913 - 7457);
    CHECK(u.period[0] == 49 && u.period[1] == 50 && u.envelope[1] == 14 && u.length[0] == 1);
    apu_tick(&u, 29828 - 14913);
    CHECK(apu_status(&u) == 67);
    apu_tick(&u, 1);
    CHECK(apu_status(&u) == 64);
    apu_write(&u, 23, 0xc0);
    CHECK(!u.frame_irq);
    apu_tick(&u, u.reset_delay);
    CHECK(u.five_step && !u.clock && u.envelope[1] == 11);
    apu_tick(&u, 37282);
    CHECK(!u.clock && !u.frame_irq && u.envelope[1] == 7);
    hos_apu v = {0};
    apu_write(&v, 16, 0x8f);
    apu_write(&v, 17, 64);
    apu_write(&v, 21, 16);
    CHECK(apu_status(&v) == 16);
    apu_dmc_supply(&v, 0x0f);
    CHECK(apu_status(&v) == 128 && apu_status(&v) == 128);
    apu_tick(&v, 54 * 4);
    CHECK(v.dmc.level == 72);
    apu_tick(&v, 54 * 4);
    CHECK(v.dmc.level == 64);
    apu_write(&v, 16, 0x4f);
    apu_write(&v, 21, 16);
    apu_dmc_supply(&v, 0);
    CHECK(v.dmc.remaining == 1 && v.dmc.address == 0xc000 && !v.dmc.irq);
    board(4, 8, 0, 0, 0);
    bank(0x46, 5);
    cpu_write8(&a->cpu, 0x4010, 0x8f);
    cpu_write8(&a->cpu, 0x4015, 16);
    CHECK(agnes_tick(a, NULL) && agnes_tick(a, NULL));
    CHECK(!a->apu.dmc.full && !a->apu.dmc.irq && a->cpu.cycles == 2);
    CHECK(agnes_tick(a, NULL) && a->apu.dmc.full && a->apu.dmc.irq);
    CHECK(a->apu.dmc.buffer == 5 && a->apu.dmc.level == 0 && a->cpu.cycles == 3);
    advance(a, 54 * 7 - 2, &(bool){false});
    CHECK(!a->apu.dmc.full && a->apu.dmc.active && a->apu.dmc.bits == 8 && !a->apu.dmc.level);
    advance(a, 54, &(bool){false});
    CHECK(a->apu.dmc.level == 2);
    cpu_write8(&a->cpu, 0x4015, 16);
    CHECK(agnes_tick(a, NULL) && a->apu.dmc.dma);
    cpu_write8(&a->cpu, 0x4015, 0);
    CHECK(!a->apu.dmc.dma && !a->apu.dmc.remaining && !a->apu.dmc.irq);
    hos_dmc *d = &a->apu.dmc;
    d->address = 0xffff;
    d->remaining = 2;
    for (int j = 0; j < 3; ++j)
        CHECK(agnes_tick(a, NULL) && !d->full);
    CHECK(agnes_tick(a, NULL) && d->full && d->address == 0x8000 && d->remaining == 1);
    for (int overlap = 0; overlap < 2; ++overlap) {
        board(4, 8, 0, 0, 0);
        bank(0x46, 5);
        for (int j = 0; j < 256; ++j)
            a->ram[512 + j] = j;
        cpu_write8(&a->cpu, 0x2003, 13);
        cpu_write8(&a->cpu, 0x4014, 2);
        CHECK(a->cpu.stall == 514 && p->oam_data[12] == 0);
        for (int j = 0; j < 8; ++j)
            CHECK(agnes_tick(a, NULL));
        CHECK(p->oam_address == 16 && p->oam_data[15] == 2);
        if (overlap)
            cpu_write8(&a->cpu, 0x4015, 16);
        while (a->cpu.stall)
            CHECK(agnes_tick(a, NULL));
        CHECK(a->cpu.cycles == 514u + 2 * overlap && p->oam_address == 13);
        if (overlap)
            CHECK(a->apu.dmc.full && a->apu.dmc.buffer == 5);
        for (int j = 0; j < 256; ++j)
            CHECK(p->oam_data[(13 + j) & 255] == j);
    }
    puts("PASS DMC 3/4 cycle fetch, PRG read, cancellation, wrap and OAM DMA contention");
    hos_apu silent = {0};
    unsigned count = 0;
    apu_drain(NULL);
    for (unsigned left = 1789773; left;) {
        unsigned batch = left > 30000 ? 30000 : left;
        apu_tick(&silent, batch);
        unsigned n = apu_drain(samples);
        count += n;
        for (unsigned i = 0; i < n; i++)
            CHECK(samples[i] == 0);
        left -= batch;
    }
    CHECK(count == 24000 && silent.sample == 0);
    puts("PASS frame IRQ, envelopes, length/sweep, five-step, DMC fetch/IRQ/loop/DAC, 24000 silent "
         "samples");
}

static void snapshot(void) {
    board(4, 4, 2, 0, 0);
    bank(6, 5);
    mapper_write(a, 0x6000, 42);
    agnes_state_t *s = malloc(agnes_state_size());
    CHECK(s);
    agnes_dump_state(a, s);
    CHECK(!s->agnes.gamepack.data && !s->agnes.cpu.agnes && !s->agnes.ppu.screen_buffer);
    mapper_write(a, 0x6000, 20);
    s->agnes.ppu.dot = 341;
    CHECK(!agnes_restore_state(a, s) && mapper_read(a, 0x6000) == 20);
    s->agnes.ppu.dot = 0;
    s->agnes.apu.dmc.dma = 5;
    CHECK(!agnes_restore_state(a, s));
    s->agnes.apu.dmc.dma = 0;
    s->agnes.ppu.addr_delay = 4;
    CHECK(!agnes_restore_state(a, s));
    s->agnes.ppu.addr_delay = 0;
    s->agnes.mapper.prg[0] = 0xffffffff;
    CHECK(agnes_restore_state(a, s) && mapper_read(a, 0x8000) == 5 && mapper_read(a, 0x6000) == 42);
    board(4, 4, 2, 1, 0);
    CHECK(!agnes_restore_state(a, s));
    free(s);
    puts("PASS snapshot validation/rebuild, SRAM and wrong image");
}

int main(void) {
    a = agnes_make();
    CHECK(a);
    mapping();
    mmc3();
    bus_edges();
    pixels();
    scroll_boundaries();
    sprites();
    sound();
    snapshot();
    agnes_destroy(a);
}
