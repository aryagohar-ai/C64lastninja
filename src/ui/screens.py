"""Title screen, Story Intro Crawl, C64-style HUD, Pause Menu, and Victory/Game Over UI."""

import math
import pygame
from src.engine.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, HUD_HEIGHT, VIEW_HEIGHT,
    C64_BLACK, C64_WHITE, C64_RED, C64_CYAN, C64_YELLOW, C64_ORANGE,
    C64_DARK_GRAY, C64_GRAY, C64_LIGHT_GRAY, C64_GREEN, GOLD, WEAPONS,
)


def draw_hud(surf: pygame.Surface, player, screen_data, sprites, font_sm, font_md, control_mode: str):
    """Draw the classic C64-inspired bottom HUD frame."""
    y0 = VIEW_HEIGHT
    pygame.draw.rect(surf, (20, 20, 28), (0, y0, SCREEN_WIDTH, HUD_HEIGHT))
    pygame.draw.line(surf, C64_GRAY, (0, y0), (SCREEN_WIDTH, y0), 3)
    pygame.draw.line(surf, GOLD, (0, y0 + 3), (SCREEN_WIDTH, y0 + 3), 1)

    # 1. Health Yin-Yang / Scroll Meter
    surf.blit(font_sm.render("VITALITY", True, C64_LIGHT_GRAY), (24, y0 + 12))
    pygame.draw.rect(surf, C64_DARK_GRAY, (24, y0 + 34, 180, 18))
    hp_w = int(176 * max(0, player.hp) / player.max_hp)
    hp_col = C64_GREEN if player.hp > 40 else C64_RED
    pygame.draw.rect(surf, hp_col, (26, y0 + 36, hp_w, 14))
    pygame.draw.rect(surf, C64_WHITE, (24, y0 + 34, 180, 18), 1)
    surf.blit(font_sm.render(f"{player.hp}/{player.max_hp}", True, C64_WHITE), (86, y0 + 56))

    # 2. Bushido Honor Meter
    surf.blit(font_sm.render("BUSHIDO HONOR", True, GOLD), (230, y0 + 12))
    pygame.draw.rect(surf, C64_DARK_GRAY, (230, y0 + 34, 160, 18))
    hon_w = int(156 * player.honor / 100)
    pygame.draw.rect(surf, C64_CYAN if player.honor >= 70 else GOLD, (232, y0 + 36, hon_w, 14))
    pygame.draw.rect(surf, C64_WHITE, (230, y0 + 34, 160, 18), 1)
    rank = "Master" if player.honor >= 70 else ("Ronin" if player.honor < 35 else "Shinobi")
    surf.blit(font_sm.render(f"{player.honor}% ({rank})", True, C64_WHITE), (252, y0 + 56))

    # 3. Equipped Weapon Box
    pygame.draw.rect(surf, C64_DARK_GRAY, (420, y0 + 14, 140, 82))
    pygame.draw.rect(surf, C64_GRAY, (420, y0 + 14, 140, 82), 2)
    surf.blit(font_sm.render("WEAPON [1/Tab]", True, C64_LIGHT_GRAY), (428, y0 + 20))
    w_info = WEAPONS[player.equipped_weapon]
    surf.blit(font_md.render(w_info["name"], True, w_info["color"]), (432, y0 + 48))

    # 4. Active Item Box
    pygame.draw.rect(surf, C64_DARK_GRAY, (580, y0 + 14, 140, 82))
    pygame.draw.rect(surf, C64_GRAY, (580, y0 + 14, 140, 82), 2)
    surf.blit(font_sm.render("ITEM [2/Q]", True, C64_LIGHT_GRAY), (590, y0 + 20))
    if player.active_item in sprites.items:
        surf.blit(sprites.items[player.active_item], (592, y0 + 46))
    cnt = player.items.get(player.active_item, 0)
    surf.blit(font_md.render(f"x{cnt}", True, C64_WHITE), (628, y0 + 50))

    # 5. Area & Score
    surf.blit(font_md.render(f"AREA: {screen_data.title}", True, C64_YELLOW), (744, y0 + 16))
    surf.blit(font_sm.render(f"ZONE: {screen_data.zone}", True, C64_LIGHT_GRAY), (744, y0 + 44))
    surf.blit(font_sm.render(f"SCORE: {player.score:06d}  [{control_mode}]", True, C64_CYAN), (744, y0 + 70))


