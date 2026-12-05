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
| Space / F / J | Strike |
| Z / X | Throw shuriken |
| Shift / K | Jump (clears one tile of water or pit) |
| E / L | Use key, rope or amulet next to a gate, chasm or seal |
| Q / Tab | Change weapon |
| P / Esc | Pause |
| M | Mute |
| Enter | Start / continue |

Touch buttons appear automatically on phones and tablets.

## The six stages

1. **The Ashen Plains** - find the key, jump the river stones, open the gate.
2. **The Whispering Forest** - fetch the woodcutter's rope and bridge the ravine.
3. **Garden of the Moon Gate** - archers, a lake with a torch island, a locked gate.
4. **The Catacombs** - dark rooms, timed spikes, pits; the torch lights your way.
5. **The Shogun's Keep** - claim the jade amulet beyond the pit and the keep key.
6. **The Hall of Shadows** - break the jade seal and defeat Kurokage the Shogun.

Weapons: fists, bo staff, nunchaku, katana. Apples restore energy. You have three lives.

## Debug URL

`?stage=3&god=1` jumps to a stage in god mode (add `&room=b`, `&torch=1`, `&items=1`).

## Layout

```
web/            static game (index.html, css/, js/)
Dockerfile      nginx:alpine serving web/
docker-compose.yml
```
