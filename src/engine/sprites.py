"""Procedural Edo-era 2.5D pixel-art generator (zero external assets).

Everything is drawn with pygame primitives at start-up and cached:
  * tiles      - isometric floor diamonds (stone, tatami, raked gravel, water...)
  * props      - kawara-roofed houses, palaces, shoji, torii with wood grain,
                 cherry trees, ishidoro stone lanterns, braziers (animated), gates
  * items      - collectibles and weapons
  * figures    - 8 facings x {walk x4, attack x3, jump x1} per character type
"""

import math
import random

import pygame

from src.engine.constants import (
    TILE_W, TILE_H,
    C64_BLACK, C64_WHITE, C64_RED, C64_CYAN, C64_PURPLE, C64_GREEN,
    C64_BROWN, C64_DARK_GRAY, C64_GRAY, C64_LIGHT_GRAY, GOLD, C64_YELLOW,
)

# 8 screen-space facings, index = angle / 45deg measured clockwise from east
# (screen y points down, so index 2 "S" faces the camera).
FACINGS8 = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]

OUTLINE = (10, 10, 14, 255)
PAPER = (236, 226, 196)
WOOD_DARK = (78, 46, 24)
WOOD_MID = (124, 82, 44)
WOOD_LIGHT = (168, 118, 66)
KAWARA = (52, 56, 66)
KAWARA_LIGHT = (84, 90, 104)
STONE_DARK = (70, 72, 82)
STONE_MID = (110, 112, 124)
STONE_LIGHT = (150, 152, 162)
SAKURA = (244, 176, 196)
SAKURA_DEEP = (214, 128, 160)
SAKURA_LIGHT = (255, 226, 236)
MOSS = (64, 112, 60)
IRON = (58, 58, 66)


