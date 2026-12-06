"""Player (Armakuni), enemies with telegraphed attacks / parries, ranged bolts, bosses, shuriken."""

import math
import random

from src.engine.constants import WEAPONS, C64_WHITE, C64_RED, C64_CYAN, GOLD  # noqa: F401 (re-exported palette)
from src.engine.sprites import FACINGS8


def vec_to_iso_facing(dc: float, dr: float) -> str:
    """Map a grid-space direction to one of 8 on-screen compass facings.

    Grid +col is screen down-right and +row is screen down-left, so the screen
    vector is (dc - dr, (dc + dr) / 2). The result indexes the 8 sprite facings.
    """
    sx = dc - dr
    sy = (dc + dr) * 0.5
    if abs(sx) < 1e-9 and abs(sy) < 1e-9:
        return "S"
    idx = round(math.atan2(sy, sx) / (math.pi / 4)) % 8
    return FACINGS8[idx]


class Shuriken:
    def __init__(self, col: float, row: float, dc: float, dr: float, owner: str = "player", damage: int = 16):
        self.col = col
        self.row = row
        mag = math.hypot(dc, dr) or 1.0
        self.vc = (dc / mag) * 9.5
        self.vr = (dr / mag) * 9.5
        self.owner = owner
        self.damage = damage
        self.life = 1.4
        self.spin = 0.0

    def update(self, dt: float) -> bool:
        self.col += self.vc * dt
        self.row += self.vr * dt
        self.life -= dt
        self.spin += dt * 18.0
        return self.life > 0


class EnemyBolt:
    """Arrow or ninja star fired by archers and summoned boss sorcery."""

    def __init__(self, col: float, row: float, dc: float, dr: float, damage: int, speed: float = 5.5, kind: str = "arrow"):
        self.col = col
        self.row = row
        mag = math.hypot(dc, dr) or 1.0
        self.vc = dc / mag * speed
        self.vr = dr / mag * speed
        self.damage = damage
        self.kind = kind
        self.life = 2.6

    def update(self, dt: float) -> bool:
        self.col += self.vc * dt
        self.row += self.vr * dt
        self.life -= dt
        return self.life > 0


class Player:
    def __init__(self, col: float = 2.0, row: float = 6.0):
        self.col = col
        self.row = row
        self.z = 0.0
        self.vz = 0.0
        self.facing = "SE"
        self.dir_vec = (1.0, 0.0)
        self.hp = 150
        self.max_hp = 150
        self.honor = 55  # 0..100 Bushido Honor Meter
        self.score = 0

        self.weapons_owned = ["unarmed", "katana"]
        self.equipped_weapon = "katana"
        self.items: dict[str, int] = {"shuriken": 8, "apple": 3, "key": 0}
        self.active_item = "shuriken"

        self.attack_timer = 0.0
        self.attack_total = 0.2
        self.invuln_timer = 0.0
        self.anim_timer = 0.0
        self.frame = 0
        self.step_timer = 0.0
        self.moving = False
        self.in_combat = False
        self.max_stamina = 100.0
        self.stamina = 100.0
        self.blocking = False
        self.stun = 0.0       # seconds unable to attack or block after a guard breaks
        self.riposte = 0.0    # seconds during which the next blow is a double-damage counter

    def cycle_weapon(self):
        idx = self.weapons_owned.index(self.equipped_weapon)
        self.equipped_weapon = self.weapons_owned[(idx + 1) % len(self.weapons_owned)]

    def set_weapon(self, name: str):
        if name in self.weapons_owned:
            self.equipped_weapon = name

    def cycle_item(self):
        keys = ["shuriken", "apple", "key", "fragment"]
        idx = keys.index(self.active_item) if self.active_item in keys else 0
        self.active_item = keys[(idx + 1) % len(keys)]

    def adjust_honor(self, delta: int):
        self.honor = max(0, min(100, self.honor + delta))

    def jump(self):
        if self.z <= 0.01:
            self.vz = 6.8

    def attack_phase(self) -> int:
        """0 = wind-up, 1 = strike, 2 = recovery (for the attack animation)."""
        if self.attack_total <= 0:
            return 2
        prog = 1.0 - self.attack_timer / self.attack_total
        return 0 if prog < 0.3 else (1 if prog < 0.6 else 2)

    def can_act(self) -> bool:
        return self.stun <= 0

    def update_physics(self, dt: float, moving: bool):
        self.moving = moving
        if self.stun > 0:
            self.stun = max(0.0, self.stun - dt)
        if self.riposte > 0:
            self.riposte = max(0.0, self.riposte - dt)
        if self.attack_timer > 0:
            self.attack_timer = max(0.0, self.attack_timer - dt)
        if self.invuln_timer > 0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)

        if self.z > 0 or self.vz != 0:
            self.vz -= 18.5 * dt
            self.z += self.vz * dt
            if self.z <= 0:
                self.z = 0.0
                self.vz = 0.0

        if moving:
            self.anim_timer += dt
            if self.anim_timer >= 0.11:
                self.anim_timer = 0.0
                self.frame = (self.frame + 1) % 4
            self.step_timer += dt
        else:
            self.frame = 0
            self.step_timer = 0.2


