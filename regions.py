# regions.py
# Region definitions and per-turn region effect functions.
# Region functions: (ateam, dteam, region) -> (text, region)
# Weather functions: (ateam, dteam, region) -> (text, region)

import random

# ── Tutorial pages (used by /help) ────────────────────────────────────────────

tutorial_pages = [
    {
        "title": "🦕 Getting Started",
        "commands": [
            ("Starting",  "Use /start, and then /choose_region and /choose_dino to begin. DNA cost is shown on each dino embed."),
            ("Profile", "/profile to view the user profile."),
            ("Leveling",  "Your dino auto-levels as you earn XP through talking."),
            ("Dinosaurs", "/dinosaurs shows all owned dinos. /select picks one by ID."),
            ("View Info", "/info shows information about the selected dino. ID picks one by ID."),
        ]
    },
    {
        "title": "📊 Battle Status",
        "commands": [
            ("Moves",     "/moves lists available moves. /learn equips one if requirements are met."),
            ("Mutations", "/mutations and /mutate — unlock and apply genetic boosts."),
            ("Passives",  "/passives and /set_passive — equip a passive battle ability."),
            ("Team",      "/build_team (up to 3 dinos) and /team to view the current team with their stats."),
            ("Dueling", "/duel @ to challenge a user to a duel using pre-built team. /random_duel generates random teams for duel (3vs3)")
        ]
    },
    {
        "title": "⭕ Miscellaneous",
        "commands": [
            ("Moves Info",     "/move_info shows the move information by name."),
            ("Dinosaur stats", "/check_stats to check stats of a dinosaur by name"),
        ]
    },
]

# ── Region templates ──────────────────────────────────────────────────────────

regions = {
    "Grasslands": {
        "name":    "Grasslands",
        "time":    "Day",
        "weather": "Clear Skies",
        "text":    "The grasslands remain calm...",
        "start":   True,
    },
    "Alpine": {
        "name":    "Alpine",
        "time":    "Day",
        "weather": "Clear Skies",
        "text":    "The cool alpine forests are pleasant...",
        "start":   True,
    },
    "Yixian Forests": {
        "name":    "Yixian Forests",
        "time":    "Day",
        "weather": "Blizzard",
        "text":    "A heavy snowstorm rages on!",
        "start":   True,
    },
}

# ── Region effect functions ───────────────────────────────────────────────────

def grassland(ateam, dteam, region):
    """
    10% chance each turn to switch weather between Clear Skies and Raining.
    Weather effects are handled entirely by the weather function.
    """
    WEATHER_POOL = ["Clear Skies", "Raining"]

    if region["start"]:
        return clear_skies(ateam, dteam, region)

    if random.random() < 0.1:
        new_weather = random.choice(
            [w for w in WEATHER_POOL if w != region["weather"]]
        )
        region["weather"] = new_weather

    return weather_funcs[region["weather"]](ateam, dteam, region)


def alpine(ateam, dteam, region):
    """
    10% chance each turn to switch weather between Clear Skies and Snowing.
    Snowing deals cold damage every turn to dinos without thermoregulation.
    """
    WEATHER_POOL = ["Clear Skies", "Snowing"]

    if region["start"]:
        return clear_skies(ateam, dteam, region)

    if random.random() < 0.1:
        new_weather = random.choice(
            [w for w in WEATHER_POOL if w != region["weather"]]
        )
        region["weather"] = new_weather

    return weather_funcs[region["weather"]](ateam, dteam, region)


def yixian_forests(ateam, dteam, region):
    """
    Permanent blizzard — every turn all active dinos without thermoregulation
    take cold damage. Yutyrannus is immune.
    Skips weather dispatch; blizzard is not a switchable state here.
    """
    if region["start"]:
        region["start"] = False

    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)

    text = "The blizzard rages on!"
    for dino in [attacker, defender]:
        if dino.name == "Yutyrannus":
            continue
        cold_dmg = int((1 - dino.status_effects["Thermoregulation_warmth"]) * 10)
        if cold_dmg > 0:
            dino.hp -= cold_dmg
            text += f" {dino.name} took {cold_dmg} cold damage!"

    return text, region

# ── Weather functions ─────────────────────────────────────────────────────────
#
# Each weather function:
#   - Receives (ateam, dteam, region)
#   - Applies any per-turn effects to active dinos
#   - Returns (text, region)
#
# Moves/abilities that change weather should set region["weather"] to one of
# the keys in weather_funcs, then the next call to the region function picks
# it up automatically.

def clear_skies(ateam, dteam, region):
    """No effects. Clears the start flag on first call."""
    if region["start"]:
        region["start"] = False
        return "The skies are clear...", region
    return "The skies remain clear.", region


def raining(ateam, dteam, region):
    """
    Rain has no damage effect currently, but the hook is here for future use
    (e.g. boosting Water-type moves, reducing Fire-type move power, etc).
    """
    if region["start"]:
        region["start"] = False
        return "Rain begins to fall!", region
    return "Rain continues to fall.", region


def snowing(ateam, dteam, region):
    """
    Every turn, active dinos without thermoregulation take cold damage.
    cold_dmg = (1 - Thermoregulation_warmth) * 10, rounded down.
    A fully warm dino (warmth=1.0) takes 0 damage.
    """
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)

    if region["start"]:
        region["start"] = False
        text = "Snow begins to fall! The dinos on the field shiver in the cold!"
    else:
        text = "Snow continues to fall."

    for dino in [attacker, defender]:
        cold_dmg = int((1 - dino.status_effects["Thermoregulation_warmth"]) * 10)
        if cold_dmg > 0:
            dino.hp -= cold_dmg
            text += f" {dino.name} took {cold_dmg} cold damage!"

    return text, region


def blizzard(ateam, dteam, region):
    """
    Harsher than snowing — cold damage multiplier is 15 instead of 10.
    Intended for use if a move/ability escalates weather beyond Snowing.
    Yutyrannus is immune (same exception as Yixian Forests).
    """
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)

    if region["start"]:
        region["start"] = False
        text = "A blizzard has erupted! Biting cold sweeps the field!"
    else:
        text = "The blizzard bites!"

    for dino in [attacker, defender]:
        if dino.name == "Yutyrannus":
            continue
        cold_dmg = int((1 - dino.status_effects["Thermoregulation_warmth"]) * 15)
        if cold_dmg > 0:
            dino.hp -= cold_dmg
            text += f" {dino.name} took {cold_dmg} cold damage!"

    return text, region

# ── Registries ────────────────────────────────────────────────────────────────

region_funcs = {
    "Grasslands":     grassland,
    "Alpine":         alpine,
    "Yixian Forests": yixian_forests,
}

weather_funcs = {
    "Clear Skies": clear_skies,
    "Raining":     raining,
    "Snowing":     snowing,
    "Blizzard":    blizzard,
}