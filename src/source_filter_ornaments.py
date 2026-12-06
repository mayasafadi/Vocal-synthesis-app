
import numpy as np

from scipy.signal import (
    lfilter,
    butter,
    sosfilt,
    fftconvolve
)

from vocal_synth import SAMPLE_RATE
from continuous_synth import smooth_random
from coarticulation_synth import apply_coarticulation
from adaptive_dynamics import build_adaptive_envelope
from pitch_performance import build_pitch_performance
from pitch_ornaments import (
    apply_glissandi,
    protect_ornament_pitch
)

# ==========================================
# SIGNAL SMOOTHING
# ==========================================

def smooth_signal(signal, duration):

    size = max(
        3,
        round(duration * SAMPLE_RATE)
    )

    if size % 2 == 0:
        size += 1

    kernel = np.hanning(size)
    kernel /= np.sum(kernel)

    padding = size // 2

    padded = np.pad(
        signal,
        (padding, padding),
        mode="edge"
    )

    return fftconvolve(
        padded,
        kernel,
        mode="valid"
    )


# ==========================================
# GLOTTAL SOURCE
# ==========================================

def generate_glottal_source(
    phase,
    open_quotient
):

    cycle = np.mod(
        phase / (2 * np.pi),
        1
    )

    opening_time = open_quotient * 0.65

    pulse = np.zeros_like(cycle)

    opening = cycle < opening_time

    closing = (
        (cycle >= opening_time)
        & (cycle < open_quotient)
    )

    pulse[opening] = (
        0.5 - 0.5 * np.cos(
            np.pi
            * cycle[opening]
            / opening_time[opening]
        )
    )

    pulse[closing] = (
        0.5 + 0.5 * np.cos(
            np.pi
            * (
                cycle[closing]
                - opening_time[closing]
            )
            / (
                open_quotient[closing]
                - opening_time[closing]
            )
        )
    )

    return pulse


# ==========================================
# RESONANT FILTER
# ==========================================

def resonant_filter(
    signal,
    frequency,
    bandwidth
):

    radius = np.exp(
        -np.pi * bandwidth
        / SAMPLE_RATE
    )

    theta = (
        2 * np.pi * frequency
        / SAMPLE_RATE
    )

    denominator = [
        1,
        -2 * radius * np.cos(theta),
        radius ** 2
    ]

    gain = (
        (1 - radius)
        * np.sqrt(
            1 + radius ** 2
            - 2 * radius * np.cos(2 * theta)
        )
    )

    return lfilter(
        [gain],
        denominator,
        signal
    )


# ==========================================
# DE-ESSER
# ==========================================

def de_ess(
    wave,
    low=4500,
    high=10000,
    threshold=0.12,
    ratio=4.0
):

    filters = butter(
        2,
        [low, high],
        btype="bandpass",
        fs=SAMPLE_RATE,
        output="sos"
    )

    sibilance = sosfilt(filters, wave)

    reference = np.sqrt(np.mean(wave**2))

    if reference < 1e-8:
        return wave

    envelope = np.sqrt(
        np.maximum(
            smooth_signal(sibilance**2, 0.015),
            0
        )
    )

    threshold_level = threshold * reference

    excess = np.maximum(
        envelope / threshold_level,
        1.0
    )

    gain = excess ** (1 / ratio - 1)

    gain = np.maximum(gain, 0.35)

    gain = smooth_signal(gain, 0.010)

    return wave - sibilance * (1 - gain)


# ==========================================
# MUSICAL PHRASE SHAPING
# ==========================================

def build_expression(
    t,
    expression=0.25
):

    duration = len(t) / SAMPLE_RATE

    position = t / max(duration, 0.001)

    # Gradual phrase development

    phrase_shape = np.interp(
        position,
        [0.0, 0.20, 0.50, 0.75, 1.0],
        [0.75, 0.95, 1.15, 1.00, 0.65]
    )

    phrase_shape = smooth_signal(
        phrase_shape,
        0.15
    )

    # Subtle natural dynamic variation

    variation = smooth_random(
        t, 1.5, 0.05
    )

    dynamics = (
        1
        + expression * (phrase_shape - 1)
        + variation
    )

    return np.clip(
        dynamics,
        0.65,
        1.30
    )


