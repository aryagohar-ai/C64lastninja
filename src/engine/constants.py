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

# Weapon definitions, modelled on how each weapon is handled in practice.
#   damage    per hit           cooldown  seconds between swings
#   range     grid tiles         honor_bonus  Bushido honor for a killing blow
#   lethal    katana/tanto/naginata cut to death: costs honor against unarmed foes
#   bleed     (chance, dps, secs)  stagger  seconds a blunt hit staggers the target
#   pull      tiles dragged toward the wielder (kusarigama chain)
#   riposte   a parry opens a double-damage counter-strike
WEAPONS = {
    "unarmed": {
        "name": "Tegatana", "damage": 12, "range": 1.2, "cooldown": 0.25,
        "honor_bonus": 6, "lethal": False, "color": C64_LIGHT_GRAY,
        "bleed": None, "stagger": 0.15, "pull": 0.0, "riposte": False,
    },
    "tanto": {
        "name": "Tanto", "damage": 18, "range": 1.3, "cooldown": 0.20,
        "honor_bonus": 3, "lethal": True, "color": C64_LIGHT_GRAY,
        "bleed": (0.5, 3.0, 2.5), "stagger": 0.0, "pull": 0.0, "riposte": False,
    },
    "kusarigama": {
        "name": "Kusarigama", "damage": 22, "range": 2.2, "cooldown": 0.45,
        "honor_bonus": 4, "lethal": False, "color": C64_GRAY,
        "bleed": None, "stagger": 0.2, "pull": 0.9, "riposte": False,
    },
    "nunchaku": {
        "name": "Nunchaku", "damage": 20, "range": 1.4, "cooldown": 0.22,
        "honor_bonus": 4, "lethal": False, "color": C64_ORANGE,
        "bleed": None, "stagger": 0.25, "pull": 0.0, "riposte": False,
    },
    "bo_staff": {
        "name": "Bo Staff", "damage": 24, "range": 2.2, "cooldown": 0.32,
        "honor_bonus": 4, "lethal": False, "color": C64_BROWN,
        "bleed": None, "stagger": 0.35, "pull": 0.0, "riposte": False,
    },
    "katana": {
        "name": "Katana", "damage": 42, "range": 1.7, "cooldown": 0.40,
        "honor_bonus": 2, "lethal": True, "color": C64_CYAN,
        "bleed": (0.35, 4.0, 3.0), "stagger": 0.0, "pull": 0.0, "riposte": True,
    },
    "naginata": {
        "name": "Naginata", "damage": 38, "range": 2.6, "cooldown": 0.50,
        "honor_bonus": 3, "lethal": True, "color": C64_LIGHT_GRAY,
        "bleed": (0.3, 3.0, 2.0), "stagger": 0.0, "pull": 0.0, "riposte": False,
    },
}

# Difficulty levels (M4). Chosen on the title screen with keys 1-4.
DIFFICULTY = {
    "novice":  {"name": "Novice",  "parry_window": 0.40, "dmg_mult": 0.6, "windup_mult": 0.8, "autoplay": True},
    "ronin":   {"name": "Ronin",   "parry_window": 0.30, "dmg_mult": 1.0, "windup_mult": 1.0, "autoplay": True},
    "shinobi": {"name": "Shinobi", "parry_window": 0.22, "dmg_mult": 1.3, "windup_mult": 1.0, "autoplay": False},
    "shogun":  {"name": "Shogun",  "parry_window": 0.16, "dmg_mult": 1.6, "windup_mult": 0.8, "autoplay": False},
}

# Direction vectors in grid space (col, row)
# 8-way: N, NE, E, SE, S, SW, W, NW
DIRS_ISO = ["NE", "NW", "SE", "SW"]
