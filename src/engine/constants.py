"""Game constants, C64-inspired palette, weapon stats, and configuration."""

SCREEN_WIDTH = 1024
SCREEN_HEIGHT = 640
FPS = 60

# Isometric grid dimensions (true 2:1 projection)
TILE_W = 64
TILE_H = 32
GRID_COLS = 12
GRID_ROWS = 12

# Playable viewport (leaving room for C64-style HUD at bottom)
HUD_HEIGHT = 112
VIEW_HEIGHT = SCREEN_HEIGHT - HUD_HEIGHT
ISO_ORIGIN_X = SCREEN_WIDTH // 2
ISO_ORIGIN_Y = 96

# C64-inspired + modernized HD retro palette
C64_BLACK = (12, 12, 16)
C64_WHITE = (240, 240, 245)
C64_RED = (168, 48, 52)
C64_CYAN = (104, 200, 208)
C64_PURPLE = (148, 68, 168)
C64_GREEN = (76, 164, 84)
C64_BLUE = (52, 56, 152)
C64_YELLOW = (232, 220, 108)
C64_ORANGE = (196, 108, 52)
C64_BROWN = (104, 68, 36)
C64_LIGHT_RED = (224, 108, 104)
C64_DARK_GRAY = (48, 48, 56)
C64_GRAY = (112, 112, 124)
C64_LIGHT_GREEN = (148, 224, 140)
C64_LIGHT_BLUE = (112, 124, 224)
C64_LIGHT_GRAY = (176, 176, 188)
GOLD = (255, 208, 64)

# Weapon definitions: name, damage, range (in grid units), cooldown (sec), speed_mult, honor_lethal
WEAPONS = {
    "unarmed": {
        "name": "Unarmed",
        "damage": 20,
        "range": 1.35,
        "cooldown": 0.22,
        "honor_bonus": 6,
        "lethal": False,
        "color": C64_LIGHT_GRAY,
    },
    "nunchaku": {
        "name": "Nunchaku",
        "damage": 28,
        "range": 1.55,
        "cooldown": 0.18,
        "honor_bonus": 4,
        "lethal": False,
        "color": C64_ORANGE,
    },
    "bo_staff": {
        "name": "Bo Staff",
        "damage": 34,
        "range": 2.10,
        "cooldown": 0.28,
        "honor_bonus": 4,
        "lethal": False,
        "color": C64_BROWN,
    },
    "katana": {
        "name": "Katana",
        "damage": 50,
        "range": 1.80,
        "cooldown": 0.26,
        "honor_bonus": 2,
        "lethal": True,
        "color": C64_CYAN,
    },
}

# Direction vectors in grid space (col, row)
# 8-way: N, NE, E, SE, S, SW, W, NW
DIRS_ISO = ["NE", "NW", "SE", "SW"]