def draw_title_screen(surf: pygame.Surface, t: float, font_lg, font_md, font_sm, difficulty: str = "ronin", names=None):
    surf.fill((10, 12, 22))
    # Animated moon & bamboo silhouettes
    moon_y = 140 + int(math.sin(t * 0.8) * 6)
    pygame.draw.circle(surf, (235, 225, 175), (SCREEN_WIDTH // 2, moon_y), 74)
    for i in range(12):
        bx = 60 + i * 84 + int(math.sin(t + i) * 4)
        pygame.draw.rect(surf, (22, 34, 28), (bx, 240, 10, SCREEN_HEIGHT - 240))

    title = font_lg.render("THE LAST NINJA: LIN-FEN", True, GOLD)
    sub = font_md.render("2.5D HD Isometric Action-Adventure (C64 Tribute)", True, C64_CYAN)
    prompt = font_md.render("Press [ENTER] or [SPACE] to Begin", True, C64_WHITE if int(t * 2) % 2 == 0 else C64_YELLOW)
    controls = font_sm.render("WASD/Arrows: Move | Space: Jump | J/Click: Attack | L: Block | K/RClick: Item | E: Talk | Esc: Pause", True, C64_LIGHT_GRAY)
    names = names or {}
    diff_line = "   ".join(
        (f"[{i + 1}] {names[k]}" if k in names else f"[{i + 1}]") for i, k in enumerate(["novice", "ronin", "shinobi", "shogun"]))
    diff_txt = font_sm.render(f"Difficulty (press 1-4):  {diff_line}", True, C64_WHITE)
    chosen = font_sm.render(f"Selected: {names.get(difficulty, difficulty)}", True, GOLD)
    surf.blit(diff_txt, (SCREEN_WIDTH // 2 - diff_txt.get_width() // 2, 450))
    surf.blit(chosen, (SCREEN_WIDTH // 2 - chosen.get_width() // 2, 476))

    surf.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 250))
    surf.blit(sub, (SCREEN_WIDTH // 2 - sub.get_width() // 2, 315))
    surf.blit(prompt, (SCREEN_WIDTH // 2 - prompt.get_width() // 2, 410))
    surf.blit(controls, (SCREEN_WIDTH // 2 - controls.get_width() // 2, 540))


def draw_story_crawl(surf: pygame.Surface, t: float, font_md, font_sm, lines: list[str]):
    surf.fill((8, 10, 16))
    y = 120
    for idx, line in enumerate(lines):
        col = GOLD if idx == 0 else (C64_CYAN if "ARMAKUNI" in line else C64_WHITE)
        txt = font_md.render(line, True, col) if idx in (0, 5) else font_sm.render(line, True, col)
        surf.blit(txt, (SCREEN_WIDTH // 2 - txt.get_width() // 2, y))
        y += 34


def draw_act_card(surf: pygame.Surface, done: int, nxt: int, font_lg, font_md, font_sm):
    """Interstitial shown between acts: the seal is reclaimed, the next act awaits."""
    surf.fill((10, 8, 14))
    pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 300.0)
    t1 = font_lg.render(f"ACT {done} COMPLETE", True, GOLD)
    t2 = font_md.render("The Ninja Seal is reclaimed.", True, C64_WHITE)
    t3 = font_md.render(f"ACT {nxt} AWAITS", True, C64_CYAN)
    t4 = font_sm.render("Press [ENTER] or [SPACE] to continue", True, (255, 255, 255) if pulse > 0.5 else C64_YELLOW)
    for i, t in enumerate((t1, t2, t3, t4)):
        surf.blit(t, (SCREEN_WIDTH // 2 - t.get_width() // 2, 230 + i * 64))


def draw_pause_menu(surf: pygame.Surface, control_mode: str, muted: bool, font_lg, font_md, font_sm, act_label: str = "Act I"):
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 175))
    surf.blit(overlay, (0, 0))

    box = pygame.Rect(SCREEN_WIDTH // 2 - 220, 160, 440, 290)
    pygame.draw.rect(surf, (24, 26, 36), box)
    pygame.draw.rect(surf, GOLD, box, 2)

    t1 = font_lg.render("PAUSED", True, GOLD)
    t2 = font_md.render(f"[C] Control Mode: {control_mode}", True, C64_CYAN)
    t3 = font_md.render(f"[M] Audio: {'MUTED' if muted else 'ON'}", True, C64_WHITE)
    t4 = font_sm.render("[ESC] Resume Game", True, C64_LIGHT_GRAY)
    t5 = font_sm.render(f"[R] Restart {act_label}", True, C64_LIGHT_GRAY)

    surf.blit(t1, (SCREEN_WIDTH // 2 - t1.get_width() // 2, 185))
    surf.blit(t2, (SCREEN_WIDTH // 2 - t2.get_width() // 2, 255))
    surf.blit(t3, (SCREEN_WIDTH // 2 - t3.get_width() // 2, 300))
    surf.blit(t4, (SCREEN_WIDTH // 2 - t4.get_width() // 2, 360))
    surf.blit(t5, (SCREEN_WIDTH // 2 - t5.get_width() // 2, 395))


def draw_revive_screen(surf: pygame.Surface, player, font_lg, font_md, font_sm):
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((12, 6, 10, 195))
    surf.blit(overlay, (0, 0))
    box = pygame.Rect(SCREEN_WIDTH // 2 - 230, 190, 460, 210)
    pygame.draw.rect(surf, (24, 20, 28), box)
    pygame.draw.rect(surf, C64_RED, box, 2)
    t1 = font_lg.render("YOU HAVE FALLEN", True, C64_RED)
    t2 = font_md.render("Do you wish to be revived and continue?", True, C64_WHITE)
    t3 = font_md.render("[Y] Revive (Full HP)   |   [N] End Game", True, GOLD)
    surf.blit(t1, (SCREEN_WIDTH // 2 - t1.get_width() // 2, 215))
    surf.blit(t2, (SCREEN_WIDTH // 2 - t2.get_width() // 2, 275))
    surf.blit(t3, (SCREEN_WIDTH // 2 - t3.get_width() // 2, 330))


def draw_end_screen(surf: pygame.Surface, victory: bool, player, font_lg, font_md, font_sm,
                    ending_title: str | None = None, ending_lines: list[str] | None = None):
    surf.fill((12, 10, 18))
    title_text = ending_title or ("VICTORY! THE BINDING IS BROKEN" if victory else "FALLEN IN BATTLE")
    title = font_lg.render(title_text, True, GOLD if victory else C64_RED)
    sub = font_md.render(f"Final Score: {player.score}  |  Bushido Honor: {player.honor}%", True, C64_CYAN)
    surf.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 150))
    surf.blit(sub, (SCREEN_WIDTH // 2 - sub.get_width() // 2, 220))
    y = 280
    for line in ending_lines or []:
        t = font_sm.render(line, True, C64_WHITE)
        surf.blit(t, (SCREEN_WIDTH // 2 - t.get_width() // 2, y))
        y += 24
    hint = font_sm.render("Press [ENTER] to Play Again or [ESC] to Quit", True, C64_WHITE)
    surf.blit(hint, (SCREEN_WIDTH // 2 - hint.get_width() // 2, max(y + 30, 420)))


def draw_dialog(surf: pygame.Surface, speaker: str, lines: list[str], index: int, font_md, font_sm, prompt: str | None):
    """Bottom dialogue box. Shows one line at a time; the last line may carry a yes/no prompt."""
    box = pygame.Rect(40, VIEW_HEIGHT_DIALOG_Y, SCREEN_WIDTH - 80, 124)
    panel = pygame.Surface((box.w, box.h), pygame.SRCALPHA)
    panel.fill((14, 16, 24, 230))
    surf.blit(panel, box.topleft)
    pygame.draw.rect(surf, GOLD, box, 2)
    surf.blit(font_md.render(speaker, True, GOLD), (box.x + 16, box.y + 10))
    surf.blit(font_sm.render(lines[index], True, C64_WHITE), (box.x + 16, box.y + 44))
    if prompt and index == len(lines) - 1:
        surf.blit(font_sm.render(prompt, True, C64_CYAN), (box.x + 16, box.y + 76))
    else:
        surf.blit(font_sm.render("[ENTER] continue", True, C64_LIGHT_GRAY), (box.x + 16, box.y + 92))


VIEW_HEIGHT_DIALOG_Y = SCREEN_HEIGHT - 150


def draw_controls_corner(surf: pygame.Surface, font_sm):
    """Draw a compact key-controls legend in the top-right corner."""
    lines = [
        "WASD/Arrows: Move",
        "Space: Jump",
        "Enter / J: Attack",
        "K / R-Click: Use Item",
        "1/Tab: Weapon | 2/Q: Item",
        "L: Block | E: Talk | P: A* Auto-Play",
        "M: Mute | Esc: Pause",
    ]
    box_w, box_h = 228, 144
    x0, y0 = SCREEN_WIDTH - box_w - 12, 12
    panel = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
    panel.fill((14, 16, 24, 185))
    pygame.draw.rect(panel, C64_GRAY, (0, 0, box_w, box_h), 1)
    for i, line in enumerate(lines):
        txt = font_sm.render(line, True, GOLD if i == 2 else C64_LIGHT_GRAY)
        panel.blit(txt, (10, 8 + i * 19))
    surf.blit(panel, (x0, y0))


def draw_minimap(surf: pygame.Surface, world: dict, current_key: tuple[int, int], font_sm,
                 boss_key: tuple[int, int] = (3, 2), title: str = "LIN-FEN MAP", visited=None):
    """Draw a 4x3 mini-map in the top-left corner showing the act's 12 screens."""
    x0, y0 = 12, 12
    cell_w, cell_h = 26, 20
    pad = 4
    box_w = 4 * cell_w + 3 * pad + 16
    box_h = 3 * cell_h + 2 * pad + 32
    panel = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
    panel.fill((14, 16, 24, 185))
    pygame.draw.rect(panel, C64_GRAY, (0, 0, box_w, box_h), 1)
    panel.blit(font_sm.render(title, True, GOLD), (8, 5))

    for (c, r), sc in world.items():
        rx = 8 + c * (cell_w + pad)
        ry = 24 + r * (cell_h + pad)
        if (c, r) == current_key:
            col = C64_CYAN
        elif (c, r) == boss_key:
            col = C64_RED  # boss chamber
        elif visited is not None and (c, r) in visited:
            col = (74, 80, 96)
        else:
            col = C64_DARK_GRAY
        pygame.draw.rect(panel, col, (rx, ry, cell_w, cell_h))
        pygame.draw.rect(panel, C64_LIGHT_GRAY, (rx, ry, cell_w, cell_h), 1)
    surf.blit(panel, (x0, y0))
