# The Last Ninja: Lin-Fen — Story & Modernisation Plan v2

**Date:** 2026-12-06
**Version:** 2 (supersedes `story-plan-2026-12-06.md`)
**Status:** Deployed 2026-12-06 on branch `full/deploy`. M1 to M7 are implemented. See section 9 for what was verified and what was not.

---

## 1. What changed from v1

- **Motive:** Armakuni's revenge is driven by the death of his sister Mizuki, killed by Kunitoki's samurai at the shrine steps. The clan's destruction is the backdrop.
- **Content boundary:** the story contains violence, war and death. It does not contain sexual violence, and no character's suffering is shown in a sexualised way. Geisha characters are dignified professionals and allies.
- **Geisha:** Kikuno keeps a teahouse in the pleasure quarter. She is a skilled, independent businesswoman who runs a network of information, and she has her own goals.
- **Stages:** Act IV is added (see 3.5) and each Act gets more sub-stages.
- **Architecture:** each Act is built in an Edo-era style, with specific buildings and their functions.
- **Weapons:** stats are changed to follow real weapon handling (see 5).

---

## 2. Story

### 2.1 Premise

Shogun Kunitoki's samurai destroyed the Lin-Fen clan and stole the Koga Scrolls. Armakuni, the clan's last surviving ninja, returns to find the village burned and his sister Mizuki dead on the shrine steps. He hunts Kunitoki, and learns the scrolls can do more than hold clan secrets: they bind the spirits of the dead to a master's will.

### 2.2 Cast

| Character | Role | Arc |
|---|---|---|
| **Armakuni** | Protagonist | From grief-driven vengeance to a choice about what the clan's name should mean. |
| **Mizuki** | Sister, killed in Act I | Her death is the inciting event. Flashbacks and a shrine ghost in Act III. |
| **Kikuno** | Geisha, teahouse owner | Gives shelter and the palace plans in Act II. Asks for the prisoners to be freed. Her price is honest; she is no one's reward. |
| **Shogun Kunitoki** | Antagonist | A former protector of Lin-Fen who turned to the scrolls to save his dying family. The binding is his way of keeping them alive. |
| **The Iron Warden** | Kunitoki's champion | A former clan brother bound by the scrolls. Freeing him is optional. |
| **The Ancestors** | Spirits in the Keep | Speak in Act III, urging Armakuni to break the binding rather than only kill. |

### 2.3 Themes

Vengeance versus honour. Bushido Honor is a moral axis, not just a stat: killing the defeated or breaking a promise lowers it, and it decides which ending is open.

---

## 3. Stages and Acts

Each Act has sub-stages. A sub-stage ends with a short crawl card or an act card.

### 3.1 Act I — The Island of Lin-Fen (ash and shrine)

Architecture: fishing village, shrine, bamboo grove, and a sunken shrine causeway.

- **1a. Burned Village:** the ruins of the clan halls. Find Mizuki's shrine token.
- **1b. Shrine Steps:** the scene of Mizuki's death. The first samurai captain to fight, who is later revealed to have been Kunitoki's messenger.
- **1c. Bamboo Grove:** stealth stage. Samurai patrols with lanterns; shadows hide the player.
- **1d. Causeway & Sanctum gate:** the Warden's first appearance. He does not attack until the player reaches the Sanctum.
- **Boss:** Iron Warden (phases: charge, shield-sweep, enraged).

### 3.2 Act II — The Palace Gardens & Dungeons (silk and stone)

Architecture: palace gardens (cherry, stone lanterns, koi pond), a pleasure-quarter teahouse, a palace hall with raised floors and sliding shoji, and underground dungeons with stone walls and iron gates.

- **2a. Pleasure Quarter:** Kikuno's teahouse, a safe-house. Dialogue on her terms. Her network reveals the patrol times.
- **2b. Palace Gardens:** archers in the cherry trees; the fragments are hidden in the koi pond.
- **2c. Palace Courtyard:** pressure plates open the Dungeon Gate.
- **2d. Dungeon Hall:** prisoners. Free them and they fight alongside the player (ally AI, limited).
- **2e. Hall of Blades:** the Vault Gate; the Warden's second fight.

### 3.3 Act III — Kunitoki's Inner Keep (stone and moat)

Architecture: a stone castle keep with a moat, a moat bridge, lever towers, a watch room, and a throne hall with a gold-leaf screen.

- **3a. Bailey & Ramparts:** archers on the walls; the wall walk is a timed run.
- **3b. Moat Bridge:** a drawbridge that must be lowered by lever towers A and B. Traps in the water.
- **3c. Inner Yard:** guards with spears, a fire-rain trap.
- **3d. Throne Gate:** two fragments needed; the ancestors speak here.
- **Boss:** Kunitoki (phases: summoning, reflecting shuriken, the enraged shockwave).

### 3.4 Act IV — The Ancestors' Shrine (new)

Architecture: a mountain shrine with torii gates, a cave with a sealed scroll chamber, and a wooden bridge over a gorge.

- **4a. Torii Path:** a timed climb along torii gates; falls send the player back a checkpoint.
- **4b. Scroll Cave:** dark, lit only by the player's lantern. Stealth against sentries.
- **4c. Gorge Bridge:** a collapsing bridge.
- **Boss:** the Bound Spirit (a choice: break the binding with the scroll, or fight it).

### 3.5 Endings

