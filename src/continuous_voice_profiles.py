
VOICE_PROFILES = {

    "Solo": {
        "vibrato_rate": 5.5,
        "vibrato_depth": 65,
        "attack": 0.10,
        "release": 0.15,
        "expression": 0.40,
        "breathiness": 1.0,
        "dynamics": 1.0,
        "pitch_offset": 0.0
    },

    "Soprano 1": {
        "vibrato_rate": 5.8,
        "vibrato_depth": 18,
        "attack": 0.07,
        "release": 0.12,
        "expression": 0.25,
        "breathiness": 0.85,
        "dynamics": 0.80,
        "pitch_offset": 2.0
    },

    "Soprano 2": {
        "vibrato_rate": 5.4,
        "vibrato_depth": 15,
        "attack": 0.08,
        "release": 0.13,
        "expression": 0.23,
        "breathiness": 1.10,
        "dynamics": 0.75,
        "pitch_offset": -2.0
    },

    "Alto 1": {
        "vibrato_rate": 5.2,
        "vibrato_depth": 16,
        "attack": 0.09,
        "release": 0.14,
        "expression": 0.25,
        "breathiness": 0.75,
        "dynamics": 0.75,
        "pitch_offset": 1.5
    },

    "Alto 1b": {
        "vibrato_rate": 5.3,
        "vibrato_depth": 14,
        "attack": 0.10,
        "release": 0.14,
        "expression": 0.22,
        "breathiness": 0.90,
        "dynamics": 0.70,
        "pitch_offset": -1.5
    },

    "Alto 2": {
        "vibrato_rate": 5.0,
        "vibrato_depth": 15,
        "attack": 0.11,
        "release": 0.15,
        "expression": 0.25,
        "breathiness": 0.70,
        "dynamics": 0.75,
        "pitch_offset": -3.0
    },

    "Bass 1": {
        "vibrato_rate": 4.8,
        "vibrato_depth": 12,
        "attack": 0.12,
        "release": 0.16,
        "expression": 0.20,
        "breathiness": 0.60,
        "dynamics": 0.80,
        "pitch_offset": 1.0
    },

    "Bass 2": {
        "vibrato_rate": 4.6,
        "vibrato_depth": 10,
        "attack": 0.13,
        "release": 0.17,
        "expression": 0.20,
        "breathiness": 0.50,
        "dynamics": 0.85,
        "pitch_offset": -1.0
    }
}

TIMBRE_PROFILES = {

    "Solo": {
        "formant_scale": 1.00,
        "brightness": 1.00,
        "glottal_opening": 0.62
    },

    "Soprano 1": {
        "formant_scale": 1.12,
        "brightness": 1.15,
        "glottal_opening": 0.67
    },

    "Soprano 2": {
        "formant_scale": 1.07,
        "brightness": 1.05,
        "glottal_opening": 0.65
    },

    "Alto 1": {
        "formant_scale": 0.95,
        "brightness": 0.90,
        "glottal_opening": 0.60
    },

    "Alto 1b": {
        "formant_scale": 0.93,
        "brightness": 0.87,
        "glottal_opening": 0.61
    },

    "Alto 2": {
        "formant_scale": 0.90,
        "brightness": 0.85,
        "glottal_opening": 0.58
    },

    "Bass 1": {
        "formant_scale": 0.82,
        "brightness": 0.80,
        "glottal_opening": 0.55
    },

    "Bass 2": {
        "formant_scale": 0.76,
        "brightness": 0.70,
        "glottal_opening": 0.52
    }
}


# Combine performance and timbre profiles

for part, timbre in TIMBRE_PROFILES.items():

    VOICE_PROFILES[part].update(timbre)