class Enemy:
    """Enemies telegraph attacks with a windup. Attacks during windup are parried.

    Ranged units (archers) keep distance and fire bolts. Bosses have two phases:
    at 50% HP they summon shadow ninjas, at 25% HP they enrage (faster, fire rings).
    """

    STATS = {
        "samurai": {"name": "Samurai", "hp": 36, "speed": 2.0, "damage": 10, "range": 1.25, "armed": True, "score": 150, "parry": 0.55, "windup": 0.45},
        "shadow_ninja": {"name": "Shadow Ninja", "hp": 30, "speed": 2.8, "damage": 9, "range": 1.15, "armed": True, "score": 200, "parry": 0.25, "windup": 0.30},
        "guardian": {"name": "Temple Guardian", "hp": 55, "speed": 1.6, "damage": 14, "range": 1.45, "armed": True, "score": 250, "parry": 0.6, "windup": 0.6},
        "archer": {"name": "Ashigaru Archer", "hp": 24, "speed": 1.7, "damage": 8, "range": 7.0, "armed": True, "score": 220, "ranged": True, "parry": 0.0, "windup": 0.55},
        "warden": {"name": "Iron Warden", "hp": 120, "speed": 1.8, "damage": 16, "range": 1.55, "armed": True, "score": 600, "parry": 0.5, "windup": 0.6, "boss": True},
        "spirit": {"name": "Bound Spirit", "hp": 200, "speed": 2.0, "damage": 20, "range": 1.7, "armed": True, "score": 1500, "parry": 0.0, "windup": 0.55, "boss": True},
        "kunitoki": {"name": "Shogun Kunitoki", "hp": 170, "speed": 2.2, "damage": 18, "range": 1.60, "armed": True, "score": 1000, "parry": 0.45, "windup": 0.5, "boss": True},
    }

    # Set from the chosen difficulty (see Game.set_difficulty).
    PARRY_WINDOW = 0.30
    WINDUP_MULT = 1.0

    def __init__(self, kind: str, col: float, row: float):
        st = self.STATS[kind]
        self.kind = kind
        self.name = st["name"]
        self.col = col
        self.row = row
        self.z = 0.0
        self.hp = st["hp"]
        self.max_hp = st["hp"]
        self.speed = st["speed"]
        self.base_speed = st["speed"]
        self.damage = st["damage"]
        self.range = st["range"]
        self.armed = st["armed"]
        self.score_value = st["score"]
        self.ranged = st.get("ranged", False)
        self.parry_chance = st["parry"]
        self.windup_time = st["windup"] * Enemy.WINDUP_MULT
        self.bleed_t = 0.0
        self.bleed_dps = 0.0
        self.yielded = False  # a spared boss stops fighting
        self.is_boss = st.get("boss", False)
        self.facing = "SW"
        self.attack_cd = 0.0
        self.hit_flash = 0.0
        self.anim_timer = 0.0
        self.frame = 0
        self.engaged = False
        # AI state
        self.windup = 0.0            # >0 while telegraphing an attack
        self.stagger = 0.0           # >0 after a parry: cannot act
        self.attacking = 0.0         # visual timer for strike pose
        self.phase = 1
        self.ring_cd = 0.0
        self.pending_spawns: list[tuple[str, float, float]] = []
        self.pending_bolts: list[EnemyBolt] = []
        self.events: list[str] = []  # 'parry', 'summon', 'enrage', 'shot'

    @property
    def guarding(self) -> bool:
        return self.windup > 0

    def in_parry_window(self) -> bool:
        """True while a telegraphed strike is close enough that a blow now parries it."""
        return 0.0 < self.windup <= Enemy.PARRY_WINDOW and self.stagger <= 0

    def try_parry(self) -> bool:
        """A player blow that lands inside the parry window parries the strike."""
        if self.in_parry_window():
            self.windup = 0.0
            self.stagger = 0.75
            self.attack_cd = 0.9
            self.events.append("parry")
            return True
        return False

    def apply_bleed(self, chance: float, dps: float, secs: float) -> bool:
        if random.random() < chance:
            self.bleed_t = max(self.bleed_t, secs)
            self.bleed_dps = max(self.bleed_dps, dps)
            return True
        return False

    def _update_phase(self):
        if not self.is_boss:
            return
        frac = self.hp / self.max_hp
        new_phase = 3 if frac <= 0.25 else (2 if frac <= 0.5 else 1)
        if new_phase > self.phase:
            self.phase = new_phase
            if new_phase == 2:
                self.events.append("summon")
                self.pending_spawns.append(("shadow_ninja", self.col + 1.2, self.row))
                self.pending_spawns.append(("shadow_ninja", self.col - 1.2, self.row))
            elif new_phase == 3:
                self.events.append("enrage")
                self.speed = self.base_speed * 1.35
                self.ring_cd = 0.5

    def update(self, dt: float, player: Player, is_walkable_fn) -> int:
        """Advance AI. Returns damage dealt to the player this frame (0 if none)."""
        if self.bleed_t > 0:
            self.bleed_t = max(0.0, self.bleed_t - dt)
            self.hp -= self.bleed_dps * dt
            if self.bleed_t <= 0:
                self.bleed_dps = 0.0
        if self.yielded:
            return 0
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.attack_cd > 0:
            self.attack_cd = max(0.0, self.attack_cd - dt)
        if self.attacking > 0:
            self.attacking = max(0.0, self.attacking - dt)
        if self.stagger > 0:
            self.stagger = max(0.0, self.stagger - dt)
        self._update_phase()

        dc = player.col - self.col
        dr = player.row - self.row
        dist = math.hypot(dc, dr)
        sight = 9.0 if self.ranged else 5.5
        if dist < sight:
            self.engaged = True
        if not self.engaged or dist < 0.01:
            return 0

        self.facing = vec_to_iso_facing(dc, dr)
        if self.stagger > 0:
            self.frame = 0
            return 0

        # Boss fire ring in phase 3
        if self.is_boss and self.phase == 3:
            self.ring_cd -= dt
            if self.ring_cd <= 0:
                self.ring_cd = 3.2
                for k in range(8):
                    a = k * math.pi / 4
                    self.pending_bolts.append(EnemyBolt(self.col, self.row, math.cos(a), math.sin(a), 10, 4.5, "fire"))
                self.events.append("shot")

        # Windup in progress: count down and strike if still in reach
        if self.windup > 0:
            self.windup -= dt
            if self.windup <= 0:
                self.windup = 0.0
                if self.ranged:
                    self.pending_bolts.append(EnemyBolt(self.col, self.row, dc, dr, self.damage))
                    self.events.append("shot")
                    self.attack_cd = 1.6
                    self.attacking = 0.25
                    return 0
                if dist <= self.range * 1.1 and player.invuln_timer <= 0 and player.z < 0.45:
                    self.attack_cd = 0.95 if not self.is_boss else (0.6 if self.phase == 3 else 0.8)
                    self.attacking = 0.25
                    return self.damage
                self.attack_cd = 0.5
            return 0

        if self.ranged:
            if dist < 2.6:
                # back off to keep range
                self._step_towards(-dc, -dr, dt, is_walkable_fn)
                self.frame = (self.frame + 1) % 4
            elif dist > 4.5:
                self._step_towards(dc, dr, dt, is_walkable_fn)
            elif self.attack_cd <= 0 and player.invuln_timer <= 0 and dist <= self.range:
                self.windup = self.windup_time
                self.frame = 0
            return 0

        # Melee
        if dist > self.range * 0.85:
            self._step_towards(dc, dr, dt, is_walkable_fn)
            self.anim_timer += dt
            if self.anim_timer >= 0.14:
                self.anim_timer = 0.0
                self.frame = (self.frame + 1) % 4
            return 0

        self.frame = 0
        if self.attack_cd <= 0 and player.invuln_timer <= 0 and player.z < 0.45:
            windup = self.windup_time * (0.75 if (self.is_boss and self.phase == 3) else 1.0)
            self.windup = windup
        return 0

    def _step_towards(self, dc: float, dr: float, dt: float, is_walkable_fn):
        dist = math.hypot(dc, dr) or 1.0
        step = self.speed * dt
        nc = self.col + (dc / dist) * step
        nr = self.row + (dr / dist) * step
        if is_walkable_fn(nc, self.row):
            self.col = nc
        if is_walkable_fn(self.col, nr):
            self.row = nr
        self.anim_timer += dt
        if self.anim_timer >= 0.14:
            self.anim_timer = 0.0
            self.frame = (self.frame + 1) % 4

    def action(self) -> str:
        """Which animation to show: 'attack' while striking or winding up, else 'walk'."""
        if self.attacking > 0 or self.windup > 0:
            return "attack"
        return "walk"


