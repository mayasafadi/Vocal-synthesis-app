
import numpy as np


# ==========================================
# BREATH PLANNING PARAMETERS
# ==========================================

DEFAULT_BREATH_SETTINGS = {

    "preferred_phrase_duration": 4.5,

    "maximum_phrase_duration": 7.0,

    "minimum_phrase_duration": 2.0,

    "minimum_breath_duration": 0.22,

    "maximum_breath_duration": 0.45,

    "minimum_note_duration": 0.15,

    "natural_rest_threshold": 0.22

}

BREATH_PROFILES = {

    "intimate": {
        "preferred_phrase_duration": 3.2,
        "maximum_phrase_duration": 5.5,
        "minimum_phrase_duration": 1.8
    },

    "natural": {
        "preferred_phrase_duration": 4.5,
        "maximum_phrase_duration": 7.0,
        "minimum_phrase_duration": 2.0
    },

    "legato": {
        "preferred_phrase_duration": 6.0,
        "maximum_phrase_duration": 10.0,
        "minimum_phrase_duration": 3.0
    },

    "choral": {
        "preferred_phrase_duration": 5.0,
        "maximum_phrase_duration": 8.0,
        "minimum_phrase_duration": 2.5
    }

}

# ==========================================
# NOTE TIMING
# ==========================================

def note_start(note):

    return float(note["start_seconds"])


def note_duration(note):

    return float(note["duration_seconds"])


def note_end(note):

    return note_start(note) + note_duration(note)


# ==========================================
# AVAILABLE REST
# ==========================================

def get_rest(current_note, next_note):

    return max(
        0,
        note_start(next_note)
        - note_end(current_note)
    )


# ==========================================
# BOUNDARY ANALYSIS
# ==========================================

def boundary_score(current_note, next_note):

    score = 0.0

    lyric = str(
        current_note.get("lyric", "") or ""
    ).strip()

    next_lyric = str(
        next_note.get("lyric", "") or ""
    ).strip()

    duration = note_duration(current_note)

    rest = get_rest(
        current_note,
        next_note
    )

    # Existing musical silence

    if rest >= 0.22:
        score += 6.0

    # Linguistic punctuation

    if lyric.endswith((".", "!", "?")):
        score += 5.0

    elif lyric.endswith((",", ";", ":")):
        score += 3.0

    # Longer notes offer more room
    # for a natural release.

    if duration >= 0.8:
        score += 2.0

    elif duration >= 0.4:
        score += 1.0

    # Avoid interrupting melismas.

    if not next_lyric:
        score -= 8.0

    position = str(
        current_note.get(
            "melisma_position", ""
        )
    ).lower()

    if position in {
        "start",
        "begin",
        "middle",
        "initial",
        "medial"
    }:
        score -= 8.0

    # Avoid interrupting tied notes.

    tie = str(
        current_note.get("tie", "")
    ).lower()

    if tie in {"start", "continue"}:
        score -= 8.0

    # Prefer a release after a descending
    # melodic movement.

    current_frequency = float(
        current_note["frequency_hz"]
    )

    next_frequency = float(
        next_note["frequency_hz"]
    )

    if next_frequency < current_frequency:
        score += 0.5

    return score


# ==========================================
# AUTOMATIC BREATH PLANNING
# ==========================================

def is_protected_boundary(current_note, next_note):

    # Protect grace note transitions

    for event in (current_note, next_note):

        if str(
            event.get("is_grace", "")
        ).strip().lower() == "true":

            return True

    # Protect glissando transitions

    if current_note.get("glissando_role") == "start":
        return True

    if next_note.get("glissando_role") == "stop":
        return True

    # Protect sustained syllables

    position = int(
        current_note.get("melisma_position") or 1
    )

    length = int(
        current_note.get("melisma_length") or 1
    )

    if position < length:
        return True

    # Protect tied note continuations

    if current_note.get("tie") in {
        "start", "continue"
    }:

        return True

    return False



def plan_breaths(notes, settings=None):

    config = DEFAULT_BREATH_SETTINGS.copy()

    if settings is not None:

        config.update(settings)

    if len(notes) < 2:

        return {}

    breath_positions = {}

    protected_boundaries = 0

    phrase_start = note_start(notes[0])

    for index in range(len(notes) - 1):

        current_note = notes[index]

        next_note = notes[index + 1]

        elapsed = (

            note_end(current_note)
            - phrase_start

        )

        rest = get_rest(
            current_note,
            next_note
        )

        # Natural rest already available

        if rest >= config["natural_rest_threshold"]:

            phrase_start = note_start(next_note)

            continue

        # Protect musical ornaments and melismas

        if is_protected_boundary(
            current_note,
            next_note
        ):

            protected_boundaries += 1

            continue

        # Evaluate musical suitability

        score = boundary_score(
            current_note,
            next_note
        )

        # Avoid unnecessary early breaths

        if elapsed < config["minimum_phrase_duration"]:

            continue

        available = (

            note_duration(current_note)
            - config["minimum_note_duration"]
            + rest

        )

        if available < config["minimum_breath_duration"]:

            continue

        # Increasing breathing demand

        demand = (

            elapsed
            / config["preferred_phrase_duration"]

        )

        combined_score = score + demand * 3.0

        should_breathe = (

            combined_score >= 5.5

            or (

                elapsed >= config["maximum_phrase_duration"]

                and score >= 0

            )

        )

        if not should_breathe:

            continue

        breath_duration = np.clip(

            0.22 + elapsed * 0.018,

            config["minimum_breath_duration"],

            config["maximum_breath_duration"]

        )

        breath_duration = min(
            breath_duration,
            available
        )

        breath_positions[index] = float(
            breath_duration
        )

        phrase_start = note_start(next_note)

    print(
        "Protected musical boundaries:",
        protected_boundaries
    )

    return breath_positions