def _iso_diamond(cx: int, cy: int, w: int = TILE_W, h: int = TILE_H) -> list[tuple[int, int]]:
    return [(cx, cy), (cx + w // 2, cy + h // 2), (cx, cy + h), (cx - w // 2, cy + h // 2)]


def _outlined(surf: pygame.Surface, col=OUTLINE) -> pygame.Surface:
    """Return a copy of surf padded by 1px with a 1px dark outline (sprite readability)."""
    w, h = surf.get_size()
    mask = pygame.mask.from_surface(surf)
    edge = mask.to_surface(setcolor=col, unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
        out.blit(edge, (dx, dy))
    out.blit(surf, (1, 1))
    return out


def _curve_y(t: float, base: float, lift: float) -> float:
    """Eave curve: 0 at the centre, rising towards both ends (Japanese upturn)."""
    return base - lift * (2 * t - 1) ** 2


class SpriteBank:
    """Generates and caches all procedural pixel-art surfaces."""

    def __init__(self):
        self.tiles: dict[str, list[pygame.Surface]] = {}
        self.props: dict[str, pygame.Surface | list[pygame.Surface]] = {}
        self.items: dict[str, pygame.Surface] = {}
        self.figs: dict[str, dict[str, dict[str, list[pygame.Surface]]]] = {}
        self.glow_surf: pygame.Surface = self._make_glow_surface(64, (255, 165, 65))
        self._build_tiles()
        self._build_props()
        self._build_items()
        self._build_characters()

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _make_glow_surface(radius: int, color: tuple[int, int, int]) -> pygame.Surface:
        surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for r in range(radius, 0, -3):
            alpha = int(10 * (1.0 - r / radius) ** 2.0)
            pygame.draw.circle(surf, (*color, alpha), (radius, radius), r)
        return surf

    def _make_base_tile(self, top_col, left_col, right_col, thickness=10, detail_fn=None) -> pygame.Surface:
        surf = pygame.Surface((TILE_W + 2, TILE_H + thickness + 2), pygame.SRCALPHA)
        cx, cy = TILE_W // 2 + 1, 1
        pts = _iso_diamond(cx, cy)
        left_face = [pts[3], pts[2], (pts[2][0], pts[2][1] + thickness), (pts[3][0], pts[3][1] + thickness)]
        right_face = [pts[2], pts[1], (pts[1][0], pts[1][1] + thickness), (pts[2][0], pts[2][1] + thickness)]
        pygame.draw.polygon(surf, left_col, left_face)
        pygame.draw.polygon(surf, right_col, right_face)
        pygame.draw.polygon(surf, top_col, pts)
        pygame.draw.polygon(surf, (0, 0, 0, 70), pts, 1)
        if detail_fn:
            detail_fn(surf, cx, cy)
        return surf

    # -------------------------------------------------------------------- tiles
    def _build_tiles(self):
        rng = random.Random(42)

        def cobble_detail(s, cx, cy):
            for _ in range(10):
                ox, oy = rng.randint(-14, 14), rng.randint(6, TILE_H - 6)
                pygame.draw.ellipse(s, (98, 102, 112) if rng.random() < 0.6 else (70, 120, 76), (cx + ox, cy + oy, 5, 3))

        def sand_detail(s, cx, cy):
            for _ in range(9):
                ox, oy = rng.randint(-14, 14), rng.randint(6, TILE_H - 6)
                pygame.draw.rect(s, (214, 192, 128), (cx + ox, cy + oy, 3, 1))
            pygame.draw.line(s, (176, 150, 92), (cx - 10, cy + 16), (cx + 10, cy + 14), 1)

        def grass_detail(s, cx, cy):
            for _ in range(14):
                ox, oy = rng.randint(-14, 14), rng.randint(6, TILE_H - 6)
                pygame.draw.line(s, (96, 170, 92), (cx + ox, cy + oy), (cx + ox + 1, cy + oy - 3), 1)

        def bridge_detail(s, cx, cy):
            for i in range(-3, 4):
                pygame.draw.line(s, (78, 48, 24), (cx - 14 + i * 2, cy + 12 + i), (cx + 14 + i * 2, cy + 20 + i), 2)
                pygame.draw.line(s, (150, 104, 56), (cx - 14 + i * 2, cy + 11 + i), (cx + 14 + i * 2, cy + 19 + i), 1)

        def dojo_detail(s, cx, cy):
            # Tatami mat seams
            pygame.draw.polygon(s, (150, 132, 88), _iso_diamond(cx, cy + 4, TILE_W - 16, TILE_H - 8), 1)
            pygame.draw.line(s, (150, 132, 88), (cx - 16, cy + 16), (cx + 16, cy + 16), 1)

        def gravel_detail(s, cx, cy):
            # Raked zen-garden lines
            for i in range(-2, 3):
                pygame.draw.line(s, (206, 200, 184), (cx - 18, cy + 16 + i * 3), (cx + 18, cy + 16 + i * 3), 1)
            for _ in range(6):
                ox, oy = rng.randint(-14, 14), rng.randint(6, TILE_H - 6)
                pygame.draw.rect(s, (120, 116, 110), (cx + ox, cy + oy, 2, 2))

        def trap_detail(s, cx, cy):
            pygame.draw.polygon(s, (170, 50, 50), _iso_diamond(cx, cy + 6, TILE_W - 24, TILE_H - 12), 1)
            pygame.draw.line(s, (190, 70, 60), (cx - 6, cy + 10), (cx + 6, cy + 22), 1)
            pygame.draw.line(s, (190, 70, 60), (cx + 6, cy + 10), (cx - 6, cy + 22), 1)

        self.tiles["cobble"] = [self._make_base_tile((86, 90, 98), (54, 56, 64), (42, 44, 52), 10, cobble_detail)]
        self.tiles["sand"] = [self._make_base_tile((194, 170, 104), (144, 124, 72), (120, 102, 58), 10, sand_detail)]
        self.tiles["grass"] = [self._make_base_tile((72, 142, 76), (48, 98, 52), (38, 78, 42), 10, grass_detail)]
        self.tiles["bridge"] = [self._make_base_tile((132, 86, 44), (92, 58, 28), (74, 46, 22), 8, bridge_detail)]
        self.tiles["stone"] = [self._make_base_tile((116, 118, 128), (78, 80, 90), (60, 62, 72), 12, cobble_detail)]
        self.tiles["dojo"] = [self._make_base_tile((184, 166, 118), (128, 112, 74), (104, 90, 58), 10, dojo_detail)]
        self.tiles["tatami"] = [self._make_base_tile((170, 160, 96), (122, 114, 70), (104, 98, 60), 10, dojo_detail)]
        self.tiles["gravel"] = [self._make_base_tile((208, 202, 186), (160, 154, 140), (140, 134, 122), 10, gravel_detail)]
        self.tiles["wood_floor"] = [self._make_base_tile((140, 92, 50), (98, 62, 32), (84, 52, 28), 10, bridge_detail)]
        self.tiles["trap"] = [self._make_base_tile((98, 84, 88), (64, 54, 58), (50, 42, 46), 10, trap_detail)]

        def cave_detail(s, cx, cy):
            for _ in range(8):
                ox, oy = rng.randint(-14, 14), rng.randint(6, TILE_H - 6)
                pygame.draw.line(s, (40, 38, 46), (cx + ox, cy + oy), (cx + ox + 3, cy + oy + 1), 1)

        def gorge_detail(s, cx, cy):
            for k in range(3):
                pygame.draw.line(s, (60, 90, 130), (cx - 14 + k * 4, cy + 10 + k * 4), (cx + 6 + k * 4, cy + 14 + k * 4), 1)

        self.tiles["cave"] = [self._make_base_tile((64, 62, 72), (40, 38, 46), (34, 32, 40), 12, cave_detail)]
        self.tiles["gorge"] = [self._make_base_tile((18, 22, 34), (12, 14, 24), (10, 12, 20), 14, gorge_detail)]

        step_s = self._make_base_tile((42, 84, 148), (30, 58, 108), (24, 46, 88), 6)
        pygame.draw.ellipse(step_s, (132, 134, 142), (TILE_W // 2 - 11, 8, 24, 14))
        pygame.draw.ellipse(step_s, (164, 166, 176), (TILE_W // 2 - 9, 9, 18, 10))
        pygame.draw.ellipse(step_s, (96, 98, 108), (TILE_W // 2 - 11, 8, 24, 14), 1)
        self.tiles["stepping"] = [step_s]

        water_frames = []
        for f in range(4):
            def water_detail(s, cx, cy, frame=f):
                ox = (frame * 5) % 16 - 8
                pygame.draw.line(s, (108, 188, 232), (cx - 10 + ox, cy + 12), (cx - 2 + ox, cy + 12), 1)
                pygame.draw.line(s, (108, 188, 232), (cx + 2 - ox, cy + 19), (cx + 10 - ox, cy + 19), 1)
                pygame.draw.line(s, (168, 220, 244), (cx - 4 + ox, cy + 16), (cx + 4 + ox, cy + 16), 1)
            water_frames.append(self._make_base_tile((42, 84, 148), (30, 58, 108), (24, 46, 88), 6, water_detail))
        self.tiles["water"] = water_frames

        # Pressure plate: inset rune diamond, lit when the palace is "armed" (static art).
        plate = self._make_base_tile((120, 110, 92), (80, 72, 60), (66, 58, 48), 4)
        pygame.draw.polygon(plate, GOLD, _iso_diamond(TILE_W // 2 + 1, 1 + 6, TILE_W - 26, TILE_H - 12), 1)
        pygame.draw.line(plate, GOLD, (TILE_W // 2 - 4, 12), (TILE_W // 2 + 4, 20), 1)
        pygame.draw.line(plate, GOLD, (TILE_W // 2 + 4, 12), (TILE_W // 2 - 4, 20), 1)
        self.tiles["plate_tile"] = [plate]

    # -------------------------------------------------------------- prop parts
    @staticmethod
    def _kawara_roof(surf, x0, y0, w, h, col, lift=None, tiers=1):
        """Curved Japanese tiled roof. Eaves rise at both ends; rows of kawara tiles."""
        lift = h * 0.45 if lift is None else lift
        for tier in range(tiers):
            ty = y0 + tier * h * 0.42
            tw = w - tier * 14
            tx = x0 + (w - tw) / 2
            th = h * 0.58
            top = [(tx + i * tw / 12, ty + 2 * math.sin(i / 12 * math.pi) * 0.0) for i in range(13)]
            bottom = [(tx + i * tw / 12, _curve_y(i / 12, ty + th, lift)) for i in range(13)]
            poly = top + list(reversed(bottom))
            pygame.draw.polygon(surf, col, poly)
            # kawara tile rows
            rows = max(3, int(th / 4))
            for r in range(1, rows):
                f = r / rows
                line = [(tx + i * tw / 12, ty + (_curve_y(i / 12, ty + th, lift) - ty) * f) for i in range(13)]
                pygame.draw.lines(surf, (30, 32, 40), False, line, 1)
            for i in range(0, 13, 2):
                x = tx + i * tw / 12
                pygame.draw.line(surf, KAWARA_LIGHT, (x, ty + 1), (x, _curve_y(i / 12, ty + th, lift) - 2), 1)
            pygame.draw.lines(surf, KAWARA_LIGHT, False, top, 2)
            # onigawara end-tiles
            pygame.draw.circle(surf, (120, 120, 130), (int(tx), int(ty + 3)), 3)
            pygame.draw.circle(surf, (120, 120, 130), (int(tx + tw), int(ty + 3)), 3)

    @staticmethod
    def _shoji(surf, x, y, w, h):
        pygame.draw.rect(surf, PAPER, (x, y, w, h))
        pygame.draw.rect(surf, WOOD_DARK, (x, y, w, h), 1)
        for i in range(1, 3):
            pygame.draw.line(surf, WOOD_DARK, (x + i * w // 3, y), (x + i * w // 3, y + h), 1)
        for j in range(1, 4):
            pygame.draw.line(surf, WOOD_DARK, (x, y + j * h // 4), (x + w, y + j * h // 4), 1)
        pygame.draw.line(surf, (255, 248, 226), (x + 2, y + 2), (x + w - 3, y + 2), 1)

    @staticmethod
    def _wood_grain(surf, x, y, w, h, col=WOOD_DARK, step=3):
        for gx in range(x + 1, x + w - 1, step):
            pygame.draw.line(surf, col, (gx, y), (gx + (1 if (gx // step) % 2 else 0), y + h - 1), 1)

    def _build_props(self):
        # ---- Bamboo cluster
        bam = pygame.Surface((48, 96), pygame.SRCALPHA)
        for bx, bh, col in [(16, 74, (64, 148, 72)), (26, 84, (82, 176, 88)), (33, 66, (52, 124, 60))]:
            pygame.draw.rect(bam, col, (bx, 90 - bh, 5, bh))
            pygame.draw.line(bam, (150, 220, 150), (bx + 1, 90 - bh), (bx + 1, 90), 1)
            for y in range(90 - bh, 90, 12):
                pygame.draw.line(bam, (32, 76, 38), (bx, y), (bx + 5, y), 1)
            pygame.draw.ellipse(bam, (104, 202, 104), (bx - 6, 90 - bh - 4, 16, 8))
            pygame.draw.ellipse(bam, (70, 150, 70), (bx - 4, 90 - bh + 16, 10, 5))
        self.props["bamboo"] = _outlined(bam)

        # ---- Pine (layered needle boughs)
        pine = pygame.Surface((64, 104), pygame.SRCALPHA)
        self._wood_grain(pine, 28, 66, 8, 32, WOOD_DARK, 2)
        pygame.draw.rect(pine, C64_BROWN, (28, 66, 8, 32))
        for i, (w, y) in enumerate([(46, 60), (38, 44), (28, 28)]):
            c = (36, 96 + i * 18, 48)
            pygame.draw.polygon(pine, c, [(32, y - 24), (32 - w // 2, y), (32 + w // 2, y)])
            for k in range(4):
                pygame.draw.line(pine, (24, 70, 34), (32, y - 20 + k * 5), (32 - w // 2 + 4 + k * 3, y - 2), 1)
        self.props["pine"] = _outlined(pine)

        # ---- Cherry blossom tree (sakura)
        sak = pygame.Surface((96, 112), pygame.SRCALPHA)
        rng = random.Random(7)
        pygame.draw.polygon(sak, WOOD_DARK, [(44, 110), (52, 110), (50, 62), (46, 62)])
        pygame.draw.line(sak, WOOD_MID, (48, 92), (30, 66), 3)
        pygame.draw.line(sak, WOOD_MID, (49, 84), (70, 56), 3)
        pygame.draw.line(sak, WOOD_MID, (48, 70), (40, 40), 2)
        for _ in range(34):
            x, y = rng.randint(18, 80), rng.randint(10, 62)
            r = rng.randint(7, 12)
            col = rng.choice([SAKURA, SAKURA, SAKURA_DEEP, SAKURA_LIGHT])
            pygame.draw.circle(sak, col, (x, y), r)
        for _ in range(16):
            x, y = rng.randint(22, 74), rng.randint(14, 56)
            pygame.draw.circle(sak, SAKURA_LIGHT, (x, y), 2)
        self.props["cherry"] = _outlined(sak)

        # ---- Stone wall (mortared ashlar blocks, iso block)
        wall = pygame.Surface((TILE_W + 4, 64), pygame.SRCALPHA)
        cx, cy = TILE_W // 2 + 2, 16
        pts = _iso_diamond(cx, cy)
        left_f = [pts[3], pts[2], (pts[2][0], pts[2][1] + 28), (pts[3][0], pts[3][1] + 28)]
        right_f = [pts[2], pts[1], (pts[1][0], pts[1][1] + 28), (pts[2][0], pts[2][1] + 28)]
        pygame.draw.polygon(wall, STONE_DARK, left_f)
        pygame.draw.polygon(wall, (58, 60, 70), right_f)
        pygame.draw.polygon(wall, STONE_MID, pts)
        for k in range(1, 4):  # mortar courses on the faces
            pygame.draw.line(wall, (48, 50, 58), (pts[3][0] + k * 3, pts[3][1] + k * 6), (pts[2][0] + k * 3 - 2, pts[2][1] + k * 6 + 4), 1)
            pygame.draw.line(wall, (48, 50, 58), (pts[2][0] + 2 + k * 3, pts[2][1] + k * 6 + 4), (pts[1][0] + 2 + k * 3, pts[1][1] + k * 6 - 2), 1)
        pygame.draw.polygon(wall, C64_BLACK, pts, 1)
        self.props["wall"] = _outlined(wall)

        # ---- Torii with wood grain, curved kasagi cap and black base
        torii = pygame.Surface((84, 108), pygame.SRCALPHA)
        vermil = (184, 52, 44)
        for px in (18, 58):
            pygame.draw.rect(torii, vermil, (px, 30, 8, 72))
            self._wood_grain(torii, px, 30, 8, 72, (132, 30, 30), 2)
            pygame.draw.rect(torii, C64_BLACK, (px - 2, 96, 12, 8))
        # kasagi (top beam) with upturned ends
        top = [(4, 22), (14, 16), (42, 10), (70, 16), (80, 22), (78, 28), (42, 20), (6, 28)]
        pygame.draw.polygon(torii, C64_BLACK, top)
        pygame.draw.polygon(torii, (60, 60, 68), [(10, 22), (42, 14), (74, 22), (42, 17)])
        # nuki (lower beam)
        pygame.draw.rect(torii, vermil, (14, 40, 56, 7))
        self._wood_grain(torii, 14, 40, 56, 7, (132, 30, 30), 4)
        pygame.draw.rect(torii, C64_BLACK, (14, 40, 56, 7), 1)
        self.props["torii"] = _outlined(torii)

        # ---- Brazier (iron bowl + animated flames, 4 frames)
        braz = []
        for f in range(4):
            fire = pygame.Surface((40, 68), pygame.SRCALPHA)
            pygame.draw.line(fire, IRON, (12, 48), (6, 66), 2)
            pygame.draw.line(fire, IRON, (28, 48), (34, 66), 2)
            pygame.draw.rect(fire, C64_DARK_GRAY, (9, 40, 22, 10))
            pygame.draw.rect(fire, C64_GRAY, (7, 38, 26, 4))
            h = 22 + (f % 2) * 4 + (f // 2) * 2
            pygame.draw.polygon(fire, (235, 85, 28), [(20 - 9, 38), (20 + 9, 38), (20 + (f - 1.5), 38 - h)])
            pygame.draw.polygon(fire, (255, 160, 40), [(20 - 6, 38), (20 + 6, 38), (20 + (f - 1.5) * 0.6, 38 - h * 0.7)])
            pygame.draw.polygon(fire, (255, 236, 130), [(20 - 3, 38), (20 + 3, 38), (20, 38 - h * 0.4)])
            braz.append(_outlined(fire))
        self.props["fire"] = braz

        # ---- Ishidoro stone lantern (animated flame in the lantern room)
        ishi = []
        for f in range(4):
            lan = pygame.Surface((36, 70), pygame.SRCALPHA)
            pygame.draw.rect(lan, STONE_MID, (10, 52, 16, 14))      # base
            pygame.draw.rect(lan, STONE_LIGHT, (6, 46, 24, 6))
            pygame.draw.rect(lan, STONE_DARK, (14, 32, 8, 16))      # shaft
            pygame.draw.rect(lan, STONE_MID, (6, 24, 24, 8))        # lantern floor
            pygame.draw.rect(lan, (40, 42, 50), (10, 12, 16, 12))   # lantern room
            flick = (f % 2) * 2
            pygame.draw.rect(lan, (255, 170, 60), (14, 14 - flick, 8, 8))
            pygame.draw.rect(lan, (255, 236, 150), (16, 16 - flick, 4, 4))
            pygame.draw.polygon(lan, STONE_DARK, [(4, 12), (18, 2), (32, 12), (32, 10), (18, 0), (4, 10)])
            pygame.draw.rect(lan, STONE_LIGHT, (16, 0, 4, 3))
            ishi.append(_outlined(lan))
        self.props["ishidoro"] = ishi

        # ---- Japanese house: kawara roof, shoji walls, engawa porch
        house = pygame.Surface((100, 104), pygame.SRCALPHA)
        pygame.draw.rect(house, WOOD_MID, (16, 46, 68, 46))
        self._wood_grain(house, 16, 46, 68, 46, WOOD_DARK, 4)
        self._shoji(house, 22, 54, 20, 30)
        self._shoji(house, 58, 54, 20, 30)
        pygame.draw.rect(house, (58, 36, 20), (42, 60, 16, 32))  # central door
        pygame.draw.rect(house, WOOD_LIGHT, (16, 88, 68, 4))     # engawa
        for px in (16, 82):
            pygame.draw.rect(house, WOOD_DARK, (px, 46, 4, 46))
        self._kawara_roof(house, 2, 10, 96, 38, KAWARA, lift=12)
        self.props["house"] = _outlined(house)

        # ---- Palace hall: two-tier roof, pillars, lacquer doors
        palace = pygame.Surface((132, 118), pygame.SRCALPHA)
        pygame.draw.rect(palace, (150, 40, 40), (22, 56, 88, 56))
        self._wood_grain(palace, 22, 56, 88, 56, (110, 26, 26), 4)
        for px in (26, 58, 74, 106):
            pygame.draw.rect(palace, C64_BLACK, (px, 58, 4, 54))
        pygame.draw.rect(palace, C64_BLACK, (52, 74, 28, 38))
        pygame.draw.rect(palace, GOLD, (52, 74, 28, 38), 1)
        self._kawara_roof(palace, 4, 16, 124, 34, KAWARA, lift=12, tiers=2)
        self.props["palace"] = _outlined(palace)

        # ---- Tall castle wall with crenellations and lattice slits
        cwall = pygame.Surface((68, 84), pygame.SRCALPHA)
        pygame.draw.rect(cwall, STONE_MID, (6, 22, 56, 56))
        for y in range(26, 78, 8):
            pygame.draw.line(cwall, STONE_DARK, (6, y), (62, y), 1)
        for x in range(6, 62, 12):
            pygame.draw.line(cwall, STONE_DARK, (x, 22), (x, 78), 1)
        pygame.draw.rect(cwall, STONE_DARK, (6, 22, 56, 56), 2)
        for bx in (6, 24, 42):
            pygame.draw.rect(cwall, STONE_LIGHT, (bx, 12, 14, 10))
        for bx in (30,):
            pygame.draw.rect(cwall, C64_BLACK, (bx, 36, 8, 12))
        self.props["castle_wall"] = _outlined(cwall)

        # ---- Shrine gate (locked/unlocked uses same art; main hides when open)
        shrine = pygame.Surface((64, 88), pygame.SRCALPHA)
        pygame.draw.rect(shrine, STONE_LIGHT, (10, 22, 10, 60))
        pygame.draw.rect(shrine, STONE_LIGHT, (44, 22, 10, 60))
        pygame.draw.rect(shrine, GOLD, (20, 32, 24, 48))
        pygame.draw.rect(shrine, GOLD, (20, 32, 24, 48), 1)
        pygame.draw.rect(shrine, C64_DARK_GRAY, (6, 14, 52, 10))
        self.props["shrine_gate"] = _outlined(shrine)

        # ---- Gates (wooden palace door / stone portcullis) — block movement until opened
        wgate = pygame.Surface((TILE_W, 80), pygame.SRCALPHA)
        for px in (8, 52):
            pygame.draw.rect(wgate, WOOD_DARK, (px, 26, 6, 54))
        pygame.draw.rect(wgate, WOOD_MID, (14, 26, 38, 54))
        self._wood_grain(wgate, 14, 26, 38, 54, WOOD_DARK, 5)
        for by in (34, 52, 70):
            pygame.draw.line(wgate, IRON, (14, by), (52, by), 2)
        for sx in (18, 30, 42):
            pygame.draw.circle(wgate, IRON, (sx, 40), 2)
        self.props["gate_wood"] = _outlined(wgate)

        pgate = pygame.Surface((TILE_W, 80), pygame.SRCALPHA)
        pygame.draw.rect(pgate, STONE_MID, (6, 10, 12, 70))
        pygame.draw.rect(pgate, STONE_MID, (46, 10, 12, 70))
        pygame.draw.rect(pgate, STONE_LIGHT, (6, 6, 52, 6))
        for bx in range(20, 46, 5):
            pygame.draw.line(pgate, IRON, (bx, 12), (bx, 78), 2)
        for by in (30, 50, 70):
            pygame.draw.line(pgate, IRON, (18, by), (46, by), 2)
        self.props["gate_stone"] = _outlined(pgate)

        # ---- Pressure plate prop (drawn flat, walkable; triggers flags)
        plate = pygame.Surface((TILE_W, 40), pygame.SRCALPHA)
        pygame.draw.polygon(plate, (120, 110, 92), _iso_diamond(TILE_W // 2, 4, TILE_W - 18, TILE_H - 8))
        pygame.draw.polygon(plate, GOLD, _iso_diamond(TILE_W // 2, 4, TILE_W - 18, TILE_H - 8), 2)
        pygame.draw.circle(plate, GOLD, (TILE_W // 2, 18), 3, 1)
        self.props["plate"] = plate

    # ------------------------------------------------------------------- items
    def _build_items(self):
        key = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.circle(key, GOLD, (8, 12), 5, 2)
        pygame.draw.line(key, GOLD, (12, 12), (21, 12), 2)
        pygame.draw.line(key, GOLD, (18, 12), (18, 16), 2)
        self.items["key"] = key

        apple = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.circle(apple, (224, 108, 104), (12, 13), 7)
        pygame.draw.circle(apple, (250, 180, 170), (10, 10), 2)
        pygame.draw.rect(apple, C64_GREEN, (11, 4, 4, 4))
        self.items["apple"] = apple

        nun = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.line(nun, (196, 108, 52), (5, 7), (10, 18), 3)
        pygame.draw.line(nun, (196, 108, 52), (19, 7), (14, 18), 3)
        pygame.draw.line(nun, C64_LIGHT_GRAY, (7, 7), (17, 7), 1)
        self.items["nunchaku"] = nun

        bo = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.line(bo, C64_BROWN, (4, 20), (20, 4), 3)
        pygame.draw.line(bo, WOOD_LIGHT, (5, 19), (20, 5), 1)
        self.items["bo_staff"] = bo

        kat = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.line(kat, C64_CYAN, (6, 18), (20, 4), 2)
        pygame.draw.line(kat, (220, 246, 250), (8, 16), (18, 6), 1)
        pygame.draw.line(kat, GOLD, (6, 15), (9, 18), 2)
        self.items["katana"] = kat

        shu = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.polygon(shu, C64_LIGHT_GRAY, [(12, 3), (15, 10), (21, 12), (15, 14), (12, 21), (9, 14), (3, 12), (9, 10)])
        pygame.draw.circle(shu, C64_DARK_GRAY, (12, 12), 2)
        self.items["shuriken"] = shu

        scr = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.rect(scr, C64_YELLOW, (6, 4, 12, 16))
        pygame.draw.rect(scr, C64_RED, (5, 4, 14, 3))
        pygame.draw.rect(scr, C64_RED, (5, 17, 14, 3))
        self.items["koga_scroll"] = scr

        frag = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.rect(frag, (244, 236, 214), (5, 6, 14, 12))
        pygame.draw.line(frag, (120, 60, 40), (8, 10), (16, 10), 1)
        pygame.draw.line(frag, (120, 60, 40), (8, 13), (16, 13), 1)
        pygame.draw.line(frag, (120, 60, 40), (8, 16), (13, 16), 1)
        pygame.draw.rect(frag, C64_BROWN, (5, 6, 14, 12), 1)
        self.items["fragment"] = frag

        tanto = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.line(tanto, (210, 214, 222), (6, 17), (18, 5), 3)
        pygame.draw.line(tanto, C64_BROWN, (4, 19), (8, 15), 3)
        self.items["tanto"] = tanto

        kusa = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.line(kusa, C64_BROWN, (5, 19), (12, 10), 2)
        pygame.draw.arc(kusa, C64_LIGHT_GRAY, (10, 3, 12, 12), 3.5, 6.2, 2)
        pygame.draw.circle(kusa, C64_GRAY, (19, 6), 3)
        self.items["kusarigama"] = kusa

        naga = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.line(naga, C64_BROWN, (3, 21), (19, 5), 2)
        pygame.draw.polygon(naga, (210, 214, 224), [(19, 5), (23, 1), (21, 8)])
        self.items["naginata"] = naga

        seal = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.circle(seal, GOLD, (12, 12), 9, 3)
        pygame.draw.rect(seal, C64_RED, (9, 9, 6, 6))
        pygame.draw.circle(seal, (255, 240, 170), (10, 10), 1)
        self.items["seal"] = seal

    # ------------------------------------------------------------- characters
    # Palette/style per figure. style selects the silhouette and gear.
    FIGURE_CFG = {
        "player": dict(body=(28, 28, 34), trim=(168, 48, 52), skin=(216, 176, 144), style="ninja", weapon="katana", hood=(36, 36, 44)),
        "samurai": dict(body=(168, 48, 52), trim=(40, 36, 40), skin=(216, 176, 144), style="yoroi", weapon="katana", hood=GOLD),
        "shadow_ninja": dict(body=(36, 24, 52), trim=(148, 68, 168), skin=(196, 156, 124), style="ninja", weapon="tanto", hood=(28, 20, 42)),
        "guardian": dict(body=(80, 92, 108), trim=GOLD, skin=(200, 164, 132), style="guard", weapon="spear", hood=(60, 70, 84)),
        "archer": dict(body=(60, 96, 60), trim=(120, 84, 50), skin=(216, 176, 144), style="archer", weapon="bow", hood=(44, 70, 44)),
        "warden": dict(body=(70, 78, 96), trim=GOLD, skin=(200, 164, 132), style="guard", weapon="naginata", hood=(52, 58, 74), boss=True),
        "spirit": dict(body=(120, 160, 200), trim=(230, 242, 255), skin=(190, 206, 228), style="boss", weapon="naginata", hood=(80, 100, 140), boss=True),
        "kunitoki": dict(body=(140, 20, 28), trim=GOLD, skin=(200, 164, 132), style="boss", weapon="naginata", hood=(30, 24, 28), boss=True),
    }

    def _build_characters(self):
        for name, cfg in self.FIGURE_CFG.items():
            self.figs[name] = {}
            for fi, facing in enumerate(FACINGS8):
                walk = [self._figure(cfg, fi, "walk", f) for f in range(4)]
                attack = [self._figure(cfg, fi, "attack", f) for f in range(3)]
                jump = [self._figure(cfg, fi, "jump", 0)]
                # Crouch: the standing walk pose squashed toward the ground.
                base = walk[0]
                cw, ch = base.get_width(), int(base.get_height() * 0.72)
                crouch = [pygame.transform.smoothscale(base, (cw, ch))]
                # Death: three frames of the body toppling over (30, 60, 90 degrees).
                death = [pygame.transform.rotate(base, ang) for ang in (-30, -60, -90)]
                self.figs[name][facing] = {"walk": walk, "attack": attack, "jump": jump,
                                           "crouch": crouch, "death": death}

    def figure(self, name: str, facing: str, action: str, frame: int) -> pygame.Surface:
        anim = self.figs[name][facing][action]
        return anim[frame % len(anim)]

    def _figure(self, cfg: dict, facing_idx: int, action: str, frame: int) -> pygame.Surface:
        """Draw one humanoid pose. Units are 'pixels at normal scale'; boss scales by 1.25."""
        boss = cfg.get("boss", False)
        s = 1.25 if boss else 1.0
        W, H = int(46 * s), int(68 * s)
        surf = pygame.Surface((W, H), pygame.SRCALPHA)
        ang = facing_idx * math.pi / 4
        fx, fy = math.cos(ang), math.sin(ang)        # screen-space facing
        front = fy > 0.25
        back = fy < -0.25
        cx = W / 2
        foot = H - 4 * s

        def P(x, y):  # unit coords (x right, y up from feet) -> screen
            return cx + x * s, foot - y * s

        def R(x0, y0, x1, y1, col):
            ax, ay = P(min(x0, x1), max(y0, y1))
            pygame.draw.rect(surf, col, (round(ax), round(ay), max(1, round(abs(x1 - x0) * s)), max(1, round(abs(y1 - y0) * s))))

        def C(x, y, r, col, width=0):
            pygame.draw.circle(surf, col, (round(P(x, y)[0]), round(P(x, y)[1])), max(1, round(r * s)), width)

        def L(p0, p1, col, w=1):
            pygame.draw.line(surf, col, P(*p0), P(*p1), max(1, round(w * s)))

        def G(pts, col):
            pygame.draw.polygon(surf, col, [P(*p) for p in pts])

        body, trim, skin, style = cfg["body"], cfg["trim"], cfg["skin"], cfg["style"]
        dark = tuple(max(0, c - 40) for c in body)
        light = tuple(min(255, c + 36) for c in body)

        # --- pose
        if action == "walk":
            stride = [0.0, 3.0, 0.0, -3.0][frame % 4]
            bob = 0.8 if frame % 2 else 0.0
            arm_r, arm_l = (-stride * 0.8, stride * 0.8)
            hand_r = (9 + arm_r * 0.3, 22 + bob)
            hand_l = (-9 + arm_l * 0.3, 22 + bob)
            weapon_vec = (fx * 3, 15)
        elif action == "attack":
            phase = frame % 3
            if phase == 0:      # wind-up: blade back over shoulder
                hand_r = (6 - fx * 6, 48)
                weapon_vec = (-fx * 4, 14)
            elif phase == 1:    # strike: arm extended along facing
                hand_r = (10 + fx * 14, 32 - fy * 4)
                weapon_vec = (fx * 18, -fy * 6 + 2)
            else:               # recover
                hand_r = (10 + fx * 9, 28 - fy * 3)
                weapon_vec = (fx * 12, -fy * 2 + 6)
            hand_l = (-9 + (fx * 2 if phase else 0), 24)
            stride, bob = 0.0, 0.0
            arm_r = arm_l = 0.0
        else:                   # jump
            stride, bob = 0.0, 0.0
            hand_r = (11, 56)
            hand_l = (-11, 54)
            weapon_vec = (fx * 3, 17)

        # --- shadow
        pygame.draw.ellipse(surf, (0, 0, 0, 110), (round(cx - 9 * s), round(foot - 2 * s), round(18 * s), round(5 * s)))

        # --- legs (hakama / leggings) — tucked when airborne
        if action == "jump":
            R(-6, 4, -2, 17, dark)
            R(2, 4, 6, 17, dark)
            R(-7, 3, -3, 6, trim)
            R(3, 3, 7, 6, trim)
        else:
            R(-6, 0, -2, 18 + stride * 0.5, dark)
            R(2, 0, 6, 18 - stride * 0.5, dark)
            if style == "yoroi" or style == "guard" or style == "boss":
                R(-6, 0 + max(0, stride) * 0.3, -2, 3, trim)
                R(2, 0 - min(0, stride) * 0.3, 6, 3, trim)
            else:
                R(-6, 0, -2, 4, trim)  # tabi / wraps
                R(2, 0, 6, 4, trim)

        # --- torso
        R(-8, 18 + bob, 8, 38 + bob, body)
        if style in ("yoroi", "guard", "boss"):
            # lamellar plates (kozane) with lacing
            for y in range(20, 38, 3):
                R(-8, y + bob, 8, y + bob + 1, dark)
            R(-8, 36 + bob, 8, 38 + bob, trim)
            for x in (-4, 0, 4):
                L((x, 19 + bob), (x, 37 + bob), dark, 1)
            # sode shoulder guards
            C(-9, 37 + bob, 4, trim)
            C(9, 37 + bob, 4, trim)
        elif style == "ninja":
            R(-8, 36 + bob, 8, 38 + bob, trim)  # obi sash
            R(-2, 18 + bob, 2, 36 + bob, dark)  # shozoku seam
        elif style == "archer":
            R(-8, 30 + bob, 8, 33 + bob, trim)  # leather belt
            L((-6, 22), (6, 36), dark, 1)
        if boss:
            C(0, 33 + bob, 3, GOLD)
            # golden cords across chest
            L((-7, 36 + bob), (7, 20 + bob), GOLD, 1)

        # --- arms (sleeves)
        for hx, hy, side in ((hand_l[0], hand_l[1], -1), (hand_r[0], hand_r[1], 1)):
            sx, sy = 8 * side, 36 + bob
            L((sx, sy), (hx, hy), body, 3)
            L((sx, sy), (hx, hy), dark, 1)
            C(hx, hy, 2.2, skin)

        # --- weapon (right hand)
        hx, hy = hand_r
        wx, wy = hx + weapon_vec[0], hy + weapon_vec[1]
        w = cfg["weapon"]
        if w == "katana":
            L((hx, hy), (wx, wy), (196, 232, 236), 2)
            L((hx, hy), (wx, wy), C64_CYAN, 1)
            L((hx - 1.5 * fx, hy + 1.5), (hx + 1.5 * fx, hy - 1.5), GOLD, 2)
        elif w == "tanto":
            L((hx, hy), (wx * 0.7, wy * 0.7), (200, 200, 210), 2)
        elif w == "spear":
            L((hx, hy - 6), (wx + fx * 6, wy + 24), C64_BROWN, 2)
            G([(wx + fx * 6 - 2, wy + 24), (wx + fx * 6 + 2, wy + 24), (wx + fx * 6, wy + 30)], (205, 205, 215))
        elif w == "naginata":
            L((hx, hy - 6), (wx + fx * 8, wy + 28), WOOD_DARK, 2)
            G([(wx + fx * 8 - 3, wy + 28), (wx + fx * 8 + 3, wy + 28), (wx + fx * 8 + fx * 8, wy + 40)], (210, 214, 224))
        elif w == "bow":
            # bow held in left hand, drawn back on strike
            bx, by = hand_l
            pull = 6 if (action == "attack" and frame % 3 == 1) else 0
            pygame.draw.arc(surf, (120, 84, 50), (round(P(bx - 4 - fx * 2, by + 16)[0]), round(P(bx, by + 16)[1]), round(12 * s), round(30 * s)),
                            -1.1 + fx * 0.3, 1.1 + fx * 0.3, max(1, round(2 * s)))
            L((bx, by - 12), (bx + fx * (2 + pull), by + 2), (230, 230, 230), 1)

        # --- head
        head_r = 7.5 if not boss else 8.5
        head_y = 47 + bob
        C(0, head_y, head_r, skin)

        if style == "boss":
            # kabuto with gold crest and horns
            R(-9, head_y + 2, 9, head_y + 8, trim)
            C(0, head_y + 4, 9, trim)
            L((-8, head_y + 6), (-13, head_y + 14), GOLD, 2)
            L((8, head_y + 6), (13, head_y + 14), GOLD, 2)
            C(0, head_y + 8, 4, (255, 230, 120))
        elif style == "guard":
            # jingasa (wide flat hat)
            G([(-14, head_y + 3), (14, head_y + 3), (6, head_y + 9), (-6, head_y + 9)], cfg["hood"])
            G([(-14, head_y + 3), (14, head_y + 3), (14, head_y + 1), (-14, head_y + 1)], dark)
        elif style == "yoroi":
            # kabuto: dome with crest
            C(0, head_y + 2, 8.5, cfg["hood"] if cfg["hood"] != GOLD else (150, 60, 60))
            L((0, head_y + 9), (0, head_y + 14), GOLD, 2)
        elif style == "archer":
            C(0, head_y + 3, 8, cfg["hood"])
            R(-8, head_y + 1, 8, head_y + 3, dark)
        else:  # ninja hood
            C(0, head_y + 1, 8.5, cfg["hood"])
            if not back:
                R(-7, head_y - 6, 7, head_y - 1, (20, 20, 26))  # face mask

        # --- face / eyes
        if front:
            eye_x = fx * 2.5
            for ex in (-2.2 + eye_x * 0.25, 2.2 + eye_x * 0.25):
                C(ex, head_y - 1, 1.2, C64_WHITE)
            if style in ("ninja",):
                L((-5, head_y - 1), (5, head_y - 1), (240, 240, 245), 1)
        elif back:
            R(-6, head_y - 5, 6, head_y - 1, dark)  # nape / topknot
            if style == "ninja":
                C(0, head_y + 7, 2.2, trim)  # hood tie
        else:  # side profile
            C(fx * 4.5, head_y - 0.5, 1.4, C64_WHITE)

        # --- headband / sash tail
        if style in ("ninja", "archer"):
            R(-8, head_y + 2, 8, head_y + 4, trim)
            L((-6 * fx, head_y + 2), (-6 * fx - fx * 8, head_y - 4), trim, 2)

        if action == "attack" and frame % 3 == 1:
            # speed trail
            L((hx - fx * 10, hy + 6), (hx - fx * 18, hy + 4), (255, 255, 255), 1)

        # Outline + return
        return _outlined(surf)

