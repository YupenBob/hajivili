# HOS R1 与 FC 兼容 R1 架构及接口 · NOT FOR FABRICATION

本页数值来自同一分支的代码常量、编译配置和 [HOS R1 自检](../docs/runs/hos-r1.md)及 [FC 兼容 R1 自检](../docs/runs/fc-r1.md)。时钟、极性和分区为可替换工程候选值。物理实测以 T72 记录为准，目前为 null。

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
| 存储 | `get/put` 以短键读写定长 blob，失败返回 false。 `rom(slot)` 返回有效至下次调用或关机的只读视图，加载失败返回空视图，invalid 标志区分缺失与已发现的格式或读入错误。路径和标签见 [使用说明](README.md)。 |

## 刷新与任务

- [主机](host/main.cpp) 默认按 60 Hz 逻辑步调度。落后时单轮最多追四步再展示，过载重设时基并记录丢失时间。SDL 窗口使用整数倍，合成完整 RGB565 画面以支持截图。整帧副本只在桌面和测试端存在。
- [目标](target/main/app.cpp) 的核 0 输入任务每次采样后休眠 4 ms，实际周期另含 I²C 和 ADC 时间。游戏任务在核 1 取边沿并按 16666/16667 µs 间隔推进。逻辑和显示任务订阅任务看门狗。核 0 的显示任务使用一对信号量独占一份待绘快照。PCF 采样优先级高于渲染。锁只覆盖输入合并和配置拷贝。
- 显示忙时继续更新游戏并丢弃中间显示请求。发布时仅复制状态，NES 额外复制 256×240 索引色，防止 DMA 与下一帧 PPU 争用。显示任务记录首次 DMA 完成时间、按键采样到 DMA 完成、窗口像素量、最小可用堆和栈余量。逻辑任务记录跳过的显示请求。每 120 次展示记录实际有像素传输的次数，每 600 步另计 FC 步数、计算时间与未发布快照数。显示尚忙时，运行时可跳过本步 NES 像素写入，保留精灵零命中、访存、中断、输入和 APU 推进。未生成图像的逻辑步不发布旧图。
- [局部刷新](core/render.cpp) 把 20 条带各分为 8 个 60×16 块。首帧及 NES 与其他场景间切换时全传。NES 直接在源 32×12 索引块判变，找到连续变化区才取 DMA 缓冲并转换这些像素。其他场景在 RGB565 条带内合并最左至最右变化块。ESP32 调用 ROM CRC32，主机使用 32 位滚动哈希。此法节省比较用的全屏副本，存在极低概率哈希碰撞，可用主机独立逐像素对照复验。静止菜单在目标端可不提交。
- [屏幕](target/main/display.cpp) 使用 SPI3、双 DMA 缓冲及中断队列。每批包含 0x2A、0x2B、0x2C 和相应数据六个事务。预回调切换 DC，[将变化区域原地收紧并转为大端](hal/spi_stripe.hpp)，每次处理两个像素。按队列顺序收回事务后才能复用该缓冲。用法依据 [ESP-IDF SPI Master](https://docs.espressif.com/projects/esp-idf/en/v5.4.2/esp32/api-reference/peripherals/spi_master.html)。40 MHz 候选频率下，全帧净数据需 480×320×16 / 40,000,000 = 61.44 ms，上限约 16.28 次/秒，命令、总线间隙和 CPU 成本另计。DMA 可重叠部分工作，滚屏时仍可能接近全量传输。
- [引脚生成](target/main/pins.py) 读取 hardware/gpio-map.json 并断言 P0–P7 与位图一致。PCF 读整字节，两路下压直接读 GPIO，四轴 ADC1 通道用 IDF 由 GPIO 解析。无实际地址时禁用 PCF。红、黄、绿分别指示错误、就绪、游戏。供电与线序等未确认项保持原基线。

## NES

选择了 [agnes](https://github.com/kgabis/agnes/tree/0e4220b084c467e39c04805d955e78c463feadd0)。其 MIT 双文件 C 实现已有 CPU、PPU、快照和 NROM / MMC1 / UxROM / MMC3。也考察了 [cNES](https://github.com/caseif/cNES)，该项目分离 c6502，文档列出缺失 APU，且没有快照目标。两者都需要自行适配音频，agnes 便于拆分索引屏和快照。原始 MIT 声明与上游 LICENSE 一并保留。查看差异可执行 `git diff 04a5809 -- hos/third_party/agnes`。

### 卡带和映射

[完整映像校验](nes/cartridge.c)由桌面、分区入口与底层 agnes 共用。主机先读 16 B 头，文件长度须精确匹配声明值，文件上限 4 MiB。板端只映射声明范围，允许分区尾部有填充。分区没有外部可信摘要，单凭头无法检测全部损坏或未写完的正文。卡带只读，整个会话保持原地址有效。启动日志给出 mapper、子型号、容量单位及内容 CRC32。校验依据 [NES 2.0 头格式](https://www.nesdev.org/wiki/NES_2.0)。

- 接受常规 NTSC iNES 和 NES 2.0 的线性小容量子集。PRG 以 16 KiB 计，CHR 以 8 KiB 计，非零页数限 2 的幂。拒绝扩展主机、PAL、非零扩展容量字节、指数编码、额外 ROM、非标准输入扩展和旧式污染头。支持 512 B trainer，要求有 PRG RAM，初始化到 $7000–$71FF。
- iNES 中 mapper 1/4、显式 RAM、电池或 trainer 提供 8 KiB PRG RAM，未配 CHR ROM 时使用 8 KiB CHR RAM。NES 2.0 只接收明确声明的 8 KiB CHR RAM 或 CHR ROM，PRG RAM 为无、8 KiB 易失或 8 KiB 电池型，电池位需一致。SRAM 跟随手动快照，本轮不提供独立电池文件自动写回。
- [串口接收抽象](nes/stream.hpp) 接受外层帧长、容量、CRC32、短读回调和暂存写回调。512 B 分块，校验正文后最后写头。调用方须提供未发布的暂存区并仅在成功时发布。测试使用内存接收端，未接入 UART 驱动或开放 Flash 修改。目标仍用 [只读分区](target/main/board.cpp)，无 SD 或 PSRAM 依赖。

[映射器实现](third_party/agnes/agnes.c)将寄存器预解码为四个 8 KiB PRG 窗口和八个 1 KiB CHR 窗口。写寄存器时按容量屏蔽地址线，读数据时不做除法。

| mapper | 当前边界及选择 |
|---|---|
| 0 NROM | 16 KiB 镜像或 32 KiB 固定 PRG，最多 8 KiB CHR ROM，写 ROM 无效。 |
| 1 MMC1 | [串行五位、复位、连续写规则](https://www.nesdev.org/wiki/INES_Mapper_001)，PRG 16/32 KiB，CHR 4/8 KiB，两种单屏及横纵镜像，PRG bit 4 控制 RAM。上限 256/128 KiB，不含大容量扩展板。 |
| 2 UxROM | 下半区可换，最后 16 KiB 固定，最大 256 KiB PRG，只接收 CHR RAM。 |
| 3 CNROM | 16/32 KiB 固定 PRG，独立 8 KiB CHR 选择，最多四页，固定镜像。按 [CNROM](https://www.nesdev.org/wiki/CNROM) 和 [子型号规则](https://www.nesdev.org/wiki/Submapper)，2/3 号 mapper 的 iNES 和子型号 0、2 采用写值与所写地址当前 PRG 字节按位与，子型号 1 直通。 |
| 4 MMC3 | 最大 512/256 KiB，R0/R1 双页对齐，R2–R5 单页，R6/R7 与末两页组装 PRG，分别支持模式反转。$A000 切横纵镜像，四屏锁定。$A001 控制 SRAM 使能与写保护。按 [MMC3](https://www.nesdev.org/wiki/MMC3) 常见 B/C 行为实现，不含 MMC6、早期 IRQ 变种和混用 CHR ROM/RAM。 |

### 时序与音频

- CPU 以指令为单位，主要 I/O 在指令末周期前同步。PPU 每 CPU 周期推进三点。MMC3 监听背景、精灵、空精灵槽和 CPU 经 PPU 发出的地址，A12 低电平跨至少三个模拟 CPU 时钟后才采上升沿。$C001 请求下次有效沿重装，$C000 设置锁存，$E001 使能，$E000 禁止并清除。请求保持到应答，NMI 优先，CPU 屏蔽期间不丢失。该模型未逐半周期还原 M2 相位、尾部空取和所有竞争窗口。
- PPU 按 [精灵求值](https://www.nesdev.org/wiki/PPU_sprite_evaluation) 每两点处理一个 OAM 字节，保留前八个精灵和溢出斜向检查。257–320 点读取下一行图案，8×16 的表由图块低位决定。缓存行记录优先级与零号身份，命中要求非透明重叠并遵守左右边界规则。按 [滚动寄存器](https://www.nesdev.org/wiki/PPU_scrolling) 和 [PPU 状态](https://www.nesdev.org/wiki/PPU_registers) 处理 XY 回卷、预渲染重装、强制空白、调色板镜像、灰度、读缓冲、奇帧短一点、垂直空白和 NMI 使能边沿。尚未实现色彩强调、渲染时 OAM 损坏及所有精确到点的竞态。
- [APU](nes/apu.c) 按 1,789,773 Hz 整数 NTSC 时基推进双脉冲、[扫频](https://www.nesdev.org/wiki/APU_Sweep)、三角线性计数、噪声移位、长度和包络。实现 [四步与五步定序](https://www.nesdev.org/wiki/APU_Status)、帧 IRQ 和状态读取清除。[DMC](https://www.nesdev.org/wiki/APU_DMC) 经当前 PRG 窗口读取，含地址回绕、循环、IRQ、直接 DAC 和增量解码。DMA 固定增加四个 CPU 周期，未精确模拟与 OAM DMA 和手柄读取竞争。按 [非线性混音近似](https://www.nesdev.org/wiki/APU_Mixer) 以整数计算并去除直流，24 kHz 单声道点采样，可能混叠。ESP32 有源蜂鸣器不播放 NES PCM。
- 未支持的 CPU 指令仍终止本局并返回错误界面。测试覆盖范围及未验证项见 [FC R1 矩阵](../docs/runs/fc-r1.md)。
- 使用 64 色查表和整数最近邻。输出 (x,y) 取源 (⌊256x/480⌋, ⌊240y/320⌋)，重复行直接复制。所有源像素保留，显示填满且无裁切。横纵放大倍率分别为 1.875 和 1.333…，形状会变宽，像素重复数不均匀。原程序自身绘制的黑色仍属游戏内容。
- [诊断程序](tests/probe.hpp) 由本项目写入 6502 指令、向量和图块，在测试时生成。测试涵盖 ADC 运算、控制器锁存、垂直空白、调色板、CHR 切换、音频、异常指令退出和快照绑定。另有[四个原创探针](tests/fc_roms.hpp)、[总线测试](tests/fc_bus.c)和[主机逐帧对照](tests/fc.cpp)。未运行或分发商业 ROM。

## 快照与恢复

[日志式存储](core/store.cpp) 对每个保存键轮换 a/b 两份记录。头含魔数、格式、长度、键、序号与 CRC32。下一次只覆盖较旧或无效副本。坏长度、错误校验和未知格式跳过。桌面先写同目录临时文件再重命名，目标使用独立 NVS 分区并 commit，初始化失败不自动擦除。保存失败保留当前游戏，允许返回。突然掉电可能丢失尚未落盘的一次操作。没有断电实测。

设置用键 9，原生单槽为 0–3，FC 各槽为 10–13。NES 存档保存 CPU、PPU、APU、RAM 与 mapper 状态，剔除画面和有效指针，恢复时重新绑定内存、重算 bank 偏移、清空待取 PCM，下一帧重绘。FC R1 的 HFC2 版本标识与 HOS R1 快照不兼容，不影响原生游戏与设置。最新副本的格式或 ROM 不匹配时继续核对另一个副本。读档先匹配 ROM 内容摘要，切换同槽文件前应另行保留旧档。CRC 仅用于损坏检查。存档是同版本同 ABI 的本地可信数据，布局变化须更新 Schema。

## 资源复现

`ui/glyphs.inc` 含 14、18、26 px 的 2 位覆盖率字形和 30×24 白色星核 H。源文件是 [星核 H SVG](../docs/brand/star-core-h.svg)，未重绘。更新 UI 文案后用 Ubuntu 22.04 的 fonts-noto-cjk、python3-pil 和 python3-cairosvg 执行 `/usr/bin/python3 hos/tools/glyphs.py`。本轮 TTC SHA-256 为 `faa5f3656a78b2e2d450d27fe8382c778bc2b6bb5ea29c986664a6a435056ceb`。字形继续适用 [OFL 1.1](third_party/OFL.txt)，品牌使用遵守 [BRAND.md](../docs/brand/BRAND.md)。
