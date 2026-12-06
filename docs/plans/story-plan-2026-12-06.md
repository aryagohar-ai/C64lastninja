# The Last Ninja: Lin-Fen — Story & Modernisation Plan

**Date:** 2026-12-06
**Status:** Proposal — awaiting approval. Nothing here is implemented yet.
**Builds on:** the three-Act campaign merged to `main` (commit `8cfebdd`).

---

## 1. Where we are

- Three Acts, about 36 screens, one boss per Act, and a Ninja Seal that ends each Act.
- Procedural art (flat, one light direction, 4 facings drawn per figure).
- Story is told in one line per Act on a crawl screen. Characters have no dialogue.
- Difficulty is flat: enemies hit at fixed rates and the player has no reason to change how they fight.

The aim of this plan is to keep the C64 spirit (sparse text, a dark mood, a chiptune soundtrack) while adding a modern narrative, better lighting and motion, and real challenge.

---

## 2. Story

### 2.1 Premise (proposed)

Armakuni is the last of the Lin-Fen clan. Shogun Kunitoki did not only steal the Koga Scrolls. He used them to bind the clan's ancestral spirits to his throne, so every ninja he defeats becomes his servant. The scrolls are the key to breaking that binding, and Armakuni has to choose what the victory costs.

**Theme:** honour versus survival. Bushido Honor (already in the game) becomes a moral axis, not just a stat.

### 2.2 Cast

| Character | Role | Arc |
|---|---|---|
| **Armakuni** | Protagonist, last of the Lin-Fen | From a vengeful blade to someone who decides what the clan's name is worth. |
| **Shogun Kunitoki** | Antagonist | A former protector of Lin-Fen who turned to the scrolls to save his dying family. Revealed in Act II. |
| **Mizuki** | Fellow survivor, a cartographer and archer who guides Armakuni. Can be lost or saved. | Gives the Act II palace map. Her survival depends on a choice in Act II. |
| **The Iron Warden** | Kunitoki's champion; Act I and Act II guardian | Bound by the scrolls. Freeing him is an optional path. |
| **The Ancestors** | Ghostly voices in the Keep | Speak in Act III, asking Armakuni to end the binding and not simply kill the Shogun. |

### 2.3 Act arcs

- **Act I — The Island of Lin-Fen.** The clan is destroyed. Armakuni survives and finds the first scroll fragment. Inciting incident: the Warden is revealed to be a former clan brother, not just a hired guardian.
- **Act II — The Palace Gardens & Dungeons.** Mizuki arrives with the palace map. The palace is more than a fortress: it is a prison for captured ninja. The Dungeon Gate scene becomes a rescue, not just a puzzle. Midpoint twist: Kunitoki's motive. Choice A: spare Mizuki. Choice B: take the scroll and leave her.
- **Act III — Kunitoki's Inner Keep.** The binding is the final stake. Two endings:
  - **Honour ending:** break the binding and spare the Shogun, who dies or repents.
  - **Vengeance ending:** kill Kunitoki with the binding intact. The clan's spirits stay bound, and the final scene shows Armakuni taking his place as their keeper.

### 2.4 Choices and endings

- Three to four meaningful choices total, shown as short prompts rather than dialogue trees.
- The Bushido Honor meter decides which ending is available. It is no longer only a stat.
- Lost Mizuki or a Warden spared is shown on the act card. It affects the final scene, not the combat.

---

## 3. Graphics

Constraints first: we keep **zero external assets**, so everything stays procedural. Modernisation comes from lighting, motion and composition rather than from imported art.

- **Lighting.** Per-tile ambient occlusion, a time-of-day tint per Act, and dynamic shadows from the torch and brazier lights. The glow sprite becomes a real light mask.
- **Shading.** Two-tone face shading on each tile and prop instead of single flat fills. Shoji glows from inside at night.
- **Figures.** A proper 8-facing set for every enemy, not just the player. Add a 4-frame crouch and a 3-frame death animation. Armour gets specular highlights.
- **Atmosphere.** Parallax backdrops (mountains, a moon, drifting clouds) in each Act. Rain and fog in Act III. Fog lowers visibility near the keep.
- **UI.** Keep the C64-style HUD for nostalgia, but add a subtle modern layer: a smoothly animated Honor meter and damage numbers that fade rather than snap.
- **Performance target:** 60 FPS at 1024×640 on a mid-range laptop. Pre-render static layers once per screen.

