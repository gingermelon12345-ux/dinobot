# moves.py
# All move functions.
#
# KEY CHANGES FROM ORIGINAL:
# 1. All range (rel / relative_position) checks removed — every move always reaches.
# 2. Secondary effects (bleed on hit, concussion on hit, stat drops on hit) removed
#    from all damaging moves. Status-only moves are unchanged.
# 3. Every damaging move follows this exact order:
#       a. Check incapacitation (concussed, etc.)
#       b. check_utility() — applies passive/utility modifiers; returns early if unsuccessful
#       c. Roll accuracy
#       d. Deal damage to defender
#       e. Return (text, region)
# 4. Function signatures: (ateam, dteam, region) — rel parameter gone everywhere.
# 5. check_utility signature: (ateam, dteam, damage, region) — rel gone.

# moves.py
import random
from factions import type_chart





# ══════════════════════════════════════════════════════════════════════════════
# Core helpers
# ══════════════════════════════════════════════════════════════════════════════


def attack_hits(attacker, defender, locked_on: bool, move_accuracy: float) -> bool:
    if locked_on:
        attacker.status_effects["Locked On"] = False
        return True
    move_accuracy = max(0.0, min(1.0, move_accuracy))
    focus_mod = (
        attacker.focus / (attacker.focus + defender.evasion)
        if (attacker.focus + defender.evasion) > 0 else 0.5
    )
    hit_chance = max(0.3, min(0.99, move_accuracy * 0.7 + focus_mod * 0.3))
    return random.random() <= hit_chance

def type_advantage(attacker, defender, move_type):
    multiplier = 1
    a_type = attacker.faction
    d_type = defender.faction
    
    #Check supereffective damage
    if move_type!="Neutral":   
        if d_type in type_chart[move_type]["strong"]:
            multiplier = multiplier * 1.5
        elif d_type in type_chart[move_type]["weak"]:
            multiplier = multiplier * 0.66
        else:
            pass

    #Check stab
    if a_type == move_type:
        multiplier = multiplier * 1.3

    return multiplier

def calculate_damage(attack, defense, base_power, momentum, attacker_stance, defender_stance) -> int:
    defense = max(defense, 1)
    atk_mult = {"aggressive": 1.2, "neutral": 1.0, "defensive": 0.8, "braced": 1.0}
    def_mult = {"aggressive": 0.8, "neutral": 1.0, "defensive": 1.2, "braced": 1.0}
    base = (attack / (defense*1.3)) * base_power
    base *= atk_mult.get(attacker_stance, 1.0) / def_mult.get(defender_stance, 1.0)
    base *= 1 + momentum / 100

    
    
    return max(1, int(base * random.uniform(1.2, 1.5)))


