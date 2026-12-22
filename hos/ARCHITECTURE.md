# HOS R1 架构与接口 · NOT FOR FABRICATION

本页数值来自同一分支的代码常量、编译配置和 [自检证据](../docs/runs/hos-r1.md)。时钟、极性和分区为可替换工程候选值。物理实测以 T72 记录为准，目前为 null。

## 运行时

`sources.cmake` 是共享源码清单。桌面与目标只有入口、调度、外设和存储实现不同。所有场景使用固定 480×320 RGB565 画布。单进程只持有一个模拟器实例。游戏逻辑只由 tick 推进，绘制函数可重复读取同一份状态。

| 层 | 责任与约定 |
|---|---|
| [hal](hal/hal.hpp) | `micros` 提供单调微秒。 `sample` 返回位图及 LX、LY、RX、RY 四个有符号轴，向右和向下为正。 `status` 输出就绪、游戏、错误状态。 |
| [输入](core/input.hpp) | 轴中心扣除后比较阈值。默认 30% 死区，可选 15%–60%，退出阈值再缩 2500 个输入单位。连续两次采样稳定才更新按位状态，锁存上升沿直到逻辑消费。方向长按第 16 步开始每 5 步重复。A/B 交换在消抖后执行。 |
| [场景](core/runtime.cpp) | 首页、设置、关于、存档、卡带库、游戏、暂停、结算和错误。错误保留返回场景。退出释放模拟器。开机回到首页，永不自动执行上次 ROM。 |
| [游戏](games/games.hpp) | 每个游戏独立状态与 step/draw。step 接收持续位、边沿和重复位，返回提示音参数。游戏随机数种子随存档保存。 |
| [画布](ui/canvas.cpp) | 每次只绘制当前 16 行，图元、字形与精灵按条带剪裁。 `acquire` 得到可写条带，`submit(x,y,w,p)` 传原始步长 480 的整条带指针，驱动只取指定跨度，`present` 完成本次提交。 |
| 声音 | `tone(hz,ms)` 为离散提示，桌面合成方波，有源蜂鸣器只能控制通断时长。 `pcm` 为 24 kHz、16 位有符号单声道，仅桌面播放。桌面限制队列积压，关闭声音仍推进模拟器时序。 |
| 存储 | `get/put` 以短键读写定长 blob，失败返回 false。 `rom(slot)` 返回有效至下次调用或关机的只读视图，加载失败返回空视图。路径和标签见 [使用说明](README.md)。 |

## 刷新与任务

