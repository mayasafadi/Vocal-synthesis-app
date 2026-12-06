
import numpy as np

from vocal_synth import (
    SAMPLE_RATE,
    VOWEL_FORMANTS,
    FORMANT_BANDWIDTHS,
    FORMANT_STRENGTHS
)

def smooth_random(t, rate, amount):

    points = np.arange(
        0,
        t[-1] + 2 / rate,
        1 / rate
    )

    values = np.random.normal(
        0, amount, len(points)
    )

    return np.interp(t, points, values)

def generate_phrase(
    notes,
    vowel="ah",
    vibrato_rate=5.5,
    vibrato_depth=35,
    transition_time=0.035,
    attack=0.18,
    release=0.15
):

    phrase_start = float(
        notes[0]["start_seconds"]
    )

    phrase_end = max(
        float(note["start_seconds"])
        + float(note["duration_seconds"])
        for note in notes
    )

    duration = phrase_end - phrase_start

    samples = round(duration * SAMPLE_RATE)

    if samples < 2:
        return np.zeros(max(samples, 0))

    t = np.arange(samples) / SAMPLE_RATE

    # Continuous pitch contour
    frequencies = np.full(
        samples,
        float(notes[0]["frequency_hz"])
    )

    for note in notes:

        start = round(
            (
                float(note["start_seconds"])
                - phrase_start
            ) * SAMPLE_RATE
        )

        frequencies[start:] = float(
            note["frequency_hz"]
        )

    # Smooth pitch transitions in log-frequency space
    log_frequency = np.log2(frequencies)

    window_size = max(
        3,
        round(transition_time * SAMPLE_RATE)
    )

    if window_size % 2 == 0:
        window_size += 1

    kernel = np.hanning(window_size)
    kernel /= np.sum(kernel)

    padding = window_size // 2

    padded = np.pad(
        log_frequency,
        (padding, padding),
        mode="edge"
    )

    smoothed = np.convolve(
        padded,
        kernel,
        mode="valid"
    )

    frequencies = 2 ** smoothed

        # Humanised vibrato

    vibrato_envelope = np.clip(
        (t - 0.5) / 0.8,
        0,
        1
    )

    vibrato_envelope *= np.clip(
        0.75 + smooth_random(t, 0.8, 0.2),
        0.2,
        1
    )

    variable_rate = (
        vibrato_rate
        + smooth_random(t, 1.5, 0.25)
    )

    variable_depth = np.maximum(
        0,
        vibrato_depth
        + smooth_random(t, 2, 5)
    )

    vibrato_phase = (
        2 * np.pi
        * np.cumsum(variable_rate)
        / SAMPLE_RATE
    )

    pitch_drift = smooth_random(
        t, 3, 5
    )

    pitch_variation = (
        variable_depth
        * vibrato_envelope
        * np.sin(vibrato_phase)
        + pitch_drift
    )

    frequencies *= 2 ** (
        pitch_variation / 1200
    )

    # One continuous oscillator phase
    phase = (
        2 * np.pi
        * np.cumsum(frequencies)
        / SAMPLE_RATE
    )

    wave = np.zeros(samples)

    formant_variation = (
        1 + smooth_random(t, 2, 0.012)
    )

    formants = [
        f * formant_variation
        for f in VOWEL_FORMANTS[vowel]
    ]

    max_frequency = np.max(frequencies)
    # Variable vocal spectral tilt

    spectral_tilt = np.clip(
        1.6 + smooth_random(t, 1.5, 0.12),
        1.3,
        1.9
    )
    # Continuous harmonic synthesis
    for h in range(1, 61):

        if h * max_frequency >= SAMPLE_RATE / 2:
            break

        harmonic_frequency = frequencies * h

        resonance = np.full(samples, 0.02)

        for formant, bandwidth, strength in zip(
            formants,
            FORMANT_BANDWIDTHS,
            FORMANT_STRENGTHS
        ):

            resonance += strength * np.exp(
                -0.5 * (
                    (harmonic_frequency - formant)
                    / bandwidth
                ) ** 2
            )

        amplitude = resonance / (
            h ** spectral_tilt
        )

        phase_offset = (
            -np.pi / 4
            * (1 - 1 / h)
        )

        wave += amplitude * np.sin(
            h * phase + phase_offset
        )

    # Normalize once per phrase
    peak = np.max(np.abs(wave))

    if peak > 0:
        wave /= peak

    # Gentle phrase-level attack and release
    attack_samples = min(
        round(attack * SAMPLE_RATE),
        samples // 2
    )

    release_samples = min(
        round(release * SAMPLE_RATE),
        samples // 2
    )

    if attack_samples > 1:

        wave[:attack_samples] *= (
            0.5 - 0.5 * np.cos(
                np.linspace(
                    0, np.pi, attack_samples
                )
            )
        )

    if release_samples > 1:

        wave[-release_samples:] *= (
            0.5 + 0.5 * np.cos(
                np.linspace(
                    0, np.pi, release_samples
                )
            )
        )
    # Natural amplitude fluctuations

    dynamics = np.clip(
        1 + smooth_random(t, 2, 0.06),
        0.8,
        1.2
    )

    wave *= dynamics
    # Aspiration noise

    noise = np.random.normal(
        0, 1, samples
    )

    spectrum = np.fft.rfft(noise)

    bins = np.fft.rfftfreq(
        samples,
        1 / SAMPLE_RATE
    )

    noise_filter = (
        1 - np.exp(-(bins / 700) ** 4)
    ) * np.exp(-(bins / 4500) ** 4)

    spectrum *= noise_filter

    breath = np.fft.irfft(
        spectrum,
        n=samples
    )

    rms = np.sqrt(np.mean(breath ** 2))

    if rms > 0:
        breath /= rms

    breath_envelope = np.interp(
        t,
        t[::441],
        np.abs(wave[::441])
    )

    wave += breath * breath_envelope * 0.012
    return wave * 0.5