def check_utility(ateam, dteam, damage, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    successful = True
    text = ""

# ══════════════════════════════════════════════════════════════════════════════
# Check if move was successful in the first place
# ══════════════════════════════════════════════════════════════════════════════

    if damage!=0:
        if defender.stance == "hidden":
            if attacker.passive == "Hunter's Instinct":
                text += f" {defender.title} {defender.name} was found despite hiding!"
                defender.stance = "neutral"
            elif random.choice([True, False]):
                damage = 0
                successful = False
                text += f" {defender.title} {defender.name} remains hidden!"
                
            else:
                text += f" {defender.title} {defender.name} was exposed!"

        if defender.status_effects["Horn Intercept"]["damage"]!=0:
            if defender.status_effects["Horn Intercept"]["hit"]==False:
                text += f" {defender.name}'s Horn Intercept missed!"
                
            else:
                text += f" {defender.name} intercepted the attack for {damage} rebound damage!"
                damage = 0
                successful = False
                attacker.hp = max(0, attacker.hp-damage)
            defender.status_effects["Horn Intercept"]["damage"]=0
            defender.status_effects["Horn Intercept"]["hit"]=False


        if defender.status_effects["In Air"] and not attacker.status_effects["In Air"]:
            damage = 0
            successful = False
            text += f" {defender.title} {defender.name} is safe in the air!"

        for dino in dteam:
            if dino.status_effects["Iron Wall"]:
                damage = 0
                successful = False
                dino.status_effects["Iron Wall turns"] -= 1
                if dino.status_effects["Iron Wall turns"] == 0:
                    dino.status_effects["Iron Wall"] = False

        if attacker.status_effects["freeze"]["freeze_turns"]>0:
            damage=0
            successful = False
            text += f" {attacker.title} has frostbite and cannot move!"

# ══════════════════════════════════════════════════════════════════════════════
# Other utility
# ══════════════════════════════════════════════════════════════════════════════

    if successful:
        attacker.stance = "neutral"

    if defender.status_effects["Recoil"] != 0 and successful and damage!=0:
        r = int(damage * defender.status_effects["Recoil"])
        attacker.hp -= r
        text += f" {attacker.title} {attacker.name} took {r} recoil!"

    if defender.status_effects["Quilled Alarm"] and random.random()<=0.5:
        attacker.speed = round(attacker.speed * 0.5)
        attacker.stat_mult["speed"] = attacker.stat_mult["speed"]*0.5
        defender.status_effects["Quilled Alarm"]=False
        text += f" {attacker.name}'s speed was lowered!"

        #If quilled alarm activated, check 50% of the time and inflict speed slow to opponent. Deactivate. Only happens once per switch in

    if attacker.status_effects["Quilled Barbs"] and random.random()<=0.5:
        defender.speed = round(defender.speed * 0.5)
        defender.stat_mult["speed"] = defender.stat_mult["speed"]*0.5
        attacker.status_effects["Quilled Barbs"]=False
        text += f" {defender.name}'s speed was lowered!"

        #If quilled barbs activated, check 50% of the time and inflict speed slow to opponent. Deactivate. Only happens once per switch in

    if attacker.passive == "Initiator" and attacker.passive_in_play and attacker.moved_in_order_this_turn == 0:
        damage = round(damage * 1.5)


    

    if (attacker.passive == "Gap-Toothed Grin") and (random.randint(0, 10) <= 3) and (successful):
        defender.status_effects["bleed"]["bleed_dmg"] += 20
        defender.status_effects["bleed"]["bleed_turns"] = 5
        text += f" {defender.name} started bleeding!"

    if (attacker.passive == "Crooked Fangs") and successful:
        cap = int(0.1 * defender.max_hp)
        if defender.status_effects["bleed"]["bleed_dmg"] < cap:
            defender.status_effects["bleed"]["bleed_dmg"] += int(0.01 * defender.max_hp)
            defender.status_effects["bleed"]["bleed_turns"] = 5
            text += f" {defender.name} started bleeding!"

    if (attacker.passive == "Gnasher") and (successful):
        damage = int(damage * 1.3)
        text += f" Gnasher amplified the damage!"

    if (attacker.passive == "Frozen Herald") and attacker.passive_in_play and successful==True and region["weather"] in ["Snowing", "Blizzard"]:
        if (random.random()<=0.3):
            defender.status_effects["freeze"]["freeze_turns"]=1
            text+=f"{defender.name} suffered a heavy frostbite!"

    for dino in dteam:
        if dino.passive == "Hold The Line" and dino != defender and dino.alive and dino.hp - damage > 0 and successful:
            dino.hp -= damage
            text += f" {dino.name} held the line, taking {damage} damage for {defender.name}!"
            damage = 0

    if attacker.passive == "Adaptability" and attacker.passive_in_play and successful:
        damage = int(damage * 1.2)
    if defender.passive == "Adaptability" and defender.passive_in_play and successful:
        damage = int(damage / 1.2)

    if (
        attacker.passive == "Infectious Bite"
        and attacker.passive_in_play
        and not defender.status_effects["infection"]
        and random.randint(0, 100) < 50
        and successful
    ):
        defender.status_effects["infection"] = True
        defender.move1_cooldown *= 2
        defender.move2_cooldown *= 2
        defender.move3_cooldown *= 2
        text += f" {defender.name} was infected! All cooldowns doubled!"

    if attacker.passive == "Heavy Crown" and attacker.passive_in_play and successful:
        damage = int(damage * 1.3)
        r = int(damage * 0.33)
        attacker.hp -= r
        text += f" Heavy Crown boosted damage! {attacker.name} took {r} recoil!"

    

    defender.status_effects["last_dmg"] = damage
    return text, round(damage), region, successful


def _blocked(dino):
    if dino.status_effects["Concussed"]:
        return f"{dino.name} is concussed and can't move!"
    return None


def get_next_alive_dino(dinos, current_slot):
    num_dinos = len(dinos)
    if num_dinos != 3 or current_slot not in [1, 2, 3]:
        return None
    for i in range(1, num_dinos):
        next_slot = ((current_slot - 1 + i) % num_dinos) + 1
        next_dino = next((d for d in dinos if d.slot == next_slot and d.alive), None)
        if next_dino:
            return next_dino
    return None


# ══════════════════════════════════════════════════════════════════════════════
# Move functions  —  signature: (ateam, dteam, region) -> (text, region)
# Order inside every damaging move:
#   1. _blocked check
#   2. calculate_damage
#   3. check_utility  (returns early if not successful)
#   4. attack_hits accuracy check
#   5. deal damage + return
# ══════════════════════════════════════════════════════════════════════════════

def strike(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Neutral") * calculate_damage(max(attacker.attack.values()), max(defender.defense.values()), 40, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 1.0):
        attacker.stance = "neutral"; return "Strike missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
    return f"Strike did {dmg} damage!{text}", region, True

def tail_flick(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    
    move_type = "Disruptor"
    dmg = type_advantage(attacker, defender, move_type) * calculate_damage(attacker.attack["tail"], defender.defense["head"], 40, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 1.0):
        attacker.stance = "neutral"; return "Tail Flick missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

    #Effectivity test
    
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"

    return f"Tail Flick did {dmg} damage!{text}", region, True

def distracting_charge(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    move_type = "Disruptor"
    dmg = type_advantage(attacker, defender, "Disruptor") * calculate_damage(attacker.attack["head"], defender.defense["body"], 30, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.9):
        attacker.stance = "neutral"; return "Distracting Charge missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

    #Effectivity test
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"

    return f"Distracting Charge hit for {dmg} damage!{text}", region, True

def camouflage(ateam, dteam, region):
    """Status — boosts evasion and hides attacker."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    if attacker.stat_mult["evasion"] * 1.2 > 5.0:
        return "Nothing happened!", region, False
    attacker.evasion *= 1.2; attacker.stat_mult["evasion"] *= 1.2
    attacker.stance = "hidden"
    return f"{attacker.title} {attacker.name} camouflaged itself!{text}", region, True

def raking_claws(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Ravager") * calculate_damage(attacker.attack["body"], defender.defense["body"], 90, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.75):
        attacker.stance = "neutral"; return "Raking Claws missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

    #Effectivity test
    move_type = "Ravager"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"

    if (attacker.passive == 'Tough Claws' and attacker.passive_in_play):
        dmg = round(dmg*1.3)
        defender.status_effects["last_dmg"] = dmg
        
    return f"Raking Claws hit for {dmg} damage!{text}", region, True

def feather_sprout(ateam, dteam, region):
    """Status — heals"""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    heal = int(attacker.max_hp * 0.2)
    attacker.hp = min(attacker.hp + heal, attacker.max_hp)
    return f"{attacker.title} {attacker.name} ruffled feathers! Healed {heal} HP!{text}", region, True

def pounce(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Scavenger") * calculate_damage(attacker.attack["body"], defender.defense["body"], 60, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.70):
        attacker.stance = "neutral"; return f"{attacker.title} {attacker.name} pounced but missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

    #Effectivity test
    move_type = "Scavenger"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"

    return f"{attacker.title} {attacker.name} pounced for {dmg} damage!{text}", region, True

def shield_slam(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Bastion") * calculate_damage(attacker.attack["head"], defender.defense["head"], 50, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.7):
        attacker.stance = "neutral"; return f"{attacker.name} slammed but missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
    #Effectivity test
    move_type = "Bastion"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Shield Slam hit for {dmg} damage!{text}", region, True

def brace(ateam, dteam, region):
    """Status — sets braced stance."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    attacker.stance = "braced"
    attacker.stance = "neutral"
    return f"{attacker.title} {attacker.name} braced itself!{text}", region, True

def lethal_swipe(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Sentinel") * calculate_damage(attacker.attack["tail"], defender.defense["body"], 120, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.4):
        attacker.stance = "neutral"; return f"{attacker.name} attempted Lethal Swipe but missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
        #Effectivity test
    move_type = "Sentinel"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Lethal Swipe hit for {dmg} massive damage!{text}", region, True

def amphibian_lunge(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Revenant") * calculate_damage(attacker.attack["head"], defender.defense["body"], 75, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.85):
        return f"{attacker.name} lunged but missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
        #Effectivity test
    move_type = "Revenant"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{attacker.name} lunged for {dmg} damage!{text}", region, True

def scale_lock(ateam, dteam, region):
    """Status — boosts body defense."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    if attacker.stat_mult["body_defense"] * 1.4 <= 5.0:
        attacker.defense["body"] = int(attacker.defense["body"] * 1.4)
        attacker.stat_mult["body_defense"] *= 1.4
    attacker.stance = "braced"
    return f"{attacker.name} tightened its scaly hide!{text}", region, True

def clamping_crush(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Ravager") * calculate_damage(attacker.attack["head"], defender.defense["head"], 90, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.75):
        return f"{attacker.name}'s jaws snapped on empty air.", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

        #Effectivity test
    move_type = "Ravager"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Clamping Crush dealt {dmg} damage!{text}", region, True

def murky_retreat(ateam, dteam, region):
    """Status — hides attacker."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    attacker.stance = "hidden"
    return f"{attacker.name} retreats into the shadows!{text}", region, True

def death_roll(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Apex") * calculate_damage(attacker.attack["body"], defender.defense["body"], 110, attacker.momentum, attacker.stance, defender.stance)
    recoil = int(0.15 * dmg); attacker.hp -= recoil
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.7):
        return f"{attacker.name} tried to death roll but missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

        #Effectivity test
    move_type = "Apex"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Death Roll dealt {dmg} damage! {attacker.name} took {recoil} recoil.{text}", region, True

def slow_bite(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Titan") * calculate_damage(attacker.attack["head"], defender.defense["head"], 80, 2, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.7):
        return f"{defender.name} escaped due to sheer speed!", region, False
    defender.hp -= dmg

        #Effectivity test
    move_type = "Titan"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{attacker.title} {attacker.name} bit for {dmg} damage!{text}", region, True

def stomp(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Sentinel") * calculate_damage(attacker.attack["body"], int((defender.defense["body"]+defender.defense["head"]+defender.defense["tail"])/3), 60, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 1.0):
        return f"{defender.name} evaded the stomp!", region, False
    defender.hp -= dmg

        #Effectivity test
    move_type = "Sentinel"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{attacker.title} {attacker.name} stomped for {dmg} damage!{text}", region, True

def heavy_stomp(ateam, dteam, region):
    """Two-turn move — charges this turn, delivers damage next turn."""
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Titan") * calculate_damage(attacker.attack["body"], int((defender.defense["body"]+defender.defense["head"]+defender.defense["tail"])/3), 95, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.8):
        return f"{defender.name} evaded!", region, False
    defender.status_effects["2-turn"]["outgoing_attack"] = dmg
    defender.status_effects["2-turn"]["attack_text"] = f"{attacker.name} stomped down on {defender.title} {defender.name} for {dmg} damage!"
    defender.status_effects["2-turn"]["hit_next_turn"] = True
        #Effectivity test
    move_type = "Titan"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{attacker.name} reared up on its hind legs!{text}", region, True

def take_off(ateam, dteam, region):
    """Status — makes attacker airborne for 2 turns."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    attacker.status_effects["In Air"] = True
    attacker.status_effects["In Air turns"] = 2
    return f"{attacker.title} {attacker.name} takes off into the air!{text}", region, True

def beak_barrage(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    hits = random.randint(1, 4)
    dmg = type_advantage(attacker, defender, "Ravager") * calculate_damage(attacker.attack["head"], defender.defense["head"], 15, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.65):
        return "Beak Barrage missed!", region, False
    total = dmg * hits; defender.hp -= total; attacker.stance = "aggressive"

        #Effectivity test
    move_type = "Ravager"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
     
    return f"Beak Barrage hit {hits}x for {total} total damage!{text}", region, True

def diving_crash(ateam, dteam, region):
    """Requires attacker to be In Air."""
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    if not attacker.status_effects["In Air"]:
        return "Diving Crash failed — not airborne!", region, False
    attacker.status_effects["In Air"]=False
    attacker.status_effects["In Air turns"]=0
    dmg = type_advantage(attacker, defender, "Vanguard") * calculate_damage(attacker.attack["head"], defender.defense["head"], 90, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 1.0):
         
        attacker.stance = "neutral"; return f"{attacker.title} {attacker.name} crashed but missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

        #Effectivity test
    move_type = "Vanguard"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"

    return f"{attacker.name} crashed down for {dmg} damage!{text}", region, True

def tail_whip(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Titan") * calculate_damage(attacker.attack["tail"], defender.defense["head"], 97, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.75):
        return f"{defender.name} evaded Tail Whip!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

        #Effectivity test
    move_type = "Titan"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Tail Whip dealt {dmg} damage!{text}", region, True

def bite(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Neutral") * calculate_damage(attacker.attack["head"], random.choice([defender.defense["head"], defender.defense["body"], defender.defense["tail"]]), 55, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.95):
        return f"{defender.name} evaded the bite!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
    return f"{attacker.name} bit for {dmg} damage!{text}", region, True

def hatchet_bite(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Ravager") * calculate_damage(attacker.attack["head"], defender.defense["head"], 60, attacker.momentum, attacker.stance, defender.stance)
    recoil = int(0.25 * dmg); attacker.hp -= recoil
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.70):
        return "Hatchet Bite snapped on empty air.", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

        #Effectivity test
    move_type = "Ravager"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
     
    return f"Hatchet Bite dealt {dmg} damage! {attacker.name} took {recoil} recoil.{text}", region, True

def bloodlust(ateam, dteam, region):
    """Status — boosts all attacks."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    attacker.attack["head"] += 35
    attacker.attack["tail"] += 25
    attacker.attack["body"] += 20
    attacker.stance = "aggressive"
    return f"{attacker.name} entered a bloodlust! Attacks rose!{text}", region, True

def heavy_bite(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Vanguard") * calculate_damage(attacker.attack["head"], random.choice([defender.defense["head"], defender.defense["body"], defender.defense["tail"]]), 75, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.85):
        return f"{defender.name} evaded the heavy bite!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

        #Effectivity test
    move_type = "Vanguard"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{attacker.name} heavy bit for {dmg} damage!{text}", region, True

def claw_attack(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Neutral") * calculate_damage(attacker.attack["body"], defender.defense["body"], 60, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.70):
        return f"{defender.name} evaded the claw attack!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
    if (attacker.passive == 'Tough Claws' and attacker.passive_in_play):
        dmg = round(dmg*1.3)
        defender.status_effects["last_dmg"] = dmg

    return f"{attacker.name} clawed for {dmg} damage!{text}", region, True

def gore_drive(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Revenant") * calculate_damage(int((attacker.attack["head"]+attacker.attack["body"])/2), random.choice([defender.defense["head"], defender.defense["body"], defender.defense["tail"]]), 100, attacker.momentum * 2, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.80):
        return f"{defender.name} evaded the gore drive!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

        #Effectivity test
    move_type = "Revenant"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Gore Drive hit for {dmg} damage!{text}", region, True

def roll_out(ateam, dteam, region):
    """Status — concusses defender and auto-advances to next alive ally."""
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return "Roll Out failed!", region, False
    defender.status_effects["Concussed"] = True
    defender.status_effects["Concussion turns"] = 2
    result = f"{attacker.name} rolled out! {defender.title} {defender.name} was concussed for one turn!"
    newdino = get_next_alive_dino(ateam, attacker.slot)
    if newdino:
        attacker.active = False; newdino.active = True
        result += f" {newdino.name} takes its place!"
    return result + text, region, True

def extended_lethal_swipe(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Sentinel") * calculate_damage(attacker.attack["tail"], defender.defense["body"], 120, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.4):
        attacker.stance = "neutral"; return f"{attacker.name} attempted Extended Lethal Swipe but missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
        #Effectivity test
    move_type = "Sentinel"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Extended Lethal Swipe hit for {dmg} damage!{text}", region, True

def quickstep(ateam, dteam, region):
    """Status — boosts evasion for 2 turns."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    attacker.status_effects["teva"] = True
    attacker.status_effects["tevaturns"] = 2
    attacker.status_effects["tevamult"] = 2
    attacker.evasion *= 2
    return f"{attacker.name} quick-stepped backwards and raised evasion!{text}", region, True

def distracting_screech(ateam, dteam, region):
    """Status — reduces defender focus."""
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    if defender.passive == "Unshakeable" or defender.stat_mult["focus"] * 0.5 < 0.2:
        return f"Distracting Screech had no effect!{text}", region, False
    defender.focus = int(min(10, defender.focus * 0.5))
    defender.stat_mult["focus"] *= 0.5
    attacker.stance = "neutral"
    return f"{defender.title} {defender.name} was thrown off-focus!{text}", region, True

def rejuvenate(ateam, dteam, region):
    """Status — heals 33% max HP."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    heal = int(attacker.max_hp * 0.33)
    attacker.hp = min(attacker.hp + heal, attacker.max_hp)
    attacker.stance = "defensive"
    return f"{attacker.title} {attacker.name} healed {heal} HP!{text}", region, True

def skirmishing_strike(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Scavenger") * calculate_damage(attacker.attack["head"], defender.defense["head"], 50, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.95):
        return f"{defender.name} evaded the skirmishing strike!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
        #Effectivity test
    move_type = "Scavenger"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{attacker.name} struck for {dmg} damage and fell back!{text}", region, True

def featherstep(ateam, dteam, region):
    """Status — boosts evasion for 2 turns."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    attacker.status_effects["teva"] = True
    attacker.status_effects["tevaturns"] = 2
    attacker.status_effects["tevamult"] = 2
    attacker.evasion *= 2
    return f"{attacker.name} raised evasion!{text}", region, True


def tendon_shredder(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Scavenger") * calculate_damage(attacker.attack["head"], defender.defense["body"], 35, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.90):
        return f"{defender.name} evaded the tendon shredder!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
        #Effectivity test
    move_type = "Scavenger"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{attacker.name} shredded for {dmg} damage!{text}", region, True

def ripping_bite(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Scavenger") * calculate_damage(attacker.attack["head"], defender.defense["tail"], 55, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.70):
        return "Ripping Bite missed!", region, False
    defender.hp -= dmg; attacker.stance = "aggressive"

        #Effectivity test
    move_type = "Scavenger"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Ripping Bite dealt {dmg} damage!{text}", region, True

def crested_menace(ateam, dteam, region):
    """Status — reduces all of defender's attack stats by 20%."""
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    if defender.passive == "Unshakeable":
        return f"{defender.title} {defender.name} shrugged off the attack debuff!{text}", region, False
    reduced = False
    for part in ["head", "body", "tail"]:
        key = f"{part}_attack"
        if defender.stat_mult[key] * 0.8 > 0.2:
            defender.attack[part] = int(max(10, defender.attack[part] * 0.8))
            defender.stat_mult[key] *= 0.8
            reduced = True
    attacker.stance = "neutral"
    if not reduced:
        return f"Crested Menace had no effect!{text}", region, False
    return f"{defender.title} {defender.name}'s attack stats were reduced to 80%!{text}", region, True

def neck_slam(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Bastion") * calculate_damage(attacker.attack["head"], random.choice([defender.defense["head"], defender.defense["body"]]), 90, attacker.momentum, attacker.stance, defender.stance)
    recoil = int(dmg / 4); attacker.hp -= recoil
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.95):
        return f"{defender.name} evaded the neck slam!", region, False
    defender.hp -= dmg
        #Effectivity test
    move_type = "Bastion"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{attacker.name} neck slammed for {dmg} damage! {attacker.name} took {recoil} recoil!{text}", region, True

def leaf_munch(ateam, dteam, region):
    """Status — heals in Grasslands or Forest only."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    if region["name"] in ("Grasslands", "Forest"):
        heal = int(attacker.max_hp / 4)
        attacker.hp = min(attacker.max_hp, attacker.hp + heal)
        return f"{attacker.name} browsed the treetops and healed {heal} HP!{text}", region, True
    return f"{attacker.name} found no leaves to munch...{text}", region, False

def neck_sweep(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Titan") * calculate_damage(attacker.attack["head"], defender.defense["body"], 90, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.85):
        attacker.stance = "neutral"; return "Neck Sweep missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

        #Effectivity test
    move_type = "Titan"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Neck Sweep did {dmg} damage!{text}", region, True

def terabite(ateam, dteam, region):
    """Stacking bite — concussion risk on consecutive uses."""
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    attacker.status_effects["terabite"] += 1
    attacker.status_effects["terabite_this_turn"] = True
    conc_text = ""
    if attacker.status_effects["terabite"] == 2 and random.choice([True, False]):
        conc = random.randint(1, 3)
        attacker.status_effects["terabite"] = 0
        attacker.status_effects["Concussed"] = True
        attacker.status_effects["Concussion turns"] = conc
        conc_text = f" {attacker.name} was concussed for {conc} turns from overuse!"
    elif attacker.status_effects["terabite"] >= 3:
        conc = random.randint(1, 3)
        attacker.status_effects["terabite"] = 0
        attacker.status_effects["Concussed"] = True
        attacker.status_effects["Concussion turns"] = conc
        conc_text = f" {attacker.name} was concussed for {conc} turns from overuse!"
    dmg = type_advantage(attacker, defender, "Vanguard") * calculate_damage(attacker.attack["head"], random.choice([defender.defense["head"], defender.defense["body"]]), 120, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text + conc_text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.98):
        return f"{defender.name} avoided the Tera-Bite!{conc_text}", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

        #Effectivity test
    move_type = "Vanguard"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Tera-Bite hit for {dmg} damage!{text}{conc_text}", region, True

def emperors_charge(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Apex") * calculate_damage(attacker.attack["head"], defender.defense["body"], 130, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.60):
        recoil = int(dmg / 2); attacker.hp -= recoil
        return f"{defender.name} evaded Emperor's Charge! {attacker.name} crashed for {recoil} damage!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

        #Effectivity test
    move_type = "Apex"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Emperor's Charge dealt {dmg} damage!{text}", region, True

def hidebuster(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    busted = random.choice([1, 2, 3])
    dmg = type_advantage(attacker, defender, "Scavenger") * calculate_damage(attacker.attack["head"], random.choice([defender.defense["body"], defender.defense["tail"]]) / busted, 84, 0, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.99):
        return f"{defender.name} evaded the Hidebuster!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
    prefix = f"{attacker.name} busted through {defender.name}'s thick hide! " if busted != 1 else ""
        #Effectivity test
    move_type = "Scavenger"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{prefix}{defender.title} {defender.name} took {dmg} damage!{text}", region, True

def earth_anchor(ateam, dteam, region):
    """Status — toggles a heal-over-time anchor that prevents repositioning."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    if not attacker.status_effects["Anchor"]:
        attacker.status_effects["Anchor"] = True
        attacker.status_effects["heal"]["heal_dmg"] = 15
        attacker.status_effects["heal"]["heal_turns"] = 15
        return f"{attacker.name} anchored down to heal!{text}", region, True
    else:
        attacker.status_effects["Anchor"] = False
        attacker.status_effects["heal"]["heal_dmg"] = 0
        attacker.status_effects["heal"]["heal_turns"] = 0
        return f"{attacker.name} got up to fight!{text}", region, True

def hook_fanged_jab(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Apex") * calculate_damage(attacker.attack["head"], int(defender.defense["head"] * 0.6), 50, attacker.momentum, attacker.stance, defender.stance)
    crit = random.random() < 0.20
    if crit: dmg = int(dmg * 1.75)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.95):
        return "Hook-Fanged Jab missed!", region, False
    defender.hp -= dmg; attacker.momentum += 1; attacker.stance = "neutral"
        #Effectivity test
    move_type = "Apex"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Hook-Fanged Jab pierced for {dmg} damage!{' Critical hit!' if crit else ''}{text}", region, True

def dart_and_dash(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Revenant") * calculate_damage(attacker.attack["tail"], defender.defense["body"], 40, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.9):
        return "Dart-and-Dash missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
        #Effectivity test
    move_type = "Revenant"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Dart-and-Dash nicked {defender.title} {defender.name} for {dmg} damage!{text}", region, True

def sickly_snap(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Scavenger") * calculate_damage(attacker.attack["head"], defender.defense["head"], 70, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.85):
        return "Sickly Snap missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

        #Effectivity test
    move_type = "Scavenger"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Sickly Snap did {dmg} damage!{text}", region, True

def counter(ateam, dteam, region):
    """Reflects the last damage taken back at the defender."""
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    if not attacker.status_effects["last_dmg"]:
        return f"{attacker.name} could not counter!", region, False
    dmg = attacker.status_effects["last_dmg"]
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.95):
        return f"{attacker.name} could not counter!", region, False
    defender.hp -= dmg
    return f"{attacker.name} countered for {dmg} damage!{text}", region, True

def thumb_of_death(ateam, dteam, region):
    """Instakill — only works if defender is concussed."""
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    if not defender.status_effects["Concussed"]:
        return f"{attacker.name} could not find the time to strike!", region, False
    dmg = defender.hp
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return f"Thumb of Death was blocked!{text}", region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.7):
        return "Thumb of Death missed the throat!", region, False
    defender.hp = 0
    return f"{attacker.name} plunged its thumb spike into the throat — instant death!{text}", region, True

def tail_slam(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Sentinel") * calculate_damage(attacker.attack["tail"], defender.defense["body"], 75, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 1):
        return f"{defender.name} evaded Tail Slam!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
    if random.random()<=0.5:
        defender.status_effects["Concussed"]=True
        defender.status_effects["Concussion turns"]+=random.choice([1, 2])
        text += f" {defender.name} was concussed!"

    #Effectivity test
    move_type = "Sentinel"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Tail Slam dealt {dmg} damage!{text}", region, True

def claw_swipe(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Ravager") * calculate_damage(attacker.attack["body"], defender.defense["body"], 70, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.90):
        return "Claw Swipe missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

    #Effectivity test
    move_type = "Ravager"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"

    if (attacker.passive == 'Tough Claws' and attacker.passive_in_play):
        dmg = round(dmg*1.3)
        defender.status_effects["last_dmg"] = dmg

    return f"Claw Swipe dealt {dmg} damage!{text}", region, True

def current_ambush(ateam, dteam, region):
    """Status — hides attacker and grants priority next turn."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    attacker.stance = "hidden"
    attacker.status_effects["priority"] = 1
    attacker.status_effects["priority_turns"] = 1
    return f"{attacker.name} is getting ready to ambush!{text}", region, True

def soar(ateam, dteam, region):
    """Status — makes attacker airborne for 6 turns."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    attacker.status_effects["In Air"] = True
    attacker.status_effects["In Air turns"] = 6
    return f"{attacker.title} {attacker.name} takes off into the air!{text}", region, True

def wing_shear(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Disruptor") * calculate_damage(attacker.attack["body"], defender.defense["tail"], 40, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.99):
        return "Wing Shear missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

    #Effectivity test
    move_type = "Disruptor"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
        
    return f"Wing Shear hit for {dmg} damage!{text}", region, True

def harpoon_beak(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Scavenger") * calculate_damage(attacker.attack["head"], defender.defense["tail"], 90, attacker.momentum, attacker.stance, defender.stance)
    crit = attacker.status_effects["In Air"] and random.random() <= 0.5
    if crit: dmg *= 1.75
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 1.0):
        attacker.status_effects["In Air"] = False
        attacker.status_effects["In Air turns"] = 0
        return f"Harpoon Beak missed!", region, False
    defender.hp -= dmg
    attacker.stance = "aggressive"
    attacker.status_effects["In Air"] = False
    attacker.status_effects["In Air turns"] = 0
    #Effectivity test
    move_type = "Scavenger"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Harpoon Beak hit for {dmg} damage!{' Critical hit!' if crit else ''}{text}", region, True

def tracker(ateam, dteam, region):
    """Status — guarantees next attack hits."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    attacker.status_effects["Locked On"] = True
    return f"{attacker.name} tracked its target — next hit confirmed!{text}", region, True

def bone_crushing_bite(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Apex") * calculate_damage(attacker.attack["head"], defender.defense["body"], 90, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.85):
        return "Bone Crushing Bite missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
    #Effectivity test
    move_type = "Apex"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"Bone Crushing Bite dealt {dmg} damage!{text}", region, True

def deadly_ambush(ateam, dteam, region):
    """Instakill with 30% base accuracy."""
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = defender.hp
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return f"Deadly Ambush was blocked!{text}", region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.3):
        return f"{attacker.name}'s jaws clamp on thin air! {defender.name} lives!", region, False
    defender.hp = 0
    return f"{attacker.name} ambushes {defender.name} — instant kill!{text}", region, True

def tuck_in(ateam, dteam, region):
    """Status — conserves body temperature (thermoregulation)."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    attacker.status_effects["Thermoregulation_warmth"] = max(1, attacker.status_effects["Thermoregulation_warmth"] + 0.2)
    return f"{attacker.title} {attacker.name} tucked its feet in, conserving body temperature!{text}", region, True

def horn_intercept(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Bastion") * calculate_damage(attacker.attack["head"], defender.defense["body"], 90, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    attacker.status_effects["Horn Intercept"]["damage"]=dmg
    attacker.status_effects["Horn Intercept"]["hit"]=attack_hits(attacker, defender, False, 1.0)
    return f"{attacker.name} used Horn Intercept! {text}", region, True

def iron_wall(ateam, dteam, region):
    """Status — blocks all damage for 3 turns if a herd ally is present."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    herd_ally = any(d != attacker and d.name == attacker.name and d.alive for d in ateam)
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    if herd_ally:
        attacker.status_effects["Iron Wall"] = True
        attacker.status_effects["Iron Wall turns"] = 2
        return f"{attacker.title} {attacker.name} formed a wall with its herd — impenetrable for 2 turns!{text}", region, True
    return f"Iron Wall failed — no herd ally present!{text}", region, False

def nibble(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Disruptor") * calculate_damage(attacker.attack["head"], defender.defense["head"], 40, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.75):
        return "Nibble missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

    #Effectivity test
    move_type = "Disruptor"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
        
    return f"Nibble dealt {dmg} damage!{text}", region, True

def charge(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Bastion") * calculate_damage(attacker.attack["head"], defender.defense["body"], 80, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.80):
        return f"{defender.name} evaded the charge!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
    #Effectivity test
    move_type = "Bastion"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{attacker.title} {attacker.name} charged for {dmg} damage!{text}", region, True

def flooded_abundance(ateam, dteam, region):
    """Status — heals the next alive ally by 250 HP."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    alive_allies = [d for d in ateam if d.alive]
    i = alive_allies.index(attacker)
    ally = alive_allies[(i + 1) % len(alive_allies)]
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    if ally.hp == ally.max_hp:
        return f"{ally.name} is already at full HP!{text}", region, False
    ally.hp = min(ally.max_hp, ally.hp + 250)
    return f"{attacker.name} healed {ally.name} for 250 HP!{text}", region, True

def winterfall(ateam, dteam, region):
    """Status — Changes weather to snow."""
    attacker = next(d for d in ateam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    
    text, _, region, successful = check_utility(ateam, dteam, 0, region)
    if not successful: return text, region, False
    if region["name"]=="Yixian Forests" and region["weather"]=="Blizzard":
        return f"{attacker.name} did not sense a change in weather...", region, False
    region["weather"]="Snowing"
    
    return f"It started snowing!", region, True

def incision(ateam, dteam, region):
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Bastion") * calculate_damage(attacker.attack["head"], defender.defense["tail"], 45, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.95):
        return f"{defender.name} evaded the attack!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"
    #Effectivity test
    move_type = "Bastion"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"

    #Bleed chance
    if random.random()<=0.3:
        defender.status_effects["bleed"]["bleed_dmg"] = 12
        defender.status_effects["bleed"]["bleed_turns"] = 6
        text += f" {defender.name} started bleeding!"

    return f"{attacker.title} {attacker.name} bit for {dmg} damage!{text}", region, True



# ══════════════════════════════════════════════════════════════════════════════
# Switch-after moves
# ══════════════════════════════════════════════════════════════════════════════

def retreating_bite(ateam, dteam, region):
    """Deals damage then retreats — player picks which dino to send in next."""
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Disruptor") * calculate_damage(attacker.attack["head"], defender.defense["body"], 55, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 0.90):
        attacker.stance = "neutral"; return f"{attacker.name} tried to retreat-bite but missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

    #Effectivity test
    move_type = "Disruptor"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{attacker.name} bit for {dmg} damage and retreated!{text}", region, True

def lunge_out(ateam, dteam, region):
    """High-power lunge that forces the user to switch out."""
    attacker = next(d for d in ateam if d.active)
    defender = next(d for d in dteam if d.active)
    if (b := _blocked(attacker)): return b, region, False
    dmg = type_advantage(attacker, defender, "Scavenger") * calculate_damage(attacker.attack["head"], defender.defense["head"], 85, attacker.momentum, attacker.stance, defender.stance)
    text, dmg, region, successful = check_utility(ateam, dteam, dmg, region)
    if not successful: return text, region, False
    if not attack_hits(attacker, defender, attacker.status_effects["Locked On"], 1):
        attacker.stance = "neutral"; return f"{attacker.name} lunged out but missed!", region, False
    defender.hp -= dmg; attacker.stance = "neutral"

    #Effectivity test
    move_type = "Scavenger"
    if (defender.faction in type_chart[move_type]["strong"]):
        text += " **It was super effective!**"
    elif (defender.faction in type_chart[move_type]["weak"]):
        text += " **It was ineffective!**"
    return f"{attacker.name} lunged for {dmg} damage and burst back!{text}", region, True


# Names in this set trigger a post-move switch prompt in the battle loop.
SWITCH_AFTER_MOVES = {
    "Retreating Bite",
    "Lunge Out",
}

# ══════════════════════════════════════════════════════════════════════════════
# Move registry
# ══════════════════════════════════════════════════════════════════════════════

moves = {
    "Strike":                 strike,
    "Tail Flick":             tail_flick,
    "Distracting Charge":     distracting_charge,
    "Camouflage":             camouflage,
    "Raking Claws":           raking_claws,
    "Feather Sprout":         feather_sprout,
    "Pounce":                 pounce,
    "Shield Slam":            shield_slam,
    "Brace":                  brace,
    "Lethal Swipe":           lethal_swipe,
    "Amphibian Lunge":        amphibian_lunge,
    "Scale Lock":             scale_lock,
    "Clamping Crush":         clamping_crush,
    "Murky Retreat":          murky_retreat,
    "Death Roll":             death_roll,
    "Slow Bite":              slow_bite,
    "Stomp":                  stomp,
    "Heavy Stomp":            heavy_stomp,
    "Take-Off":               take_off,
    "Beak Barrage":           beak_barrage,
    "Diving Crash":           diving_crash,
    "Tail Whip":              tail_whip,
    "Bite":                   bite,
    "Hatchet Bite":           hatchet_bite,
    "Bloodlust":              bloodlust,
    "Heavy Bite":             heavy_bite,
    "Claw Attack":            claw_attack,
    "Gore Drive":             gore_drive,
    "Roll Out":               roll_out,
    "Extended Lethal Swipe":  extended_lethal_swipe,
    "Quickstep":              quickstep,
    "Distracting Screech":    distracting_screech,
    "Rejuvenate":             rejuvenate,
    "Skirmishing Strike":     skirmishing_strike,  
    "Featherstep":            featherstep,
    "Tendon Shredder":        tendon_shredder,
    "Ripping Bite":           ripping_bite,
    "Crested Menace":         crested_menace,
    "Neck Slam":              neck_slam,
    "Leaf Munch":             leaf_munch,
    "Neck Sweep":             neck_sweep,
    "Tera-Bite":              terabite,
    "Emperor's Charge":       emperors_charge,
    "Hidebuster":             hidebuster,
    "Earth Anchor":           earth_anchor,
    "Hooked Fang Jab":        hook_fanged_jab,
    "Dart-and-Dash":          dart_and_dash,
    "Sickly Snap":            sickly_snap,
    "Counter":                counter,
    "Thumb of Death":         thumb_of_death,
    "Tail Slam":              tail_slam,
    "Claw Swipe":             claw_swipe,
    "Current Ambush":         current_ambush,
    "Soar":                   soar,
    "Wing Shear":             wing_shear,
    "Harpoon Beak":           harpoon_beak,
    "Tracker":                tracker,
    "Bone Crushing Bite":     bone_crushing_bite,
    "Deadly Ambush":          deadly_ambush,
    "Tuck In":                tuck_in,
    "Horn Intercept":         horn_intercept,
    "Iron Wall":              iron_wall,
    "Nibble":                 nibble,
    "Charge":                 charge,
    "Flooded Abundance":      flooded_abundance,
    "Retreating Bite":        retreating_bite,
    "Lunge Out":              lunge_out,
    "Winterfall":             winterfall,
    "Incision":               incision,
}


# Names in this set trigger a post-move switch prompt in the battle loop.
SWITCH_AFTER_MOVES = {
    "Retreating Bite",
    "Lunge Out",
}