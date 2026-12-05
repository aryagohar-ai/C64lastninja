// SID-flavoured WebAudio synth: square lead, triangle bass, noise drums.
// All tunes are original compositions written for this project.
const Audio64 = (() => {
  let ac = null, master = null, muted = false, noiseBuf = null;
  let song = null, step = 0, nextTime = 0, timer = null;

  const NOTE = { C: 0, 'C#': 1, D: 2, 'D#': 3, E: 4, F: 5, 'F#': 6, G: 7, 'G#': 8, A: 9, 'A#': 10, B: 11 };
  function freq(n) {
    const m = /^([A-G]#?)(\d)$/.exec(n);
    if (!m) return 0;
    const midi = 12 * (+m[2] + 1) + NOTE[m[1]];
    return 440 * Math.pow(2, (midi - 69) / 12);
  }
  function parse(str) { return str.trim().split(/\s+/); }

  // Tunes: lead (8th notes), bass (8th notes), drums (k=kick s=snare h=hat).
  const SONGS = {
    title: { bpm: 126,
      lead: parse('A4 - C5 - E5 - D5 C5 B4 - A4 - E4 - - - F4 - A4 - C5 - B4 A4 E5 - - - - - . . A4 - C5 - E5 - F5 E5 D5 - C5 - B4 - A4 - G4 - A4 - B4 - C5 - E5 - D5 C5 A4 - - - - - - -'),
      bass: parse('A2 . A2 A3 . A2 E2 . F2 . F2 F3 . F2 E2 . A2 . A2 A3 . A2 G2 . F2 . E2 E3 . E2 E2 .'),
      drums: parse('k . h . s . h h k . k h s . h .') },
    s1: { bpm: 112,
      lead: parse('E4 - - G4 A4 - - - B4 - A4 G4 E4 - - - D4 - E4 - G4 - A4 - G4 - E4 - - - . . E4 - - G4 A4 - - - C5 - B4 A4 G4 - - - A4 - G4 - E4 - D4 - E4 - - - - - . .'),
      bass: parse('E2 . . E2 . . E3 . D2 . . D2 . . D3 . C2 . . C2 . . C3 . D2 . . D2 B1 . D2 .'),
      drums: parse('k . . h s . . h k . k . s . h h') },
    s2: { bpm: 132,
      lead: parse('D5 - A4 - D5 E5 F5 - E5 D5 A4 - - - C5 - A#4 - A4 - G4 - A4 - D4 - - - - - . . D5 - A4 - D5 E5 F5 - G5 F5 E5 - D5 - C5 - A4 - C5 - D5 - - - - - . . . . . .'),
      bass: parse('D2 . D3 . D2 . D3 . A#1 . A#2 . A#1 . A#2 . C2 . C3 . C2 . C3 . A1 . A2 . A1 . C2 .'),
      drums: parse('k . h . s . h . k h k . s . h s') },
    s3: { bpm: 100,
      lead: parse('G4 - B4 - D5 - - - C5 - B4 - G4 - - - A4 - B4 - C5 - D5 - B4 - - - - - . . E5 - D5 - B4 - - - C5 - B4 - A4 - - - G4 - A4 - B4 - A4 - G4 - - - - - . .'),
      bass: parse('G2 . D3 . G2 . D3 . C2 . G2 . C2 . G2 . A1 . E2 . A1 . E2 . D2 . A2 . D2 . F#2 .'),
      drums: parse('k . . . h . . . s . . . h . . h') },
    s4: { bpm: 96,
      lead: parse('A3 - - - C4 - B3 - A3 - - - E3 - - - F3 - - - E3 - D#3 - E3 - - - - - . . A3 - - - C4 - D4 - E4 - - - F4 - E4 - D#4 - - - E4 - - - - - - - . .'),
      bass: parse('A1 . . . A1 . . . F1 . . . F1 . . . D2 . . . D2 . . . E1 . . . E1 . E2 .'),
      drums: parse('k . . . . . h . s . . . . . h .') },
    s5: { bpm: 138,
      lead: parse('C5 - G4 - C5 - D#5 - D5 - C5 - G4 - - - G#4 - G4 - F4 - D#4 - D4 - G3 - - - . . C5 - G4 - C5 - D#5 - F5 - G5 - D#5 - D5 - C5 - D5 - D#5 - D5 - C5 - - - - - . .'),
      bass: parse('C2 C3 C2 C3 C2 C3 C2 C3 G#1 G#2 G#1 G#2 G1 G2 G1 G2 C2 C3 C2 C3 C2 C3 C2 C3 F1 F2 G1 G2 G1 G2 B1 B2'),
      drums: parse('k h s h k h s h k k s h k h s s') },
    s6: { bpm: 144,
      lead: parse('E5 - - D#5 E5 - B4 - C5 - B4 - A4 - G#4 - A4 - - - E4 - - - - - . . . . . . E5 - - D#5 E5 - G5 - F5 - E5 - D5 - C5 - B4 - C5 - B4 - G#4 - E4 - - - - - . .'),
      bass: parse('A1 A2 A1 A2 A1 A2 A1 A2 F1 F2 F1 F2 E1 E2 E1 E2 A1 A2 A1 A2 D2 D3 D2 D3 E1 E2 E1 E2 G#1 G#2 E1 E2'),
      drums: parse('k h s h k k s h k h s h k k s s') }
  };

  function init() {
    if (ac) { if (ac.state === 'suspended') ac.resume(); return; }
    try {
      ac = new (window.AudioContext || window.webkitAudioContext)();
    } catch (e) { ac = null; return; }
    master = ac.createGain(); master.gain.value = muted ? 0 : 0.5; master.connect(ac.destination);
    noiseBuf = ac.createBuffer(1, ac.sampleRate * 0.5, ac.sampleRate);
    const d = noiseBuf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  }

  function tone(type, f, t, dur, vol, slideTo) {
    if (!ac || !f) return;
    const o = ac.createOscillator(), g = ac.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + 0.008);
    g.gain.setValueAtTime(vol, t + Math.max(0.01, dur * 0.6));
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g); g.connect(master); o.start(t); o.stop(t + dur + 0.02);
  }
  function noise(t, dur, vol, hp, lp) {
    if (!ac) return;
    const s = ac.createBufferSource(); s.buffer = noiseBuf;
    const f1 = ac.createBiquadFilter(); f1.type = 'highpass'; f1.frequency.value = hp || 1000;
    const f2 = ac.createBiquadFilter(); f2.type = 'lowpass'; f2.frequency.value = lp || 12000;
    const g = ac.createGain();
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.connect(f1); f1.connect(f2); f2.connect(g); g.connect(master);
    s.start(t); s.stop(t + dur + 0.02);
  }

  function holdLen(arr, i) { let n = 1; while (arr[(i + n) % arr.length] === '-' && n < arr.length) n++; return n; }

  function schedule() {
    if (!ac || !song) return;
    const spb = 60 / song.bpm / 2; // 8th note
    while (nextTime < ac.currentTime + 0.15) {
      const L = song.lead, B = song.bass, D = song.drums;
      const li = step % L.length, bi = step % B.length, di = step % D.length;
      const ln = L[li], bn = B[bi], dn = D[di];
      if (ln !== '-' && ln !== '.') tone('square', freq(ln), nextTime, spb * holdLen(L, li) * 0.95, 0.07);
      if (bn !== '-' && bn !== '.') tone('triangle', freq(bn), nextTime, spb * holdLen(B, bi) * 0.9, 0.22);
      if (dn === 'k') tone('sine', 150, nextTime, 0.12, 0.35, 40);
      else if (dn === 's') noise(nextTime, 0.12, 0.18, 1200, 8000);
      else if (dn === 'h') noise(nextTime, 0.04, 0.06, 7000);
      nextTime += spb; step++;
    }
  }

  return {
    init,
    play(name) {
      if (!ac) return;
      if (song === SONGS[name]) return;
      song = SONGS[name] || null; step = 0; nextTime = ac.currentTime + 0.05;
      if (!timer) timer = setInterval(schedule, 25);
    },
    stop() { song = null; },
    toggleMute() {
      muted = !muted;
      if (master) master.gain.value = muted ? 0 : 0.5;
      return muted;
    },
    get muted() { return muted; },
    sfx(name) {
      if (!ac) return;
      const t = ac.currentTime;
      switch (name) {
        case 'swing': noise(t, 0.09, 0.12, 2500, 6000); break;
        case 'hit': noise(t, 0.08, 0.3, 300, 3000); tone('square', 110, t, 0.08, 0.1, 60); break;
        case 'hurt': tone('square', 300, t, 0.2, 0.12, 80); break;
        case 'jump': tone('square', 220, t, 0.18, 0.06, 660); break;
        case 'throw': tone('triangle', 900, t, 0.12, 0.12, 1800); break;
        case 'pickup': [523, 659, 784, 1047].forEach((f, i) => tone('square', f, t + i * 0.05, 0.06, 0.08)); break;
        case 'unlock': [392, 523, 659, 784, 1047].forEach((f, i) => tone('triangle', f, t + i * 0.07, 0.1, 0.2)); break;
        case 'splash': noise(t, 0.5, 0.3, 200, 2500); break;
        case 'fall': tone('square', 600, t, 0.7, 0.1, 50); break;
        case 'die': [440, 392, 330, 262, 196].forEach((f, i) => tone('square', f, t + i * 0.12, 0.12, 0.1)); break;
        case 'kill': tone('square', 200, t, 0.3, 0.1, 40); noise(t, 0.2, 0.15, 500, 4000); break;
        case 'spike': noise(t, 0.05, 0.12, 4000); break;
        case 'deny': tone('square', 140, t, 0.15, 0.1); tone('square', 120, t + 0.15, 0.2, 0.1); break;
        case 'clear': [523, 659, 784, 659, 784, 1047].forEach((f, i) => tone('square', f, t + i * 0.12, 0.14, 0.09)); break;
        case 'over': [392, 370, 349, 330, 311, 294].forEach((f, i) => tone('triangle', f, t + i * 0.2, 0.22, 0.25)); break;
      }
    }
  };
})();
