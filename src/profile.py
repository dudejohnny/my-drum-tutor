from dataclasses import make_dataclass

from src.store import settings, users

Profile = make_dataclass(
    "Profile",
    [
        "database",
        "user",
        "switch_user",
        "preferences",
        "save_preferences",
        "input",
        "save_input",
        "audio",
        "save_audio",
        "calibrations",
        "save_calibrations",
        "kit_ranges",
        "save_kit_ranges",
    ],
    frozen=True,
    slots=True,
    kw_only=True,
)


def open_profile(database):
    users.ensure_user(database)
    user = users.last_user(database)
    preferences = users.load_preferences(database, user)
    input_settings = settings.load_input(database)
    audio_settings = settings.load_audio(database)
    calibrations = settings.load_calibrations(database)
    kit_ranges = settings.load_kit_ranges(database)

    def switch_user(chosen):
        nonlocal user, preferences
        users.touch_user(database, chosen)
        user, preferences = chosen, users.load_preferences(database, chosen)

    def save_preferences(changed):
        nonlocal preferences
        preferences = changed
        users.save_preferences(database, user, changed)

    def save_input(changed):
        nonlocal input_settings
        input_settings = changed
        settings.save_input(database, changed)

    def save_audio(changed):
        nonlocal audio_settings
        audio_settings = changed
        settings.save_audio(database, changed)

    def save_calibrations(changed):
        nonlocal calibrations
        calibrations = changed
        settings.save_calibrations(database, changed)

    def save_kit_ranges(changed):
        nonlocal kit_ranges
        kit_ranges = changed
        settings.save_kit_ranges(database, changed)

    users.touch_user(database, user)
    return Profile(
        database=database,
        user=lambda: user,
        switch_user=switch_user,
        preferences=lambda: preferences,
        save_preferences=save_preferences,
        input=lambda: input_settings,
        save_input=save_input,
        audio=lambda: audio_settings,
        save_audio=save_audio,
        calibrations=lambda: calibrations,
        save_calibrations=save_calibrations,
        kit_ranges=lambda: kit_ranges,
        save_kit_ranges=save_kit_ranges,
    )
