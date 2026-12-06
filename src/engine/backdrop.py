"""Per-Act parallax backdrops: sky gradient, moon, distant and near hill silhouettes.

Drawn once per Act and scrolled slowly with the player for depth. Pure pygame,
no external images.
"""

import math
import random

import pygame

# Sky top/bottom, moon colour, and hill colours per Act (index by act number).
PALETTES = {
    1: dict(sky=((20, 30, 52), (74, 96, 120)), moon=(236, 226, 186), far=(38, 56, 72), near=(20, 36, 32)),
    2: dict(sky=((36, 18, 44), (150, 86, 110)), moon=(255, 214, 180), far=(70, 44, 70), near=(34, 22, 40)),
    3: dict(sky=((10, 10, 18), (44, 40, 58)), moon=(170, 170, 190), far=(40, 40, 56), near=(18, 18, 28)),
    4: dict(sky=((14, 22, 40), (60, 84, 120)), moon=(210, 230, 255), far=(60, 80, 108), near=(26, 34, 52)),
}


def make_backdrop(act_no: int, width: int, height: int) -> pygame.Surface:
    """Return a surface wider than the screen so it can scroll for parallax."""
    pal = PALETTES.get(act_no, PALETTES[1])
    w = int(width * 1.4)
    surf = pygame.Surface((w, height))
    top, bottom = pal["sky"]
    for y in range(height):
        t = y / height
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        pygame.draw.line(surf, col, (0, y), (w, y))
    # Moon with a soft halo
    mx, my = int(w * 0.72), int(height * 0.2)
    halo = pygame.Surface((180, 180), pygame.SRCALPHA)
    for r in range(90, 0, -6):
        pygame.draw.circle(halo, (*pal["moon"], int(8 + (90 - r) * 0.3)), (90, 90), r)
    surf.blit(halo, (mx - 90, my - 90))
    pygame.draw.circle(surf, pal["moon"], (mx, my), 34)
    # Hill silhouettes: far (lighter, taller) then near (darker, lower)
    rng = random.Random(act_no * 97)
    for layer, (col, base, amp) in enumerate(((pal["far"], height * 0.62, 46), (pal["near"], height * 0.78, 30))):
        pts = [(0, height)]
        phase = rng.uniform(0, math.tau)
        for x in range(0, w + 16, 16):
            y = base - amp * (0.5 + 0.5 * math.sin(x / 90.0 + phase + layer)) - amp * 0.4 * math.sin(x / 37.0)
            pts.append((x, y))
        pts.append((w, height))
        pygame.draw.polygon(surf, col, pts)
    return surf
