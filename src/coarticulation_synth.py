
import numpy as np

from scipy.signal import butter, sosfilt

from vocal_synth import (
    SAMPLE_RATE,
    VOWEL_FORMANTS,
    DIPHTHONGS
)

from phoneme_timeline import build_phoneme_timeline


# ==========================================
# CONSONANT RESONANCE PROFILES
# ==========================================

CONSONANT_FORMANTS = {
    "m": [250, 1100, 2200],
    "n": [280, 1700, 2600],
    "l": [350, 1300, 2700],
    "y": [250, 2400, 3100],
    "w": [300, 700, 2200],
    "hw": [300, 1700, 2500],
    "r": [500, 1200, 2600],
    "r_en": [350, 1300, 1600]
}


# Voicing and airflow

CONSONANT_CONTROLS = {
    "m": (0.85, 0.00),
    "n": (0.85, 0.00),
    "l": (0.85, 0.00),
    "y": (0.90, 0.00),
    "w": (0.90, 0.00),
    "hw": (0.80, 0.01),
    "r": (0.65, 0.04),
    "r_en": (0.80, 0.00),
    "s": (0.02, 0.055),
    "sh": (0.02, 0.12),
    "f": (0.02, 0.10),
    "h": (0.05, 0.08),
    "th": (0.02, 0.10),
    "z": (0.45, 0.10),
    "zh": (0.50, 0.10),
    "v": (0.50, 0.08),
    "dh": (0.50, 0.06),
    "p": (0.02, 0.00),
    "t": (0.02, 0.00),
    "k": (0.02, 0.00),
    "b": (0.20, 0.00),
    "d": (0.20, 0.00),
    "g": (0.20, 0.00)
}


# Fricative frequency bands

NOISE_BANDS = {
    "s": (5000, 10000),
    "z": (5000, 10000),
    "sh": (2000, 5000),
    "zh": (2000, 5000),
    "f": (1500, 8000),
    "v": (1500, 8000),
    "th": (2500, 7000),
    "dh": (2500, 7000),
    "h": (700, 4500)
}


# Plosive release settings:
# (low frequency, high frequency,
#  burst duration, amplitude)

PLOSIVE_RELEASES = {
    "p": (500, 2500, 0.012, 0.18),
    "b": (500, 2500, 0.009, 0.12),
    "t": (2500, 5500, 0.006, 0.10),
    "d": (1800, 4500, 0.005, 0.07),
    "k": (1500, 4500, 0.015, 0.20),
    "g": (1500, 4500, 0.010, 0.14)
}


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def rms(signal):

    if len(signal) == 0:
        return 0.0

    return np.sqrt(np.mean(signal**2))


def filtered_noise(noise, low, high):

    noise_filter = butter(
        2,
        [low, high],
        btype="bandpass",
        fs=SAMPLE_RATE,
        output="sos"
    )

    result = sosfilt(noise_filter, noise)

    level = rms(result)

    if level > 0:
        result /= level

    return result


def phoneme_mask(
    timeline,
    phoneme,
    samples,
    smooth_signal,
    transition=0.020
):

    mask = np.zeros(samples)

    for event in timeline:

        if event["phoneme"] == phoneme:

            start = max(
                0, event["start_sample"]
            )

            end = min(
                samples, event["end_sample"]
            )

            mask[start:end] = 1

    if np.any(mask):

        mask = np.clip(
            smooth_signal(mask, transition),
            0, 1
        )

    return mask


# ==========================================
# CONTINUOUS VOCAL TRACT CONTROLS
# ==========================================

