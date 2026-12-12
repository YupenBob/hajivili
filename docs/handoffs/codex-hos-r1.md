# Codex HOS R1 执行单（`gpt-6.3-astra` / xhigh，新会话）

> 全新 Codex 软件会话；不接 Astra 美学/硬件 R3 会话。只提交 `hos/r1`，不 push main。

- 角色：HOS 软件工程
- 渠道：Codex CLI
- 模型/档位：`gpt-6.3-astra` / `xhigh`
- worktree/branch：`/home/ubuntu/hajivili-hos-r1` / `hos/r1`
- 基线：main 最新（R2.2.2 + MIT；R3 不合并）
- 任务书：`docs/hos-r1-brief.md`
- 输入：`hardware/gpio-map.json`、`hardware/components.json`、`hardware/constraints.json`、`docs/firmware.md`、`docs/requirements.md`、`docs/license.md`、R2.2.2 品牌/设计文档
- 状态：**直接实现，不止计划**

## 目标

构建完整 HOS：ESP-IDF/FreeRTOS/C/C++、480×320 ST7796S、PCF8574 八键、双摇杆、蜂鸣器/灯、中文 UI、SDL2 桌面仿真、NES 核心适配、4 个原生游戏（星核大冒险/方块消除/像素飞车/贪吃蛇）。全屏无黑边/无缩小/无常驻状态栏。

## 必须

1. 先建立可编译、可运行的 SDL2 主机仿真与统一 480×320 渲染；中文 UI；全屏。
2. HAL/输入/存档/设置/音频/场景/暂停退出；键盘与手柄映射。
3. NES 核心：研究并择优复用开源核心；核对许可证；商业 ROM 不随仓库；桌面从用户文件加载；目标端存储抽象，不假设 SD/PSRAM。至少用合法测试 ROM 跑通。
4. 四个原生游戏完整可玩、独立美术；不是占位空壳。
5. ESP-IDF 目标工程/CMake/sdkconfig/分区/引脚；SPI DMA/分块/局部刷新/双核任务；如实记录是否完成目标编译。
6. 测试与基准：单元、渲染、输入、存档、模拟器基础、游戏冒烟/可玩路径；内存/帧率/输入延迟/启动。
7. 文档：架构、HAL API、构建、运行、ROM/存档路径、许可证、已知限制、主机/目标/真机状态。

## 边界

- 不更换硬件；不添加 PSRAM/SD；不伪造目标编译/真机/帧率。
- 480×320 全屏；NES 缩放/裁切策略必须记录；不得黑边。
- 商业 ROM/Mario ROM 不入库；只允许用户本地提供。开源核心保留原许可；不与 MIT 冲突地重新许可。
- 不修改硬件 R3 分支；不 push main。
- 若 ESPN-IDF/SDL2 环境缺失，代码/构建文件照交，明确未验证，不写“通过”。
- 先实现 P0/P1 可玩闭环，再扩展；每阶段 commit；额度不足保留 WIP。

## 运行

- 新 Codex 会话；核验实际 model ID、xhigh、cwd/branch；日志写 `docs/runs/`。
- 充分使用 token/计算；多轮实现/测试/审计。
- 交付来自 `hos/r1` commit；lead 独立验收后合并。
- 所有输出标注 `NOT FOR FABRICATION` / software-only。
