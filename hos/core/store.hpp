#pragma once
#include "hal/hal.hpp"
namespace hos {
// 回调原地填写 / 读取快照，避免同时持有两个 NES 状态缓冲区。
using SaveCodec = bool (*)(uint8_t *payload, bool writing);
bool transferSave(Hal &, int, size_t, bool, SaveCodec);
uint32_t crc(const void *, size_t);
bool readSave(Hal &, int key, void *, size_t);
bool writeSave(Hal &, int key, const void *, size_t);
} // namespace hos
