"""Particle effects, slash trails, floating text, and camera juice."""

import math
import random
import pygame
from src.engine.iso import grid_to_screen


class Particle:
    def __init__(self, x, y, vx, vy, vz, color, size, life, gravity=180.0):
        self.x = x
        self.y = y
        self.z = 0.0
        self.vx = vx
        self.vy = vy
        self.vz = vz
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life
        self.gravity = gravity

    def update(self, dt: float) -> bool:
        self.life -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vz -= self.gravity * dt
        self.z = max(0.0, self.z + self.vz * dt)
        return self.life > 0

    def draw(self, surf: pygame.Surface, ox: int, oy: int):
        alpha = max(0, min(255, int(255 * (self.life / self.max_life))))
        py = int(self.y - self.z + oy)
        px = int(self.x + ox)
        r = max(1, int(self.size * (0.5 + 0.5 * (self.life / self.max_life))))
        if alpha > 20:
            s = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.color[:3], alpha), (r + 1, r + 1), r)
            surf.blit(s, (px - r - 1, py - r - 1))


class FloatingText:
    def __init__(self, x, y, text, color, life=0.9):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.life = life
        self.max_life = life

    def update(self, dt: float) -> bool:
        self.life -= dt
        self.y -= 28.0 * dt
        return self.life > 0

    def draw(self, surf: pygame.Surface, font: pygame.font.Font, ox: int, oy: int):
        alpha = max(0, min(255, int(255 * (self.life / self.max_life))))
        txt_surf = font.render(self.text, True, self.color)
        txt_surf.set_alpha(alpha)
        surf.blit(txt_surf, (int(self.x - txt_surf.get_width() // 2 + ox), int(self.y + oy)))


class Petal:
    """Cherry blossom petal: drifts down with a sine sway, then fades."""

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.t = random.uniform(0.0, math.tau)
        self.life = random.uniform(3.0, 5.0)
        self.max_life = self.life
        self.color = random.choice([(250, 190, 206), (244, 164, 188), (255, 220, 230)])

    def update(self, dt: float) -> bool:
        self.life -= dt
        self.t += dt * 2.2
        self.x += math.sin(self.t) * 14.0 * dt
        self.y += 16.0 * dt
        return self.life > 0

    def draw(self, surf: pygame.Surface, ox: int, oy: int):
        alpha = max(0, min(255, int(230 * min(1.0, self.life / self.max_life * 2))))
        s = pygame.Surface((5, 4), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (*self.color, alpha), (0, 0, 5, 3))
        surf.blit(s, (int(self.x + ox), int(self.y + oy)))


class SlashTrail:
    def __init__(self, x, y, angle, radius, color, life=0.18):
        self.x = x
        self.y = y
        self.angle = angle
        self.radius = radius
        self.color = color
        self.life = life
        self.max_life = life

    def update(self, dt: float) -> bool:
        self.life -= dt
        return self.life > 0

    def draw(self, surf: pygame.Surface, ox: int, oy: int):
        alpha = max(0, min(255, int(220 * (self.life / self.max_life))))
        s = pygame.Surface((self.radius * 2 + 8, self.radius * 2 + 8), pygame.SRCALPHA)
        cx, cy = self.radius + 4, self.radius + 4
        pts = []
        for i in range(-3, 4):
            a = self.angle + i * 0.28
            px = cx + math.cos(a) * self.radius
            py = cy + math.sin(a) * (self.radius * 0.65)
            pts.append((px, py))
        if len(pts) >= 2:
            pygame.draw.lines(s, (*self.color[:3], alpha), False, pts, 4)
        surf.blit(s, (int(self.x - cx + ox), int(self.y - cy + oy)))


class EffectsManager:
    def __init__(self):
        self.particles: list[Particle] = []
        self.texts: list[FloatingText] = []
        self.slashes: list[SlashTrail] = []
        self.petals: list[Petal] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.hitstop_timer = 0.0

    def trigger_hitstop(self, duration: float = 0.045):
        self.hitstop_timer = max(self.hitstop_timer, duration)

    def trigger_shake(self, intensity: float = 5.0, duration: float = 0.16):
        self.shake_intensity = max(self.shake_intensity, intensity)
        self.shake_timer = max(self.shake_timer, duration)

    def get_shake_offset(self) -> tuple[int, int]:
        if self.shake_timer <= 0:
            return 0, 0
        mag = int(self.shake_intensity * (self.shake_timer / 0.16))
        return random.randint(-mag, mag), random.randint(-mag, mag)

    def spawn_burst(self, col: float, row: float, z: float, color, count=10, speed=75.0):
        sx, sy = grid_to_screen(col, row, z)
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(speed * 0.3, speed)
            self.particles.append(
                Particle(
                    sx, sy,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd * 0.5,
                    random.uniform(30, 90),
                    color,
                    random.randint(2, 4),
                    random.uniform(0.22, 0.48),
                )
            )

    def spawn_floating_text(self, col: float, row: float, z: float, text: str, color):
        sx, sy = grid_to_screen(col, row, z + 0.9)
        self.texts.append(FloatingText(sx, sy, text, color))

    def spawn_petal(self, x: float, y: float):
        if len(self.petals) < 90:
            self.petals.append(Petal(x, y))

    def spawn_slash(self, col: float, row: float, z: float, angle: float, color, radius=26):
        sx, sy = grid_to_screen(col, row, z + 0.45)
        self.slashes.append(SlashTrail(sx, sy, angle, radius, color))

    def update(self, dt: float):
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
        self.particles = [p for p in self.particles if p.update(dt)]
        self.texts = [t for t in self.texts if t.update(dt)]
        self.slashes = [s for s in self.slashes if s.update(dt)]
        self.petals = [p for p in self.petals if p.update(dt)]

    def draw(self, surf: pygame.Surface, font: pygame.font.Font, ox: int, oy: int):
        for pt in self.petals:
            pt.draw(surf, ox, oy)
        for s in self.slashes:
            s.draw(surf, ox, oy)
        for p in self.particles:
            p.draw(surf, ox, oy)
        for t in self.texts:
            t.draw(surf, font, ox, oy)
