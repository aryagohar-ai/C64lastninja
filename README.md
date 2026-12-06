# C64 NINJA

A browser-playable isometric martial-arts adventure in the spirit of the Commodore 64 classic *The Last Ninja*.
All code, sprites and music are original: canvas rendering at 320x200 with the C64 palette, a WebAudio SID-style synth, six stages and a boss.

## Run it (Docker)

```bash
docker compose up --build
# then open http://localhost:8080
```

or without compose:

```bash
docker build -t c64ninja .
docker run --rm -p 8080:80 c64ninja
```

No Docker? Any static server works: `cd web && python3 -m http.server 8080`.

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

## Debug URL

`?stage=3&god=1` jumps to a stage in god mode (add `&room=b`, `&torch=1`, `&items=1`).

## Layout

```
web/            static game (index.html, css/, js/)
Dockerfile      nginx:alpine serving web/
docker-compose.yml
```
