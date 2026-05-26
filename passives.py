# passives.py
# Passive ability functions.
# All relative_position (range) parameters have been removed.
# Each passive receives (attacking_team, defending_team, region) and returns (text, region).

import random

# ── Helper ────────────────────────────────────────────────────────────────────

def _active(team):
    """Return the active dinosaur from a team list."""
    return next(d for d in team if d.active)


# ══════════════════════════════════════════════════════════════════════════════
# Struthiosaurus
# ══════════════════════════════════════════════════════════════════════════════

def dermal_overgrowth(ateam, dteam, region):
    """Applies recoil damage to attackers that hit this dino."""
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.status_effects["Recoil"] = 0.5
        attacker.passive_in_play = True
    return f"Overgrown dermal scutes protect {attacker.name}!", region

def catatonic_defense(ateam, dteam, region):
    """Drastically raises defenses."""
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.defense["body"] += 20
        attacker.defense["head"] += 10
        attacker.defense["tail"] += 10
        attacker.passive_in_play = True
    return f"{attacker.name} enters a near-immobile state, boosting its defenses!", region


# ══════════════════════════════════════════════════════════════════════════════
# Balaur
# ══════════════════════════════════════════════════════════════════════════════

def double_sickle_drive(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.attack["body"] *= 1.2
        attacker.stat_mult["body_attack"] *= 1.2
        attacker.passive_in_play = True
    return f"{attacker.name}'s twin sickle claws enhance its attack!", region

def island_hyperactivity(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.focus += 5
        attacker.speed *= 1.1
        attacker.stat_mult["speed"] *= 1.1
        attacker.passive_in_play = True
    return f"{attacker.name} is hyper-adapted to confined spaces!", region


# ══════════════════════════════════════════════════════════════════════════════
# Zalmoxes
# ══════════════════════════════════════════════════════════════════════════════

def nutrient_efficiency(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        
        attacker.passive_in_play = True
        return f"{attacker.name} thrives on scarce resources, sustaining itself longer!", region

    attacker.hp = min(attacker.max_hp, attacker.hp+40)
    return f"{attacker.name} recovered some HP!"

def darting_reposition(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.evasion *= 1.15
        attacker.stat_mult["evasion"] *= 1.15
        attacker.passive_in_play = True
    return f"{attacker.name} darts and dodges with precision!", region


# ══════════════════════════════════════════════════════════════════════════════
# Allodaposuchus
# ══════════════════════════════════════════════════════════════════════════════

def amphibious_lurk(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.focus += 10
        attacker.passive_in_play = True
    return f"{attacker.name} lurks, waiting for the perfect strike.", region

def mossy_growth(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.evasion += 10
        attacker.passive_in_play = True
    return f"{attacker.name}'s mossy hide makes it blend with its surroundings.", region


# ══════════════════════════════════════════════════════════════════════════════
# Magyarosaurus
# ══════════════════════════════════════════════════════════════════════════════

def osteoderm_bulwark(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.defense["tail"] += 15
        attacker.passive_in_play = True
    return f"{attacker.name}'s thick osteoderms form a natural bulwark!", region

def resource_miniaturization(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.hp += 20
        attacker.speed += 5
        attacker.passive_in_play = True
    return f"{attacker.name} adapted to island life, becoming compact and resilient.", region


# ══════════════════════════════════════════════════════════════════════════════
# Hatzegopteryx
# ══════════════════════════════════════════════════════════════════════════════

def sky_terror(ateam, dteam, region):
    attacker = _active(ateam)
    defender = _active(dteam)
    if not attacker.passive_in_play:
        defender.attack["head"] *= 0.8
        defender.stat_mult["head_attack"] *= 0.8
        attacker.passive_in_play = True
    return f"{attacker.name} looms above, intimidating its foe!", region

def aerial_supremacy(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.evasion *= 1.25
        attacker.stat_mult["evasion"] *= 1.25
        attacker.passive_in_play = True
    return f"{attacker.name} dominates the skies, harder to track!", region


# ══════════════════════════════════════════════════════════════════════════════
# Simple flag passives (passive_in_play is enough; logic lives in check_utility)
# ══════════════════════════════════════════════════════════════════════════════

def unshakeable(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    return f"{attacker.name} stands unwavering, ignoring stat reductions!", region

def gaptoothedgrin(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    return f"{attacker.name} bares its serrated teeth, ready to draw blood!", region

def gnasher(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    return f"{attacker.name}'s Gnasher amplifies damage on bleeding targets!", region

def hold_the_line(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    return f"{attacker.name} guards its team from direct damage!", region

def adaptability(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    return f"{attacker.name} adapts to the course of the battle!", region

def keen_observer(ateam, dteam, region):
    attacker = _active(ateam)
    defender = _active(dteam)
    text = ""
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
        move_name = random.choice([defender.move1, defender.move2, defender.move3])
        text = f"{attacker.name} observed its opponent — one of their moves is **{move_name}**!"
    return text, region

def scavenger(ateam, dteam, region):
    attacker = _active(ateam)
    defender = _active(dteam)
    text = ""
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
        text = f"{attacker.title} {attacker.name} looks for an opportunity to scavenge..."
    if defender.status_effects["bleed"]["bleed_dmg"] > 0 and random.choice([True, False]):
        attacker.hp = min(attacker.max_hp, attacker.hp + 50)
        text += f" {attacker.name} scavenged flesh and blood, healing 50 HP!"
    return text, region

def infectious_bite(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    return f"{attacker.name} carries a devastating infection in its bite!", region

def no_escape(ateam, dteam, region):
    attacker = _active(ateam)
    defender = _active(dteam)
    text = ""
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
        text = f"{attacker.name} cuts off all escape routes!"
    return text, region

def heavy_crown(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    return f"{attacker.name}'s heavy crest makes every hit devastating — but painful!", region

def territorial_presence(ateam, dteam, region):
    attacker = _active(ateam)
    defender = _active(dteam)
    text = ""
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
        defender.attack["head"] *= 0.9
        defender.attack["body"] *= 0.9
        defender.attack["tail"] *= 0.9
        text = f"{attacker.name}'s territorial presence intimidates {defender.name}!"
    return text, region

def cannibalistic(ateam, dteam, region):
    attacker = _active(ateam)
    text = ""
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    # Heal when a teammate faints (check externally in battle loop)
    return text, region

def tremor_step(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    # Tremor Step no longer pushes back (range removed) — it now has no effect
    return f"{attacker.title} {attacker.name} stands firm!", region

def crooked_fangs(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    return f"{attacker.title} {attacker.name} snares its crooked teeth!", region

def retaliator(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
        attacker.status_effects["Recoil"] += 0.35
    return f"{attacker.title} {attacker.name} is ready to retaliate with its thumb claw!", region

def semi_aquatic(ateam, dteam, region):
    attacker = _active(ateam)
    text = ""
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
        if region["weather"] == "Rainy":
            attacker.speed *= 2
            text = f"{attacker.name} gained a speed boost due to the wet weather!"
    return text, region

def hunters_instinct(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    return f"{attacker.name} uses its keen senses to track down hidden prey!", region

def apex_predator(ateam, dteam, region):
    attacker = _active(ateam)
    defender = _active(dteam)
    text = ""
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
        total_power = sum(1 for d in ateam if not d.alive) + sum(1 for d in dteam if d.alive)
        boost = 1 + (0.15 * total_power)
        attacker.attack["head"] *= boost
        attacker.attack["body"] *= boost
        attacker.attack["tail"] *= boost
        attacker.stat_mult["head_attack"] = attacker.stat_mult["body_attack"] = attacker.stat_mult["tail_attack"] = boost
        text = f"{attacker.name}'s Apex Predator >>> attacks boosted by {int((boost-1)*100)}%!"
    return text, region

def light_thermoregulation(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    attacker.status_effects["Thermoregulation_warmth"] = 0.2
    return f"{attacker.name}'s light fur minimizes cold weather damage!", region

def unbreakable(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    return f"{attacker.name} stands its ground!", region

def call_of_the_herd(ateam, dteam, region):
    attacker = _active(ateam)
    text = ""
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
        attacker.hp = min(attacker.max_hp, attacker.hp + 60)
        text = f"{attacker.name} rejoins its herd and heals 60 HP!"
    return text, region

def frozen_herald(ateam, dteam, region):
    attacker = _active(ateam)
    text = ""
    if not attacker.passive_in_play and region["weather"]==("Snowing" or "Blizzard"):
        attacker.passive_in_play = True
        text = f"{attacker.name} will now use the snow to its advantage!"
    if region["weather"]!=("Snowing" or "Blizzard"):
        attacker.passive_in_play = False
    return text, region

def seasonal_shift(ateam, dteam, region):
    attacker = _active(ateam)
    text = ""
    if not attacker.passive_in_play and region["weather"]==("Sunny" or "Drought"):
        attacker.passive_in_play = True
        text = f"{attacker.name} has heated up its claws! "
        attacker.status_effects["Form"] = "Scorched Slash"
        attacker.speed /= 1.5
        attacker.stat_mult["speed"]/=1.5
        attacker.speed = round(attacker.speed)
        
    elif not attacker.passive_in_play and region["weather"]==("Rainy"):
        attacker.passive_in_play = True
        text = f"{attacker.name} increased speed in the flooded grounds! "
        attacker.status_effects["Form"] = "Monsoon Mirage"
        attacker.speed *= 1.5
        attacker.stat_mult["speed"]*=1.5
        attacker.speed = round(attacker.speed)

    text+= f"{attacker.name} is now in its **{attacker.status_effects["Form"]}** form!"
    return text, region

def tough_claws(ateam, dteam, region):
    attacker = _active(ateam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
    return f"{attacker.name} strengthens its claws!", region


# ══════════════════════════════════════════════════════════════════════════════
# Repenomamus
# ══════════════════════════════════════════════════════════════════════════════

def spiteful_malice(ateam, dteam, region):
    attacker = _active(ateam)
    defender = _active(dteam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True

        if defender.name in ["Zalmoxes", "Balaur", "Coelurus", "Psittacosaurus"]:
            attacker.attack["head"] = attacker.attack["head"]*2
            attacker.stat_mult["head_attack"] = 2
            attacker.attack["body"] = attacker.attack["head"]*2
            attacker.stat_mult["body_attack"] = 2
            attacker.attack["tail"] = attacker.attack["head"]*2
            attacker.stat_mult["tail_attack"] = 2

            return f"{attacker.name} doubled its attacks out of spite!", region
        
    return "", region

def quilled_alarm(ateam, dteam, region):
    attacker = _active(ateam)
    defender = _active(dteam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
        attacker.status_effects["Quilled Alarm"]=True

        return f"{attacker.name}'s quills stand on guard.", region
    
    return "", region

def quilled_barbs(ateam, dteam, region):
    attacker = _active(ateam)
    defender = _active(dteam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True
        attacker.status_effects["Quilled Barbs"]=True

        return f"{attacker.name}'s quills are spread across its tail.", region
    
    return "", region

def initiator(ateam, dteam, region):
    attacker = _active(ateam)
    defender = _active(dteam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True

        return f"{attacker.name}'s Initiator activated!", region
    
    return "", region

def blinding_plume(ateam, dteam, region):
    attacker = _active(ateam)
    defender = _active(dteam)
    if not attacker.passive_in_play:
        attacker.passive_in_play = True

        defender.focus = round(defender.focus * 0.5)
        defender.stat_mult["focus"] = defender.stat_mult["focus"]*0.5

        return f"{defender.name}'s focus was lowered!", region
    
    return "", region



# ══════════════════════════════════════════════════════════════════════════════
# Passive registry
# ══════════════════════════════════════════════════════════════════════════════

passives = {
    "Dermal Overgrowth":      dermal_overgrowth,
    "Catatonic Defense":      catatonic_defense,
    "Double Sickle Drive":    double_sickle_drive,
    "Island Hyperactivity":   island_hyperactivity,
    "Nutrient Efficiency":    nutrient_efficiency,
    "Darting Reposition":     darting_reposition,
    "Amphibious Lurk":        amphibious_lurk,
    "Mossy Growth":           mossy_growth,
    "Osteoderm Bulwark":      osteoderm_bulwark,
    "Resource Miniaturization": resource_miniaturization,
    "Sky Terror":             sky_terror,
    "Aerial Supremacy":       aerial_supremacy,
    "Unshakeable":            unshakeable,
    "Gap-Toothed Grin":       gaptoothedgrin,
    "Gnasher":                gnasher,
    "Hold The Line":          hold_the_line,
    "Adaptability":           adaptability,
    "Keen Observer":          keen_observer,
    "Scavenger":              scavenger,
    "Infectious Bite":        infectious_bite,
    "No Escape":              no_escape,
    "Heavy Crown":            heavy_crown,
    "Territorial Presence":   territorial_presence,
    "Cannibalistic":          cannibalistic,
    "Tremor Step":            tremor_step,
    "Crooked Fangs":          crooked_fangs,
    "Retaliator":             retaliator,
    "Semi-Aquatic":           semi_aquatic,
    "Hunter's Instinct":      hunters_instinct,
    "Apex Predator":          apex_predator,
    "Light Thermoregulation": light_thermoregulation,
    "Unbreakable":            unbreakable,
    "Call of the Herd":       call_of_the_herd,
    "Frozen Herald":          frozen_herald,
    "Seasonal Shift":         seasonal_shift,
    "Tough Claws":            tough_claws,
    "Spiteful Malice":        spiteful_malice,
    "Quilled Alarm":          quilled_alarm,
    "Quilled Barbs":          quilled_barbs,
    "Initiator":              initiator,
    "Blinding Plume":         blinding_plume,
    
}


# ══════════════════════════════════════════════════════════════════════════════
# Dormant passive check (runs every turn for bench dinos)
# ══════════════════════════════════════════════════════════════════════════════

def check_dormant_passives(ateam, dteam, region):
    """
    Checks passives on bench dinos that affect the active attacker.
    Returns (text, region).
    """
    attacker = _active(ateam)
    text = ""

    # Fighting Spirit: bench allies with this passive lower attacker's attack each turn
    for dino in ateam:
        if dino != attacker and dino.passive == "Fighting Spirit" and dino.alive:
            attacker.attack["head"] *= 0.95
            attacker.attack["body"] *= 0.95
            attacker.attack["tail"] *= 0.95
            text += f" {dino.name} loses its will to fight! Attack decreased!\n"

    return text, region
