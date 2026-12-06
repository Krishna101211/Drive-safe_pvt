"""Audio quality gate: is there a human voice in this clip, or only silence / steady background noise?

Runs on the server BEFORE any paid speech-to-text call, so silence, wind, engine hum and a far-away horn are never
sent to Sarvam or Groq (they cost money and come back as invented words). Pure Python on 16-bit PCM WAV, no extra
dependencies; a 15 s clip takes a few milliseconds.

How it decides (energy voice-activity detection with an adaptive noise floor):
  1. Remove DC offset, cut the clip into 30 ms frames, measure each frame's loudness in dBFS.
  2. Noise floor = the quiet end of the clip (10th percentile). A frame is "voice" when it is clearly louder than
     the floor (+SNR_DB) and not near digital silence (VOICE_MIN_DB).
  3. Voice needs at least MIN_VOICE_MS in total, or the clip is rejected as no_speech.
  Thresholds were tuned on 40 real Hindi/English voice clips, clean and mixed with loud traffic-like noise
  (160/160 accepted), against silence, engine hum and noise-only clips (all rejected).
Steady noise (traffic, fan, engine) raises the floor with it, so it is not mistaken for voice. Bluetooth headset
audio (8/16 kHz, quieter) is handled by the same relative rule.
"""
from __future__ import annotations

import math
import struct
from array import array
from dataclasses import dataclass

FRAME_MS = 30
NOISE_PCT = 0.1         # noise floor = this percentile of frame loudness (the quiet gaps)
VOICE_MIN_DB = -48.0    # quieter than this is digital silence, never voice
SNR_DB = 6.0            # a voice frame must be this much louder than the noise floor
MIN_VOICE_MS = 90       # "हाँ" is ~250 ms; anything shorter is a click or a bump
SILENCE_DB = -50.0      # even the loudest part of the clip is quieter than this = silence
MIN_SNR_DB = 3.5        # speech rises and falls by syllable; a flat clip is hum / wind / engine
CLIP_LEVEL = 32000      # |sample| above this = clipped (mic overloaded by wind or shouting)
STEADY_DB = 1.5         # the voiced part varies less than this (std dev, dB): a horn / siren / tone, not a voice
SYLLABLE_DIP_DB = 3.0   # loudness falls this much from a peak and rises again = one syllable boundary
MIN_SYLLABLES_PER_S = 1.2
LONG_MS = 900           # the rhythm check needs this much voiced sound (a single word may be one syllable)
QUIET_DB = -38.0        # background quieter than this: the shape checks above are trustworthy


@dataclass(frozen=True)
class AudioStats:
    seconds: float
    sample_rate: int
    peak_db: float
    loud_db: float
    noise_db: float
    voice_ms: int
    voice_ratio: float
    snr_db: float
    clipped_ratio: float
    voiced_std_db: float = 99.0
    syllables: int = 0

    @property
    def reject_reason(self) -> str | None:
        """Why this clip holds no voice ('silence' / 'steady_noise' / 'no_voice'), or None if it may hold speech.
        Errs on the side of letting speech through: a wrong reject makes the rider repeat, a wrong accept costs a call."""
        if self.loud_db < SILENCE_DB:
            return "silence"
        if self.snr_db < MIN_SNR_DB:
            return "steady_noise"
        if self.voice_ms < MIN_VOICE_MS:
            return "no_voice"
        # Shape checks only on a quiet background: there they are reliable (a horn or a passing vehicle framed by
        # quiet). In loud traffic a voice's rise and fall is squashed and these checks rejected real speech
        # (34/60 real clips), so there the phone's own detector (VoiceDetector.java) does this job.
        if self.noise_db < QUIET_DB:
            if self.voiced_std_db < STEADY_DB:
                return "steady_noise"  # loud but flat: a horn or siren framed by quiet
        # (A syllable-rhythm check was tried here and removed: on 30 ms frames it rejected real clean sentences.)
        return None

    @property
    def has_voice(self) -> bool:
        return self.reject_reason is None

    @property
    def noisy(self) -> bool:
        """Loud background (traffic, wind): speech-to-text will struggle, the app can suggest the headset mic.
        Measured on real voice clips: clean speech always has >= 14 dB contrast; loud traffic noise brings it to
        <= 13 dB with a noise floor above -30 dBFS. A clipping mic (wind, shouting) also counts."""
        return (self.snr_db < 13.0 and self.noise_db > -30.0) or self.clipped_ratio > 0.01