def build_controls(notes, samples, smooth_signal):

    timeline = build_phoneme_timeline(notes)

    formants = np.zeros((3, samples))
    voicing = np.ones(samples)
    airflow = np.zeros(samples)

    current_formants = VOWEL_FORMANTS["ah"]

    for event in timeline:

        phoneme = event["phoneme"]

        start = max(0, event["start_sample"])
        end = min(samples, event["end_sample"])

        length = end - start

        if length <= 0:
            continue

        if phoneme in VOWEL_FORMANTS:

            current_formants = VOWEL_FORMANTS[phoneme]

            formants[:, start:end] = np.array(
                current_formants
            )[:, None]

        elif phoneme in DIPHTHONGS:

            first, second = DIPHTHONGS[phoneme]

            movement = np.clip(
                (np.linspace(0, 1, length) - 0.70)
                / 0.30,
                0, 1
            )

            movement = movement**2 * (3 - 2 * movement)

            for i in range(3):

                formants[i, start:end] = (
                    VOWEL_FORMANTS[first][i]
                    * (1 - movement)
                    + VOWEL_FORMANTS[second][i]
                    * movement
                )

            current_formants = VOWEL_FORMANTS[second]

        else:

            target = CONSONANT_FORMANTS.get(
                phoneme,
                current_formants
            )

            formants[:, start:end] = np.array(
                target
            )[:, None]

            voice, air = CONSONANT_CONTROLS[phoneme]

            voicing[start:end] = voice
            airflow[start:end] = air

    for i in range(3):

        valid = np.flatnonzero(formants[i] > 0)

        if len(valid):

            formants[i] = np.interp(
                np.arange(samples),
                valid,
                formants[i, valid]
            )

        else:

            formants[i] = VOWEL_FORMANTS["ah"][i]

        formants[i] = smooth_signal(
            formants[i], 0.055
        )

    voicing = np.clip(
        smooth_signal(voicing, 0.025),
        0, 1
    )

    airflow = np.maximum(
        smooth_signal(airflow, 0.020),
        0
    )

    return formants, voicing, airflow


# ==========================================
# CONTINUOUS RESONANT FILTER
# ==========================================

def variable_resonator(source, frequencies, bandwidth):

    radius = np.exp(
        -np.pi * bandwidth / SAMPLE_RATE
    )

    theta = (
        2 * np.pi * frequencies / SAMPLE_RATE
    )

    coefficient = 2 * radius * np.cos(theta)

    gain = (1 - radius) * np.sqrt(
        1 + radius**2
        - 2 * radius * np.cos(2 * theta)
    )

    output = np.zeros(len(source))

    previous = 0.0
    previous_two = 0.0

    for i in range(len(source)):

        value = (
            gain[i] * source[i]
            + coefficient[i] * previous
            - radius**2 * previous_two
        )

        output[i] = value

        previous_two = previous
        previous = value

    return output


# ==========================================
# NASAL ARTICULATION
# ==========================================

def apply_nasals(
    wave,
    source,
    timeline,
    smooth_signal,
    reference
):

    samples = len(wave)

    for phoneme, frequency in [
        ("m", 250),
        ("n", 300)
    ]:

        mask = phoneme_mask(
            timeline,
            phoneme,
            samples,
            smooth_signal,
            transition=0.025
        )

        if not np.any(mask):
            continue

        nasal_filter = butter(
            2,
            [150, 650],
            btype="bandpass",
            fs=SAMPLE_RATE,
            output="sos"
        )

        nasal_voice = sosfilt(
            nasal_filter,
            source
        )

        resonance = variable_resonator(
            source,
            np.full(samples, frequency),
            180
        )

        nasal_voice = (
            nasal_voice * 0.60
            + resonance * 0.40
        )

        level = rms(nasal_voice)

        if level > 0:

            nasal_voice *= min(
                reference * 0.70 / level,
                4.0
            )

        wave = (
            wave * (1 - 0.70 * mask)
            + nasal_voice * 0.70 * mask
        )

    return wave


# ==========================================
# FRENCH UVULAR R
# ==========================================

def apply_french_r(
    wave,
    timeline,
    raw_noise,
    smooth_signal,
    reference
):

    samples = len(wave)

    mask = phoneme_mask(
        timeline,
        "r",
        samples,
        smooth_signal,
        transition=0.015
    )

    if not np.any(mask):
        return wave

    throat_filter = butter(
        2,
        900,
        btype="lowpass",
        fs=SAMPLE_RATE,
        output="sos"
    )

    throat_voice = sosfilt(
        throat_filter, wave
    )

    wave = (
        wave * (1 - 0.60 * mask)
        + throat_voice * 0.60 * mask
    )

    friction = filtered_noise(
        raw_noise,
        700,
        1800
    )

    # Subtle irregular uvular vibration

    t = np.arange(samples) / SAMPLE_RATE

    vibration = (
        0.80
        + 0.15 * np.sin(2 * np.pi * 24 * t)
        + 0.05 * np.sin(2 * np.pi * 37 * t)
    )

    wave *= 1 - mask * (1 - vibration)

    wave += (
        friction
        * mask
        * reference
        * 0.045
    )

    return wave

