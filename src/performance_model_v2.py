
import numpy as np

from scipy.signal import fftconvolve

from vocal_synth import SAMPLE_RATE
from continuous_synth import smooth_random


# ==========================================
# SIGNAL SMOOTHING
# ==========================================

def smooth_control(signal, duration):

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
# DECIBELS TO LINEAR AMPLITUDE
# ==========================================

def db_to_amplitude(db):

    return 10 ** (db / 20)


# ==========================================
# SYLLABLE EMPHASIS
# ==========================================

def syllable_emphasis(note):

    duration = float(
        note["duration_seconds"]
    )

    lyric = note.get("lyric", "")

    # Short connecting syllables
    # receive less emphasis.

    weak_syllables = {
        "de",
        "le",
        "la",
        "les",
        "et",
        "the",
        "of",
        "a",
        "to"
    }

    emphasis_db = 0.0

    if lyric.lower() in weak_syllables:

        emphasis_db -= 3.0

    if duration < 0.25:

        emphasis_db -= 2.0

    elif duration > 0.8:

        emphasis_db += 1.0

    return emphasis_db


# ==========================================
# INDIVIDUAL NOTE DYNAMICS
# ==========================================

def build_note_dynamics(
    notes,
    samples,
    phrase_start
):

    control_db = np.zeros(samples)

    for index, note in enumerate(notes):

        duration = float(
            note["duration_seconds"]
        )

        start = max(
            0,
            round(
                (
                    float(note["start_seconds"])
                    - phrase_start
                ) * SAMPLE_RATE
            )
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

        position = np.linspace(
            0, 1, length
        )

        # Longer notes develop
        # more pronounced dynamic shapes.

        if duration >= 0.8:

            shape_db = np.interp(

                position,

                [0, 0.10, 0.25, 0.60, 1.0],

                [-4, 0, -1, -3, -7]

            )

        elif duration >= 0.35:

            shape_db = np.interp(

                position,

                [0, 0.20, 0.50, 1.0],

                [-3, 0, -1, -3]

            )

        else:

            shape_db = np.interp(

                position,

                [0, 0.35, 1.0],

                [-2, 0, -2]

            )

        emphasis_db = syllable_emphasis(
            note
        )

        natural_variation = np.random.uniform(
            -1.0,
            1.0
        )

        control_db[start:end] = (

            shape_db

            + emphasis_db

            + natural_variation

        )

    return smooth_control(
        control_db,
        0.035
    )


# ==========================================
# PHRASE-LEVEL DYNAMICS
# ==========================================

def build_phrase_dynamics(t):

    duration = len(t) / SAMPLE_RATE

    position = t / max(
        duration,
        0.001
    )

    shape_db = np.interp(

        position,

        [0, 0.08, 0.25, 0.50, 0.75, 1.0],

        [-3, 0, -1, -2, -4, -10]

    )

    return smooth_control(
        shape_db,
        0.080
    )


# ==========================================
# ORGANIC AMPLITUDE VARIATION
# ==========================================

def build_dynamic_variation(t):

    slow_variation = smooth_random(
        t,
        2.5,
        0.8
    )

    faster_variation = smooth_random(
        t,
        8.0,
        0.35
    )

    return (
        slow_variation
        + faster_variation
    )


# ==========================================
# COMPLETE PERFORMANCE ENVELOPE
# ==========================================

def build_performance_envelope(
    notes,
    samples,
    phrase_start,
    expression=1.0
):

    if samples <= 0:

        return np.zeros(0)

    t = np.arange(samples) / SAMPLE_RATE

    note_dynamics = build_note_dynamics(
        notes,
        samples,
        phrase_start
    )

    phrase_dynamics = build_phrase_dynamics(
        t
    )

    variation = build_dynamic_variation(
        t
    )

    total_db = (

        note_dynamics

        + phrase_dynamics

        + variation

    ) * expression

    total_db = np.clip(
        total_db,
        -24,
        3
    )

    return db_to_amplitude(
        total_db
    )