def _db(rms: float) -> float:
    return 20 * math.log10(rms / 32768.0) if rms > 0 else -120.0


def _pcm16(audio: bytes) -> tuple[array, int, int] | None:
    """(samples, sample_rate, channels) of a 16-bit PCM WAV, or None for anything else (then the gate is skipped)."""
    if len(audio) < 44 or audio[:4] != b"RIFF" or audio[8:12] != b"WAVE":
        return None
    pos, fmt = 12, None
    while pos + 8 <= len(audio):
        cid, size = audio[pos:pos + 4], struct.unpack("<I", audio[pos + 4:pos + 8])[0]
        body = audio[pos + 8:pos + 8 + size]
        if cid == b"fmt " and size >= 16:
            fmt = struct.unpack("<HHIIHH", body[:16])
        elif cid == b"data" and fmt:
            tag, channels, rate, _, _, bits = fmt
            if tag != 1 or bits != 16 or channels < 1:
                return None
            body = body[: len(body) - len(body) % 2]
            samples = array("h")
            samples.frombytes(body)
            if struct.pack("=H", 1) != struct.pack("<H", 1):  # big-endian host
                samples.byteswap()
            return samples, rate, channels
        pos += 8 + size + (size & 1)
    return None


@dataclass(frozen=True)
class Frames:
    """Loudness of each 30 ms frame (measured once; the decision below is cheap)."""
    levels: list[float]
    sample_rate: int
    samples: int
    peak: float
    clipped: int


def frame_levels(audio: bytes) -> Frames | None:
    parsed = _pcm16(audio)
    if not parsed:
        return None
    samples, rate, channels = parsed
    if channels > 1:
        samples = samples[::channels]  # first channel is enough to hear a voice
    n = len(samples)
    if n == 0 or rate <= 0:
        return None
    mean = sum(samples) / n
    frame = max(1, rate * FRAME_MS // 1000)
    levels: list[float] = []
    clipped = 0
    peak = 0.0
    for start in range(0, n - frame + 1, frame):
        acc = 0.0
        for s in samples[start:start + frame]:
            v = s - mean
            acc += v * v
            a = v if v >= 0 else -v
            if a > peak:
                peak = a
            if a >= CLIP_LEVEL:
                clipped += 1
        levels.append(_db(math.sqrt(acc / frame)))
    return Frames(levels, rate, n, peak, clipped)


def summarize(f: Frames) -> AudioStats:
    seconds = round(f.samples / f.sample_rate, 3)
    if not f.levels:
        return AudioStats(seconds, f.sample_rate, _db(f.peak), -120.0, -120.0, 0, 0.0, 0.0, 0.0)
    ordered = sorted(f.levels)
    noise = ordered[int(NOISE_PCT * (len(ordered) - 1))]
    loud = ordered[int(0.9 * (len(ordered) - 1))]
    threshold = max(noise + SNR_DB, VOICE_MIN_DB)
    voiced_levels = [lv for lv in f.levels if lv >= threshold]
    voiced = len(voiced_levels)
    return AudioStats(
        seconds=seconds, sample_rate=f.sample_rate, peak_db=round(_db(f.peak), 1), loud_db=round(loud, 1),
        noise_db=round(noise, 1), voice_ms=voiced * FRAME_MS, voice_ratio=round(voiced / len(f.levels), 3),
        snr_db=round(loud - noise, 1), clipped_ratio=round(f.clipped / f.samples, 4),
        voiced_std_db=round(_std(voiced_levels), 2) if voiced_levels else 0.0, syllables=syllables(voiced_levels),
    )


def _std(xs: list[float]) -> float:
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def syllables(dbs: list[float]) -> int:
    """Loudness dips (3-frame smoothed): peak -> fall >= 3 dB -> rise >= 3 dB. Same rule as the phone's VoiceDetector."""
    count, hi, lo, falling = 0, None, None, False
    for i in range(len(dbs)):
        win = dbs[max(0, i - 1):i + 2]
        v = sum(win) / len(win)
        if hi is None:
            hi = lo = v
            continue
        if not falling:
            hi = max(hi, v)
            if hi - v >= SYLLABLE_DIP_DB:
                falling, lo = True, v
        else:
            lo = min(lo, v)
            if v - lo >= SYLLABLE_DIP_DB:
                count, falling, hi = count + 1, False, v
    return count


def analyze(audio: bytes) -> AudioStats | None:
    f = frame_levels(audio)
    return summarize(f) if f else None