---

## 4. Gameplay and challenge

Current pain points from the autoplay runs: enemies are predictable, the parry window is a random roll rather than a skill, and the player rarely needs their full kit.

### 4.1 Combat

- **Readable parries.** Every windup gets a visual cue (a flash and a short wind-up sound). Parry on time to stagger; the window is about 0.25 s and shrinks at higher difficulties. Replaces the current random roll.
- **Blocking.** Hold a key to block frontal attacks. Blocking drains a stamina bar; a broken guard leaves the player open for a turn.
- **Stamina.** Attacks and jumps cost stamina. Creates decisions instead of button mashing.
- **Enemy variety.** Add a flanker that goes around the player's guard, a poison-dart ninja that forces movement, and a hooded assassin that is only visible in the lantern light.

### 4.2 Bosses

- Three phases each, with clear telegraphs and one unique mechanic per Act:
  - **Iron Warden:** charges across the room; the player must sidestep, then strike the exposed back.
  - **Mizuki's rescue (optional boss):** not a fight. A stealth sequence through shadows with timed alarms.
  - **Kunitoki:** summons spirits, reflects shuriken, and enrages with a grounded shockwave that must be jumped.

### 4.3 Difficulty

Four levels, chosen at the title screen:

| Level | Parry window | Enemy damage | Enemy windup | Autoplay |
|---|---|---|---|---|
| Novice | 0.40 s | 0.6× | 0.8× | Allowed |
| Ronin | 0.30 s | 1.0× | 1.0× | Allowed |
| Shinobi | 0.22 s | 1.3× | 1.0× | Disabled for scoring |
| Shogun | 0.16 s | 1.6× | 0.8× | Disabled, no checkpoints |

### 4.4 Stealth

- Shadows (dark tiles behind lanterns) hide the player from archers and sentries unless they are within 2 tiles.
- A detection meter fills when the player is seen. Breaking line of sight drains it.

---

## 5. Sound

- Keep the procedural SID-style music. Add a distinct theme per Act and a tension layer that fades in when an enemy is aware of the player.
- Voice-like ancestor whispers in Act III, made from filtered noise and no recorded samples.

---

## 6. Plan and milestones

Each milestone ends with autoplay and the headless test suite passing.

| Milestone | Scope | Done when |
|---|---|---|
| **M1 — Story text** | Premise, cast and act text in the crawls and act cards. Mizuki added to Act II. | Text reads cleanly on the crawl and act cards; no gameplay change. |
| **M2 — Combat feel** | Readable parries, blocking, stamina. | A human player can parry the Samurai at least once in three tries on Ronin. |
| **M3 — Difficulty** | Four levels, title-screen picker, autoplay rules. | All levels launch; the test suite covers the level table. |
| **M4 — Graphics pass** | Lighting, shading, parallax, 8-facing enemies, death frames. | Frame time under 16 ms on the autoplay run. |
| **M5 — Stealth and bosses** | Shadows and detection, new Act II and III boss mechanics. | Each boss has a documented phase table. |
| **M6 — Endings and choices** | Honour and vengeance endings, Mizuki's fate. | Both endings reachable in autoplay-off test runs. |

---

## 7. Open questions for you

1. **Story:** are you happy with Kunitoki as a fallen protector, or should he be a purely evil Shogun?
2. **Mizuki:** keep her as a new companion character, or drop her to keep the original solo-ninja tone?
3. **Endings:** two endings (honour / vengeance) as proposed, or a single ending?
4. **Difficulty:** four levels as above, or a simpler Normal / Hard?
5. **Graphics priority:** lighting and parallax first, or enemy animation first?
6. **Scope:** do all six milestones now, or pause after M2 to playtest?

Once you approve (or change) this plan, I will implement it milestone by milestone, starting with M1, and update `CHANGELOG.md` after each one.
