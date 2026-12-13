"""Proceduralny silnik audio oparty na syntezie fal NumPy i Pygame Mixer."""

from __future__ import annotations

import math
from typing import List

import numpy as np
import pygame

SAMPLE_RATE = 44100

# Częstotliwości nut (Hz) — skala C-dur / F-dur dla melodii świątecznej
NOTE_FREQ = {
    "C4": 261.63,
    "D4": 293.66,
    "E4": 329.63,
    "F4": 349.23,
    "G4": 392.00,
    "A4": 440.00,
    "B4": 493.88,
    "C5": 523.25,
    "D5": 587.33,
    "E5": 659.25,
    "F5": 698.46,
    "G5": 783.99,
    "A5": 880.00,
}

# Rozpoznawalna melodia kolędy ("Jingle Bells" refren) odgrywana przy łapaniu prezentów
CAROL_MELODY = [
    "E5", "E5", "E5",
    "E5", "E5", "E5",
    "E5", "G5", "C5", "D5", "E5",
    "F5", "F5", "F5", "F5", "F5", "E5", "E5",
    "E5", "D5", "D5", "E5", "D5", "G5",
]


def _to_stereo_int16(mono_or_stereo: np.ndarray, gain: float = 0.35) -> np.ndarray:
    """Konwertuje bufor float32 [-1..1] na stereo int16 akceptowane przez SDL/Pygame."""
    arr = np.asarray(mono_or_stereo, dtype=np.float32) * gain
    arr = np.tanh(arr)  # miękkie nasycenie zapobiegające przesterom
    if arr.ndim == 1:
        stereo = np.column_stack((arr, arr))
    else:
        stereo = arr
    return np.ascontiguousarray((stereo * 32767.0).astype(np.int16))