- **Honour ending:** break the binding, spare Kunitoki. He dies or repents.
- **Vengeance ending:** kill Kunitoki with the binding intact. Armakuni becomes the spirits' keeper.

Honor and choices decide which is open; there are three to four key choices in total.

---

## 4. Graphics and architecture

Constraints: zero external assets. All art stays procedural.

- **Edo architecture:** each Act uses period-correct building forms: kawara roofs with curved eaves, tiered palace roofs, shoji panels, raised engawa porches, and iron-banded gates.
- **Lighting:** per-tile ambient occlusion, time-of-day tint per Act, dynamic torch and brazier shadows.
- **Atmosphere:** parallax backdrops (mountains, moon, clouds), rain and fog in Act III and IV.
- **Figures:** 8 facings for every enemy, plus a crouch (4 frames) and death (3 frames).
- **Performance target:** 60 FPS at 1024×640. Pre-render static layers per screen.

---

## 5. Realistic weapons

Stats now follow how the weapons are handled, not only arcade numbers. Damage is per hit, cooldown is the time between swings, range is in grid tiles.

| Weapon | Damage | Cooldown (s) | Range | Notes |
|---|---|---|---|---|
| Unarmed (tegatana) | 12 | 0.25 | 1.2 | Fast, low damage, can parry at close range. |
| Tanto (short blade) | 18 | 0.20 | 1.3 | Fast stabs, bleed chance, good for backstabs. |
| Kusarigama | 22 | 0.45 | 2.2 | Hook-and-chain: pulls enemies and disarms. Slower. |
| Nunchaku | 20 | 0.22 | 1.4 | Fast, hard to block. |
| Bo staff | 24 | 0.32 | 2.2 | Long reach; blocks well, low kill speed. |
| Katana | 42 | 0.40 | 1.7 | Heavy and deadly, slow recovery; a parry opens a riposte. |
| Naginata | 38 | 0.50 | 2.6 | Longest reach; hard to swing in tight rooms. |

- **Shuriken:** 16 damage, 8 per run, reusable only after retrieval.
- **Bow (ninja/archer):** 26 damage, slow reload, ranged only.
- **Bleed and stagger:** tanto and katana can cause a short bleed; blunt weapons stagger.

---

## 6. Difficulty

Four levels chosen on the title screen. Autoplay is allowed on Novice and Ronin only.

| Level | Parry window | Enemy damage | Enemy windup |
|---|---|---|---|
| Novice | 0.40 s | 0.6× | 0.8× |
| Ronin | 0.30 s | 1.0× | 1.0× |
| Shinobi | 0.22 s | 1.3× | 1.0× |
| Shogun | 0.16 s | 1.6× | 0.8× |

---

## 7. Milestones

| Milestone | Scope | Done when |
|---|---|---|
| **M1 — Story text** (done on branch `story/v2-m1`) | New crawls for Acts I–III, Kikuno and Mizuki in the text. | Text on each crawl and act card matches the plan. |
| **M2 — Realistic weapons** | Weapon table in section 5; katana riposte; bleed/stagger. | Test suite covers the weapon table; autoplay still completes. |
| **M3 — Combat feel** | Readable parries, blocking, stamina. | A player can parry the Samurai on Ronin at least one time in three. |
| **M4 — Difficulty** | Four levels, title picker, autoplay rules. | All levels launch; tests cover the table. |
| **M5 — Architecture and graphics** | Edo building forms, lighting, parallax, 8-facing enemies, death frames. | Frame time under 16 ms on the autoplay run. |
| **M6 — Stages and Act IV** | Sub-stages, Kikuno's teahouse, Act IV, the Bound Spirit. | Act IV is reachable and completes in autoplay. |
| **M7 — Endings** | Honour and vengeance endings, prisoner allies. | Both endings reachable with autoplay off. |

---

## 8. Open questions

1. Is the Kikuno role (a geisha who runs the teahouse and makes a price for her help) acceptable to you?
2. Act IV: is a fourth Act wanted now, or should it wait until after M5?
3. Weapon table: are the numbers realistic enough, or should some stats be tuned for fun?
4. Should M2–M7 run in one go, or pause after M3 for a playtest?

## 9. Deployment status (2026-12-06)

Implemented: M2 weapons (table, katana riposte, bleed, stagger, pull), M3 combat feel (timed parry, guard, stamina), M4 four difficulty levels with the title picker and autopilot rules, M5 graphics (backdrop with parallax, rain and fog, darkness, crouch and death frames, spirit figure), M6 Act IV with Kikuno, prisoners and the Bound Spirit, and M7 endings with prisoner allies.

Verified:
- 19 unit tests pass, including the weapon table, difficulty ordering, timed parry, NPC wiring, endings logic, item placement, and that no exit lands on a hazard.
- Headless autopilot runs the full four-Act campaign to VICTORY in about 231 s of game time, with three seeds. The seeds gave the same result.

Not verified:
- Frame time (M5 target under 16 ms) was not measured.
- The parry rate (M3 target of one in three) was not measured.
- The honour ending was checked by unit test only. Autopilot never spares Kunitoki, so no playthrough reached it.
- Visual judgement of the new art and lighting has not been done by a person.

Autopilot fixes made during verification: unreachable items are skipped, arrivals never land on a hazard or inside an exit trigger, and exits trigger at 0.6 tiles so a stunned hero still leaves. Level-data fixes: a fragment and a nunchaku sat inside props, a tanto was inside a prop, the Act IV north gap led into gorge, and the north path was disconnected from the bridge.

