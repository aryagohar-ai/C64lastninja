"""Procedural C64 SID-inspired chiptune music and retro SFX synthesizer (pure Python)."""

import array
import math
import random
import pygame

SAMPLE_RATE = 22050


def _make_sound(samples: list[float], volume: float = 0.35) -> pygame.mixer.Sound:
    buf = array.array("h")
    scale = int(32767 * volume)
    for s in samples:
        v = max(-1.0, min(1.0, s))
        buf.append(int(v * scale))
    return pygame.mixer.Sound(buffer=buf.tobytes())


class SoundEngine:
    """Synthesizes C64 SID-style music loops and crisp retro SFX."""

    def __init__(self):
        self.muted = False
        self.enabled = False
        self.sfx: dict[str, pygame.mixer.Sound] = {}
        self.music_loop: pygame.mixer.Sound | None = None
        self.music_channel: pygame.mixer.Channel | None = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
            self.enabled = True
            self._build_sfx()
            self._build_music()
        except Exception:
            self.enabled = False

    def _build_sfx(self):
        # Katana / melee whoosh
        whoosh = []
        n = int(SAMPLE_RATE * 0.12)
        for i in range(n):
            t = i / n
            env = (1.0 - t) ** 1.5
            whoosh.append((random.uniform(-1, 1) * 0.7 + math.sin(i * 0.08) * 0.3) * env)
        self.sfx["whoosh"] = _make_sound(whoosh, 0.28)

        # Metallic parry / hit clang
        clang = []
        n = int(SAMPLE_RATE * 0.18)
        for i in range(n):
            t = i / SAMPLE_RATE
            env = math.exp(-t * 22.0)
            sig = math.sin(math.tau * 920 * t) * 0.5 + math.sin(math.tau * 1480 * t) * 0.5
            clang.append(sig * env)
        self.sfx["clang"] = _make_sound(clang, 0.32)

        # Shuriken zip
        zip_s = []
        n = int(SAMPLE_RATE * 0.09)
        for i in range(n):
            t = i / n
            freq = 1200 - 700 * t
            zip_s.append(math.sin(math.tau * freq * (i / SAMPLE_RATE)) * (1.0 - t))
        self.sfx["shuriken"] = _make_sound(zip_s, 0.25)

        # Water splash
        splash = []
        n = int(SAMPLE_RATE * 0.22)
        for i in range(n):
            t = i / n
            splash.append(random.uniform(-1, 1) * ((1.0 - t) ** 1.8))
        self.sfx["splash"] = _make_sound(splash, 0.30)

        # Item pickup chime (pentatonic arpeggio)
        chime = []
        notes = [523.25, 659.25, 783.99, 1046.50]
        step_n = int(SAMPLE_RATE * 0.06)
        for freq in notes:
            for i in range(step_n):
                t = i / step_n
                env = 1.0 - t * 0.5
                val = 1.0 if math.sin(math.tau * freq * (i / SAMPLE_RATE)) >= 0 else -1.0
                chime.append(val * env * 0.6)
        self.sfx["pickup"] = _make_sound(chime, 0.25)

        # Footstep tap
        tap = []
        n = int(SAMPLE_RATE * 0.035)
        for i in range(n):
            t = i / n
            tap.append(random.uniform(-1, 1) * (1.0 - t) * 0.5)
        self.sfx["step"] = _make_sound(tap, 0.14)

    def _build_music(self):
        # Dark pentatonic C64 Last Ninja-inspired 8-bar loop (D minor pentatonic: D, F, G, A, C)
        bpm = 128
        step_dur = 60.0 / bpm / 2.0  # eighth notes
        step_samples = int(SAMPLE_RATE * step_dur)
        lead_notes = [
            293.66, 0, 349.23, 392.00, 440.00, 0, 392.00, 349.23,
            293.66, 0, 261.63, 293.66, 349.23, 392.00, 440.00, 523.25,
            587.33, 0, 523.25, 440.00, 392.00, 0, 349.23, 392.00,
            440.00, 392.00, 349.23, 293.66, 261.63, 0, 293.66, 0,
        ]
        bass_notes = [
            73.42, 73.42, 73.42, 73.42, 87.31, 87.31, 98.00, 98.00,
            73.42, 73.42, 65.41, 65.41, 87.31, 98.00, 110.00, 110.00,
            73.42, 73.42, 73.42, 73.42, 98.00, 98.00, 87.31, 87.31,
            110.00, 110.00, 98.00, 87.31, 65.41, 65.41, 73.42, 73.42,
        ]
        samples: list[float] = []
        for idx in range(len(lead_notes)):
            lf = lead_notes[idx]
            bf = bass_notes[idx]
            has_hat = idx % 2 == 1
            for i in range(step_samples):
                t = i / SAMPLE_RATE
                env = max(0.0, 1.0 - (i / step_samples) * 0.7)
                # Pulse wave lead (25% duty)
                lead = 0.0
                if lf > 0:
                    phase = (t * lf) % 1.0
                    lead = (0.45 if phase < 0.25 else -0.45) * env
                # Triangle bassline
                bphase = (t * bf) % 1.0
                bass = (4.0 * abs(bphase - 0.5) - 1.0) * 0.45
                # Noise hi-hat
                hat = 0.0
                if has_hat and i < step_samples * 0.2:
                    hat = random.uniform(-0.22, 0.22) * (1.0 - i / (step_samples * 0.2))
                samples.append(lead + bass + hat)
        self.music_loop = _make_sound(samples, 0.22)

    def start_music(self):
        if self.enabled and self.music_loop and not self.muted:
            if self.music_channel is None or not self.music_channel.get_busy():
                self.music_channel = self.music_loop.play(loops=-1)

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if self.enabled and self.music_channel:
            self.music_channel.set_volume(0.0 if self.muted else 1.0)
        return self.muted

    def play(self, name: str):
        if self.enabled and not self.muted and name in self.sfx:
            self.sfx[name].play()
