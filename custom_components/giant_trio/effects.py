"""Built-in scene tables, verbatim from Giant Home 1.4.5 TrioSceneViewModel.

Each entry: ("mode", code) -> CMD 03, or ("rgb", r, g, b) / ("white", pct) -> CMD 05
(the app implements a few upper "scenes" as plain colours).
"""
UPPER = {
    "Gradient": ("mode", 258), "Rainbow": ("mode", 333), "Breath": ("mode", 455),
    "Colorful": ("mode", 280), "Forest": ("rgb", 0, 255, 0), "Terrace": ("white", 100),
    "Autumn": ("rgb", 255, 255, 0), "Flow": ("rgb", 255, 255, 255), "Mountain": ("mode", 458),
    "Sky": ("rgb", 0, 255, 255), "Sunrise": ("mode", 513), "Candlelight": ("mode", 516),
}

SIDE = {
    # Nature
    "Forest": 303, "Aurora": 301, "Flame": 536, "Ripple": 314, "Rainbow": 333,
    "Starlit Sky": 415, "Lightning": 452, "Ocean": 419, "Meteor": 280, "Sea Wave": 290,
    "Waves of Wheat": 288, "Snowflake": 535,
    # Festival
    "Christmas": 437, "Halloween": 478, "Easter": 258, "Valentine's Day": 487, "Carnival": 339,
    # Mood
    "Film": 524, "Sunrise": 513, "Sunset": 514, "Candlelight": 516, "Romantic": 521,
    "Soft": 486, "Birthday": 515,
    # Life
    "Work": 531, "Read": 530, "Sleep": 527, "Colorful": 295, "Party": 518, "Disco": 359,
    "Wedding Day": 534,
}
SIDE = {k: ("mode", v) for k, v in SIDE.items()}
# lamp-mic music effects (CMD 06)
SIDE.update({f"Music {i + 1}": ("mic", i) for i in range(6)})

CUSTOM = "Custom"  # shown as current effect after giant_trio.set_custom_effect
