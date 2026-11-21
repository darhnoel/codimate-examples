"""A small band shared by films: plucked bass, electric piano, strings.

Each function returns a mono clip at ``dsp.SR``. First written for the
neon dance's score (``explainers/neon_dance/sounds.py``), now shared.
"""

import numpy as np

from .dsp import SR, TAU, decay, lowpass, norm, times


def bass(freq: float, seconds: float) -> np.ndarray:
    """A plucked synth bass: bright at the pluck, darker as it rings.

    Args:
        freq: The note's frequency, in hertz.
        seconds: How long the note lasts.

    Returns:
        The samples of the note.
    """
    t = times(seconds)
    tone = sum(np.sin(TAU * k * freq * t) / k * np.exp(-t * 4 * k)
               for k in range(1, 9))
    return norm(lowpass(tone, 1400)) * decay(seconds, seconds * 0.6, 0.003)


def piano(freqs: tuple, seconds: float) -> np.ndarray:
    """An electric piano chord: a round tone with a short bell on top.

    Args:
        freqs: The chord's frequencies, in hertz.
        seconds: How long it rings.

    Returns:
        The samples of the chord.
    """
    t = times(seconds)
    tone = sum(
        np.sin(TAU * f * t)
        + 0.25 * np.sin(TAU * 2 * f * t) * np.exp(-t / 0.2)
        + 0.10 * np.sin(TAU * 7 * f * t) * np.exp(-t / 0.03)
        for f in freqs
    )
    return norm(lowpass(tone, 4500)) * decay(seconds, 0.35, 0.002)


def strings(freqs: tuple, seconds: float, attack: float = 0.12) -> np.ndarray:
    """A string section: three slightly detuned saws per note, with vibrato.

    Args:
        freqs: The notes' frequencies, in hertz.
        seconds: How long the notes are held.
        attack: How long the bows take to reach full sound.

    Returns:
        The samples of the strings.
    """
    t = times(seconds)
    vibrato = 1 + 0.003 * np.sin(TAU * 5.5 * t)
    tone = np.zeros_like(t)
    for f in freqs:
        for detune in (0.994, 1.0, 1.006):
            phase = TAU * np.cumsum(f * detune * vibrato) / SR
            harmonics = range(1, int(7000 // f) + 1)
            tone += sum(np.sin(k * phase) / k for k in harmonics)
    release = min(0.12, seconds / 3)
    shape = np.minimum(t / attack, 1) * np.clip((seconds - t) / release, 0, 1)
    return norm(lowpass(tone, 3200)) * shape
