# battlestats.py
# Dinosaur class and all stat calculation functions.
# Removed: mobility, relative_position references.

import random

# ── Stat scaling formulas ─────────────────────────────────────────────────────

def calculate_attack(base_attack, level, momentum):
    level_bonus = base_attack * (level * 0.05)
    momentum_bonus = base_attack * (0.1 * momentum)
    return round(base_attack + level_bonus + momentum_bonus)

def calculate_defense(base_defense, level, momentum):
    level_bonus = base_defense * (level * 0.04)
    momentum_penalty = base_defense * (0.05 * momentum)
    return round(base_defense + level_bonus - momentum_penalty)

def calculate_speed(base_speed, level, momentum):
    return round(base_speed + (level * 0.2) + (momentum * 0.3))

def calculate_health(base_health, level):
    return round(base_health + (level * 2.5))

def calculate_focus(base_focus, level):
    return round(base_focus + (level * 0.5))






# ── Dinosaur class ────────────────────────────────────────────────────────────

class Dinosaur:
    def __init__(
        self, name, level, faction,
        base_hp, base_speed, base_focus, 
        base_attack_head, base_attack_body, base_attack_tail,
        base_defense_head, base_defense_body, base_defense_tail,
        title, move1, move2, move3,
        move1_cooldown, move2_cooldown, move3_cooldown,
        move1_priority, move2_priority, move3_priority,  # NEW: priority per move
        move1_faction, move2_faction, move3_faction,
        move1_info, move2_info, move3_info,
        user_id, passive, passive_info, imgurl,
        gr1=None, gr2=None, gr3=None
    ):
        self.name = name
        self.level = level
        self.title = title
        self.user_id = user_id
        self.passive = passive
        self.passive_desc = passive_info
        self.imgurl = imgurl
        self.faction = faction

        # ── Current HP / max HP ───────────────────────────────────────────────
        self.hp = self.max_hp = base_hp

        # ── Stats ─────────────────────────────────────────────────────────────
        self.speed       = base_speed
        self.focus       = base_focus

        # Attack and defense split into hit zones
        self.attack  = {"head": base_attack_head,  "body": base_attack_body,  "tail": base_attack_tail}
        self.defense = {"head": base_defense_head, "body": base_defense_body, "tail": base_defense_tail}

        # Tracks how much each stat has been multiplied (for capping and resetting)
        self.stat_mult = {
            "speed": 1.0, "focus": 1.0, 
            "evasion": 1.0,
            "head_attack": 1.0, "body_attack": 1.0, "tail_attack": 1.0,
            "head_defense": 1.0, "body_defense": 1.0, "tail_defense": 1.0,
        }

        # ── Moves ─────────────────────────────────────────────────────────────
        self.move1 = move1
        self.move2 = move2
        self.move3 = move3

        self.move1_cooldown = move1_cooldown
        self.move2_cooldown = move2_cooldown
        self.move3_cooldown = move3_cooldown

        self.move1_faction = move1_faction
        self.move2_faction = move2_faction
        self.move3_faction = move3_faction

        self.move1_info = move1_info
        self.move2_info = move2_info
        self.move3_info = move3_info

        self.move1_current_cooldown = 0
        self.move2_current_cooldown = 0
        self.move3_current_cooldown = 0

        # Priority values fetched from DB (0 = normal, higher = goes first)
        self.move1_priority = move1_priority
        self.move2_priority = move2_priority
        self.move3_priority = move3_priority

        self.last_move = None

        # ── Battle flags ──────────────────────────────────────────────────────
        self.momentum         = 0
        self.evasion          = 1
        self.stance           = "neutral"
        self.alive            = True
        self.active           = False
        self.passive_in_play  = False

        # ── Growth boosts (gr1/gr2/gr3 are stat keys like "hattk", "hp", etc.) ─
        self.gr1 = gr1
        self.gr2 = gr2
        self.gr3 = gr3

        self.moved_in_order_this_turn = 0 #Which order the dino moves in battle

        # ── Status effects dict ───────────────────────────────────────────────
        # Groups related fields together for clarity.
        self.status_effects = {
            # Damage-over-time
            "bleed":  {"bleed_dmg": 0,  "bleed_turns": 0},
            "heal":   {"heal_dmg":  0,  "heal_turns":  0},
            "freeze": {"freeze_turns": 0},
            "burn": False,

            # Recoil: fraction of incoming damage reflected back to attacker
            "Recoil": 0,

            # Anchor: prevents movement (kept for non-range moves that reference it)
            "Anchor": False,

            # Two-turn moves: stores pending outgoing damage
            "2-turn": {"outgoing_attack": 0, "attack_text": "", "hit_next_turn": False},

            # In Air: makes dino untargetable for N turns
            "In Air":        False,
            "In Air turns":  0,

            # Concussion: skips the dino's action for N turns
            "Concussed":          False,
            "Concussion turns":   0,

            # Temporary evasion boost
            "teva":      False,
            "tevaturns": 0,
            "tevamult":  1,

            # Infection: doubles all move cooldowns
            "infection": False,

            # Terabite counter (species-specific mechanic)
            "terabite":           0,
            "terabite_this_turn": False,

            # Tracks damage dealt last hit (used by some passives)
            "last_dmg": 0,

            # Hidden stance (camouflage)
            "hidden": False,

            # Locked On: next attack always hits
            "Locked On": False,

            # Thermoregulation: reduces cold weather damage
            "Thermoregulation_warmth": 0,
            "Thermoregulation_cold":   0,

            # Iron Wall: blocks all incoming damage for N turns
            "Iron Wall":       False,
            "Iron Wall turns": 0,

            # Horn Intercept : cancel attack if active
            "Horn Intercept": {"damage" : 0, "hit" : False},

            #Form
            "Form": None,

            # Quilled Alarm
            "Quilled Alarm": False,
            "Quilled Barbs": False
        }

        # Apply growth stat boosts
        self._apply_growth_boosts(gr1, gr2, gr3)

        # Store originals so reset_stats() can restore them
        self.base_stats  = {"speed": self.speed, "focus": self.focus,
                             }
        self.base_attack = {k: v for k, v in self.attack.items()}
        self.base_defense= {k: v for k, v in self.defense.items()}

    # ── Growth boosts ─────────────────────────────────────────────────────────

    def _apply_growth_boosts(self, gr1=None, gr2=None, gr3=None):
        """Apply the 20% stat bonus for each growth slot."""
        boost_map = {
            "hattk": ("attack",  "head"),
            "battk": ("attack",  "body"),
            "tattk": ("attack",  "tail"),
            "hdef":  ("defense", "head"),
            "bdef":  ("defense", "body"),
            "tdef":  ("defense", "tail"),
        }
        scalar_map = {
            "hp":          "hp",
            "focus":       "focus",
            "speed":       "speed",
        }
        for boost in (gr1, gr2, gr3):
            if boost is None:
                continue
            if boost in boost_map:
                group, part = boost_map[boost]
                target = self.attack if group == "attack" else self.defense
                target[part] = int(target[part] * 1.2)
            elif boost == "hp":
                self.max_hp += 25
                self.hp     += 25
            elif boost in scalar_map:
                attr = scalar_map[boost]
                setattr(self, attr, int(getattr(self, attr) * 1.2))

    # ── End-of-turn status ticks ──────────────────────────────────────────────

    def update_status_effects(self):
        """
        Tick all time-based status effects (bleed, heal, concussion, etc.).
        Returns a string describing what happened (empty string if nothing).
        """
        messages = []

        # ── Bleed ─────────────────────────────────────────────────────────────
        bleed = self.status_effects["bleed"]
        if bleed["bleed_dmg"] > 0 and bleed["bleed_turns"] > 0:
            self.hp -= bleed["bleed_dmg"]
            bleed["bleed_turns"] -= 1
            messages.append(f"{self.name} is bleeding and took {bleed['bleed_dmg']} damage!")
            if self.hp <= 0:
                self.hp = 0
                self.alive = False
                self.active = False
                messages.append(f"{self.name} has succumbed to its wounds...")
                
            if bleed["bleed_turns"] == 0:
                bleed["bleed_dmg"] = 0
                messages.append(f"{self.name} has stopped bleeding.")
        # Keep consistent (both zero or both non-zero)
        if bleed["bleed_dmg"] == 0 or bleed["bleed_turns"] == 0:
            bleed["bleed_dmg"] = bleed["bleed_turns"] = 0

        # ── Freeze ─────────────────────────────────────────────────────────────
        freeze = self.status_effects["freeze"]
        if freeze["freeze_turns"]>0:
            freeze["freeze_turns"]+=1
            turns=freeze["freeze_turns"]
            if random.random()<=((30+5*turns)*0.01):
                messages.append(f"{self.name} recovered from the frostbite and is ready to battle again!")
                freeze["freeze_turns"]=0
            else:
                messages.append(f"{self.name} is suffering from frostbite! It will be unable to move this turn!")

        # ── Heal ──────────────────────────────────────────────────────────────
        heal = self.status_effects["heal"]
        if heal["heal_dmg"] > 0 and heal["heal_turns"] > 0:
            self.hp = min(self.hp + heal["heal_dmg"], self.max_hp)
            heal["heal_turns"] -= 1
            messages.append(f"{self.name} healed {heal['heal_dmg']} HP!")
            if heal["heal_turns"] == 0:
                heal["heal_dmg"] = 0
                messages.append(f"{self.name} has stopped healing.")
        if heal["heal_dmg"] == 0 or heal["heal_turns"] == 0:
            heal["heal_dmg"] = heal["heal_turns"] = 0

        # ── Two-turn delayed damage ───────────────────────────────────────────
        two_turn = self.status_effects["2-turn"]
        if two_turn["hit_next_turn"]:
            self.hp -= two_turn["outgoing_attack"]
            messages.append(two_turn["attack_text"])
            self.status_effects["2-turn"] = {"outgoing_attack": 0, "attack_text": "", "hit_next_turn": False}

        # ── In Air countdown ─────────────────────────────────────────────────
        if self.status_effects["In Air"]:
            self.status_effects["In Air turns"] -= 1
            if self.status_effects["In Air turns"] == 0:
                self.status_effects["In Air"] = False
                messages.append(f"{self.name} lands on the ground!")

        # ── Concussion countdown ─────────────────────────────────────────────
        if self.status_effects["Concussed"]:
            self.status_effects["Concussion turns"] -= 1
            if self.status_effects["Concussion turns"] == 0:
                self.status_effects["Concussed"] = False
                messages.append(f"{self.title} {self.name} shook off the concussion!")

        # ── Temporary evasion countdown ───────────────────────────────────────
        if self.status_effects["teva"]:
            self.status_effects["tevaturns"] -= 1
            if self.status_effects["tevaturns"] == 0:
                self.status_effects["teva"] = False
                self.evasion /= self.status_effects["tevamult"]
                self.status_effects["tevamult"] = 1
                messages.append(f"{self.title} {self.name} lost the evasion boost!")

        # ── Terabite cooldown ─────────────────────────────────────────────────
        if not self.status_effects["terabite_this_turn"]:
            self.status_effects["terabite"] = max(0, self.status_effects["terabite"] - 1)
        else:
            self.status_effects["terabite_this_turn"] = False

        # ── Disable horn intercept ─────────────────────────────────────────────────
        self.status_effects["Horn Intercept"] = {"damage" : 0, "hit" : False}



        return "\n".join(messages) if messages else ""

    # ── Reset on switch-out ───────────────────────────────────────────────────

    def reset_stats(self):
        """
        Reset all in-battle stat changes when a dino is switched out.
        Bleed and infection persist (intentional — they follow the dino).
        """
        self.speed      = self.base_stats["speed"]
        self.focus      = self.base_stats["focus"]
        self.attack     = {k: v for k, v in self.base_attack.items()}
        self.defense    = {k: v for k, v in self.base_defense.items()}

        for key in self.stat_mult:
            self.stat_mult[key] = 1.0

        self.momentum        = 0
        self.evasion         = 1
        self.stance          = "neutral"
        self.passive_in_play = False

        self.move1_current_cooldown = 0
        self.move2_current_cooldown = 0
        self.move3_current_cooldown = 0

        # Preserve bleed and infection; reset everything else
        self.status_effects = {
            "bleed":                self.status_effects["bleed"],
            "heal":                 {"heal_dmg": 0, "heal_turns": 0},
            "freeze":               self.status_effects["freeze"],
            "Recoil":               0,
            "Anchor":               False,
            "2-turn":               {"outgoing_attack": 0, "attack_text": "", "hit_next_turn": False},
            "In Air":               False,
            "In Air turns":         0,
            "Concussed":            False,
            "Concussion turns":     0,
            "teva":                 False,
            "tevaturns":            0,
            "tevamult":             1,
            "infection":            self.status_effects["infection"],
            "terabite":             0,
            "terabite_this_turn":   False,
            "last_dmg":             0,
            "hidden":               False,
            "Locked On":            False,
            "Thermoregulation_warmth": 0,
            "Thermoregulation_cold":   0,
            "Iron Wall":            False,
            "Iron Wall turns":      0,
            "Horn Intercept": {"damage" : 0, "hit" : False},
            "Form": None,
            "Quilled Alarm": False,
            "Quilled Barbs": False,


        }