class Npc:
    """A talkable character. `lines` is shown in order; `choice` offers a yes/no decision."""

    def __init__(self, kind: str, col: float, row: float, name: str, lines: list[str], choice=None):
        self.kind = kind
        self.col = col
        self.row = row
        self.name = name
        self.lines = lines
        self.choice = choice   # (prompt, flag_yes, honor_yes, flag_no, honor_no) or None
        self.talked = False
        self.freed = False     # prisoners: set once freed


class Ally:
    """A freed prisoner who follows the player and fights the nearest enemy.

    Allies are not attacked by enemies: they draw the blows of the enemies they
    engage, but enemies only strike the player (kept simple on purpose).
    """

    def __init__(self, name: str, col: float, row: float):
        self.name = name
        self.kind = "samurai"
        self.col = col
        self.row = row
        self.facing = "S"
        self.frame = 0
        self.anim = 0.0
        self.cd = 0.0
        self.damage = 9
        self.range = 1.4

    def update(self, dt: float, player: Player, enemies: list[Enemy], is_walkable_fn) -> list[tuple[Enemy, int]]:
        """Returns hits as (enemy, damage) for the caller to apply."""
        hits: list[tuple[Enemy, int]] = []
        self.cd = max(0.0, self.cd - dt)
        target = None
        if enemies:
            en = min(enemies, key=lambda e: math.hypot(e.col - self.col, e.row - self.row))
            if math.hypot(en.col - self.col, en.row - self.row) <= 6.0:
                target = en
        if target is not None:
            dc, dr = target.col - self.col, target.row - self.row
            dist = math.hypot(dc, dr) or 1.0
            self.facing = vec_to_iso_facing(dc, dr)
            if dist > self.range * 0.85:
                self._step(dc / dist, dr / dist, 2.6 * dt, is_walkable_fn)
            elif self.cd <= 0:
                self.cd = 1.2
                hits.append((target, self.damage))
        else:
            dc, dr = player.col - self.col, player.row - self.row
            dist = math.hypot(dc, dr)
            if dist > 2.5:
                self._step(dc / dist, dr / dist, 3.4 * dt, is_walkable_fn)
        self.anim += dt
        if self.anim > 0.14:
            self.anim = 0.0
            self.frame = (self.frame + 1) % 4
        return hits

    def _step(self, ux: float, uy: float, step: float, is_walkable_fn):
        if is_walkable_fn(self.col + ux * step, self.row):
            self.col += ux * step
        if is_walkable_fn(self.col, self.row + uy * step):
            self.row += uy * step
