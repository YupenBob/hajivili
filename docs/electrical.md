# 电气架构（逻辑设计，不是已验证接线图）

M01 经典 ESP32-WROOM-32 类30P，芯片修订及Flash待查；典型双核 LX6 240MHz、520KB SRAM、4MB Flash（典型，实物未确认），无已知 PSRAM；M02 扩展底板仅引出 G/V/S，非新增GPIO。实际丝印见照片索引。
- 30 物理引脚含 25 GPIO；扣除露出的启动相关 2/5/12/15 和下载串口1/3，优先19（含四个仅输入ADC1引脚）。GPIO0未在该排针引出。GPIO34/35/36/39 仅输入且无内部上下拉。
- 完整功能直连：8按钮＋4模拟轴＋2下压＋3灯＋1蜂鸣器＋5显示=23。PCF负责8按钮，I²C占2，总17，普通引脚余2。无需放弃下压等功能。GPIO映射见 JSON，属于候选逻辑分配。
- PCF8574 为准双向端口，不能当普通推挽GPIO。输入读取需保持相应输出锁存为高；一次读取八位，支持组合键；按键极性、实际3.3V供电兼容性、输出类型及上拉需在审核后验证。地址按到货拨码和芯片型号扫描，不能假定板上标记；100kHz I²C 标准速率，轮询延迟需实测。INT不作为必需。
- 摇杆丝印 +5V 不代表 ESP32 可接受5V模拟输出，审核方核实电压与信号兼容；按钮模块 VCC/OUT/GND 也须核实。扩展板电源跳线不代表电平转换。
- ST7796S 四线SPI逻辑需要 SCK、MOSI、CS、DC、RST 五路；实际丝印、顺序、背光及供电能力等待商家。SD/MISO/触摸及独立背光控制非基础需求，不擅自增加。TFT_eSPI候选，屏幕与驱动需实测。
- 红黄绿模块 G/Y/R/GND 丝印、蜂鸣器 TMB12A05 标记；具体驱动电流、极性及是否需要缓冲由审核方核验，不默认直驱。
- 电池盒只用于 CAD 空间候选；DC插头匹配不证明供电安全。扩展板 DC6.5–16V 为照片丝印，不证明可充电。内置供电方案由加工负责人负责批准；不自行改造或充电。开发使用审核方认可的成品USB电源。电源开关、热量、续航和电源容量待定。
- 参考：Espressif https://www.espressif.com/sites/default/files/documentation/esp32-wroom-32_datasheet_en.pdf ；TI https://www.ti.com/product/PCF8574 ；NXP https://www.nxp.com/part/PCF8574AT ；同外廓显示模组参考 https://www.lcdwiki.com/zh/4.0inch_SPI_Module_ST7796 （不等同所购SKU）。