# ==========================================
# NOTE-DEPENDENT VIBRATO
# ==========================================

def build_vibrato_envelope(
    notes,
    samples,
    phrase_start
):

    envelope = np.zeros(samples)

    for note in notes:

        start = max(
            0,
            round(
                (
                    float(note["start_seconds"])
                    - phrase_start
                ) * SAMPLE_RATE
            )
        )

        duration = float(
            note["duration_seconds"]
        )

        end = min(
            samples,
            start + round(
                duration * SAMPLE_RATE
            )
        )

        length = end - start

        if length <= 0:
            continue

        # Very short notes have little vibrato

        if duration < 0.25:
            continue

        note_time = (
            np.arange(length)
            / SAMPLE_RATE
        )

        onset = np.clip(
            (note_time - 0.15) / 0.45,
            0,
            1
        )

        onset = onset**2 * (3 - 2 * onset)

        strength = np.clip(
            duration / 0.8,
            0,
            1
        )

        envelope[start:end] = (
            onset * strength
        )

    return np.clip(
        smooth_signal(envelope, 0.080),
        0,
        1
    )


# ==========================================
# MAIN PHRASE SYNTHESIS
# ==========================================

def generate_phrase(
    notes,
    vowel="ah",
    use_lyrics=False,
    use_consonants=False,
    vibrato_rate=5.5,
    vibrato_depth=35,
    transition_time=0.025,
    attack=0.18,
    release=0.15,
    expression=0.25,
    breathiness=1.0,
    dynamics=1.0,
    pitch_offset=0.0,
    formant_scale=1.0,
    brightness=1.0,
    glottal_opening=0.62
):

    if not notes:
        return np.zeros(0)

    phrase_start = float(
        notes[0]["start_seconds"]
    )

    phrase_end = max(
        float(note["start_seconds"])
        + float(note["duration_seconds"])
        for note in notes
    )

    duration = phrase_end - phrase_start

    samples = round(
        duration * SAMPLE_RATE
    )

    if samples < 2:
        return np.zeros(max(samples, 0))

    t = np.arange(samples) / SAMPLE_RATE

    # --------------------------------------
    # CONTINUOUS PITCH CONTOUR
    # --------------------------------------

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

    frequencies = 2 ** smooth_signal(
        np.log2(frequencies),
        transition_time
    )

    frequencies = apply_glissandi(
        frequencies,
        notes,
        phrase_start,
        slide_duration=0.180
    )

    # --------------------------------------
    # HUMANIZED VIBRATO
    # --------------------------------------

    vibrato_envelope = build_vibrato_envelope(
        notes,
        samples,
        phrase_start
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

    human_pitch = build_pitch_performance(
        notes,
        samples,
        phrase_start,
        strength=1.0
    )

    pitch_variation = (
        variable_depth
        * vibrato_envelope
        * np.sin(vibrato_phase)
        + pitch_drift
        + pitch_offset
        + human_pitch
    )

    frequencies *= 2 ** (
        pitch_variation / 1200
    )

    # --------------------------------------
    # ORNAMENT PITCH PROTECTION
    # --------------------------------------

    frequencies = protect_ornament_pitch(
        frequencies,
        notes,
        phrase_start,
        transition_ms=12.0
    )
    
    # --------------------------------------
    # CONTINUOUS OSCILLATOR PHASE
    # --------------------------------------

    phase = (
        2 * np.pi
        * np.cumsum(frequencies)
        / SAMPLE_RATE
    )

    # --------------------------------------
    # PHRASE ENVELOPE
    # --------------------------------------

    envelope = np.ones(samples)

    attack_samples = min(
        round(attack * SAMPLE_RATE),
        samples // 2
    )

    release_samples = min(
        round(release * SAMPLE_RATE),
        samples // 2
    )

    if attack_samples > 1:

        envelope[:attack_samples] = (
            0.5 - 0.5 * np.cos(
                np.linspace(
                    0, np.pi, attack_samples
                )
            )
        )

    if release_samples > 1:

        envelope[-release_samples:] = (
            0.5 + 0.5 * np.cos(
                np.linspace(
                    0, np.pi, release_samples
                )
            )
        )

    # --------------------------------------
    # MUSICAL EXPRESSION
    # --------------------------------------

    expression_curve = build_adaptive_envelope(
        notes,
        samples,
        phrase_start,
        expression=1.0,
        seed=int(phrase_start * 1000) + 42
    )

    # --------------------------------------
    # VARIABLE GLOTTAL OPENING
    # --------------------------------------

    open_quotient = np.clip(
        glottal_opening
        + smooth_random(t, 1.5, 0.025)
        + 0.12 * (1 - envelope)
        + 0.04 * (1 - expression_curve),
        0.48,
        0.85
    )

    source = generate_glottal_source(
        phase,
        open_quotient
    )

    # Balanced glottal excitation
 
    pulse = source.copy()

    radiated = np.diff(
       pulse,
       prepend=pulse[0]
    )

    pulse -= np.mean(pulse)

    pulse /= max(
        np.sqrt(np.mean(pulse ** 2)),
        1e-8
    )

    radiated /= max(
    np.sqrt(np.mean(radiated ** 2)),
       1e-8
    )

    # Retain vocal body while reducing excessive buzz.

    source = (
        0.35 * pulse
        + 0.65 * radiated
    )

    # Subtle variation in vocal-fold vibration.

    cycle_index = np.floor(
        phase / (2 * np.pi)
    ).astype(int)

    rng = np.random.default_rng(
        int(phrase_start * 1000) + 42
    )

    cycle_gain = rng.normal(
        1.0,
        0.025,
        cycle_index[-1] + 1
    )

    source *= cycle_gain[cycle_index]
    source_rms = np.sqrt(
        np.mean(source ** 2)
    )

    if source_rms > 0:
        source /= source_rms

    # --------------------------------------
    # ASPIRATION AND BREATHINESS
    # --------------------------------------

    noise = np.random.normal(
        0, 1, samples
    )

    noise_filter = butter(
        2,
        [700, 4500],
        btype="bandpass",
        fs=SAMPLE_RATE,
        output="sos"
    )

    breath = sosfilt(
        noise_filter,
        noise
    )

    breath_rms = np.sqrt(
        np.mean(breath ** 2)
    )

    if breath_rms > 0:
        breath /= breath_rms

    phrase_position = t / duration

    ending_breath = np.clip(
        (phrase_position - 0.85) / 0.15,
        0,
        1
    )

    breath_amount = (
        0.015
        + 0.04 * (1 - envelope)
        + 0.008 * ending_breath
    ) * breathiness

    source += breath * breath_amount

    # --------------------------------------
    # VOCAL TRACT AND COARTICULATION
    # --------------------------------------

    wave = apply_coarticulation(
        source,
        notes,
        smooth_signal,
        formant_scale=formant_scale,
        brightness=brightness
    )

    # --------------------------------------
    # WARMTH FILTER
    # --------------------------------------

    warmth_filter = butter(
        2,
        10000,
        btype="lowpass",
        fs=SAMPLE_RATE,
        output="sos"
    )

    wave = sosfilt(warmth_filter, wave)

    # --------------------------------------
    # DYNAMIC DE-ESSING
    # --------------------------------------

    wave = de_ess(
        wave,
        low=4500,
        high=10000,
        threshold=0.25,
        ratio=2.0
    )

    # --------------------------------------
    # PHRASE NORMALISATION
    # --------------------------------------

    peak = np.max(np.abs(wave))

    if peak > 0:
        wave /= peak

    # Apply expression after normalisation
    # to preserve differences in dynamics

    phrase_level = np.random.uniform(
        0.92,
        1.0
    )

    wave *= expression_curve
    wave *= envelope
    wave *= phrase_level
    wave *= dynamics

    return wave * 0.5
