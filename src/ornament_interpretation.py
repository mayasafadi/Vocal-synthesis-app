
def is_grace(event):

    return str(
        event.get("is_grace", "")
    ).strip().lower() == "true"


def set_timing(
    event,
    start,
    duration,
    tempo_map
):

    event["start_beat"] = start

    event["duration_beats"] = duration

    event["start_seconds"] = (
        tempo_map.beat_to_seconds(start)
    )

    event["duration_seconds"] = (
        tempo_map.note_duration(
            start,
            duration
        )
    )


def allocate_grace_notes(
    events,
    tempo_map,
    preferred_duration=0.25,
    maximum_fraction=1/3
):

    parts = {}

    for event in events:

        parts.setdefault(
            event["part"], []
        ).append(event)

    allocated = 0
    unresolved = 0

    for part, notes in parts.items():

        notes.sort(
            key=lambda n: float(n["start_beat"])
        )

        index = 0

        while index < len(notes):

            if not is_grace(notes[index]):

                index += 1
                continue

            # Collect consecutive grace notes

            group_start = index

            while (
                index < len(notes)
                and is_grace(notes[index])
            ):

                index += 1

            group = notes[group_start:index]

            previous = (
                notes[group_start - 1]
                if group_start > 0
                else None
            )

            following = (
                notes[index]
                if index < len(notes)
                else None
            )

            if following is None:

                unresolved += len(group)
                continue

            anchor = float(
                following["start_beat"]
            )

            requested = (
                preferred_duration * len(group)
            )

            # Determine available time

            previous_end = 0.0

            if previous is not None:

                previous_start = float(
                    previous["start_beat"]
                )

                previous_duration = float(
                    previous["duration_beats"]
                )

                previous_end = (
                    previous_start
                    + previous_duration
                )

            rest = max(
                0.0,
                anchor - previous_end
            )

            borrowable = 0.0

            if previous is not None:

                borrowable = max(
                    0.0,
                    previous_duration
                    * maximum_fraction
                )

            total_duration = min(
                requested,
                rest + borrowable
            )

            # Prefer existing silence,
            # then borrow from the preceding note.

            if total_duration > 0:

                start = anchor - total_duration

                if (
                    previous is not None
                    and start < previous_end
                ):

                    set_timing(
                        previous,
                        previous_start,
                        start - previous_start,
                        tempo_map
                    )

            else:

                # Opening grace notes:
                # borrow from the principal note.

                principal_duration = float(
                    following["duration_beats"]
                )

                total_duration = min(
                    requested,
                    principal_duration
                    * maximum_fraction
                )

                if total_duration <= 0:

                    unresolved += len(group)
                    continue

                start = anchor

                set_timing(
                    following,
                    anchor + total_duration,
                    principal_duration
                    - total_duration,
                    tempo_map
                )

            # Distribute time across the group

            individual_duration = (
                total_duration / len(group)
            )

            for offset, event in enumerate(group):

                event_start = (
                    start
                    + offset * individual_duration
                )

                set_timing(
                    event,
                    event_start,
                    individual_duration,
                    tempo_map
                )

                allocated += 1

                print(
                    "Grace note |",
                    part,
                    "| Measure", event["measure"],
                    "|", event["pitch"],
                    "| Beat",
                    round(event_start, 4),
                    "| Duration",
                    round(
                        event["duration_seconds"]
                        * 1000, 1
                    ),
                    "ms"
                )

    print("Grace notes allocated:", allocated)

    print("Unresolved grace notes:", unresolved)

    return events
