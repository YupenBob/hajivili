# Codex HOS R2「H1 Stream」执行单

- 新 Codex 会话；`gpt-6.3-astra` / xhigh；worktree `/home/ubuntu/hajivili-hos-r2`，分支 `hos/r2`
- 读 `docs/hos-r2-brief.md`、HOS R1 架构/源码、`hardware/gpio-map.json`、`docs/license.md`
- 直接实现，不止计划；优先闭环：PC 捕获/编码 → USB/Wi-Fi → ESP32 解码/SPI 全屏 → 掌机输入回 PC
- 不更改硬件；不假设 PSRAM/SD；480×320 全屏；不下载/提交商业游戏；不伪造 FPS/延迟/真机
- 保留可运行主机模拟/目标编译/真机未测三态；每阶段 commit、测试、日志
- 只提交 `hos/r2`；不 push main；额度不足保留 WIP
