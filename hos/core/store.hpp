#pragma once
#include "hal/hal.hpp"
namespace hos {
uint32_t crc(const void*,size_t);
bool readSave(Hal&,int key,void*,size_t);
bool writeSave(Hal&,int key,const void*,size_t);
}
