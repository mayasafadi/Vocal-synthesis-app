
import numpy as np

from vocal_synth import SAMPLE_RATE
from performance_model_v2 import smooth_control


# ==========================================
# MUSICAL DYNAMICS
# ==========================================

DYNAMIC_LEVELS = {
    "ppp": -12.0,
    "pp": -9.0,
    "p": -6.0,
    "mp": -3.0,
    "mf": 0.0,
    "f": 3.0,
    "ff": 5.0,
    "fff": 7.0
}


# ==========================================
# NOTE INFORMATION
# ==========================================

def get_note_duration(note):

    return float(note["duration_seconds"])


def get_note_frequency(note):

    return float(note["frequency_hz"])


# ==========================================
# MUSICAL EMPHASIS
# ==========================================

def calculate_emphasis(notes, index):

    note = notes[index]

    duration = get_note_duration(note)

    frequency = get_note_frequency(note)

    emphasis = 0.0

    # Sustained notes receive slightly
    # greater musical weight.

    if duration > 0.8:

        emphasis += 1.2

    elif duration < 0.25:

        emphasis -= 0.8

    # Melodic direction

    if index > 0:

        previous_frequency = get_note_frequency(
            notes[index - 1]
        )

        interval = 12 * np.log2(
            frequency / previous_frequency
        )

        emphasis += np.clip(
            interval * 0.15,
            -1.0,
            1.5
        )

    # Optional written musical dynamics

    dynamic = str(
        note.get("dynamic", "")
    ).lower().strip()

    emphasis += DYNAMIC_LEVELS.get(
        dynamic,
        0.0
    )

    return emphasis


# ==========================================
# NOTE-LEVEL DYNAMIC CONTROL
# ==========================================

def build_adaptive_note_dynamics(
    notes,
    samples,
    phrase_start,
    rng
):

    control = np.zeros(samples)

    for index, note in enumerate(notes):

        duration = get_note_duration(note)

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

        emphasis = calculate_emphasis(
            notes,
            index
        )

        variation = rng.uniform(
            -0.7,
            0.7
        )

        # Sustained notes develop gradually
        # rather than continuously fading.

        if duration >= 0.8:

            shape = np.interp(
                position,
                [0, 0.15, 0.45, 0.80, 1],
                [-1.5, 0, 0.8, -0.5, -2.0]
            )

        else:

            shape = np.interp(
                position,
                [0, 0.30, 0.75, 1],
                [-1, 0, 0, -1]
            )

        # Preserve continuity across melismas.

        if not note.get("lyric"):

            shape *= 0.35

        control[start:end] = (
            shape
            + emphasis
            + variation
        )

    return smooth_control(
        control,
        0.080
    )


# ==========================================
# MELODIC PHRASE DEVELOPMENT
# ==========================================

def build_adaptive_phrase_dynamics(
    notes,
    samples,
    phrase_start
):

    control = np.zeros(samples)

    frequencies = np.array([
        get_note_frequency(note)
        for note in notes
    ])

    pitches = 12 * np.log2(
        frequencies / 440.0
    )

    centre = np.median(pitches)

    # Relative melodic register,
    # independent of the absolute voice range.

    melodic_weight = np.clip(
        (pitches - centre) * 0.25,
        -2.0,
        2.0
    )

    for index, note in enumerate(notes):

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
                get_note_duration(note)
                * SAMPLE_RATE
            )
        )

        control[start:end] = (
            melodic_weight[index]
        )

    control = smooth_control(
        control,
        0.25
    )

    # Gentle phrase-level development

    position = np.linspace(
        0, 1, samples
    )

    phrase_shape = np.interp(
        position,
        [0, 0.20, 0.55, 0.85, 1],
        [-1.5, 0, 1.0, 0, -3.0]
    )

    return control + phrase_shape


# ==========================================
# ORGANIC DYNAMIC VARIATION
# ==========================================

def build_variation(samples, rng):

    t = np.arange(samples) / SAMPLE_RATE

    control_times = np.arange(
        0,
        t[-1] + 0.4,
        0.30
    )

    values = rng.normal(
        0,
        0.65,
        len(control_times)
    )

    return np.interp(
        t,
        control_times,
        values
    )


# ==========================================
# COMPLETE ADAPTIVE PERFORMANCE
# ==========================================

def build_adaptive_envelope(
    notes,
    samples,
    phrase_start,
    expression=1.0,
    seed=None
):

    if samples <= 0 or not notes:

        return np.zeros(samples)

    rng = np.random.default_rng(seed)

    note_control = build_adaptive_note_dynamics(
        notes,
        samples,
        phrase_start,
        rng
    )

    phrase_control = build_adaptive_phrase_dynamics(
        notes,
        samples,
        phrase_start
    )

    variation = build_variation(
        samples,
        rng
    )

    total_db = (
        note_control
        + phrase_control
        + variation
    ) * expression

    # Softly constrain extreme dynamics.
    # This avoids abrupt gain clipping.

    total_db = np.where(
        total_db < 0,
        7.0 * np.tanh(total_db / 7.0),
        4.0 * np.tanh(total_db / 4.0)
    )

    return 10 ** (total_db / 20)
