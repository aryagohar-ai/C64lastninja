'use strict';
// C64 NINJA - an isometric martial-arts adventure in the spirit of the 8-bit classics.
// Everything here (code, sprites, music) is original.
(function () {
  const W = 320, H = 200, TW = 28, TH = 14, OX = 160, OY = 30;
  const cv = document.getElementById('screen');
  const ctx = cv.getContext('2d');
  const dc = document.createElement('canvas'); dc.width = W; dc.height = H;
  const dctx = dc.getContext('2d');

  // C64 (Pepto-ish) palette
  const PAL = ['#000000', '#ffffff', '#883932', '#67b6bd', '#8b3f96', '#55a049', '#40318d', '#bfce72',
    '#8b5429', '#574200', '#b86962', '#505050', '#787878', '#94e089', '#7869c4', '#9f9f9f'];
  const C = i => PAL[i];
  const SOLID = '#T|SFbGA';
  const params = new URLSearchParams(location.search);
  const GOD = params.get('god') === '1';

  const WEAPONS = [
    { n: 'FISTS', dmg: 1, rng: 0.95, cd: 0.3 },
    { n: 'BO STAFF', dmg: 2, rng: 1.5, cd: 0.38 },
    { n: 'NUNCHAKU', dmg: 3, rng: 1.2, cd: 0.3 },
    { n: 'KATANA', dmg: 5, rng: 1.4, cd: 0.4 }
  ];
  const ITEM_INFO = {
    staff: { msg: 'YOU FOUND A BO STAFF', w: 1 }, nunchaku: { msg: 'YOU FOUND NUNCHAKU', w: 2 },
    sword: { msg: 'YOU FOUND A KATANA', w: 3 }, apple: { msg: 'AN APPLE. ENERGY RESTORED' },
    key: { msg: 'YOU FOUND A KEY' }, shuriken: { msg: 'SHURIKEN +5' }, rope: { msg: 'YOU FOUND A ROPE' },
    torch: { msg: 'YOU FOUND A TORCH' }, amulet: { msg: 'THE JADE AMULET!' }
  };
  const ETYPES = {
    bandit: { hp: 3, sp: 1.7, dmg: 1, body: 8, trim: 2, head: 8, legs: 9, pts: 100 },
    guard: { hp: 5, sp: 1.5, dmg: 2, body: 6, trim: 14, head: 8, legs: 11, pts: 200, helm: 1 },
    samurai: { hp: 8, sp: 1.9, dmg: 2, body: 2, trim: 0, head: 8, legs: 0, pts: 400, helm: 2 },
    archer: { hp: 4, sp: 1.4, dmg: 1, body: 9, trim: 7, head: 8, legs: 0, pts: 250, ranged: 1 },
    skeleton: { hp: 4, sp: 1.3, dmg: 2, body: 15, trim: 12, head: 1, legs: 15, pts: 200, skel: 1 },
    shogun: { hp: 40, sp: 2.1, dmg: 3, body: 4, trim: 7, head: 8, legs: 0, pts: 5000, helm: 3, boss: 1, s: 1.5 }
  };

  // ---------- input ----------
  const held = {}, press = {};
  const KEYMAP = {
    ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', ArrowLeft: 'left', KeyA: 'left',
    ArrowRight: 'right', KeyD: 'right', Space: 'fire', KeyF: 'fire', KeyJ: 'fire',
    ShiftLeft: 'jump', ShiftRight: 'jump', KeyK: 'jump', KeyE: 'use', KeyL: 'use',
    KeyQ: 'weapon', Tab: 'weapon', KeyZ: 'throw', KeyX: 'throw', Enter: 'start', KeyP: 'pause',
    Escape: 'pause', KeyM: 'mute'
  };
  addEventListener('keydown', e => {
    const k = KEYMAP[e.code]; if (!k) return;
    e.preventDefault(); Audio64.init();
    if (!held[k]) press[k] = true;
    held[k] = 1;
  });
  addEventListener('keyup', e => { const k = KEYMAP[e.code]; if (k) { held[k] = 0; e.preventDefault(); } });
  addEventListener('blur', () => { for (const k in held) held[k] = 0; });
  function bindTouch() {
    document.body.classList.add('touch');
    document.querySelectorAll('#touch button').forEach(b => {
      const k = b.dataset.k;
      const on = e => { e.preventDefault(); Audio64.init(); if (!held[k]) press[k] = true; held[k] = 1; b.classList.add('on'); };
      const off = e => { e.preventDefault(); held[k] = 0; b.classList.remove('on'); };
      b.addEventListener('pointerdown', on); b.addEventListener('pointerup', off);
      b.addEventListener('pointercancel', off); b.addEventListener('pointerleave', off);
    });
  }
  let touchBound = false;
  addEventListener('touchstart', () => { if (!touchBound) { touchBound = true; bindTouch(); } }, { passive: true });
  cv.addEventListener('pointerdown', () => { Audio64.init(); press.start = true; });

  function resize() {
    const s = Math.min(innerWidth / W, innerHeight / H);
    cv.style.width = Math.floor(W * s) + 'px'; cv.style.height = Math.floor(H * s) + 'px';
  }
  addEventListener('resize', resize); resize();

  // ---------- state ----------
  let S, rooms = {};
  function newGame() {
    return {
      mode: 'title', stage: 0, t: 0, score: 0, lives: 3, msg: null, safe: null, rm: null, shake: 0, wait: 0,
      p: { x: 2, y: 4, hp: 12, maxhp: 12, face: { x: 1, y: 1 }, jt: 0, atk: 0, atkMax: 0.3, inv: 0, walk: 0, moving: 0, dead: 0,
        weapons: [true, false, false, false], wi: 0, shur: 0, key: 0, rope: 0, torch: false, amulet: false, kb: null, swung: false }
    };
  }
  S = newGame();
  const say = (text, t) => { S.msg = { text, t: t || 3 }; };
  const rand = (a, b) => a + Math.random() * (b - a);

  // ---------- particles ----------
  const particles = [];
  function spawnParticle(x, y, type) {
    if (particles.length > 60) return;
    const p = { x, y, type, life: 1, maxLife: 1 };
    switch (type) {
      case 'ember': p.vx = rand(-0.3, 0.3); p.vy = rand(-1.5, -0.6); p.maxLife = p.life = rand(0.6, 1.4); break;
      case 'firefly': p.vx = rand(-0.4, 0.4); p.vy = rand(-0.3, 0.3); p.maxLife = p.life = rand(1.5, 3); p.phase = rand(0, 6.28); break;
      case 'dust': p.vx = rand(-0.15, 0.15); p.vy = rand(-0.4, -0.1); p.maxLife = p.life = rand(1, 2.5); break;
    }
    particles.push(p);
  }
  function updateParticles(dt) {
    for (let i = particles.length - 1; i >= 0; i--) {
      const p = particles[i];
      p.x += p.vx * dt * 20; p.y += p.vy * dt * 20;
      p.life -= dt;
      if (p.life <= 0) { particles.splice(i, 1); }
    }
  }
  function drawParticles() {
    for (const p of particles) {
      const a = Math.max(0, p.life / p.maxLife);
      switch (p.type) {
        case 'ember':
          ctx.fillStyle = a > 0.5 ? C(7) : C(8);
          ctx.globalAlpha = a * 0.9;
          ctx.fillRect(Math.round(p.x), Math.round(p.y), 2, 2);
          break;
        case 'firefly':
          ctx.fillStyle = C(7);
          ctx.globalAlpha = (Math.sin(p.phase + S.t * 5) * 0.5 + 0.5) * a * 0.7;
          ctx.fillRect(Math.round(p.x), Math.round(p.y), 1, 1);
          break;
        case 'dust':
          ctx.fillStyle = C(15);
          ctx.globalAlpha = a * 0.3;
          ctx.fillRect(Math.round(p.x), Math.round(p.y), 1, 1);
          break;
      }
    }
    ctx.globalAlpha = 1;
  }

  function getRoom(id) {
    const k = S.stage + id;
    if (!rooms[k]) {
      const d = STAGES[S.stage].rooms[id];
      rooms[k] = {
        id, def: d, g: d.map.map(r => r.split('')), items: d.items.map(i => Object.assign({}, i)),
        en: d.enemies.map(mkEnemy), proj: [], hinted: false
      };
    }
    return rooms[k];
  }
  function mkEnemy(d) {
    const T = ETYPES[d.t];
    return { t: d.t, x: d.x, y: d.y, hp: T.hp, cd: rand(0.5, 1.5), wind: 0, flash: 0, kb: 0, kx: 0, ky: 0, face: { x: 0, y: 1 },
      aware: false, walk: 0, moving: 0, dash: 0, phase: 0 };
  }
  function startStage(n) {
    S.stage = n; rooms = {}; S.p.key = 0; S.mode = 'story'; S.wait = 0.4;
  }
  function beginPlay() {
    const st = STAGES[S.stage];
    S.mode = 'play'; S.p.hp = S.p.maxhp; S.p.inv = 1.5; S.p.dead = 0; S.p.jt = 0;
    startRoom(st.start.room, st.start.x, st.start.y);
  }
  function startRoom(id, x, y) {
    S.p.x = x; S.p.y = y;
    const r = getRoom(id); S.rm = r; S.room = id; r.proj.length = 0; S.safe = { id, x, y };
    if (r.def.hint && !r.hinted) { r.hinted = true; say(r.def.hint, 4.5); }
    if (r.def.boss && !r.intro) { r.intro = true; say('KUROKAGE THE SHOGUN!', 3); }
  }

  // ---------- collision ----------
  function tileAt(r, i, j) { return (i < 0 || j < 0 || i > 9 || j > 9) ? null : r.g[j][i]; }
  function solidFor(r, i, j, pl) {
    const c = tileAt(r, i, j);
    if (c === null) {
      if (!pl) return true;
      const ex = r.def.exits;
      if (i < 0) return !ex.w; if (i > 9) return !ex.e; if (j < 0) return !ex.n; return !ex.s;
    }
    if (SOLID.indexOf(c) >= 0) return true;
    if (!pl && (c === '~' || c === ' ' || c === 'C')) return true;
    return false;
  }
  function blocked(r, x, y, rad, pl) {
    return solidFor(r, Math.floor(x - rad), Math.floor(y - rad), pl) || solidFor(r, Math.floor(x + rad), Math.floor(y - rad), pl) ||
      solidFor(r, Math.floor(x - rad), Math.floor(y + rad), pl) || solidFor(r, Math.floor(x + rad), Math.floor(y + rad), pl);
  }
  function move(r, e, dx, dy, rad, pl) {
    let m = 0;
    if (!blocked(r, e.x + dx, e.y, rad, pl)) { e.x += dx; m = 1; }
    if (!blocked(r, e.x, e.y + dy, rad, pl)) { e.y += dy; m = 1; }
    return m;
  }

  // ---------- player ----------
  const WEAPON_ICON = ['', 'S', 'N', 'K'];
  function hurtPlayer(n, src) {
    const p = S.p;
    if (p.inv > 0 || p.dead > 0 || GOD) return;
    p.hp -= n; p.inv = 1.1; Audio64.sfx('hurt'); S.shake = 0.2;
    if (src) { const dx = p.x - src.x, dy = p.y - src.y, d = Math.hypot(dx, dy) || 1; p.kb = { x: dx / d, y: dy / d, t: 0.15 }; }
    if (p.hp <= 0) killPlayer('YOU WERE SLAIN');
  }
  function killPlayer(why) {
    const p = S.p; if (p.dead > 0) return;
    p.dead = 1.6; p.hp = Math.max(0, p.hp); Audio64.sfx('die'); say(why, 1.6);
  }
  function respawn() {
    const p = S.p;
    if (!GOD) S.lives--;
    if (S.lives <= 0) { S.mode = 'over'; S.wait = 1; Audio64.sfx('over'); return; }
    p.hp = p.maxhp; p.dead = 0; p.inv = 2; p.jt = 0; p.kb = null;
    startRoom(S.safe.id, S.safe.x, S.safe.y);
  }
  function spikeUp(i, j) { return ((S.t * 1.1 + i * 0.37 + j * 0.53) % 2) < 1; }

  function nearTiles(r, p, ch, rad) {
    const out = [];
    for (let j = 0; j < 10; j++) for (let i = 0; i < 10; i++) {
      if (r.g[j][i] !== ch) continue;
      const d = Math.hypot(i + 0.5 - p.x, j + 0.5 - p.y);
      if (d < rad) out.push({ i, j, d });
    }
    return out;
  }
  function useAction() {
    const p = S.p, r = S.rm;
    const gates = nearTiles(r, p, 'G', 1.7), seals = nearTiles(r, p, 'A', 1.7), chasm = nearTiles(r, p, 'C', 1.7);
    if (gates.length) {
      if (p.key > 0) { p.key--; gates.forEach(t => r.g[t.j][t.i] = '.'); Audio64.sfx('unlock'); say('THE GATE OPENS', 2); S.score += 250; }
      else { Audio64.sfx('deny'); say('THE GATE IS LOCKED. FIND A KEY', 2.5); }
    } else if (seals.length) {
      if (p.amulet) { seals.forEach(t => r.g[t.j][t.i] = '.'); Audio64.sfx('unlock'); say('THE JADE SEAL BREAKS', 2.5); S.score += 500; }
      else { Audio64.sfx('deny'); say('A SEAL. ONLY THE AMULET OPENS IT', 2.5); }
    } else if (chasm.length) {
      if (p.rope > 0) {
        p.rope--;
        for (let j = 0; j < 10; j++) for (let i = 0; i < 10; i++) if (r.g[j][i] === 'C') r.g[j][i] = '=';
        Audio64.sfx('unlock'); say('YOU LAY THE ROPE ACROSS', 2.5);
      } else { Audio64.sfx('deny'); say('YOU NEED A ROPE TO CROSS', 2.5); }
    } else say('NOTHING TO USE HERE', 1.5);
  }
  function attack() {
    const p = S.p, r = S.rm, w = WEAPONS[p.wi];
    if (p.atk > 0 || p.jt > 0) return;
    p.atk = w.cd; p.atkMax = w.cd; p.swung = false; Audio64.sfx('swing');
    let hit = false;
    r.en.forEach(e => {
      const dx = e.x - p.x, dy = e.y - p.y, d = Math.hypot(dx, dy);
      if (d > w.rng + 0.25) return;
      if (d > 0.5 && (dx * p.face.x + dy * p.face.y) / d < 0.15) return;
      damageEnemy(e, w.dmg, p.x, p.y, 0.55); hit = true;
    });
    if (hit) Audio64.sfx('hit');
  }
  function damageEnemy(e, dmg, fx, fy, kb) {
    const T = ETYPES[e.t];
    e.hp -= dmg; e.flash = 0.15; e.aware = true;
    const dx = e.x - fx, dy = e.y - fy, d = Math.hypot(dx, dy) || 1;
    e.kx = dx / d; e.ky = dy / d; e.kb = T.boss ? 0.04 : 0.12 * (kb || 0.5) * 2; e.wind = 0;
    if (e.hp <= 0) {
      e.dead = true; S.score += T.pts; Audio64.sfx('kill');
      if (T.boss) { S.wait = 2.2; S.bossDown = true; say('THE SHOGUN IS DEFEATED!', 3); }
    }
  }
  function throwStar() {
    const p = S.p;
    if (p.shur <= 0 || p.jt > 0) { if (p.shur <= 0) { Audio64.sfx('deny'); say('NO SHURIKEN LEFT', 1.2); } return; }
    p.shur--; Audio64.sfx('throw');
    S.rm.proj.push({ x: p.x, y: p.y, vx: p.face.x * 7.5, vy: p.face.y * 7.5, dmg: 2, from: 'p', life: 1.2, star: 1 });
  }

  function updatePlayer(dt) {
    const p = S.p, r = S.rm;
    if (p.dead > 0) { p.dead -= dt; if (p.dead <= 0) respawn(); return; }
    p.inv = Math.max(0, p.inv - dt); p.atk = Math.max(0, p.atk - dt);
    if (press.weapon) {
      for (let n = 1; n <= WEAPONS.length; n++) { const k = (p.wi + n) % WEAPONS.length; if (p.weapons[k]) { p.wi = k; break; } }
      Audio64.sfx('pickup');
    }
    if (press.fire) attack();
    if (press.throw) throwStar();
    if (press.use) useAction();
    if (press.jump && p.jt <= 0 && p.atk <= 0) { p.jt = 0.45; Audio64.sfx('jump'); }

    let ix = (held.right ? 1 : 0) - (held.left ? 1 : 0), iy = (held.down ? 1 : 0) - (held.up ? 1 : 0);
    let dx = 0, dy = 0;
    if (ix || iy) {
      if (ix && iy) { dx = ix > 0 ? (iy > 0 ? 1 : 0) : (iy > 0 ? 0 : -1); dy = ix > 0 ? (iy > 0 ? 0 : -1) : (iy > 0 ? 1 : 0); }
      else { dx = ix + 2 * iy; dy = -ix + 2 * iy; const l = Math.hypot(dx, dy); dx /= l; dy /= l; }
      if (p.jt <= 0) p.face = { x: dx, y: dy };
    }
    let sp = 3.1;
    if (p.jt > 0) {
      p.jt -= dt; sp = 5;
      if (!(ix || iy)) { dx = p.face.x; dy = p.face.y; }
    } else if (p.atk > 0) sp *= 0.3;
    p.moving = (ix || iy || p.jt > 0) ? 1 : 0;
    if (p.kb) {
      p.kb.t -= dt; move(r, p, p.kb.x * dt * 6, p.kb.y * dt * 6, 0.25, true);
      if (p.kb.t <= 0) p.kb = null;
    }
    if (dx || dy) { move(r, p, dx * sp * dt, dy * sp * dt, 0.25, true); p.walk += dt; }

    // room transitions
    const ex = r.def.exits;
    if (p.x < -0.2 && ex.w) startRoom(ex.w, 9.55, p.y);
    else if (p.x > 10.2 && ex.e) startRoom(ex.e, 0.45, p.y);
    else if (p.y < -0.2 && ex.n) startRoom(ex.n, p.x, 9.55);
    else if (p.y > 10.2 && ex.s) startRoom(ex.s, p.x, 0.45);
    if (S.rm !== r) return;

    // hazards
    const i = Math.floor(p.x), j = Math.floor(p.y), c = tileAt(r, i, j);
    if (p.jt <= 0 && c !== null) {
      if (c === '~') { Audio64.sfx('splash'); killPlayer('YOU DROWNED'); }
      else if (c === ' ' || c === 'C') { Audio64.sfx('fall'); killPlayer('YOU FELL TO YOUR DEATH'); }
      else if (c === '^' && spikeUp(i, j)) { hurtPlayer(2, null); Audio64.sfx('spike'); }
      else if (c === 'X') { stageClear(); return; }
    }
    // pickups
    r.items.forEach(it => {
      if (it.got) return;
      if (Math.hypot(it.x - p.x, it.y - p.y) < 0.65) pickup(it);
    });
    r.items = r.items.filter(it => !it.got);
  }
  function pickup(it) {
    const p = S.p, info = ITEM_INFO[it.t];
    if (it.t === 'apple') { if (p.hp >= p.maxhp) return; p.hp = Math.min(p.maxhp, p.hp + 5); }
    else if (it.t === 'key') p.key++;
    else if (it.t === 'shuriken') p.shur += 5;
    else if (it.t === 'rope') p.rope++;
    else if (it.t === 'torch') p.torch = true;
    else if (it.t === 'amulet') p.amulet = true;
    else if (info.w) { p.weapons[info.w] = true; p.wi = info.w; }
    it.got = true; S.score += 50; Audio64.sfx('pickup'); say(info.msg, 2.5);
  }
  function stageClear() {
    S.mode = 'clear'; S.wait = 0.8; S.bonus = 1000 + S.lives * 500; S.score += S.bonus; Audio64.sfx('clear');
  }

  // ---------- enemies ----------
  function chase(r, e, tx, ty, sp, dt) {
    const dx = tx - e.x, dy = ty - e.y, d = Math.hypot(dx, dy) || 1, a0 = Math.atan2(dy, dx);
    for (const da of [0, 0.7, -0.7, 1.4, -1.4]) {
      const a = a0 + da, mx = Math.cos(a) * sp * dt, my = Math.sin(a) * sp * dt;
      if (!blocked(r, e.x + mx, e.y + my, 0.28, false)) { e.x += mx; e.y += my; e.walk += dt; return true; }
    }
    return false;
  }
  function updateEnemy(e, r, dt) {
    const T = ETYPES[e.t], p = S.p;
    e.flash = Math.max(0, e.flash - dt); e.cd -= dt;
    if (e.kb > 0) { e.kb -= dt; move(r, e, e.kx * dt * 6, e.ky * dt * 6, 0.28, false); return; }
    const dx = p.x - e.x, dy = p.y - e.y, d = Math.hypot(dx, dy) || 1;
    e.face = { x: dx / d, y: dy / d }; e.moving = 0;
    if (!e.aware) { if (d < 6.5) e.aware = true; else return; }
    if (p.dead > 0) return;
    if (T.boss) return updateBoss(e, r, dt, d);
    if (T.ranged) {
      let sp = T.sp;
      if (d < 3.2) { chase(r, e, e.x - dx, e.y - dy, sp, dt); e.moving = 1; }
      else if (d > 6.5) { chase(r, e, p.x, p.y, sp, dt); e.moving = 1; }
      if (e.cd <= 0 && d < 8) {
        e.cd = 1.9; Audio64.sfx('throw');
        r.proj.push({ x: e.x, y: e.y, vx: dx / d * 4.8, vy: dy / d * 4.8, dmg: T.dmg, from: 'e', life: 3, arrow: 1 });
      }
      return;
    }
    if (e.wind > 0) {
      e.wind -= dt;
      if (e.wind <= 0 && Math.hypot(p.x - e.x, p.y - e.y) < 1.2 && p.jt <= 0) hurtPlayer(T.dmg, e);
    } else if (d > 0.9) { if (chase(r, e, p.x, p.y, T.sp, dt)) e.moving = 1; }
    else if (e.cd <= 0) { e.wind = 0.35; e.cd = 1.2; Audio64.sfx('swing'); }
  }
  function updateBoss(e, r, dt, d) {
    const p = S.p, T = ETYPES.shogun, rage = e.hp < T.hp / 2 ? 1.35 : 1;
    if (e.dash > 0) {
      e.dash -= dt; const sp = 7 * rage;
      const mx = e.face.x * sp * dt, my = e.face.y * sp * dt;
      if (!move(r, e, mx, my, 0.3, false)) e.dash = 0;
      e.moving = 1;
      if (d < 1.1) { hurtPlayer(T.dmg, e); e.dash = 0; }
      return;
    }
    e.phase -= dt;
    if (e.wind > 0) {
      e.wind -= dt;
      if (e.wind <= 0) {
        if (e.mode === 'dash') { e.dash = 0.55; Audio64.sfx('swing'); }
        else if (Math.hypot(p.x - e.x, p.y - e.y) < 1.4 && p.jt <= 0) hurtPlayer(T.dmg, e);
      }
      return;
    }
    if (d > 1.1) { if (chase(r, e, p.x, p.y, T.sp * rage, dt)) e.moving = 1; }
    if (e.cd <= 0) {
      if (d < 1.3) { e.mode = 'slash'; e.wind = 0.4; e.cd = 0.9; Audio64.sfx('swing'); }
      else if (Math.random() < 0.5) { e.mode = 'dash'; e.wind = 0.5; e.cd = 2.6 / rage; }
      else {
        e.cd = 2.2 / rage; Audio64.sfx('throw');
        const a0 = Math.atan2(p.y - e.y, p.x - e.x);
        for (const da of [-0.3, 0, 0.3]) r.proj.push({ x: e.x, y: e.y, vx: Math.cos(a0 + da) * 4.6, vy: Math.sin(a0 + da) * 4.6, dmg: 2, from: 'e', life: 3, star: 1 });
      }
    }
  }
  function updateProj(r, dt) {
    const p = S.p;
    r.proj.forEach(q => {
      q.x += q.vx * dt; q.y += q.vy * dt; q.life -= dt;
      const i = Math.floor(q.x), j = Math.floor(q.y);
      if (i < 0 || j < 0 || i > 9 || j > 9) { q.life = 0; return; }
      if (SOLID.indexOf(r.g[j][i]) >= 0) { q.life = 0; return; }
      if (q.from === 'p') {
        for (const e of r.en) if (!e.dead && Math.hypot(e.x - q.x, e.y - q.y) < 0.6) {
          damageEnemy(e, q.dmg, q.x - q.vx * 0.1, q.y - q.vy * 0.1, 0.4); Audio64.sfx('hit'); q.life = 0; break;
        }
      } else if (p.dead <= 0 && Math.hypot(p.x - q.x, p.y - q.y) < 0.42 && p.jt <= 0.2) {
        hurtPlayer(q.dmg, { x: q.x - q.vx * 0.1, y: q.y - q.vy * 0.1 }); q.life = 0;
      }
    });
    r.proj = r.proj.filter(q => q.life > 0);
  }

  // ---------- update ----------
  function wantTrack() {
    if (S.mode === 'title' || S.mode === 'win') return 'title';
    if (S.mode === 'over') return null;
    return STAGES[S.stage].music;
  }
  function update(dt) {
    S.t += dt;
    updateParticles(dt);
    if (press.mute) Audio64.toggleMute();
    const tr = wantTrack();
    if (tr) Audio64.play(tr); else Audio64.stop();
    if (S.msg) { S.msg.t -= dt; if (S.msg.t <= 0) S.msg = null; }
    S.shake = Math.max(0, S.shake - dt);
    S.wait = Math.max(0, S.wait - dt);
    switch (S.mode) {
      case 'title':
        if (press.start) { const g = newGame(); S = g; Audio64.init(); startStage(0); }
        break;
      case 'story':
        if (press.start && S.wait <= 0) beginPlay();
        break;
      case 'play': {
        if (press.pause) { S.mode = 'pause'; break; }
        updatePlayer(dt);
        if (S.mode !== 'play') break;
        const r = S.rm;
        r.en.forEach(e => { if (!e.dead) updateEnemy(e, r, dt); });
        r.en = r.en.filter(e => !e.dead);
        updateProj(r, dt);
        if (S.bossDown && S.wait <= 0) { S.mode = 'win'; S.wait = 1.5; S.score += 10000 + S.lives * 1000; Audio64.sfx('clear'); }
        break;
      }
      case 'pause': if (press.pause || press.start) S.mode = 'play'; break;
      case 'clear':
        if (press.start && S.wait <= 0) { if (S.stage + 1 < STAGES.length) startStage(S.stage + 1); else S.mode = 'win'; }
        break;
      case 'over': case 'win':
        if (press.start && S.wait <= 0) { S = newGame(); }
        break;
    }
  }

  // ---------- rendering ----------
  const PX = (x, y, z) => [OX + (x - y) * TW / 2, OY + (x + y) * TH / 2 - (z || 0)];
  function poly(pts, col) {
    ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (let k = 1; k < pts.length; k++) ctx.lineTo(pts[k][0], pts[k][1]);
    ctx.closePath(); ctx.fill();
  }
  function diamond(i, j, z, col) { poly([PX(i, j, z), PX(i + 1, j, z), PX(i + 1, j + 1, z), PX(i, j + 1, z)], col); }
  function box(i, j, h, top, left, right, inset) {
    const a = inset || 0, x0 = i + a, y0 = j + a, x1 = i + 1 - a, y1 = j + 1 - a;
    poly([PX(x1, y0, 0), PX(x1, y1, 0), PX(x1, y1, h), PX(x1, y0, h)], right);
    poly([PX(x0, y1, 0), PX(x1, y1, 0), PX(x1, y1, h), PX(x0, y1, h)], left);
    poly([PX(x0, y0, h), PX(x1, y0, h), PX(x1, y1, h), PX(x0, y1, h)], top);
  }
  function ell(x, y, rx, ry, col) { ctx.fillStyle = col; ctx.beginPath(); ctx.ellipse(x, y, rx, ry, 0, 0, 7); ctx.fill(); }
  function hash(i, j, k) { return ((i * 73856093) ^ (j * 19349663) ^ (k * 83492791)) >>> 0; }

  function drawFloorTile(r, pal, i, j) {
    const c = r.g[j][i], t = S.t;
    if (c === ' ') {
      diamond(i, j, 0, '#050010');
      ctx.strokeStyle = '#1a1030'; ctx.lineWidth = 1; ctx.beginPath();
      const a = PX(i, j), b = PX(i + 1, j), d = PX(i + 1, j + 1), e = PX(i, j + 1);
      ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(d[0], d[1]); ctx.lineTo(e[0], e[1]); ctx.closePath(); ctx.stroke();
      for (let s = 0; s < 3; s++) {
        const h = hash(i, j, s + 20), sx = (h % 80) / 100, sy = ((h >> 6) % 80) / 100;
        const sp = PX(i + 0.1 + sx, j + 0.1 + sy);
        const twinkle = Math.sin(S.t * 2 + s * 2.1 + i) * 0.5 + 0.5;
        ctx.globalAlpha = twinkle * 0.6; ctx.fillStyle = C(1); ctx.fillRect(Math.round(sp[0]), Math.round(sp[1]), 1, 1);
      }
      ctx.globalAlpha = 1;
      return;
    }
    if (c === '~' || c === 'o') {
      diamond(i, j, 0, C(pal.water));
      const wShift = Math.sin(t * 1.2 + i * 0.7 + j * 0.5) * 0.08;
      ctx.globalAlpha = 0.25; diamond(i, j, 0, C(pal.waterHi)); ctx.globalAlpha = 1;
      ctx.fillStyle = C(pal.waterHi);
      for (let k = 0; k < 4; k++) {
        const ph = (t * 0.8 + k * 0.25 + hash(i, j, k) % 7 * 0.13) % 1, p = PX(i + 0.15 + ph * 0.6 + wShift, j + 0.15 + k * 0.2);
        ctx.fillRect(Math.round(p[0] - 3), Math.round(p[1]), 5, 1);
      }
      ctx.fillStyle = C(1); ctx.globalAlpha = 0.15;
      const sp = PX(i + 0.5 + Math.sin(t * 0.9 + j) * 0.15, j + 0.5);
      ctx.fillRect(Math.round(sp[0] - 2), Math.round(sp[1]), 3, 1);
      ctx.globalAlpha = 1;
      if (c === 'o') { const p = PX(i + 0.5, j + 0.5, 1); ell(p[0], p[1] + 1, 10, 5, C(11)); ell(p[0], p[1] - 1, 10, 5, C(12)); ell(p[0] - 1, p[1] - 2, 5, 2, C(15)); }
      return;
    }
    if (c === 'C') {
      diamond(i, j, 0, '#050014'); diamond(i, j, 0, 'rgba(64,49,141,.35)');
      ctx.fillStyle = '#000'; const p = PX(i + 0.5, j + 0.5); ctx.fillRect(Math.round(p[0] - 4), Math.round(p[1] - 1), 8, 2);
      return;
    }
    let col = C(((i + j) & 1) ? pal.f1 : pal.f2);
    if (c === ':') col = C(((i + j) & 1) ? pal.path : 15 === pal.path ? 12 : pal.path);
    if (c === ',') col = C(pal.f2);
    if (c === '=') col = C(9);
    diamond(i, j, 0, col);
    if (c === ':' || c === ',' || c === '.') {
      ctx.fillStyle = 'rgba(0,0,0,.18)';
      for (let k = 0; k < 2; k++) {
        const h = hash(i, j, k + 3), p = PX(i + 0.2 + (h % 60) / 100, j + 0.2 + ((h >> 8) % 60) / 100);
        ctx.fillRect(Math.round(p[0]), Math.round(p[1]), 2, 1);
      }
    }
    if (c === '=') {
      ctx.strokeStyle = C(0); ctx.lineWidth = 1;
      for (let k = 1; k < 5; k++) { const a = PX(i + k / 5, j), b = PX(i + k / 5, j + 1); ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke(); }
    }
    if (c === '^') {
      const up = spikeUp(i, j);
      for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) {
        const p = PX(i + 0.3 + a * 0.4, j + 0.3 + b * 0.4);
        if (up) { ctx.fillStyle = C(1); ctx.beginPath(); ctx.moveTo(p[0] - 2, p[1]); ctx.lineTo(p[0] + 2, p[1]); ctx.lineTo(p[0], p[1] - 7); ctx.fill(); }
        else { ctx.fillStyle = C(11); ctx.fillRect(Math.round(p[0] - 1), Math.round(p[1]), 2, 1); }
      }
    }
    if (c === 'X') {
      const f = (Math.sin(t * 6) + 1) / 2;
      diamond(i, j, 0, f > 0.5 ? C(7) : C(1));
      const p = PX(i + 0.5, j + 0.5); drawTextC(ctx, '>', p[0], p[1] - 3, C(0), 1);
    }
  }
  function drawTall(r, pal, i, j) {
    const c = r.g[j][i], p = PX(i + 0.5, j + 0.5);
    switch (c) {
      case '#': {
        box(i, j, 12, C(pal.wt), C(pal.wl), C(pal.wr));
        ctx.strokeStyle = 'rgba(0,0,0,.28)'; ctx.lineWidth = 1;
        for (const h of [4, 8]) {
          let a = PX(i + 1, j, h), b = PX(i + 1, j + 1, h), d = PX(i, j + 1, h);
          ctx.beginPath(); ctx.moveTo(a[0], a[1] + .5); ctx.lineTo(b[0], b[1] + .5); ctx.lineTo(d[0], d[1] + .5); ctx.stroke();
        }
        break;
      }
      case 'T': {
        ctx.fillStyle = C(9); ctx.fillRect(Math.round(p[0] - 2), Math.round(p[1] - 12), 4, 14);
        ell(p[0], p[1] - 3, 7, 3, 'rgba(0,0,0,.3)');
        ell(p[0], p[1] - 20, 12, 8, C(pal.bush)); ell(p[0] - 3, p[1] - 23, 8, 6, C(pal.bushT)); ell(p[0] + 4, p[1] - 17, 7, 5, C(pal.bush));
        break;
      }
      case 'b': ell(p[0], p[1] - 2, 11, 6, 'rgba(0,0,0,.3)'); ell(p[0], p[1] - 5, 10, 7, C(pal.bush)); ell(p[0] - 2, p[1] - 8, 6, 3, C(pal.bushT)); break;
      case '|': {
        ell(p[0], p[1] + 1, 6, 3, 'rgba(0,0,0,.3)');
        ctx.fillStyle = C(pal.wr); ctx.fillRect(Math.round(p[0] - 4), Math.round(p[1] - 24), 8, 24);
        ctx.fillStyle = C(pal.wt); ctx.fillRect(Math.round(p[0] - 4), Math.round(p[1] - 24), 3, 24);
        ctx.fillRect(Math.round(p[0] - 6), Math.round(p[1] - 26), 12, 3); ctx.fillRect(Math.round(p[0] - 6), Math.round(p[1] - 2), 12, 2);
        break;
      }
      case 'S': {
        box(i, j, 6, C(pal.wt), C(pal.wl), C(pal.wr), 0.22);
        ctx.fillStyle = C(15); ctx.fillRect(Math.round(p[0] - 3), Math.round(p[1] - 22), 6, 14);
        ctx.fillRect(Math.round(p[0] - 2), Math.round(p[1] - 27), 4, 5);
        ctx.fillStyle = C(12); ctx.fillRect(Math.round(p[0] + 1), Math.round(p[1] - 22), 2, 14); ctx.fillRect(Math.round(p[0] - 6), Math.round(p[1] - 20), 3, 2);
        break;
      }
      case 'F': {
        box(i, j, 7, C(11), C(0), C(11), 0.25);
        const f = Math.sin(S.t * 14 + i) * 1.5, f2 = Math.sin(S.t * 11 + j) * 1.2;
        ctx.fillStyle = C(2); ctx.beginPath(); ctx.moveTo(p[0] - 5, p[1] - 8); ctx.lineTo(p[0] + 5, p[1] - 8); ctx.lineTo(p[0] + f * 0.8, p[1] - 21); ctx.fill();
        ctx.fillStyle = C(8); ctx.beginPath(); ctx.moveTo(p[0] - 4, p[1] - 8); ctx.lineTo(p[0] + 4, p[1] - 8); ctx.lineTo(p[0] + f, p[1] - 19); ctx.fill();
        ctx.fillStyle = C(7); ctx.beginPath(); ctx.moveTo(p[0] - 2, p[1] - 8); ctx.lineTo(p[0] + 2, p[1] - 8); ctx.lineTo(p[0] - f * .5, p[1] - 15); ctx.fill();
        ctx.fillStyle = C(1); ctx.fillRect(Math.round(p[0] + f2), Math.round(p[1] - 14), 1, 2);
        ctx.globalAlpha = 0.15; ctx.fillStyle = C(8);
        ell(p[0], p[1] - 2, 14, 7, C(8));
        ctx.globalAlpha = 1;
        break;
      }
      case 'G': {
        box(i, j, 12, C(9), C(8), C(9));
        ctx.fillStyle = C(11);
        for (let k = 1; k < 4; k++) { const a = PX(i + k / 4, j + 1, 1), b = PX(i + k / 4, j + 1, 11); ctx.fillRect(Math.round(a[0]), Math.round(b[1]), 1, 10); }
        const a = PX(i + 0.5, j + 1, 6); ctx.fillStyle = C(7); ctx.fillRect(Math.round(a[0] - 1), Math.round(a[1] - 1), 3, 3);
        break;
      }
      case 'A': {
        box(i, j, 12, C(5), C(13), C(5));
        const a = PX(i + 0.5, j + 1, 6); ctx.fillStyle = C(1); ctx.fillRect(Math.round(a[0] - 2), Math.round(a[1] - 2), 5, 5);
        ctx.fillStyle = C(5); ctx.fillRect(Math.round(a[0] - 1), Math.round(a[1] - 1), 3, 3);
        break;
      }
    }
  }

  function human(sx, sy, o) {
    const s = o.s || 1, w = o.walk ? Math.sin(o.walk * 11) : 0, bob = o.walk ? Math.abs(w) : 0;
    ctx.save(); ctx.translate(Math.round(sx), Math.round(sy - (o.z || 0))); ctx.scale(s * (o.flip || 1), s);
    const F = o.flash ? '#fff' : null;
    ctx.fillStyle = F || o.legs; ctx.fillRect(-3, -6, 2, 6 - (w > 0 ? Math.round(w * 2) : 0)); ctx.fillRect(1, -6, 2, 6 - (w < 0 ? Math.round(-w * 2) : 0));
    ctx.translate(0, -Math.round(bob));
    ctx.fillStyle = F || o.body; ctx.fillRect(-4, -14, 8, 8);
    ctx.fillStyle = F || o.trim; ctx.fillRect(-4, -8, 8, 1);
    ctx.fillStyle = F || o.body; ctx.fillRect(-6, -13 + Math.round(w), 2, 6); ctx.fillRect(4, -13 - Math.round(w), 2, 6);
    ctx.fillStyle = F || o.head;
    if (o.skel) {
      ctx.fillStyle = F || C(1); ctx.fillRect(-3, -20, 6, 6); ctx.fillStyle = C(0); ctx.fillRect(-2, -18, 2, 2); ctx.fillRect(1, -18, 2, 2); ctx.fillRect(-1, -15, 2, 1);
      ctx.fillStyle = C(0); for (let k = 0; k < 3; k++) ctx.fillRect(-3, -13 + k * 2, 6, 1);
    } else if (o.mask) {
      ctx.fillStyle = F || C(0); ctx.fillRect(-3, -20, 6, 6);
      ctx.fillStyle = F || C(10); ctx.fillRect(-2, -18, 5, 2); ctx.fillStyle = C(0); ctx.fillRect(1, -18, 1, 1);
      ctx.fillStyle = F || C(2); ctx.fillRect(-3, -20, 6, 1); ctx.fillRect(-6, -19, 3, 1); ctx.fillRect(-7, -17, 2, 1);
    } else {
      ctx.fillRect(-3, -20, 6, 6); ctx.fillStyle = C(0); ctx.fillRect(1, -18, 1, 1);
      if (o.helm) {
        ctx.fillStyle = F || o.trim; ctx.fillRect(-4, -21, 8, 3);
        if (o.helm >= 2) { ctx.fillRect(-6, -23, 2, 3); ctx.fillRect(4, -23, 2, 3); }
        if (o.helm >= 3) { ctx.fillRect(-7, -26, 2, 4); ctx.fillRect(5, -26, 2, 4); ctx.fillRect(-1, -24, 2, 3); }
      } else { ctx.fillStyle = F || o.trim; ctx.fillRect(-3, -21, 6, 2); }
    }
    if (o.bow) { ctx.fillStyle = C(9); ctx.fillRect(6, -17, 1, 11); ctx.fillStyle = C(1); ctx.fillRect(7, -16, 1, 9); }
    ctx.restore();
  }
  function shadow(x, y, r) { const p = PX(x, y); ell(p[0], p[1], r, r / 2, 'rgba(0,0,0,.35)'); }

  function drawPlayer() {
    const p = S.p, r = S.rm;
    const sp = PX(p.x, p.y), jh = p.jt > 0 ? Math.sin(Math.PI * (1 - p.jt / 0.45)) * 11 : 0;
    if (p.inv > 0 && p.dead <= 0 && Math.floor(S.t * 20) % 2 === 0) return;
    shadow(p.x, p.y, 7 - jh * 0.15);
    const flip = (p.face.x - p.face.y) < -0.01 ? -1 : 1;
    if (p.dead > 0) { // collapse
      ctx.save(); ctx.translate(sp[0], sp[1] - 2); ctx.rotate(Math.min(1, (1.6 - p.dead) * 3) * 1.5);
      ctx.fillStyle = C(0); ctx.fillRect(-4, -8, 8, 8); ctx.fillStyle = C(2); ctx.fillRect(-3, -9, 6, 1); ctx.restore(); return;
    }
    human(sp[0], sp[1], { body: C(6), legs: C(0), trim: C(2), head: C(0), mask: 1, walk: p.moving ? p.walk : 0, flip, z: jh, flash: 0 });
    if (p.atk > 0) {
      const w = WEAPONS[p.wi], t = 1 - p.atk / p.atkMax;
      const dxs = (p.face.x - p.face.y) * TW / 2, dys = (p.face.x + p.face.y) * TH / 2, len = Math.hypot(dxs, dys) || 1;
      const a0 = Math.atan2(dys, dxs) + (t - 0.5) * 2.0, L = w.rng * 17;
      const hx = sp[0], hy = sp[1] - 10 - jh;
      ctx.lineWidth = p.wi === 0 ? 3 : 2;
      ctx.strokeStyle = p.wi === 3 ? C(1) : p.wi === 1 ? C(8) : p.wi === 2 ? C(9) : C(10);
      ctx.beginPath(); ctx.moveTo(hx, hy); ctx.lineTo(hx + Math.cos(a0) * L, hy + Math.sin(a0) * L * 0.7); ctx.stroke();
      if (p.wi === 2) { ctx.strokeStyle = C(12); ctx.beginPath(); ctx.moveTo(hx + Math.cos(a0) * L, hy + Math.sin(a0) * L * 0.7); ctx.lineTo(hx + Math.cos(a0 + 0.8) * L * 1.1, hy + Math.sin(a0 + 0.8) * L * 0.77); ctx.stroke(); }
      ctx.strokeStyle = 'rgba(255,255,255,.35)'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(hx, hy, L * 0.9, a0 - 0.9, a0, false); ctx.stroke();
    }
  }
  function drawEnemy(e) {
    const T = ETYPES[e.t], sp = PX(e.x, e.y), flip = (e.face.x - e.face.y) < -0.01 ? -1 : 1;
    shadow(e.x, e.y, T.boss ? 11 : 7);
    human(sp[0], sp[1], { body: C(T.body), legs: C(T.legs), trim: C(T.trim), head: C(T.head), skel: T.skel, helm: T.helm, s: T.s,
      bow: T.ranged, walk: e.moving ? e.walk : 0, flip, flash: e.flash > 0 });
    if (e.wind > 0 || e.dash > 0) {
      ctx.fillStyle = C(10); ctx.fillRect(Math.round(sp[0] - 1), Math.round(sp[1] - 34 * (T.s || 1)), 3, 5);
      ctx.fillRect(Math.round(sp[0] - 1), Math.round(sp[1] - 28 * (T.s || 1)), 3, 2);
    }
    if (T.boss) { // health bar
      ctx.fillStyle = C(0); ctx.fillRect(100, 20, 120, 5); ctx.fillStyle = C(2); ctx.fillRect(101, 21, Math.max(0, 118 * e.hp / T.hp), 3);
      drawTextC(ctx, 'KUROKAGE', 160, 12, C(7), 1);
    }
  }
  function drawProj(q) {
    const sp = PX(q.x, q.y, 6);
    if (q.star) {
      const a = S.t * 25; ctx.fillStyle = C(1);
      ctx.fillRect(Math.round(sp[0] + Math.cos(a) * 3 - 1), Math.round(sp[1] + Math.sin(a) * 3 - 1), 2, 2);
      ctx.fillRect(Math.round(sp[0] - Math.cos(a) * 3 - 1), Math.round(sp[1] - Math.sin(a) * 3 - 1), 2, 2);
      ctx.fillRect(Math.round(sp[0] - 1), Math.round(sp[1] - 1), 2, 2);
    } else {
      const dxs = (q.vx - q.vy), dys = (q.vx + q.vy) / 2, l = Math.hypot(dxs, dys) || 1;
      ctx.strokeStyle = C(7); ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(sp[0], sp[1]); ctx.lineTo(sp[0] - dxs / l * 6, sp[1] - dys / l * 6); ctx.stroke();
      ctx.fillStyle = C(1); ctx.fillRect(Math.round(sp[0] - 1), Math.round(sp[1] - 1), 2, 2);
    }
  }
  function drawItem(it) {
    const bob = Math.sin(S.t * 4 + it.x) * 1.5, sp = PX(it.x, it.y, 6 + bob), g = PX(it.x, it.y);
    ell(g[0], g[1], 5, 2.5, 'rgba(0,0,0,.35)');
    const x = Math.round(sp[0]), y = Math.round(sp[1]);
    switch (it.t) {
      case 'apple': ctx.fillStyle = C(2); ctx.fillRect(x - 3, y - 3, 6, 5); ctx.fillStyle = C(10); ctx.fillRect(x - 2, y - 3, 2, 2); ctx.fillStyle = C(5); ctx.fillRect(x, y - 6, 2, 3); break;
      case 'key': ctx.fillStyle = C(7); ctx.fillRect(x - 3, y - 4, 4, 4); ctx.fillStyle = C(0); ctx.fillRect(x - 2, y - 3, 2, 2); ctx.fillStyle = C(7); ctx.fillRect(x, y - 3, 6, 2); ctx.fillRect(x + 4, y - 1, 2, 2); break;
      case 'shuriken': ctx.fillStyle = C(15); ctx.fillRect(x - 4, y - 1, 8, 2); ctx.fillRect(x - 1, y - 4, 2, 8); ctx.fillStyle = C(0); ctx.fillRect(x - 1, y - 1, 2, 2); break;
      case 'rope': ctx.fillStyle = C(8); ctx.fillRect(x - 4, y - 4, 8, 6); ctx.fillStyle = C(9); for (let k = 0; k < 3; k++) ctx.fillRect(x - 4, y - 3 + k * 2, 8, 1); break;
      case 'torch': ctx.fillStyle = C(9); ctx.fillRect(x - 1, y - 2, 3, 8); ctx.fillStyle = C(8); ctx.fillRect(x - 2, y - 6, 5, 4); ctx.fillStyle = C(7); ctx.fillRect(x - 1, y - 8, 3, 3); break;
      case 'amulet': ctx.fillStyle = C(5); ctx.fillRect(x - 4, y - 5, 8, 8); ctx.fillStyle = C(13); ctx.fillRect(x - 3, y - 4, 3, 3); ctx.fillStyle = C(0); ctx.fillRect(x - 1, y - 2, 2, 2); break;
      case 'staff': ctx.fillStyle = C(8); ctx.fillRect(x - 7, y - 1, 14, 2); ctx.fillStyle = C(9); ctx.fillRect(x - 7, y - 1, 2, 2); ctx.fillRect(x + 5, y - 1, 2, 2); break;
      case 'nunchaku': ctx.fillStyle = C(9); ctx.fillRect(x - 6, y - 4, 2, 7); ctx.fillRect(x + 4, y - 4, 2, 7); ctx.fillStyle = C(15); ctx.fillRect(x - 4, y - 4, 8, 1); break;
      case 'sword': ctx.fillStyle = C(1); ctx.fillRect(x - 6, y - 2, 12, 2); ctx.fillStyle = C(2); ctx.fillRect(x - 8, y - 3, 2, 4); ctx.fillStyle = C(7); ctx.fillRect(x - 7, y - 4, 1, 6); break;
    }
    if (it.t !== 'apple') { ctx.fillStyle = 'rgba(255,255,160,' + (0.5 + 0.5 * Math.sin(S.t * 6 + it.y)) + ')'; ctx.fillRect(x + 6, y - 7, 1, 3); ctx.fillRect(x + 5, y - 6, 3, 1); }
  }

  function drawWorld() {
    const r = S.rm, pal = STAGES[S.stage].pal;
    for (let j = 0; j < 10; j++) for (let i = 0; i < 10; i++) drawFloorTile(r, pal, i, j);
    const list = [];
    for (let j = 0; j < 10; j++) for (let i = 0; i < 10; i++) {
      const ch = r.g[j][i];
      if (SOLID.indexOf(ch) >= 0) list.push({ d: i + j + 1, f: () => drawTall(r, pal, i, j) });
      if (ch === 'F' && Math.random() < 0.12) {
        const fp = PX(i + 0.5, j + 0.5);
        spawnParticle(fp[0] + rand(-3, 3), fp[1] - 18, 'ember');
      }
    }
    if (S.stage === 1 && Math.random() < 0.02) {
      const fp = PX(rand(1, 9), rand(1, 9));
      spawnParticle(fp[0], fp[1] - 10, 'firefly');
    }
    if (S.stage === 3 && Math.random() < 0.03) {
      const fp = PX(rand(1, 9), rand(1, 9));
      spawnParticle(fp[0], fp[1] - 5, 'dust');
    }
    r.items.forEach(it => list.push({ d: it.x + it.y, f: () => drawItem(it) }));
    r.en.forEach(e => list.push({ d: e.x + e.y, f: () => drawEnemy(e) }));
    r.proj.forEach(q => list.push({ d: q.x + q.y + 0.1, f: () => drawProj(q) }));
    list.push({ d: S.p.x + S.p.y, f: drawPlayer });
    list.sort((a, b) => a.d - b.d).forEach(o => o.f());
    drawParticles();
    if (r.def.dark) {
      const p = S.p, sp = PX(p.x, p.y, 8);
      dctx.globalCompositeOperation = 'source-over'; dctx.clearRect(0, 0, W, H);
      dctx.fillStyle = 'rgba(0,0,0,0.94)'; dctx.fillRect(0, 0, W, H);
      dctx.globalCompositeOperation = 'destination-out';
      const light = (x, y, rad) => {
        const g = dctx.createRadialGradient(x, y, 0, x, y, rad);
        g.addColorStop(0, 'rgba(0,0,0,1)'); g.addColorStop(0.6, 'rgba(0,0,0,.75)'); g.addColorStop(1, 'rgba(0,0,0,0)');
        dctx.fillStyle = g; dctx.fillRect(x - rad, y - rad, rad * 2, rad * 2);
      };
      light(sp[0], sp[1], p.torch ? 92 : 40);
      for (let j = 0; j < 10; j++) for (let i = 0; i < 10; i++) if (r.g[j][i] === 'F') { const q = PX(i + .5, j + .5, 10); light(q[0], q[1], 55); }
      ctx.drawImage(dc, 0, 0);
    }
  }

  function hud() {
    const p = S.p;
    ctx.fillStyle = C(0); ctx.fillRect(0, 172, W, 28); ctx.fillRect(0, 0, W, 9);
    drawTextC(ctx, 'STAGE ' + (S.stage + 1) + '  ' + STAGES[S.stage].name, 160, 1, C(7), 1);
    drawText(ctx, 'LIVES', 6, 176, C(14), 1);
    for (let k = 0; k < Math.min(5, S.lives); k++) { ctx.fillStyle = C(0); ctx.fillRect(40 + k * 9, 175, 7, 8); ctx.fillStyle = C(2); ctx.fillRect(40 + k * 9, 176, 7, 2); ctx.fillStyle = C(10); ctx.fillRect(42 + k * 9, 179, 4, 2); }
    drawText(ctx, 'SCORE ' + String(S.score).padStart(6, '0'), 214, 176, C(1), 1);
    drawText(ctx, 'ENERGY', 6, 188, C(14), 1);
    for (let k = 0; k < p.maxhp; k++) { ctx.fillStyle = k < p.hp ? (p.hp <= 4 ? C(2) : C(5)) : C(11); ctx.fillRect(46 + k * 6, 187, 5, 7); }
    drawText(ctx, WEAPONS[p.wi].n, 128, 188, C(7), 1);
    let x = 200;
    drawText(ctx, '*' + p.shur, x, 188, C(1), 1); x += 26;
    if (p.key) { drawText(ctx, 'KEY', x, 188, C(7), 1); x += 22; }
    if (p.rope) { drawText(ctx, 'ROPE', x, 188, C(8), 1); x += 28; }
    if (p.torch) { drawText(ctx, 'TORCH', x, 188, C(8), 1); x += 34; }
    if (p.amulet) drawText(ctx, 'JADE', x, 188, C(13), 1);
    if (S.msg) {
      ctx.fillStyle = 'rgba(0,0,0,.65)'; ctx.fillRect(0, 160, W, 11);
      drawTextC(ctx, S.msg.text, 160, 162, C(1), 1);
    }
  }
  function overlay(title, lines, sub, tcol) {
    ctx.fillStyle = C(6); ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = C(0); ctx.fillRect(10, 10, W - 20, H - 20);
    for (let k = 0; k < 3; k++) {
      const bx = 11 + k, by = 11 + k;
      ctx.strokeStyle = k === 0 ? C(14) : 'rgba(120,120,120,' + (0.3 - k * 0.1) + ')';
      ctx.lineWidth = 1; ctx.strokeRect(bx, by, W - 2 * bx - 1, H - 2 * by - 1);
    }
    drawTextC(ctx, title, 160, 28, tcol || C(7), 3, C(2));
    lines.forEach((l, k) => drawTextC(ctx, l, 160, 70 + k * 12, C(1), 1));
    if (sub && Math.floor(S.t * 2) % 2 === 0) drawTextC(ctx, sub, 160, 174, C(13), 1);
  }

  const LORE = [
    'THE KOGA CLAN GUARDED THE',
    'FIVE SCROLLS OF SHADOW',
    'ANCIENT TEXTS OF FORBIDDEN POWER.',
    '',
    'KUROKAGE, THE ROGUE SHOGUN,',
    'RAIDED THE MOUNTAIN SHRINE',
    'AT DAWN. THE MONKS FELL.',
    'THE SCROLLS WERE TAKEN.',
    '',
    'ONLY ONE NINJA SURVIVED.',
    'THE LAST SHADOW OF KOGA.',
    '',
    'YOUR PATH IS VENGEANCE.',
    'YOUR DUTY IS THE SCROLLS.',
  ];

  function drawTitle() {
    ctx.fillStyle = C(0); ctx.fillRect(0, 0, W, H);
    for (let k = 0; k < 14; k++) {
      const y = 38 + k * 4 + Math.sin(S.t * 2 + k * 0.5) * 12;
      ctx.fillStyle = C([6, 14, 3, 1, 3, 14, 6][k % 7]); ctx.fillRect(0, Math.round(y), W, 2);
    }
    ctx.fillStyle = C(0); ctx.fillRect(40, 28, 240, 82);
    drawTextC(ctx, 'C64', 160, 34, C(7), 4, C(2));
    drawTextC(ctx, 'NINJA', 160, 66, C(1), 5, C(6));
    const ninjaWalk = Math.sin(S.t) > 0.5 ? S.t : 0;
    human(42, 106, { body: C(6), legs: C(0), trim: C(2), head: C(0), mask: 1, s: 2.5, walk: ninjaWalk });
    human(278, 106, { body: C(4), legs: C(0), trim: C(7), head: C(8), helm: 3, s: 2, flip: -1, walk: Math.sin(S.t * 0.7) > 0.3 ? S.t * 0.6 : 0 });

    const scrollY = ((S.t * 9) % (LORE.length * 11 + 60)) - 10;
    ctx.save();
    ctx.beginPath(); ctx.rect(20, 112, 280, 48); ctx.clip();
    LORE.forEach((l, k) => {
      const ly = 118 + k * 10 - scrollY;
      if (ly > 108 && ly < 165) {
        const fade = Math.min(1, (165 - ly) / 20, (ly - 108) / 12);
        ctx.globalAlpha = fade;
        drawTextC(ctx, l, 160, ly, l === '' ? C(0) : C(14), 1);
      }
    });
    ctx.globalAlpha = 1; ctx.restore();

    if (Math.floor(S.t * 2) % 2 === 0) drawTextC(ctx, 'PRESS ENTER TO START', 160, 170, C(13), 1);
    drawTextC(ctx, '6 STAGES  1 SHOGUN  0 MERCY', 160, 182, C(12), 1);

    const ctl = 'WASD MOVE  SPACE STRIKE  Z STAR  SHIFT JUMP';
    drawTextC(ctx, ctl, 160, 192, C(15), 1);
  }

  function render() {
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = C(0); ctx.fillRect(0, 0, W, H);
    switch (S.mode) {
      case 'title': drawTitle(); break;
      case 'story': {
        const st = STAGES[S.stage];
        overlay('STAGE ' + (S.stage + 1), st.story, 'PRESS ENTER', C(7));
        drawTextC(ctx, st.name, 160, 54, C(14), 1);
        const swordX = 30 + Math.sin(S.t * 2) * 2;
        ctx.fillStyle = C(1); ctx.fillRect(Math.round(swordX), 30, 8, 2);
        ctx.fillStyle = C(2); ctx.fillRect(Math.round(swordX) - 2, 29, 2, 4);
        const swordX2 = W - 38 - Math.sin(S.t * 2) * 2;
        ctx.fillStyle = C(1); ctx.fillRect(Math.round(swordX2), 30, 8, 2);
        ctx.fillStyle = C(2); ctx.fillRect(Math.round(swordX2) + 8, 29, 2, 4);
        break;
      }
      case 'clear':
        overlay('STAGE CLEAR', ['BONUS ' + S.bonus, 'SCORE ' + S.score, '', S.stage + 1 < STAGES.length ? 'NEXT: ' + STAGES[S.stage + 1].name : 'THE SHOGUN AWAITS...'], 'PRESS ENTER', C(13));
        break;
      case 'over': overlay('GAME OVER', ['THE SHADOWS CLAIM ANOTHER SOUL.', 'THE SCROLLS REMAIN IN DARKNESS.', 'THE KOGA CLAN IS NO MORE.', '', 'SCORE ' + S.score], 'PRESS ENTER', C(2)); break;
      case 'win': overlay('VICTORY', ['KUROKAGE FALLS.', 'THE SCROLLS ARE RECLAIMED.', 'THE KOGA CLAN\'S HONOR IS RESTORED.', 'YOU VANISH INTO THE MIST.', '', 'FINAL SCORE ' + S.score, 'LIVES REMAINING ' + S.lives], 'PRESS ENTER', C(13)); break;
      default: {
        ctx.save();
        if (S.shake > 0) ctx.translate(Math.round(rand(-2, 2)), Math.round(rand(-1, 1)));
        drawWorld();
        ctx.restore();
        hud();
        if (S.mode === 'pause') { ctx.fillStyle = 'rgba(0,0,0,.6)'; ctx.fillRect(0, 0, W, H); drawTextC(ctx, 'PAUSED', 160, 90, C(7), 3, C(2)); }
      }
    }
    for (let y = 0; y < H; y += 2) { ctx.fillStyle = 'rgba(0,0,0,0.08)'; ctx.fillRect(0, y, W, 1); }
  }

  // ---------- boot ----------
  let last = performance.now();
  function frame(ts) {
    const dt = Math.min(0.05, (ts - last) / 1000 || 0.016); last = ts;
    update(dt); render();
    for (const k in press) press[k] = false;
    requestAnimationFrame(frame);
  }
  const qs = params.get('stage');
  if (qs !== null) {
    const n = Math.max(0, Math.min(STAGES.length - 1, (+qs || 1) - 1));
    S.lives = GOD ? 99 : 3; startStage(n);
    const p = S.p; p.weapons = [true, true, true, true]; p.wi = 3; p.shur = 20; p.torch = params.get('torch') === '1';
    if (params.get('items') === '1') { p.rope = 1; p.amulet = true; p.key = 1; }
    S.wait = 0; beginPlay();
    const rm = params.get('room'); if (rm && STAGES[n].rooms[rm]) startRoom(rm, 4.5, 4.5);
  }
  window.__game = { get S() { return S; }, STAGES, getRoom, startRoom, held, press };
  requestAnimationFrame(frame);
})();