# ==========================================
# MAIN COARTICULATION ENGINE
# ==========================================
def apply_plosive_releases(
    wave,
    timeline,
    raw_noise,
    reference
):

    samples = len(wave)

    for event in timeline:

        phoneme = event["phoneme"]

        if phoneme not in PLOSIVE_RELEASES:
            continue

        low, high, duration, strength = (
            PLOSIVE_RELEASES[phoneme]
        )

        end = min(
            samples,
            event["end_sample"]
        )

        start = max(
            0,
            event["start_sample"],
            end - round(duration * SAMPLE_RATE)
        )

        length = end - start

        if length < 3:
            continue

        burst = filtered_noise(
            raw_noise[start:end],
            low,
            high
        )

        envelope = np.hanning(length)

        burst *= envelope

        wave[start:end] += (
            burst * reference * strength
        )

    return wave

def apply_coarticulation(
    source,
    notes,
    smooth_signal,
    formant_scale=1.0,
    brightness=1.0
):

    samples = len(source)

    if samples < 2:
        return source.copy()

    timeline = build_phoneme_timeline(notes)

    formants, voicing, airflow = build_controls(
        notes,
        samples,
        smooth_signal
    )

 
    # Individual vocal tract length

    formants *= formant_scale

    t = np.arange(samples) / SAMPLE_RATE

    rng = np.random.default_rng(
        int(float(notes[0]["start_seconds"]) * 1000)
        + int(formant_scale * 10000)
    )

    # Additional upper vocal tract resonances

    upper_formants = np.array([
        np.full(samples, 3500 * formant_scale),
        np.full(samples, 4600 * formant_scale)
    ])

    formants = np.vstack([
        formants,
        upper_formants
    ])

    # Subtle continuous vocal tract movement

    control_times = np.arange(
        0, t[-1] + 0.20, 0.20
    )

    movement_amounts = [
        0.018,
        0.015,
        0.012,
        0.010,
        0.008
    ]

    for i in range(5):

        movement = np.interp(
            t,
            control_times,
            rng.normal(
                0,
                movement_amounts[i],
                len(control_times)
            )
        )

        movement = smooth_signal(
            movement, 0.10
        )

        formants[i] *= 1 + movement

    formants = np.clip(
        formants,
        100,
        SAMPLE_RATE * 0.45
    )

    excitation = source * voicing

    # Preserve some direct glottal excitation

    wave = excitation * 0.045

    # Five vocal tract resonances

    bandwidths = [
        130,
        190,
        260,
        350,
        450
    ]

    strengths = [
        0.85,
        0.85 * brightness,
        0.65 * brightness,
        0.40 * brightness,
        0.22 * brightness
    ]

    for i, (bandwidth, strength) in enumerate(
        zip(bandwidths, strengths)
    ):

        resonance = variable_resonator(
            excitation,
            formants[i],
            bandwidth
        )

        wave += resonance * strength

    reference = rms(wave)


    raw_noise = np.random.normal(
        0, 1, samples
    )

    # Nasal consonants

    wave = apply_nasals(
        wave,
        source,
        timeline,
        smooth_signal,
        reference
    )

    # Fricatives

    for phoneme, band in NOISE_BANDS.items():

        mask = phoneme_mask(
            timeline,
            phoneme,
            samples,
            smooth_signal
        )

        if not np.any(mask):
            continue

        noise = filtered_noise(
            raw_noise,
            band[0],
            band[1]
        )

        wave += (
            noise
            * mask
            * airflow
            * reference
        )

    # French R

    wave = apply_french_r(
        wave,
        timeline,
        raw_noise,
        smooth_signal,
        reference
    )

    # Plosive releases

    wave = apply_plosive_releases(
        wave,
        timeline,
        raw_noise,
        reference
    )

    return wave