class AudioEngine:
    """Syntezuje na starcie muzykę ambientową, nuty celesty i efekty dźwiękowe."""

    def __init__(self) -> None:
        self.available = False
        self.muted = False
        self._ambient_sound: pygame.mixer.Sound | None = None
        self._ambient_channel: pygame.mixer.Channel | None = None
        self._notes: dict[str, pygame.mixer.Sound] = {}
        self._sfx: dict[str, pygame.mixer.Sound] = {}
        self._melody_idx = 0
        self._energy_bars: List[float] = [0.12] * 14
        self._time = 0.0

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.pre_init(SAMPLE_RATE, -16, 2, 512)
                pygame.mixer.init()
            pygame.mixer.set_num_channels(16)
            self.available = True
            self._build_bank()
        except pygame.error:
            self.available = False

    def _synth_celesta(self, freq: float, duration: float = 0.85) -> pygame.mixer.Sound:
        """Synteza krystalicznego dzwonka/celesty z subtelnym efektem stereo chorus."""
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)

        attack = np.minimum(t / 0.008, 1.0)
        decay1 = np.exp(-4.2 * t)
        decay2 = np.exp(-9.5 * t)

        left = (
            0.62 * np.sin(2.0 * np.pi * freq * t) * decay1
            + 0.25 * np.sin(2.0 * np.pi * (freq * 2.002) * t) * decay2
            + 0.13 * np.sin(2.0 * np.pi * (freq * 3.998) * t) * np.exp(-15.0 * t)
        ) * attack
        right = (
            0.62 * np.sin(2.0 * np.pi * (freq * 0.9985) * t) * decay1
            + 0.25 * np.sin(2.0 * np.pi * (freq * 2.0) * t) * decay2
            + 0.13 * np.sin(2.0 * np.pi * (freq * 4.003) * t) * np.exp(-15.0 * t)
        ) * attack

        fade_out = np.minimum((duration - t) / 0.03, 1.0)
        stereo = np.column_stack((left * fade_out, right * fade_out))
        return pygame.sndarray.make_sound(_to_stereo_int16(stereo, gain=0.45))

    def _synth_ambient_pad(self, duration: float = 8.0) -> pygame.mixer.Sound:
        """Bezszwowy, ciepły podkład ambientowy w tonacji zimowej Cmaj9 -> Fmaj7."""
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)

        # Częstotliwości dobrane jako wielokrotności 1/duration, by pętla nie klikała
        def snap(f: float) -> float:
            return round(f * duration) / duration

        freqs_left = [snap(130.81), snap(196.00), snap(246.94), snap(293.66), snap(329.63)]
        freqs_right = [snap(130.81), snap(196.25), snap(246.94), snap(294.10), snap(330.00)]

        lfo1 = 0.55 + 0.45 * np.sin(2.0 * np.pi * (1.0 / duration) * t)
        lfo2 = 0.55 + 0.45 * np.cos(2.0 * np.pi * (2.0 / duration) * t)

        left = np.zeros(n, dtype=np.float32)
        right = np.zeros(n, dtype=np.float32)
        for idx, (fl, fr) in enumerate(zip(freqs_left, freqs_right)):
            weight = 0.28 / (1.0 + 0.35 * idx)
            mod = lfo1 if idx % 2 == 0 else lfo2
            left += weight * mod * np.sin(2.0 * np.pi * fl * t)
            right += weight * mod * np.sin(2.0 * np.pi * fr * t)

        # Delikatny zimowy szum wiatru w tle (bardzo cichy)
        rng = np.random.default_rng(42)
        noise = rng.normal(0.0, 0.015, n).astype(np.float32)
        kernel = np.ones(64, dtype=np.float32) / 64.0
        wind = np.convolve(noise, kernel, mode="same") * (0.5 + 0.5 * lfo2)
        left += wind
        right += wind

        stereo = np.column_stack((left, right))
        return pygame.sndarray.make_sound(_to_stereo_int16(stereo, gain=0.28))

    def _synth_sfx_bank(self) -> None:
        rng = np.random.default_rng(123)

        # 1. Pęknięcie pieczęci lakowej (klik + magiczny dzwonek)
        dur = 0.55
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        crack = rng.normal(0.0, 1.0, n).astype(np.float32) * np.exp(-65.0 * t) * 0.7
        chime = (
            np.sin(2 * np.pi * 880 * t) * np.exp(-7 * t)
            + 0.6 * np.sin(2 * np.pi * 1318.5 * t) * np.exp(-6 * t)
        ) * 0.45
        self._sfx["seal_break"] = pygame.sndarray.make_sound(
            _to_stereo_int16(crack + chime, gain=0.5)
        )

        # 2. Otwarcie koperty (szelest papieru)
        dur = 0.42
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        env = np.sin(np.pi * t / dur) ** 1.4
        raw = rng.normal(0.0, 0.45, n).astype(np.float32)
        smooth = np.convolve(raw, np.ones(18, dtype=np.float32) / 18.0, mode="same")
        self._sfx["envelope_open"] = pygame.sndarray.make_sound(
            _to_stereo_int16(smooth * env, gain=0.4)
        )

        # 3. Wielki finał (akord C-E-G-B-D-G w arpeggio)
        dur = 1.8
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        chord_freqs = [261.63, 329.63, 392.00, 493.88, 587.33, 783.99]
        left = np.zeros(n, dtype=np.float32)
        right = np.zeros(n, dtype=np.float32)
        for i, f in enumerate(chord_freqs):
            delay = i * 0.065
            dt = np.maximum(t - delay, 0.0)
            active = (t >= delay).astype(np.float32)
            env = np.minimum(dt / 0.015, 1.0) * np.exp(-2.3 * dt) * active
            left += 0.3 * env * np.sin(2 * np.pi * f * dt)
            right += 0.3 * env * np.sin(2 * np.pi * (f * 1.003) * dt)
        self._sfx["star_finale"] = pygame.sndarray.make_sound(
            _to_stereo_int16(np.column_stack((left, right)), gain=0.5)
        )

        # 4. Delikatne trafienie chmurki/poślizgu
        dur = 0.22
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        freq_sweep = 160.0 - 80.0 * (t / dur)
        thump = np.sin(2 * np.pi * freq_sweep * t) * np.exp(-14.0 * t)
        self._sfx["oops"] = pygame.sndarray.make_sound(_to_stereo_int16(thump, gain=0.4))

        # 5. Wystrzał fajerwerku (świst w górę)
        dur = 0.38
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        phase = 2 * np.pi * (420 * t + 1100 * (t ** 2))
        whistle = np.sin(phase) * np.sin(np.pi * t / dur) * 0.35
        self._sfx["fw_launch"] = pygame.sndarray.make_sound(_to_stereo_int16(whistle, gain=0.3))

        # 6. Eksplozja fajerwerku (ciepły boom + iskrzenie stereo)
        dur = 0.85
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        boom = np.sin(2 * np.pi * (90 - 45 * np.minimum(t * 3, 1.0)) * t) * np.exp(-8 * t)
        spark_l = rng.normal(0.0, 0.5, n).astype(np.float32) * np.exp(-4.5 * t)
        spark_r = rng.normal(0.0, 0.5, n).astype(np.float32) * np.exp(-4.5 * t)
        l = boom * 0.5 + spark_l * 0.45
        r = boom * 0.5 + spark_r * 0.45
        self._sfx["fw_burst"] = pygame.sndarray.make_sound(
            _to_stereo_int16(np.column_stack((l, r)), gain=0.45)
        )

        # 7. Kliknięcie bombki / UI / maszyna do pisania
        self._sfx["ornament"] = self._synth_celesta(1046.5, duration=0.5)
        self._sfx["ui_click"] = self._synth_celesta(783.99, duration=0.18)

        dur = 0.04
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        tick = np.sin(2 * np.pi * 620 * t) * np.exp(-90.0 * t) * 0.22
        self._sfx["tick"] = pygame.sndarray.make_sound(_to_stereo_int16(tick, gain=0.35))

    def _build_bank(self) -> None:
        self._ambient_sound = self._synth_ambient_pad()
        for name, freq in NOTE_FREQ.items():
            self._notes[name] = self._synth_celesta(freq)
        self._synth_sfx_bank()

    def start_ambient(self) -> None:
        if not self.available or self._ambient_sound is None:
            return
        if self._ambient_channel is None or not self._ambient_channel.get_busy():
            self._ambient_channel = self._ambient_sound.play(loops=-1, fade_ms=900)
            if self._ambient_channel:
                self._ambient_channel.set_volume(0.0 if self.muted else 0.65)

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if self._ambient_channel:
            self._ambient_channel.set_volume(0.0 if self.muted else 0.65)
        return self.muted

    def play_sfx(self, name: str, volume: float = 0.8) -> None:
        self._pulse_bars(high_energy=(name in ("star_finale", "fw_burst", "seal_break")))
        if not self.available or self.muted:
            return
        snd = self._sfx.get(name)
        if snd:
            ch = snd.play()
            if ch:
                ch.set_volume(volume)

    def play_next_carol_note(self) -> str:
        """Odgrywa kolejną nutę kolędy i podbija wizualizator."""
        note_name = CAROL_MELODY[self._melody_idx % len(CAROL_MELODY)]
        self._melody_idx += 1
        self._pulse_bars(high_energy=True, note_idx=self._melody_idx)
        if self.available and not self.muted:
            snd = self._notes.get(note_name)
            if snd:
                ch = snd.play()
                if ch:
                    ch.set_volume(0.85)
        return note_name

    def reset_melody(self) -> None:
        self._melody_idx = 0

    def _pulse_bars(self, high_energy: bool = False, note_idx: int = 0) -> None:
        n = len(self._energy_bars)
        center = (note_idx * 3) % n
        for i in range(n):
            dist = abs(i - center)
            boost = max(0.0, (0.95 if high_energy else 0.55) - dist * 0.14)
            self._energy_bars[i] = min(1.0, max(self._energy_bars[i], boost))

    def update(self, dt: float) -> None:
        self._time += dt
        base = 0.08 if self.muted else 0.16
        for i in range(len(self._energy_bars)):
            wave = base + 0.08 * math.sin(self._time * 2.6 + i * 0.65)
            self._energy_bars[i] = max(wave, self._energy_bars[i] - dt * 1.9)

    def get_spectrum(self) -> List[float]:
        return list(self._energy_bars)
