"""The three Acts of the Lin-Fen campaign.

Each act is a grid of 12 interconnected 12x12 isometric screens laid out on a
4x3 minimap grid. Screens connect through exits (N/S/E/W), and exits are
guarded by:
  * Gate   - a wooden or stone gate blocking an exit corridor. It opens when the
             player holds the required items (consumed) and all required flags
             are set.
  * Plate  - a pressure plate; stepping on it sets a named flag for the act.
Bosses drop the Ninja Seal when defeated; collecting the seal ends the act.
"""

from src.engine.constants import GRID_COLS, GRID_ROWS
from src.entities.actors import Enemy, Npc


class WorldItem:
    def __init__(self, kind: str, col: float, row: float):
        self.kind = kind
        self.col = col
        self.row = row
        self.collected = False


class Gate:
    """A barrier across one or more cells. Opens when needs are met (see module docs)."""

    def __init__(self, cells, ptype: str, label: str, need_items=None, need_flags=None):
        self.cells = list(cells)
        self.ptype = ptype
        self.label = label
        self.need_items: dict[str, int] = dict(need_items or {})
        self.need_flags: list[str] = list(need_flags or [])
        self.open = False


class ScreenData:
    def __init__(self, key: tuple[int, int], title: str, zone: str):
        self.key = key
        self.title = title
        self.zone = zone
        self.tiles: list[list[str]] = [["grass" for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]
        self.props: list[tuple[str, int, int]] = []  # (prop_type, col, row)
        self.lights: list[tuple[int, int]] = []
        self.enemies: list[Enemy] = []
        self.items: list[WorldItem] = []
        self.exits: dict[str, tuple[int, int]] = {}  # 'N','S','E','W' -> target screen key
        self.shrine_locked: bool = False
        self.gates: list[Gate] = []
        self.plates: list[tuple[int, int, str]] = []  # (col, row, flag)
        self.npcs: list[Npc] = []
        self.dark: int = 0  # extra darkness overlay strength (0-255), for caves and nights


class Act:
    def __init__(self, number: int, title: str, screens, start_key, start_pos, crawl, boss_key, final: bool):
        self.number = number
        self.title = title
        self.screens = screens
        self.start_key = start_key
        self.start_pos = start_pos
        self.crawl = crawl
        self.boss_key = boss_key
        self.final = final


# ----------------------------------------------------------------- helpers
def _fill(tiles, kind: str):
    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            tiles[r][c] = kind


def _rect(sc: ScreenData, kind: str, c0: int, r0: int, c1: int, r1: int):
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            sc.tiles[r][c] = kind


def _river(sc: ScreenData, c0: int, c1: int, step_rows=(5, 6), r0=0, r1=GRID_ROWS - 1):
    """Water channel across columns c0..c1, with stepping stones on step_rows."""
    _rect(sc, "water", c0, r0, c1, r1)
    for c in range(c0, c1 + 1):
        for r in step_rows:
            sc.tiles[r][c] = "stepping"


def _border(sc: ScreenData, prop: str = "pine"):
    """Perimeter walls. Sides with an exit get a 2-cell gap at cells 5 and 6."""
    for i in range(GRID_COLS):
        gap = i in (5, 6)
        if not (gap and "N" in sc.exits):
            sc.props.append((prop, i, 0))
        if not (gap and "S" in sc.exits):
            sc.props.append((prop, i, GRID_ROWS - 1))
        if not (gap and "W" in sc.exits):
            sc.props.append((prop, 0, i))
        if not (gap and "E" in sc.exits):
            sc.props.append((prop, GRID_COLS - 1, i))


def _enemies(sc: ScreenData, specs):
    for kind, c, r in specs:
        sc.enemies.append(Enemy(kind, c, r))


def _items(sc: ScreenData, specs):
    for kind, c, r in specs:
        sc.items.append(WorldItem(kind, c, r))


def _props(sc: ScreenData, specs):
    sc.props.extend(specs)


def _gate(sc: ScreenData, cells, ptype, label, need_items=None, need_flags=None):
    g = Gate(cells, ptype, label, need_items, need_flags)
    sc.gates.append(g)
    for c, r in cells:
        sc.props.append((ptype, c, r))


def _plate(sc: ScreenData, c: int, r: int, flag: str):
    sc.plates.append((c, r, flag))
    sc.props.append(("plate", c, r))


def _mk(key, title, zone, exits):
    sc = ScreenData(key, title, zone)
    sc.exits = exits
    return sc


# ================================================================== ACT I
def build_act_one_screens() -> dict[tuple[int, int], ScreenData]:
    screens: dict[tuple[int, int], ScreenData] = {}

    # --- ZONE 1: THE ROCKY SHORE & WASTELANDS ---
    s0 = _mk((0, 0), "Landing Beach", "Rocky Shore", {"E": (1, 0)})
    _fill(s0.tiles, "sand")
    for r in range(GRID_ROWS):
        s0.tiles[r][0] = "water"
    _props(s0, [("pine", 2, 2), ("pine", 3, 9), ("fire", 8, 5)])
    s0.lights.append((8, 5))
    _items(s0, [("apple", 4.5, 8.5)])
    _enemies(s0, [("samurai", 8.0, 6.0)])
    screens[(0, 0)] = s0

    s1 = _mk((1, 0), "Rocky Wastelands", "Rocky Shore", {"W": (0, 0), "E": (2, 0)})
    _fill(s1.tiles, "cobble")
    _rect(s1, "sand", 0, 0, GRID_COLS - 1, 0)
    _props(s1, [("castle_wall", 4, 3), ("castle_wall", 4, 4), ("fire", 6, 2), ("pine", 9, 9)])
    s1.lights.append((6, 2))
    _items(s1, [("nunchaku", 6.0, 6.0)])
    _enemies(s1, [("shadow_ninja", 8.5, 5.5)])
    screens[(1, 0)] = s1

    s2 = _mk((2, 0), "River Crossing", "Rocky Shore", {"W": (1, 0), "E": (3, 0)})
    _fill(s2.tiles, "cobble")
    _river(s2, 4, 7, (5, 6))
    _props(s2, [("fire", 3, 4), ("fire", 8, 7)])
    s2.lights.extend([(3, 4), (8, 7)])
    _items(s2, [("shuriken", 2.5, 8.0), ("apple", 8.5, 3.0)])
    screens[(2, 0)] = s2

    s3 = _mk((3, 0), "Shoreline Ruins", "Rocky Shore", {"W": (2, 0), "S": (3, 1)})
    _fill(s3.tiles, "cobble")
    _props(s3, [("house", 7, 2), ("castle_wall", 8, 2), ("torii", 5, 10), ("fire", 4, 8)])
    s3.lights.append((4, 8))
    _items(s3, [("key", 9.0, 3.0)])
    _enemies(s3, [("samurai", 6.5, 6.5), ("archer", 10.0, 9.0)])
    screens[(3, 0)] = s3

    # --- ZONE 2: THE BAMBOO WILDERNESS & SHRINE ---
    s4 = _mk((3, 1), "Bamboo Grove", "Bamboo Wilderness", {"N": (3, 0), "W": (2, 1)})
    _fill(s4.tiles, "grass")
    _rect(s4, "cobble", 2, 6, 9, 6)
    _props(s4, [("bamboo", 2, 2), ("bamboo", 3, 4), ("house", 8, 3), ("bamboo", 9, 8), ("fire", 5, 4)])
    s4.lights.append((5, 4))
    _enemies(s4, [("shadow_ninja", 5.0, 7.0)])
    _items(s4, [("apple", 7.0, 8.5)])
    screens[(3, 1)] = s4

    s5 = _mk((2, 1), "Mist Path & Traps", "Bamboo Wilderness", {"E": (3, 1), "W": (1, 1)})
    _fill(s5.tiles, "grass")
    for c in range(GRID_COLS):
        s5.tiles[5][c] = "cobble"
        s5.tiles[6][c] = "cobble"
    s5.tiles[5][5] = "trap"
    s5.tiles[6][7] = "trap"
    _props(s5, [("bamboo", 2, 2), ("bamboo", 9, 2), ("bamboo", 4, 9)])
    _items(s5, [("bo_staff", 6.0, 3.0)])
    _enemies(s5, [("samurai", 4.0, 6.0)])
    screens[(2, 1)] = s5

    s6 = _mk((1, 1), "Lantern Crossroads", "Bamboo Wilderness", {"E": (2, 1), "W": (0, 1)})
    _fill(s6.tiles, "grass")
    for i in range(GRID_COLS):
        s6.tiles[6][i] = "cobble"
        s6.tiles[i][6] = "cobble"
    _props(s6, [("fire", 4, 4), ("fire", 8, 4), ("fire", 4, 8), ("bamboo", 2, 9)])
    s6.lights.extend([(4, 4), (8, 4), (4, 8)])
    _enemies(s6, [("guardian", 6.0, 6.0), ("archer", 10.0, 2.0)])
    _items(s6, [("apple", 2.5, 2.5), ("tanto", 9.0, 9.0)])
    screens[(1, 1)] = s6

    s7 = _mk((0, 1), "Sacred Shrine Gate", "Bamboo Wilderness", {"E": (1, 1), "S": (0, 2)})
    _fill(s7.tiles, "stone")
    s7.shrine_locked = True
    _props(s7, [("shrine_gate", 5, 10), ("fire", 3, 9), ("fire", 8, 9), ("house", 2, 3)])
    s7.lights.extend([(3, 9), (8, 9)])
    _items(s7, [("apple", 3.0, 5.0)])
    _enemies(s7, [("guardian", 6.0, 7.0)])
    screens[(0, 1)] = s7

    # --- ZONE 3: THE PALACE COURTYARD & INNER SANCTUM ---
    s8 = _mk((0, 2), "Outer Courtyard", "Palace Sanctum", {"N": (0, 1), "E": (1, 2)})
    _fill(s8.tiles, "stone")
    _props(s8, [("torii", 5, 2), ("fire", 3, 5), ("fire", 8, 5), ("castle_wall", 2, 9), ("castle_wall", 9, 9)])
    s8.lights.extend([(3, 5), (8, 5)])
    _enemies(s8, [("samurai", 7.0, 6.0)])
    screens[(0, 2)] = s8

    s9 = _mk((1, 2), "Dojo Approach", "Palace Sanctum", {"W": (0, 2), "E": (2, 2)})
    _fill(s9.tiles, "tatami")
    _props(s9, [("fire", 3, 3), ("fire", 8, 3), ("house", 5, 9)])
    s9.lights.extend([(3, 3), (8, 3)])
    _items(s9, [("katana", 6.0, 4.0)])
    _enemies(s9, [("guardian", 7.5, 6.5)])
    screens[(1, 2)] = s9

    s10 = _mk((2, 2), "Fire Hall", "Palace Sanctum", {"W": (1, 2), "E": (3, 2)})
    _fill(s10.tiles, "tatami")
    _props(s10, [("fire", 2, 2), ("fire", 9, 2), ("fire", 2, 9), ("fire", 9, 9), ("castle_wall", 5, 2)])
    s10.lights.extend([(2, 2), (9, 2), (2, 9), (9, 9)])
    _items(s10, [("apple", 6.0, 2.5)])
    _enemies(s10, [("shadow_ninja", 5.0, 5.0), ("samurai", 7.5, 7.0)])
    screens[(2, 2)] = s10

    s11 = _mk((3, 2), "Inner Sanctum", "Palace Sanctum", {"W": (2, 2)})
    _fill(s11.tiles, "tatami")
    _props(s11, [("torii", 5, 2), ("fire", 2, 4), ("fire", 9, 4), ("fire", 2, 8), ("fire", 9, 8), ("castle_wall", 1, 2), ("castle_wall", 10, 2)])
    s11.lights.extend([(2, 4), (9, 4), (2, 8), (9, 8)])
    _enemies(s11, [("warden", 7.5, 6.0)])
    screens[(3, 2)] = s11

    for sc in screens.values():
        _border(sc, "pine" if sc.zone != "Palace Sanctum" else "castle_wall")
    return screens


# ================================================================== ACT II
def build_act_two_screens() -> dict[tuple[int, int], ScreenData]:
    """ACT II: The Palace Gardens & Dungeons.

    Progression is linear through two gates:
      Garden -> Palace Gate (2 fragments) -> Courtyard -> Dungeon Gate (plates) ->
      Dungeon Hall -> Vault Gate (key) -> Hall of Blades (Iron Warden boss).
    """
    s = {}

    a = _mk((0, 0), "Garden Gate", "Cherry Gardens", {"E": (1, 0), "S": (0, 1)})
    _fill(a.tiles, "gravel")
    _props(a, [("cherry", 2, 2), ("cherry", 8, 3), ("cherry", 3, 8), ("ishidoro", 6, 6)])
    a.lights.append((6, 6))
    _items(a, [("fragment", 1.5, 8.5)])  # was under the cherry at (3,8)
    _enemies(a, [("archer", 8.0, 7.0)])
    s[(0, 0)] = a

    b = _mk((1, 0), "Cherry Lane", "Cherry Gardens", {"W": (0, 0), "E": (2, 0), "S": (1, 1)})
    _fill(b.tiles, "gravel")
    _rect(b, "stone", 0, 6, GRID_COLS - 1, 6)
    _props(b, [("cherry", 5, 2), ("cherry", 9, 9), ("ishidoro", 3, 4), ("ishidoro", 8, 4)])
    b.lights.extend([(3, 4), (8, 4)])
    _items(b, [("fragment", 8.5, 2.5), ("nunchaku", 6.5, 9.5)])
    _enemies(b, [("samurai", 6.0, 8.0), ("archer", 9.5, 9.0)])
    s[(1, 0)] = b

    c = _mk((2, 0), "Moon Pond", "Cherry Gardens", {"W": (1, 0), "E": (3, 0), "S": (2, 1)})
    _fill(c.tiles, "grass")
    _river(c, 3, 8, (5, 6), 0, 8)
    _props(c, [("ishidoro", 1, 2), ("ishidoro", 10, 9), ("cherry", 9, 2)])
    c.lights.extend([(1, 2), (10, 9)])
    _enemies(c, [("shadow_ninja", 3.0, 9.0)])
    _gate(c, [(5, 10), (6, 10)], "gate_stone", "PALACE GATE (2 fragments)", need_items={"fragment": 2})
    s[(2, 0)] = c

    d = _mk((3, 0), "Lantern Walk", "Cherry Gardens", {"W": (2, 0), "S": (3, 1)})
    _fill(d.tiles, "stone")
    _props(d, [("ishidoro", 2, 2), ("ishidoro", 9, 2), ("ishidoro", 2, 9), ("ishidoro", 9, 9), ("cherry", 6, 4)])
    d.lights.extend([(2, 2), (9, 2), (2, 9), (9, 9)])
    _items(d, [("apple", 6.0, 6.0), ("kusarigama", 2.5, 8.5)])
    _enemies(d, [("samurai", 7.0, 4.0), ("shadow_ninja", 3.0, 8.0)])
    d.npcs.append(Npc("geisha", 5.5, 4.5, "Kikuno", [
        "Armakuni. Sit. You have blood on your sleeve.",
        "The palace patrols change at the second bell. I know",
        "the times because my guests tell me everything.",
        "The Koga prisoners are kept in the dungeon hall.",
        "I will give you the palace plans. In return, free them.",
    ], choice=("Will you free the prisoners? [Y] Yes  [N] No", "prisoners_quest", 5, "refused", -5)))
    s[(3, 0)] = d

    e = _mk((3, 1), "Shrine of Keys", "Cherry Gardens", {"N": (3, 0)})
    _fill(e.tiles, "tatami")
    _props(e, [("fire", 3, 3), ("fire", 8, 3), ("fire", 3, 8), ("fire", 8, 8)])
    e.lights.extend([(3, 3), (8, 3), (3, 8), (8, 8)])
    _items(e, [("key", 9.0, 3.0)])
    _enemies(e, [("shadow_ninja", 5.0, 8.0)])
    s[(3, 1)] = e

    f = _mk((2, 1), "Palace Courtyard", "Palace Dungeons", {"N": (2, 0), "S": (2, 2)})
    _fill(f.tiles, "tatami")
    _rect(f, "wood_floor", 3, 4, 8, 7)
    _props(f, [("palace", 3, 0), ("torii", 9, 6), ("fire", 1, 4), ("fire", 10, 4)])
    f.lights.extend([(1, 4), (10, 4)])
    _enemies(f, [("archer", 9.0, 3.0), ("archer", 3.0, 8.0), ("guardian", 6.5, 9.0)])
    _plate(f, 3, 3, "plate_a")
    _plate(f, 8, 8, "plate_b")
    _gate(f, [(5, 10), (6, 10)], "gate_stone", "DUNGEON GATE (plates)", need_flags=["plate_a", "plate_b"])
    s[(2, 1)] = f

    g = _mk((2, 2), "Dungeon Hall", "Palace Dungeons", {"N": (2, 1), "E": (3, 2)})
    _fill(g.tiles, "stone")
    _props(g, [("castle_wall", 4, 4), ("castle_wall", 8, 4), ("fire", 6, 2), ("fire", 6, 9)])
    g.lights.extend([(6, 2), (6, 9)])
    _items(g, [("apple", 3.0, 9.0)])
    _enemies(g, [("shadow_ninja", 4.0, 4.0), ("archer", 8.0, 8.0), ("guardian", 6.0, 6.0)])
    _gate(g, [(10, 5), (10, 6)], "gate_stone", "VAULT GATE (key)", need_items={"key": 1})
    g.npcs.append(Npc("prisoner", 2.5, 4.5, "Prisoner", ["Ninja of Lin-Fen! Break these chains!"]))
    g.npcs.append(Npc("prisoner", 9.5, 9.0, "Prisoner", ["Hurry, the guards are coming back."]))
    s[(2, 2)] = g

    h = _mk((3, 2), "Hall of Blades", "Palace Dungeons", {"W": (2, 2)})
    _fill(h.tiles, "wood_floor")
    _props(h, [("torii", 5, 1), ("fire", 2, 4), ("fire", 9, 4), ("palace", 4, 9)])
    h.lights.extend([(2, 4), (9, 4)])
    _enemies(h, [("warden", 7.0, 6.0), ("guardian", 3.5, 3.5)])
    s[(3, 2)] = h

    i = _mk((1, 1), "Lotus Pond", "Cherry Gardens", {"N": (1, 0), "W": (0, 1), "S": (1, 2)})
    _fill(i.tiles, "grass")
    _rect(i, "water", 3, 3, 8, 8)  # central pond; routes wrap around it
    _props(i, [("cherry", 10, 2), ("bamboo", 1, 9)])
    _enemies(i, [("archer", 1.5, 5.5)])
    _items(i, [("apple", 9.0, 9.0)])
    s[(1, 1)] = i

    j = _mk((0, 1), "Garden Pavilion", "Cherry Gardens", {"N": (0, 0), "E": (1, 1), "S": (0, 2)})
    _fill(j.tiles, "gravel")
    _props(j, [("house", 2, 2), ("ishidoro", 7, 7), ("cherry", 9, 9)])
    j.lights.append((7, 7))
    _items(j, [("apple", 6.0, 6.0)])
    _enemies(j, [("archer", 3.0, 8.0)])
    s[(0, 1)] = j

    k = _mk((0, 2), "Stone Garden", "Palace Dungeons", {"N": (0, 1), "E": (1, 2)})
    _fill(k.tiles, "stone")
    _rect(k, "gravel", 3, 3, 8, 8)
    _props(k, [("ishidoro", 6, 5), ("cherry", 2, 9)])
    k.lights.append((6, 5))
    _enemies(k, [("guardian", 8.0, 2.5)])
    s[(0, 2)] = k

    m = _mk((1, 2), "Ossuary Crypt", "Palace Dungeons", {"N": (1, 1), "W": (0, 2)})
    _fill(m.tiles, "stone")
    _props(m, [("fire", 3, 3), ("fire", 8, 8), ("castle_wall", 5, 5)])
    m.lights.extend([(3, 3), (8, 8)])
    _items(m, [("apple", 9.0, 2.0)])
    _enemies(m, [("shadow_ninja", 4.0, 8.0), ("shadow_ninja", 9.0, 6.0)])
    s[(1, 2)] = m

    for sc in s.values():
        _border(sc, "castle_wall" if sc.zone == "Palace Dungeons" else "pine")
    return s


# ================================================================== ACT III
def build_act_three_screens() -> dict[tuple[int, int], ScreenData]:
    """ACT III: Shogun Kunitoki's Inner Keep.

    Progression: Bailey -> Ramparts -> Moat Bridge (lever A from Lever Tower) ->
    Inner Yard (levers B from Watch Room and C from Ramparts Annex) ->
    Keep Vestibule -> Throne Gate (2 fragments) -> Throne Hall (Kunitoki).
    """
    s = {}

    a = _mk((0, 0), "Keep Bailey", "Kunitoki's Keep", {"E": (1, 0), "S": (0, 1)})
    _fill(a.tiles, "stone")
    _props(a, [("castle_wall", 2, 2), ("castle_wall", 9, 2), ("fire", 5, 7)])
    a.lights.append((5, 7))
    _items(a, [("apple", 3.0, 9.0)])
    _enemies(a, [("samurai", 7.0, 6.0), ("samurai", 9.0, 9.0)])
    s[(0, 0)] = a

    b = _mk((1, 0), "Ramparts", "Kunitoki's Keep", {"W": (0, 0), "E": (2, 0), "S": (1, 1)})
    _fill(b.tiles, "stone")
    _props(b, [("castle_wall", 2, 2), ("castle_wall", 8, 9), ("torii", 5, 5)])
    _enemies(b, [("archer", 3.0, 3.0), ("archer", 9.0, 3.0), ("guardian", 6.0, 8.0)])
    _items(b, [("naginata", 9.0, 9.0)])
    s[(1, 0)] = b

    c = _mk((2, 0), "Moat Bridge", "Kunitoki's Keep", {"W": (1, 0), "E": (3, 0), "S": (2, 1)})
    _fill(c.tiles, "stone")
    _river(c, 3, 8, (5, 6), 0, 8)
    c.tiles[4][1] = "trap"
    c.tiles[8][10] = "trap"
    _props(c, [("fire", 2, 2), ("fire", 9, 9)])
    c.lights.extend([(2, 2), (9, 9)])
    _gate(c, [(5, 10), (6, 10)], "gate_stone", "BRIDGE GATE (lever A)", need_flags=["lever_a"])
    s[(2, 0)] = c

    d = _mk((3, 0), "Lever Tower", "Kunitoki's Keep", {"W": (2, 0), "S": (3, 1)})
    _fill(d.tiles, "wood_floor")
    _plate(d, 6, 6, "lever_a")
    _props(d, [("torii", 8, 3), ("fire", 2, 2)])
    d.lights.append((2, 2))
    _enemies(d, [("shadow_ninja", 3.5, 8.0), ("guardian", 8.5, 8.5)])
    s[(3, 0)] = d

    e = _mk((3, 1), "Watch Room", "Kunitoki's Keep", {"N": (3, 0)})
    _fill(e.tiles, "wood_floor")
    _plate(e, 6, 6, "lever_b")
    _items(e, [("fragment", 9.0, 3.0)])
    _props(e, [("fire", 3, 3), ("fire", 9, 9)])
    e.lights.extend([(3, 3), (9, 9)])
    _enemies(e, [("archer", 5.0, 3.0)])
    s[(3, 1)] = e

    f = _mk((2, 1), "Inner Yard", "Kunitoki's Keep", {"N": (2, 0), "S": (2, 2)})
    _fill(f.tiles, "gravel")
    _rect(f, "stone", 3, 3, 8, 8)
    _props(f, [("castle_wall", 1, 1), ("castle_wall", 10, 1), ("ishidoro", 5, 5)])
    f.lights.append((5, 5))
    _enemies(f, [("guardian", 6.0, 4.0), ("shadow_ninja", 2.5, 8.0), ("archer", 9.5, 9.5)])
    _gate(f, [(5, 10), (6, 10)], "gate_stone", "INNER GATE (levers B + C)", need_flags=["lever_b", "lever_c"])
    s[(2, 1)] = f

    g = _mk((1, 1), "Ramparts Annex", "Kunitoki's Keep", {"N": (1, 0), "W": (0, 1), "S": (1, 2)})
    _fill(g.tiles, "stone")
    _plate(g, 6, 6, "lever_c")
    _props(g, [("castle_wall", 3, 3), ("castle_wall", 8, 8), ("fire", 9, 3)])
    g.lights.append((9, 3))
    _items(g, [("apple", 2.0, 9.0)])
    _enemies(g, [("samurai", 4.0, 8.0)])
    s[(1, 1)] = g

    h = _mk((0, 1), "Scroll Vault", "Kunitoki's Keep", {"N": (0, 0), "E": (1, 1), "S": (0, 2)})
    _fill(h.tiles, "wood_floor")
    _props(h, [("house", 2, 2), ("fire", 7, 7)])
    h.lights.append((7, 7))
    _items(h, [("fragment", 9.0, 9.0), ("tanto", 2.5, 9.0)])
    _enemies(h, [("archer", 5.0, 5.0)])
    s[(0, 1)] = h

    i = _mk((0, 2), "Walled Garden", "Kunitoki's Keep", {"N": (0, 1), "E": (1, 2)})
    _fill(i.tiles, "gravel")
    _props(i, [("cherry", 2, 2), ("cherry", 8, 8), ("ishidoro", 5, 5)])
    _enemies(i, [("shadow_ninja", 7.0, 4.0), ("guardian", 4.0, 8.0)])
    s[(0, 2)] = i

    j = _mk((1, 2), "Ash Corridor", "Kunitoki's Keep", {"N": (1, 1), "W": (0, 2)})
    _fill(j.tiles, "stone")
    _props(j, [("fire", 3, 3), ("fire", 8, 8)])
    j.lights.extend([(3, 3), (8, 8)])
    _enemies(j, [("archer", 9.0, 4.0), ("shadow_ninja", 4.0, 8.0)])
    s[(1, 2)] = j

    k = _mk((2, 2), "Keep Vestibule", "Kunitoki's Keep", {"N": (2, 1), "E": (3, 2)})
    _fill(k.tiles, "tatami")
    _props(k, [("castle_wall", 3, 9), ("castle_wall", 8, 9), ("fire", 2, 4), ("fire", 9, 4)])
    k.lights.extend([(2, 4), (9, 4)])
    _enemies(k, [("samurai", 6.0, 6.0), ("archer", 9.0, 2.0)])
    _gate(k, [(10, 5), (10, 6)], "gate_stone", "THRONE GATE (2 fragments)", need_items={"fragment": 2})
    s[(2, 2)] = k

    m = _mk((3, 2), "Throne Hall", "Kunitoki's Keep", {"W": (2, 2)})
    _fill(m.tiles, "wood_floor")
    _props(m, [("torii", 5, 1), ("fire", 2, 3), ("fire", 9, 3), ("fire", 2, 9), ("fire", 9, 9)])
    m.lights.extend([(2, 3), (9, 3), (2, 9), (9, 9)])
    _enemies(m, [("kunitoki", 7.5, 6.0)])
    s[(3, 2)] = m

    for sc in s.values():
        _border(sc, "castle_wall")
    return s


# ================================================================== ACT IV
def build_act_four_screens() -> dict[tuple[int, int], ScreenData]:
    """ACT IV: The Ancestors' Shrine.

    Stages: Torii Path (0,0)-(3,0) -> Fragment Shelf and Lower Cave (0,1),(0,2) ->
    Scroll Cave (2,1) -> Gorge Edge (2,2) behind the Gorge Gate (1 fragment) ->
    Spirit Shrine (3,2), the Bound Spirit.
    Dark caves carry an extra darkness overlay; the gorge is a fall hazard.
    """
    s = {}

    a = _mk((0, 0), "Torii Foot", "Ancestors' Shrine", {"E": (1, 0), "S": (0, 1)})
    _fill(a.tiles, "stone")
    _props(a, [("torii", 3, 2), ("torii", 8, 2), ("cherry", 2, 8), ("ishidoro", 9, 8)])
    a.lights.append((9, 8))
    _enemies(a, [("archer", 8.0, 6.0), ("shadow_ninja", 3.0, 6.0)])
    s[(0, 0)] = a

    b = _mk((1, 0), "Torii Path I", "Ancestors' Shrine", {"W": (0, 0), "E": (2, 0)})
    _fill(b.tiles, "stone")
    _rect(b, "gravel", 0, 5, GRID_COLS - 1, 6)
    _props(b, [("torii", 2, 3), ("torii", 6, 3), ("torii", 10, 3)])
    _enemies(b, [("shadow_ninja", 5.0, 8.0), ("shadow_ninja", 8.0, 8.5)])
    _items(b, [("apple", 4.0, 9.0)])
    s[(1, 0)] = b

    c = _mk((2, 0), "Torii Path II", "Ancestors' Shrine", {"W": (1, 0), "E": (3, 0)})
    _fill(c.tiles, "stone")
    _rect(c, "gravel", 0, 5, GRID_COLS - 1, 6)
    _props(c, [("torii", 3, 2), ("torii", 8, 2), ("cherry", 9, 9)])
    _enemies(c, [("guardian", 6.0, 8.0), ("archer", 9.0, 3.0)])
    s[(2, 0)] = c

    d = _mk((3, 0), "Ridge Shrine", "Ancestors' Shrine", {"W": (2, 0), "S": (3, 1)})
    _fill(d.tiles, "tatami")
    _props(d, [("palace", 4, 6), ("ishidoro", 1, 1), ("ishidoro", 10, 1)])
    d.lights.extend([(1, 1), (10, 1)])
    _items(d, [("apple", 9.0, 9.0)])
    _enemies(d, [("samurai", 7.0, 3.0)])
    s[(3, 0)] = d

    e = _mk((3, 1), "Offering Hall", "Ancestors' Shrine", {"N": (3, 0)})
    _fill(e.tiles, "wood_floor")
    _props(e, [("fire", 3, 3), ("fire", 8, 3)])
    e.lights.extend([(3, 3), (8, 3)])
    _items(e, [("fragment", 9.0, 9.0)])
    _enemies(e, [("shadow_ninja", 5.0, 5.0)])
    s[(3, 1)] = e

    f = _mk((2, 1), "Scroll Cave", "Ancestors' Shrine", {"W": (1, 1), "S": (2, 2)})
    _fill(f.tiles, "cave")
    f.dark = 140
    _props(f, [("ishidoro", 4, 4), ("ishidoro", 8, 7)])
    f.lights.extend([(4, 4), (8, 7)])
    _items(f, [("apple", 2.5, 2.5), ("tanto", 9.0, 2.0)])
    _enemies(f, [("shadow_ninja", 5.0, 3.0), ("shadow_ninja", 8.0, 8.0), ("archer", 3.0, 8.0)])
    s[(2, 1)] = f

    g = _mk((1, 1), "Cave Hall", "Ancestors' Shrine", {"E": (2, 1), "W": (0, 1), "S": (1, 2)})
    _fill(g.tiles, "cave")
    g.dark = 110
    _props(g, [("castle_wall", 3, 3), ("castle_wall", 8, 8)])
    _enemies(g, [("archer", 8.0, 2.0), ("guardian", 5.0, 6.0)])
    s[(1, 1)] = g

    h = _mk((0, 1), "Fragment Shelf", "Ancestors' Shrine", {"N": (0, 0), "E": (1, 1), "S": (0, 2)})
    _fill(h.tiles, "wood_floor")
    _props(h, [("house", 2, 2), ("ishidoro", 7, 7)])
    h.lights.append((7, 7))
    _items(h, [("fragment", 8.5, 8.5), ("apple", 3.0, 8.0)])
    _enemies(h, [("archer", 4.0, 4.0)])
    s[(0, 1)] = h

    i = _mk((0, 2), "Lower Cave", "Ancestors' Shrine", {"N": (0, 1), "E": (1, 2)})
    _fill(i.tiles, "cave")
    i.dark = 130
    _enemies(i, [("shadow_ninja", 6.0, 6.0), ("guardian", 3.0, 8.0)])
    s[(0, 2)] = i

    j = _mk((1, 2), "Dark Pool", "Ancestors' Shrine", {"N": (1, 1), "W": (0, 2), "E": (2, 2)})
    _fill(j.tiles, "cave")
    j.dark = 120
    _rect(j, "water", 3, 2, 8, 4)
    for c in range(3, 9):
        j.tiles[6][c] = "stepping"  # causeway across the pool
    _enemies(j, [("archer", 9.0, 9.0)])
    s[(1, 2)] = j

    k = _mk((2, 2), "Gorge Edge", "Ancestors' Shrine", {"N": (2, 1), "W": (1, 2), "E": (3, 2)})
    _fill(k.tiles, "stone")
    _rect(k, "gorge", 4, 0, 7, GRID_ROWS - 1)
    _rect(k, "stone", 5, 0, 6, 4)  # stone path from the north gap down to the bridge
    _rect(k, "bridge", 4, 5, 7, 6)
    k.dark = 60
    _props(k, [("torii", 2, 2), ("ishidoro", 9, 2)])
    k.lights.append((9, 2))
    _enemies(k, [("shadow_ninja", 2.5, 8.0), ("samurai", 8.5, 8.5)])
    _gate(k, [(10, 5), (10, 6)], "gate_stone", "GORGE GATE (1 fragment)", need_items={"fragment": 1})
    s[(2, 2)] = k

    m = _mk((3, 2), "Spirit Shrine", "Ancestors' Shrine", {"W": (2, 2)})
    _fill(m.tiles, "stone")
    _props(m, [("torii", 5, 1), ("fire", 2, 3), ("fire", 9, 3)])
    m.lights.extend([(2, 3), (9, 3)])
    m.dark = 80
    _enemies(m, [("spirit", 7.5, 6.0)])
    s[(3, 2)] = m

    for sc in s.values():
        _border(sc, "pine")
    return s


# ---------------------------------------------------------------- campaign
ACT_CRAWLS = {
    1: [
        "ACT I: THE ISLAND OF LIN-FEN",
        "",
        "Shogun Kunitoki's samurai came at dawn. They burned the",
        "clan halls of Lin-Fen and took the Koga Scrolls.",
        "",
        "Armakuni returned from the mountains to find the village",
        "ash, and his sister Mizuki dead on the shrine steps.",
        "",
        "Vengeance is the only path left. Break the Warden",
        "who guards the Inner Sanctum, and take the seal.",
        "",
        "Press [SPACE] or [ENTER] to land on the shore...",
    ],
    2: [
        "ACT II: THE PALACE GARDENS & DUNGEONS",
        "",
        "Beyond the cherry gardens lies the palace of Kunitoki.",
        "In the pleasure quarter, the geisha Kikuno keeps a",
        "teahouse where ninja of the old clans once hid.",
        "",
        "She offers tea, a safe room, and the palace plans.",
        "Her price is simple: free the prisoners in the dungeons.",
        "",
        "Press [SPACE] or [ENTER] to enter the gardens...",
    ],
    3: [
        "ACT III: SHOGUN KUNITOKI'S INNER KEEP",
        "",
        "Lever towers unbar the moat bridge and the inner gate.",
        "Kunitoki waits on the throne, the Koga Scrolls at his",
        "side. He binds the dead of Lin-Fen to his will.",
        "",
        "You may spare him when he falls. Mercy has a price.",
        "",
        "Press [SPACE] or [ENTER] to climb the keep...",
    ],
    4: [
        "ACT IV: THE ANCESTORS' SHRINE",
        "",
        "Behind the torii gates the mountain shrine holds the",
        "spirit of the first Lin-Fen master, bound by the scrolls.",
        "Cross the caves and the gorge, and face the Bound Spirit.",
        "",
        "Break the binding, or destroy what is bound.",
        "",
        "Press [SPACE] or [ENTER] to climb the mountain...",
    ],
}


def build_act(number: int) -> Act:
    if number == 1:
        return Act(1, "Act I: The Island of Lin-Fen", build_act_one_screens(), (0, 0), (2.5, 6.0),
                   ACT_CRAWLS[1], (3, 2), False)
    if number == 2:
        return Act(2, "Act II: The Palace Gardens & Dungeons", build_act_two_screens(), (0, 0), (6.0, 9.5),
                   ACT_CRAWLS[2], (3, 2), False)
    if number == 3:
        return Act(3, "Act III: Shogun Kunitoki's Inner Keep", build_act_three_screens(), (0, 0), (6.0, 9.5),
                   ACT_CRAWLS[3], (3, 2), False)
    if number == 4:
        return Act(4, "Act IV: The Ancestors' Shrine", build_act_four_screens(), (0, 0), (6.0, 9.5),
                   ACT_CRAWLS[4], (3, 2), True)
    raise ValueError(f"unknown act {number}")


NUM_ACTS = 4


def build_act_one() -> dict[tuple[int, int], ScreenData]:
    """Backward-compatible accessor for Act I screens."""
    return build_act_one_screens()
