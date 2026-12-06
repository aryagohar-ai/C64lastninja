# C64 NINJA

A browser-playable isometric martial-arts adventure in the spirit of the Commodore 64 classic *The Last Ninja*.
All code, sprites and music are original: canvas rendering at 320x200 with the C64 palette, a WebAudio SID-style synth, six stages and a boss.

## Quick start

Needs Python 3.10 or newer. From this folder:

```
python play.py            # installs pygame if missing, then starts the game
python play.py --test     # run the unit tests first, then start the game
python play.py --check    # install and run the tests only (no window)
python play.py --setup    # install dependencies only
```

Windows PowerShell: `.\play.ps1` (or `.\play.ps1 -Test` / `-Check`) does the same thing.
Also works: `py play.py`. Dependencies are pinned in `requirements.txt` (pygame 2.6.1).
Everything is drawn in code, so there are no external assets to download.

## Controls

| Key | Action |
| --- | --- |
| Arrows / WASD | Move (two keys together walk along the floor grid) |
| Space | Jump (costs stamina; clears water, pits and stepping stones) |
| J / Enter / left click | Strike (costs stamina; a parry opens a katana riposte) |
| L (hold) | Guard. Blocks frontal hits and drains stamina |
| K / right click | Throw shuriken or use an apple |
| 1 / Tab | Change weapon |
| 2 / Q | Change active item |
| E | Talk to a nearby character. Answer Y or N in dialogue |
| S / F | Spare or finish Kunitoki when he falters (Act III) |
| P | Auto-play (A* route, weapons, dialogue). Disabled on Shinobi and Shogun |
| 1 2 3 4 (title) | Difficulty: Novice, Ronin, Shinobi, Shogun |
| C | Switch control scheme (pause menu) |
| M | Mute |
| Esc | Pause |

## The four Acts

1. **The Island of Lin-Fen** - the ruined shrine coast, bamboo and river paths, the Iron Warden.
2. **The Palace Gardens & Dungeons** - cherry gardens, the Palace and Dungeon gates, prisoners to free, and Kikuno's offer of help.
3. **Shogun Kunitoki's Inner Keep** - dark halls, rain, levers, and the Shogun, who can be spared or finished.
4. **The Ancestors' Shrine** - torii, the Scroll Cave, the Gorge Gate and the Bound Spirit, in fog.

Weapons are realistic and differ in reach, speed and damage: tanto, katana, nunchaku, bo staff, kusarigama and naginata. Heavier blades are slower but hit harder, and some cause bleeding or stagger. Stamina limits attacks, jumps and guarding. Your ending depends on whether you spared Kunitoki and on your honour.

## Debug keys

Title screen: **1–4** sets difficulty. Pause menu: **C** switches control scheme, **R** restarts the current Act.

## Layout

```
play.py              one-file launcher (setup, tests, start)
main.py              game loop, campaign flow, combat, autopilot
requirements.txt     pinned dependencies (pygame 2.6.1)
src/engine/          sprites, backdrops, iso projection, A*, particles, constants
src/entities/        player, enemies, allies, NPCs
src/world/           the four Acts and their screen layouts
src/ui/              title, story, HUD, minimap, dialogue, end screens
src/audio/           procedural sound
tests/               unit tests (python -m unittest discover -s tests)
docs/plans/          dated story and design plans
run.py, web/, Dockerfile, docker-compose.yml, nginx.conf
                     legacy browser build (not the Lin-Fen game)
```
