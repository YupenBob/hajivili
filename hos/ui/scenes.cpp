#include "core/runtime.hpp"
namespace hos {
namespace {
constexpr const char *names[] = {"星核大冒险", "方块消除", "像素飞车", "贪吃蛇", "经典卡带"};
constexpr const char *hints[] = {"左右移动   A 跳跃   B 加速", "选中相连色块   A 消除   B 撤回",
                                 "左右转向   A 加速   B 减速", "方向转弯   按住 A 加速",
                                 "选择卡槽   载入本地文件"};
constexpr const char *tags[] = {"云海探险", "连色解谜", "落日竞速", "果园挑战", "FC / NES"};
constexpr Pixel accents[] = {mint, gold, red, rgb(0xbbe871), rgb(0xb8adff)};
constexpr Pixel soft = rgb(0xa4bbce);
void badge(Canvas &v, int id, int x, int y) {
    Pixel c = accents[id];
    switch (id) {
    case Star:
        hero(v, x, y + 18, 2, 1, 1);
        break;
    case Blocks:
        for (int i = 0; i < 4; i++)
            v.round(x - 16 + i % 2 * 17, y - 16 + i / 2 * 17, 15, 15, 3, accents[i]);
        break;
    case Race:
        carSprite(v, x, y + 13, 2, c);
        break;
    case Snake:
        v.round(x - 19, y - 9, 28, 21, 7, c);
        v.disc(x + 1, y - 3, 3, ink);
        v.box(x + 8, y + 4, 9, 2, red);
        v.disc(x + 15, y - 9, 4, red);
        break;
    case FC:
        v.round(x - 20, y - 13, 40, 26, 5, c);
        v.box(x - 16, y - 2, 12, 4, ink);
        v.box(x - 12, y - 6, 4, 12, ink);
        v.disc(x + 9, y + 3, 3, ink);
        v.disc(x + 15, y - 3, 3, ink);
        break;
    }
}
void home(Canvas &v, const View &s) {
    v.logo(23, 21);
    v.text(66, 17, "HOS", paper, 26);
    const char *tabs[] = {"存档", "设置", "关于"};
    for (int i = 0; i < 3; i++) {
        bool focus = s.focus == i + 1;
        if (focus)
            v.round(247 + i * 72, 16, 63, 35, 11, mint);
        v.text(260 + i * 72, 22, tabs[i], focus ? ink : soft);
    }
    int id = s.selection;
    auto c = accents[id];
    v.round(18, 65, 444, 149, 19, mix(slate, c, 1, 9));
    for (int i = 0; i < 18; i++) {
        int x = 266 + (i * 71) % 181, y = 78 + (i * 31) % 120;
        v.diamond(x, y, i % 3 + 1, mix(ink, c, 2, 3));
    }
    v.disc(364, 139, 60, mix(slate, c, 1, 3));
    v.disc(364, 139, 48, mix(slate, c, 1, 6));
    if (id == Star)
        hero(v, 367, 181, 5, 1, 1);
    else if (id == Race)
        carSprite(v, 363, 169, 4, c);
    else if (id == Blocks)
        for (int i = 0; i < 9; i++)
            v.round(328 + (i % 3) * 25, 103 + (i / 3) * 25, 22, 22, 4, accents[(i * 3 + i / 3) % 5]);
    else {
        badge(v, id, 364, 139);
        v.diamond(404, 119, 6, c);
        v.diamond(326, 163, 6, c);
    }
    v.text(37, 83, tags[id], c, 14);
    v.text(36, 108, names[id], paper, 26);
    v.text(37, 151, hints[id], paper, 14);
    v.text(37, 180, id == FC ? "A  选择卡带" : "A  开始游戏", c, 14);
    for (int i = 0; i < Count; i++) {
        int x = 18 + 91 * i;
        bool sel = id == i && !s.focus;
        v.round(x, 226, 80, 54, 12, sel ? c : slate);
        if (sel)
            v.round(x + 3, 229, 74, 48, 10, ink);
        badge(v, i, x + 40, 253);
    }
    v.text(22, 291, "左右选择    上下切换    摇杆下压暂停", soft, 14);
    v.text(375, 291, "X  存档", mint, 14);
}
void item(Canvas &v, int y, const char *text, const char *tail, bool on) {
    v.round(23, y, 434, 37, 9, on ? mint : slate);
    v.text(40, y + 7, text, on ? ink : paper);
    if (tail)
        v.text(330, y + 7, tail, on ? ink : soft);
}
} // namespace
void drawUI(Canvas &v, const View &s) {
    v.gradient(0, H, rgb(0x13233a), rgb(0x081320));
    if (s.scene == Home) {
        home(v, s);
        return;
    }
    const char *head[] = {"", "系统设置", "关于系统", "我的存档", "卡带库", "", "暂停游戏", "", "提示"};
    v.text(25, 18, s.scene == Finish ? (s.game.result == Won ? "挑战成功" : "本局结束") : head[s.scene],
           paper, 26);
    v.logo(420, 23);
    const char *foot = "A  确认       B  返回";
    switch (s.scene) {
    case Options: {
        const char *labels[] = {"游戏声音", "交换确认与返回键", "摇杆死区", "摇杆校准"};
        const char *values[] = {s.prefs.sound ? "开启" : "关闭", s.prefs.swap ? "已交换" : "默认",
                                nullptr, "松开后确认"};
        for (int i = 0; i < 4; i++)
            item(v, 72 + i * 48, labels[i], values[i], s.focus == i);
        auto c = s.focus == 2 ? ink : paper;
        v.number(330, 175, s.prefs.zone, c);
        v.text(357, 175, "%", c);
        foot = "左右调整    A  确认    B  返回";
        break;
    }
    case Saves:
        for (int i = 0; i < Count; i++)
            item(v, 60 + i * 43, names[i],
                 i == FC               ? "进入卡槽"
                 : s.saves & (1u << i) ? "继续"
                                       : "空",
                 s.focus == i);
        break;
    case Library: {
        const char *labels[] = {"01     超级马里奥兄弟", "02     超级马里奥兄弟 3", "03     坦克大战",
                                "04     冒险岛"};
        for (int i = 0; i < 4; i++)
            item(v, 64 + i * 44, labels[i], nullptr, s.focus == i);
        v.text(26, 246, "需自备合法文件    游戏内 Y 选择    X 开始", soft, 14);
        foot = "A  载入      X  继续存档      B  返回";
        break;
    }
    case Pause: {
        const char *labels[] = {"继续游戏", "保存进度", "重新开始", "退出到主页"};
        v.text(26, 57, names[s.game.title], mint);
        if (s.game.title != FC) {
            v.text(270, 57, "关卡", soft);
            v.number(318, 57, s.game.level + 1, paper);
            v.number(381, 57, s.game.score, gold);
        }
        for (int i = 0; i < 4; i++)
            item(v, 88 + i * 45, labels[i], nullptr, s.focus == i);
        break;
    }
    case Finish:
        v.text(26, 104, names[s.game.title], mint, 26);
        v.text(26, 164, "得分", soft);
        v.number(84, 158, s.game.score, gold, 26);
        hero(v, 352, 200, 6, 1, 1);
        foot = "A  再来一局       B  返回主页";
        break;
    case Error:
        v.text(25, 132, s.message, red);
        foot = "B  返回";
        break;
    case About:
        v.text(26, 76, "HajiVILI-H1    /    HOS  R1", mint, 26);
        v.text(26, 124, "哈基维利    HajiVILI_official", paper);
        v.text(26, 157, "Yulsoh & Jutzly    /    480 x 320", soft);
        v.text(26, 198, "NES   agnes  /  Krzysztof Gabis  /  MIT", soft, 14);
        v.text(26, 224, "Noto Sans CJK SC  /  SIL OFL 1.1", soft, 14);
        foot = "B  返回主页";
        break;
    default:
        break;
    }
    v.text(26, 286, s.toast ? s.message : foot, s.toast ? gold : soft);
}
} // namespace hos