- [主机](host/main.cpp) 默认按 60 Hz 逻辑步调度。落后时单轮最多追四步再展示，过载重设时基并记录丢失时间。SDL 窗口使用整数倍，合成完整 RGB565 画面以支持截图。整帧副本只在桌面和测试端存在。
- [目标](target/main/app.cpp) 的核 0 输入任务每次采样后休眠 4 ms，实际周期另含 I²C 和 ADC 时间。游戏任务在核 1 取边沿并按 16666/16667 µs 间隔推进。逻辑和显示任务订阅任务看门狗。核 0 的显示任务使用一对信号量独占一份待绘快照。PCF 采样优先级高于渲染。锁只覆盖输入合并和配置拷贝。
- 显示忙时继续更新游戏并丢弃中间显示请求。发布时仅复制状态，NES 额外复制 256×240 索引色，防止 DMA 与下一帧 PPU 争用。显示任务记录首次 DMA 完成时间、按键采样到 DMA 完成、窗口像素量、最小可用堆和栈余量。逻辑任务记录跳过的显示请求。日志将静止帧也计作展示，实测需区分真正有像素传输的帧。
- [局部刷新](core/render.cpp) 把 20 条带各分为 8 个 60×16 块。首帧全传，随后按行段哈希判变，每条带合并最左至最右变化块。ESP32 调用 ROM CRC32，主机使用 32 位滚动哈希。此法节省比较用的全屏副本，存在极低概率哈希碰撞，且两个远端小变化会包含中间未变像素。静止菜单在目标端可不提交。
- [屏幕](target/main/display.cpp) 使用 SPI3、双 DMA 缓冲及中断队列。每批包含 0x2A、0x2B、0x2C 和相应数据六个事务。预回调切换 DC，将变化区域原地收紧并转为大端。按队列顺序收回事务后才能复用该缓冲。用法依据 [ESP-IDF SPI Master](https://docs.espressif.com/projects/esp-idf/en/v5.4.2/esp32/api-reference/peripherals/spi_master.html)。40 MHz 候选频率下，全帧净数据需 480×320×16 / 40,000,000 = 61.44 ms，上限约 16.28 次/秒，命令、总线间隙和 CPU 成本另计。DMA 可重叠部分工作，滚屏时仍可能接近全量传输。
- [引脚生成](target/main/pins.py) 读取 hardware/gpio-map.json 并断言 P0–P7 与位图一致。PCF 读整字节，两路下压直接读 GPIO，四轴 ADC1 通道用 IDF 由 GPIO 解析。无实际地址且未启用扫描时禁用 PCF；`HOS_PCF_SCAN` 可扫描 PCF8574/PCF8574A 候选地址。`HOS_LCD_FULL_INIT` 可切换 ST7796S 扩展初始化，两者默认关闭。红、黄、绿分别指示错误、就绪、游戏。供电与线序等未确认项保持原基线。
- [硬件自检](target/main/selftest.cpp) 使用同一 Board 与 SPI/DMA 驱动，不进入 HOS 运行时；页面由 [selftest_view.cpp](ui/selftest_view.cpp) 生成，主机测试可复现布局。它用于到货后的屏幕、PCF、ADC、下压、LED 与蜂鸣器观测，不代表电气或真机验收；详见 [SELFTEST.md](SELFTEST.md)。

## NES

选择了 [agnes](https://github.com/kgabis/agnes/tree/0e4220b084c467e39c04805d955e78c463feadd0)。其 MIT 双文件 C 实现已有 CPU、PPU、快照和 NROM / MMC1 / UxROM / MMC3。也考察了 [cNES](https://github.com/caseif/cNES)，该项目分离 c6502，文档列出缺失 APU，且没有快照目标。两者都需要自行适配音频，agnes 便于拆分索引屏和快照。原始 MIT 声明与上游 LICENSE 一并保留。查看差异可执行 `git diff 04a5809 -- hos/third_party/agnes`。

- [适配层](nes/nes.cpp) 检查魔数、iNES 标志、PRG/CHR 容量与 mapper。文件或分区只读映射，模拟器不复制整份 ROM。HOS 在上游加入 mapper 3 的 CHR 切换、MMC1/MMC3 越界限制、四屏地址处理、左遮罩背景色、索引屏分配以及 APU 接口。
- 每次通过 CPU 指令周期推进 PPU 与 APU。按 [NESdev APU 寄存器](https://www.nesdev.org/wiki/APU_registers) 在 [apu.c](nes/apu.c) 近似合成两路脉冲、三角和噪声，含长度、线性计数器与包络。暂缺 DMC、脉冲扫频、精确帧 IRQ、非线性混音和 PAL 时序。目标保留模拟状态，有源蜂鸣器不承担 PCM。未支持的 CPU 指令会退出本局并显示提示。MMC3 IRQ 时序、不同卡带版本与实际速度待专项测试。
- 使用 64 色查表和整数最近邻。输出 (x,y) 取源 (⌊256x/480⌋, ⌊240y/320⌋)，重复行直接复制。所有源像素保留，显示填满且无裁切。横纵放大倍率分别为 1.875 和 1.333…，形状会变宽，像素重复数不均匀。原程序自身绘制的黑色仍属游戏内容。
- [诊断程序](tests/probe.hpp) 由本项目写入 6502 指令、向量和图块，在测试时生成。测试涵盖 ADC 运算、控制器锁存、垂直空白、调色板、CHR 切换、音频、异常指令退出和快照绑定。Mapper 0–4 冒烟只代表合成程序可启动。未运行或分发商业 ROM。

## 快照与恢复

[日志式存储](core/store.cpp) 对每个保存键轮换 a/b 两份记录。头含魔数、格式、长度、键、序号与 CRC32。下一次只覆盖较旧或无效副本。坏长度、错误校验和未知格式跳过。桌面先写同目录临时文件再重命名，目标使用独立 NVS 分区并 commit，初始化失败不自动擦除。保存失败保留当前游戏，允许返回。突然掉电可能丢失尚未落盘的一次操作。没有断电实测。

设置用键 9，原生单槽为 0–3，FC 各槽为 10–13。NES 存档保存 CPU、PPU、APU、RAM 与 mapper 状态，剔除画面和有效指针，恢复时重新绑定内存。读档先匹配 ROM 内容摘要，切换同槽文件前应另行保留旧档。CRC 仅用于损坏检查。存档是同版本同 ABI 的本地可信数据，布局变化须更新 Schema。

## 资源复现

`ui/glyphs.inc` 含 14、18、26 px 的 2 位覆盖率字形和 30×24 白色星核 H。源文件是 [星核 H SVG](../docs/brand/star-core-h.svg)，未重绘。更新 UI 文案后用 Ubuntu 22.04 的 fonts-noto-cjk、python3-pil 和 python3-cairosvg 执行 `/usr/bin/python3 hos/tools/glyphs.py`。本轮 TTC SHA-256 为 `faa5f3656a78b2e2d450d27fe8382c778bc2b6bb5ea29c986664a6a435056ceb`。字形继续适用 [OFL 1.1](third_party/OFL.txt)，品牌使用遵守 [BRAND.md](../docs/brand/BRAND.md)。
