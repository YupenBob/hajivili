# 第三方材料 · NOT FOR FABRICATION

- [agnes 0.2.0](https://github.com/kgabis/agnes/tree/0e4220b084c467e39c04805d955e78c463feadd0)，仅引入 agnes.c、agnes.h、LICENSE。MIT，Krzysztof Gabis，保留 2019 根许可和 2022 源文件声明。未引入示例、截图、录制或 ROM。首次提交保留原样，后续提交为 HOS 适配。
- [Noto Sans CJK SC Bold](https://github.com/notofonts/noto-cjk/tree/main/Sans)，2.004，© 2014–2021 Adobe，SIL OFL 1.1（[全文](OFL.txt)）。仅将子集栅格化到 ui/glyphs.inc，字形部分继续按 OFL 分发，未分发原字体。品牌标识遵循 [BRAND.md](../../docs/brand/BRAND.md)。
- ST7796S 扩展初始化寄存器序列参考 [TFT_eSPI](https://github.com/Bodmer/TFT_eSPI) 的 `TFT_Drivers/ST7796_Init.h`；上游为混合 MIT/BSD 许可（见其 `license.txt`）。本项目仅复现寄存器初始化序列，未引入其库代码或字体；所购屏幕 SKU 仍待验证。
- [SDL2](https://github.com/libsdl-org/SDL/tree/SDL2) 为外部动态依赖，zlib 许可。ESP-IDF 使用外部 SDK，遵循其各组件许可。仓库 MIT 不替代上述许可或授予商业游戏使用权。
