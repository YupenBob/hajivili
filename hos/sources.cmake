set(HOS_SOURCES
    upload/store.cpp upload/protocol.cpp
    core/render.cpp core/runtime.cpp core/store.cpp ui/canvas.cpp ui/scenes.cpp
    games/games.cpp games/adventure.cpp games/puzzle.cpp games/race.cpp games/snake.cpp
    nes/nes.cpp nes/cartridge.c nes/apu.c third_party/agnes/agnes.c)
list(TRANSFORM HOS_SOURCES PREPEND "${CMAKE_CURRENT_LIST_DIR}/")
