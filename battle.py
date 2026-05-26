# battle.py
# The core duel battle loop, extracted cleanly from sourcenew.py.
#
# KEY CHANGES:
# 1. COMMIT-THEN-RESOLVE: Both players submit their actions simultaneously
#    (challenger first, then accepter — inputs are collected in order).
#    Resolution happens only after BOTH have chosen.
# 2. PRIORITY SYSTEM:
#    - Switches always get priority 7 (highest).
#    - Moves use their priority column from the DB (stored on the Dino object).
#    - After both players submit, if priorities differ the higher one goes first.
#    - If priorities are equal, speed determines order.
# 3. NO RANGE: relative_position is completely gone. All moves always reach.
# 4. DB FETCH: initialize_teams now also fetches move priorities from the DB.

import discord
import random
import copy
import asyncio

from regions import regions, region_funcs
from battlestats import (
    Dinosaur,
    calculate_attack, calculate_defense, calculate_health,
    calculate_speed, calculate_focus,
    
)
from moves import moves as setmoves
from passives import passives as setpassives, check_dormant_passives


def generate_random_team(conn, user_id, title):
    cur = conn.cursor()
    cur.execute("SELECT dinosaur_id, dinosaur_name, info_pic, faction FROM dinosaurs ORDER BY RANDOM() LIMIT 3")
    species_rows = cur.fetchall()
    team = []

    growthboosts = [
        "hattk", "battk", "tattk", "hdef", "bdef", "tdef",
        "hp", "focus", "speed"
    ]

    for slot, (species_id, name, img_url, faction) in enumerate(species_rows, 1):
        level = 30

        cur.execute("""
            SELECT hp, speed, focus,
                   head_attack, body_attack, tail_attack,
                   head_defense, body_defense, tail_defense
            FROM base_pvp_stats WHERE dinosaur_id = %s
        """, (species_id,))
        stats = cur.fetchone()
        if not stats:
            continue

        base_hp         = calculate_health(stats[0], level)
        base_speed      = calculate_speed(stats[1], level, 0)
        base_focus      = calculate_focus(stats[2], level)
        atk_h = calculate_attack(stats[3], level, 0)
        atk_b = calculate_attack(stats[4], level, 0)
        atk_t = calculate_attack(stats[5], level, 0)
        def_h = calculate_defense(stats[6], level, 0)
        def_b = calculate_defense(stats[7], level, 0)
        def_t = calculate_defense(stats[8], level, 0)

        cur.execute("""
            SELECT move_name, cooldown, priority, faction, info
            FROM moves WHERE dinosaur_id = %s ORDER BY RANDOM() LIMIT 3
        """, (species_id,))
        move_rows = cur.fetchall()

        if len(move_rows) < 3:
            move_rows.append(("Strike", 0, 0, "Neutral", "Simple attack that deals damage."))
            while len(move_rows) < 3:
                move_rows.append(random.choice(move_rows))

        print((move for move in m[3]) for m in move_rows)
        move1, move2, move3 = [m[0] for m in move_rows]
        cd1,   cd2,   cd3   = [m[1] for m in move_rows]
        pr1,   pr2,   pr3   = [m[2] for m in move_rows]
        f1,    f2,    f3   = [m[3] for m in move_rows]
        i1,    i2,    i3   = [m[4] for m in move_rows]


        cur.execute("SELECT name, description FROM passives WHERE dinosaur_id=%s ORDER BY RANDOM() LIMIT 1", (species_id,))
        passive_row = cur.fetchone()
        passive = passive_row[0]
        passive_desc = passive_row[1]

        dino = Dinosaur(
            name=name, level=level, faction=faction,
            base_hp=base_hp,
            base_speed=base_speed,
            base_focus=base_focus,
            base_attack_head=atk_h, base_attack_body=atk_b, base_attack_tail=atk_t,
            base_defense_head=def_h, base_defense_body=def_b, base_defense_tail=def_t,
            title=title,
            move1=move1, move2=move2, move3=move3,
            move1_cooldown=cd1, move2_cooldown=cd2, move3_cooldown=cd3,
            move1_priority=pr1, move2_priority=pr2, move3_priority=pr3,
            move1_faction=f1, move2_faction=f2, move3_faction=f3,
            move1_info=i1, move2_info=i2, move3_info=i3,
            user_id=user_id,
            passive=passive,
            passive_info=passive_desc,
            imgurl=img_url,
            gr1=random.choice(growthboosts),
            gr2=random.choice(growthboosts),
            gr3=random.choice(growthboosts),
        )
        dino.slot = slot
        team.append(dino)

    return team

# ══════════════════════════════════════════════════════════════════════════════
# DB team loader
# ══════════════════════════════════════════════════════════════════════════════


def initialize_teams(conn, player1_id, player2_id):
    """
    Fetches both teams from the database and builds Dinosaur objects.
    Requires a 'priority' column in the moves table.
    """
    cur = conn.cursor()
 
    def get_team(user_id, title):
        cur.execute("""
            SELECT
                pd.player_dinosaur_id, pd.dinosaur_id, pd.level, pd.dinosaur_name, d.info_pic, d.faction,
                p.hp, p.speed, p.focus,
                p.head_attack, p.body_attack, p.tail_attack,
                p.head_defense, p.body_defense, p.tail_defense,
                m1.move_name, m2.move_name, m3.move_name,
                m1.cooldown,  m2.cooldown,  m3.cooldown,
                m1.priority,  m2.priority,  m3.priority,
                m1.faction, m2.faction, m3.faction,
                m1.info, m2.info, m3.info,
                pd.gr1, pd.gr2, pd.gr3,
                p.slot, p.passive, pass.description
            FROM player_dinosaurs pd
            JOIN pvp_stats  p  ON p.player_dinosaur_id = pd.player_dinosaur_id
            JOIN moves m1      ON m1.move_id = p.move1_id
            JOIN moves m2      ON m2.move_id = p.move2_id
            JOIN moves m3      ON m3.move_id = p.move3_id
            JOIN dinosaurs d   ON d.dinosaur_id = pd.dinosaur_id
            LEFT JOIN (
                SELECT DISTINCT ON (name) name, description
                FROM passives
            ) pass ON p.passive = pass.name
            WHERE pd.in_team = 1 AND pd.user_id = %s
            ORDER BY p.slot
            LIMIT 3
        """, (user_id,))
 
        team = []
        for row in cur.fetchall():
            (
                _pid, _sid, level, name, img_url, faction,
                base_hp, base_speed, base_focus, 
                atk_h, atk_b, atk_t,
                def_h, def_b, def_t,
                move1, move2, move3,
                cd1,   cd2,   cd3,
                pr1,   pr2,   pr3,
                f1, f2, f3,
                i1, i2, i3,
                gr1, gr2, gr3,
                slot, passive, passive_desc
            ) = row
 
            dino = Dinosaur(
                name=name, level=level, faction=faction,
                base_hp=base_hp,
                base_speed=base_speed,
                base_focus=base_focus,
                base_attack_head=atk_h, base_attack_body=atk_b, base_attack_tail=atk_t,
                base_defense_head=def_h, base_defense_body=def_b, base_defense_tail=def_t,
                title=title,
                move1=move1, move2=move2, move3=move3,
                move1_cooldown=cd1, move2_cooldown=cd2, move3_cooldown=cd3,
                move1_priority=pr1, move2_priority=pr2, move3_priority=pr3,
                move1_faction=f1, move2_faction=f2, move3_faction=f3,
                move1_info=i1, move2_info=i2, move3_info=i3,

                user_id=user_id,
                passive=passive,
                passive_info=passive_desc,
                imgurl=img_url,
                gr1=gr1, gr2=gr2, gr3=gr3,
            )
            dino.slot = slot
            team.append(dino)
 
        return team
 
    return get_team(player1_id, "Challenger"), get_team(player2_id, "Defender")
 
 
# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════
 
def all_dead(team):
    return all(not d.alive for d in team)
 
 
def get_active(team):
    return next(d for d in team if d.active)
 
 
def determine_speed_order(dino1, dino2):
    """
    Returns 1 if dino1 is faster, 2 if dino2 is faster.
    Uses weighted random — faster dino wins more often but not always.
    """
    s1 = max(dino1.speed, 1) ** 2
    s2 = max(dino2.speed, 1) ** 2
    return 1 if random.uniform(0, s1 + s2) < s1 else 2
 
import math
def _hp_bar(hp, max_hp, length=9):
    """Returns a plain-text HP bar using block characters."""
    ratio = max(0, hp) / max(max_hp, 1)
    filled = math.ceil(ratio * length)
    bar=""
    if filled==1:
        bar="<:bar1:1498041355585191936>"*filled
    elif filled==2:
        bar="<:bar2:1498041408328831127>"*filled
    elif filled==3:
        bar="<:bar3:1498041437663658066>"*filled 
    elif filled==4:
        bar="<:bar4:1498041465404657934>"*filled
    elif filled==5:
        bar="<:bar5:1498041489815507055>"*filled
    elif filled==6:
        bar="<:bar6:1498041516151668768>"*filled
    elif filled==7:
        bar="<:bar7:1498041552088596660>"*filled
    elif filled==8:
        bar="<:bar8:1498041589719630036>"*filled
    elif filled==9:
        bar="<:bar9:1498041619394461696>"*filled
    return bar




 
def _ansi_hp_text(hp, max_hp):
    ratio = hp / max(max_hp, 1)
    if ratio > 0.5:
        color = 32
    elif ratio > 0.25:
        color = 33
    else:
        color = 31

    return f"\u001b[1;{color}m{hp}/{max_hp}\u001b[0m"
 
def _hp_color(hp, max_hp):
    """Returns a Discord colour matching HP % (green/yellow/red)."""
    ratio = hp / max(max_hp, 1)
    if ratio > 0.5:
        return discord.Color.from_rgb(99, 153, 34)    # green
    if ratio > 0.25:
        return discord.Color.from_rgb(186, 117, 23)   # amber
    return discord.Color.from_rgb(226, 75, 74)        # red
 
 
def _status_badges(dino):
    """Returns a compact status string for a dino."""
    parts = []
    bleed = dino.status_effects["bleed"]
    if bleed["bleed_turns"] > 0:
        parts.append(f"Bleeding - {bleed['bleed_turns']} turns")
    if dino.status_effects["Concussed"]:
        parts.append(f"Concussed - {dino.status_effects['Concussion turns']} turns")
    if dino.status_effects["In Air"]:
        parts.append(f"Airborne - {dino.status_effects['In Air turns']} turns")
    if dino.stance == "hidden":
        parts.append("Hidden")
    if dino.status_effects["infection"]:
        parts.append("Infected")
    if dino.status_effects["Iron Wall"]:
        parts.append(f"Iron Wall ({dino.status_effects['Iron Wall turns']}t)")
    return " · ".join(parts) if parts else "None"
 
 
def _move_line(name, cd, pr):
    """Formats a single move entry for the dino embed."""
    if cd > 0:
        cd_str = f"CD: {cd}"
    else:
        cd_str = "Ready" + (f" · P{pr}" if pr != 0 else "")
    return cd_str
 
 
def build_status_embed(team1, team2, region, turn):
    """
    End-of-turn status embed shown to both players and the channel.
    Shows HP bars, stance, and status for every dino on both teams.
    """
    def team_lines(team, label):
        lines = [f"**{label}**"]
        for d in team:
            if d.active:
                ratio = round(d.hp / max(d.max_hp, 1) * 100)
                lines.append(
                    f"▶ **{d.name}** : {d.hp}/{d.max_hp} ({ratio}%)\n"
                    f"  Stance: {d.stance.capitalize()} · {_status_badges(d)}"
                )
            elif not d.alive:
                lines.append(f"✗ ~~{d.name}~~ — Fainted")
            else:
                lines.append(f"◌ {d.name} : {d.hp}/{d.max_hp} — Benched")
        return "\n".join(lines)
 
    # Colour reflects the active dino of team1's HP
    active1 = next((d for d in team1 if d.active), None)
    color   = _hp_color(active1.hp, active1.max_hp) if active1 else discord.Color.greyple()
 
    embed = discord.Embed(color=color)
    embed.add_field(
        name="Battlefield",
        value=f"{region['name']} · {region['weather']}",
        inline=False
    )
    embed.add_field(name="​", value=team_lines(team1, "Challenger"), inline=False)
    embed.add_field(name="", value="          ")
    embed.add_field(name="", value="     ------- VS -------     ")
    embed.add_field(name="​", value=team_lines(team2, "Defender"),   inline=False)
    embed.set_footer(text=f"Turn {turn}")
    return embed
 
 
from factions import type_chart
def build_dino_embed(dino, opponent):
    """
    Private per-player embed shown each turn alongside the action UI.
    Shows: title, HP bar + ANSI HP text, status (only if active), passive (only if present).
    Speed/Focus/Stance/Moves removed — moves visible via UI buttons, full stats via View Info.
    """
    stage = (
        "Adult"      if all([dino.gr1, dino.gr2, dino.gr3]) else
        "Sub-Adult"  if dino.gr1 and dino.gr2 else
        "Adolescent" if dino.gr1 else
        "Juvenile"
    )
 
    bar     = _hp_bar(dino.hp, dino.max_hp)
    opp_bar = _hp_bar(opponent.hp, opponent.max_hp)

    ratio   = round(dino.hp / max(dino.max_hp, 1) * 100)
    opp_ratio = round(opponent.hp / max(opponent.max_hp, 1) * 100)
    color   = _hp_color(dino.hp, dino.max_hp)
    hp_text = _ansi_hp_text(dino.hp, dino.max_hp)
    opp_hp_text = _ansi_hp_text(opponent.hp, opponent.max_hp)
 
    embed = discord.Embed(
        title=f"{dino.title} {dino.name}  ·  Lv.{dino.level}",
        color=color
    )
    embed.set_image(url=dino.imgurl)
 
    embed.add_field(
        name="HP",
        value=(
            bar + "\n"
            "```ansi\n"
            f"{hp_text} ({ratio}%)\n"
            "```"
        ),
        inline=False
    )
 
    status_str = _status_badges(dino)
    if status_str != "None":
        embed.add_field(name="Status", value=status_str, inline=False)
 
    if dino.passive:
        embed.add_field(name="Passive", value=dino.passive, inline=False)

    embed.add_field(name="Faction", value=dino.faction+"\n", inline=False)   
    embed.add_field(name=" ", value=" ")
    embed.add_field(name=" ", value=" ")
    embed.add_field(name=" ", value="---- VS ----", inline=False)
    embed.add_field(name=" ", value=" ", inline=False)
    embed.add_field(name="**Opponent: **", value=f"**{opponent.name}**", inline=False)
    embed.add_field(
        name="HP",
        value=(
            opp_bar + "\n"
            "```ansi\n"
            f"{opp_hp_text} ({opp_ratio}%)\n"
            "```"
        ),
        inline=False
    )
    embed.add_field(name="Faction", value=opponent.faction+"\n", inline=False)
    status_str = _status_badges(opponent)
    if status_str != "None":
        embed.add_field(name="Status", value=status_str, inline=False)

    if opponent.passive:
        embed.add_field(name="Passive", value=opponent.passive, inline=False)

    embed.add_field(name=f"What will {dino.name} do?", value="")


 
    if dino.imgurl:
        embed.set_thumbnail(url=type_chart[dino.faction]["address"])
    embed.set_footer(text=f"Growth: {stage}")
    return embed
 
def build_team_preview_embed(team, label):
    """
    Shown to both players before the first turn so they can plan.
    Lists every dino: level, max HP, speed, passive, and moves.
    """
    embed = discord.Embed(
        title=f"Team Preview  ·  {label}",
        color=discord.Color.from_rgb(83, 74, 183)
    )
    for d in team:
        embed.add_field(
            name=f"{d.name}  ·  Lv.{d.level}",
            value=(
                f"HP: {d.max_hp}  ·  Speed: {d.speed}\n"
                f"Passive: {d.passive or 'None'}\n"
                f"Moves: {d.move1} / {d.move2} / {d.move3}"
            ),
            inline=False
        )
    return embed
 
def build_action_embed(actions):
    """
    Blue-accented embed for all moves this turn.
    actions: list of (dino, move_name_or_None, result_text) in resolution order.
             move_name_or_None is None when the action was a skip or switch.
    """
    lines = []
    for dino, move_name, result_text in actions:
        if move_name is None:
            lines.append(result_text)
        else:
            lines.append(f"**{dino.title} {dino.name}** used **{move_name}**\n{result_text}")
    return discord.Embed(
        description="\n\n".join(lines),
        color=discord.Color.from_rgb(55, 138, 221),
        thumbnail="https://media.discordapp.net/attachments/1255081127560089600/1500533302094856405/move_logo.png?ex=69f8c809&is=69f77689&hm=0a6522ffe5adcbfa82b6984e53188e55218a6afead60e832c42cc531cd097656&=&format=webp&quality=lossless&width=720&height=635"
    )
 
def build_faint_embed(fainted_dino, replacement_dino=None):
    """Red-accented embed for faint events."""
    desc = f"**{fainted_dino.title} {fainted_dino.name}** fainted!"
    
        
    return discord.Embed(description=desc, color=discord.Color.from_rgb(226, 75, 74))
 
def build_passive_embed(passives_fired):
    """
    Purple-accented embed for all passive triggers this turn.
    passives_fired: list of (passive_name, text) — only non-empty entries included.
    Returns None if the list is empty so the caller can skip sending.
    """
    if not passives_fired:
        return None
    lines = [f"**{name}**\n{text}" for name, text in passives_fired]
    return discord.Embed(
        description="\n\n".join(lines),
        color=discord.Color.from_rgb(83, 74, 183),
        thumbnail= "https://media.discordapp.net/attachments/1255081127560089600/1500535297656754328/passive_activation_pic.png?ex=69f8c9e5&is=69f77865&hm=4fa54bab3fc7e4581fe45a756fc668b60bccfcdb03733ff774766d13d3a7e4a2&=&format=webp&quality=lossless&width=914&height=699"
        )
 
def build_event_embed(title, text, color=None):
    """Generic embed for region events, status ticks, etc."""
    return discord.Embed(
        title=title,
        description=text,
        color=color or discord.Color.greyple()
    )
 
async def check_faint(team1, team2, fainted_mid_turn, challenger_dm, opponent_dm, channel, send_now=True):
    """
    Checks both active dinos for HP <= 0 and handles faint logic.
    Marks the dino as dead, auto-sends the next alive replacement, and adds the
    team to fainted_mid_turn so the replacement cannot act this same turn.
    Returns True if the battle is over (one team is fully wiped).
    """
    faint_messages = []

    for team in [team1, team2]:
        active = next((d for d in team if d.active), None)

        if active and active.hp <= 0 and active.alive:
            active.hp = 0
            active.alive = False
            active.active = False

            faint_embed = discord.Embed(
                title="💀 Fainted!",
                description=f"{active.title} {active.name} fainted!"
            )

            next_dino = next((d for d in team if d.alive), None)

            if next_dino:
                next_dino.active = True
                fainted_mid_turn.add(id(team))

                switch_embed = discord.Embed(
                    description=f"**{next_dino.title} {next_dino.name}** entered the field!"
                )
            else:
                switch_embed = None

            if send_now:
                await broadcast(faint_embed, challenger_dm, opponent_dm, channel, is_embed=True)
                if switch_embed:
                    await broadcast(switch_embed, challenger_dm, opponent_dm, channel, is_embed=True)
            else:
                faint_messages.append(faint_embed)
                if switch_embed:
                    faint_messages.append(switch_embed)

    battle_over = all_dead(team1) or all_dead(team2)
    return battle_over, faint_messages
 
 
async def broadcast(text_or_embed, challenger_dm, opponent_dm, channel, *, is_embed=False):
    if is_embed:
        await challenger_dm.send(embed=text_or_embed)
        await opponent_dm.send(embed=text_or_embed)
        try:
            await channel.send(embed=text_or_embed)
        except discord.Forbidden:
            pass  # no channel access — battle continues in DMs only
    else:
        if text_or_embed:
            emb = discord.Embed(description=text_or_embed)
            await challenger_dm.send(embed=emb)
            await opponent_dm.send(embed=emb)
            try:
                await channel.send(embed=emb)
            except discord.Forbidden:
                pass
 
 
# ══════════════════════════════════════════════════════════════════════════════
# Action execution helpers
# ══════════════════════════════════════════════════════════════════════════════

class _SwitchAfterView(discord.ui.View):
    """
    Minimal switch-select UI shown only to the user whose move triggered a
    post-move switch (Retreating Bite, Lunge Out, etc.).
    Sets chosen_slot (1-indexed) when the player picks, or leaves it None on timeout.
    """
    def __init__(self, team):
        super().__init__(timeout=30)
        self.chosen_slot = None
 
        options = []
        for idx, dino in enumerate(team, start=1):
            if dino.alive and not dino.active:
                options.append(
                    discord.SelectOption(label=f"{idx}. {dino.name} (HP: {dino.hp})", value=str(idx))
                )
 
        select = discord.ui.Select(
            placeholder="Choose a dinosaur to send in",
            min_values=1, max_values=1,
            options=options
        )
 
        async def _callback(interaction: discord.Interaction):
            self.chosen_slot = int(select.values[0])
            self.stop()
            await interaction.response.defer()
 
        select.callback = _callback
        self.add_item(select)


async def execute_move(player, dino, attacker_team, defender_team, slot, region,
                       challenger_dm, opponent_dm, channel):
    """
    Executes a move for dino in attacker_team against defender_team.
 
    If the move is in SWITCH_AFTER_MOVES and the player has a living bench dino,
    a second input is collected after damage to pick the replacement (U-Turn style).
    If no bench dinos are alive the move just deals damage and nothing else happens.
 
    Returns updated region.
    """
    from moves import SWITCH_AFTER_MOVES
 
    move_map = {"1": (dino.move1, 1), "2": (dino.move2, 2), "3": (dino.move3, 3), "4": ("Strike", 4)}
    move_name, move_num = move_map[slot]
 
    text, region, success = setmoves[move_name](attacker_team, defender_team, region)
 
    # Apply cooldown (cooldown value + 1 because it's decremented at end of turn)
    if move_num == 1:
        dino.move1_current_cooldown = dino.move1_cooldown + 1
    elif move_num == 2:
        dino.move2_current_cooldown = dino.move2_cooldown + 1
    elif move_num == 3:
        dino.move3_current_cooldown = dino.move3_cooldown + 1
 
    dino.last_move = move_name
 
    await broadcast(
        discord.Embed(title="⚔️ Action", description=f"**{dino.title} {dino.name}** used **{move_name}**!\n{text}"),
        challenger_dm, opponent_dm, channel, is_embed=True
    )
    # ── Switch-after logic (U-Turn style) ─────────────────────────────────────
    # Conditions: move is flagged AND dino survived AND there is a bench dino alive.
    if move_name in SWITCH_AFTER_MOVES and dino.alive and success:
        bench_options = [d for d in attacker_team if d.alive and not d.active]
        if bench_options:
            dm = await player.create_dm()
            view = _SwitchAfterView(attacker_team)
            await dm.send(
                embed=discord.Embed(
                    title="🔄 Switch Out!",
                    description=f"{dino.name} is pulling back — pick your next dinosaur! (30s)"
                ),
                view=view
            )
            await view.wait()
 
            if view.chosen_slot is not None:
                # Player picked a dino
                await execute_switch(player, dino, attacker_team, view.chosen_slot,
                                     challenger_dm, opponent_dm, channel)
            else:
                # Timed out — auto-switch to first alive bench dino
                first_bench = bench_options[0]
                await dm.send("⏱️ No response — switching to next available dino.")
                await execute_switch(player, dino, attacker_team,
                                     attacker_team.index(first_bench) + 1,
                                     challenger_dm, opponent_dm, channel)
    return region
 
 
async def execute_move_silent(player, dino, attacker_team, defender_team, slot, region,
                              challenger_dm, opponent_dm, channel):
    """
    Executes a move exactly like execute_move but does NOT send its own embed.
    Returns (updated_region, result_text) so the caller can batch-send with other actions.
    Also handles switch-after moves (U-Turn style) as a side effect.
    """
    from moves import SWITCH_AFTER_MOVES
 
    move_map = {"1": (dino.move1, 1), "2": (dino.move2, 2), "3": (dino.move3, 3), "4": ("Strike", 4)}
    move_name, move_num = move_map[slot]
 
    text, region, success = setmoves[move_name](attacker_team, defender_team, region)
 
    if move_num == 1:
        dino.move1_current_cooldown = dino.move1_cooldown + 1
    elif move_num == 2:
        dino.move2_current_cooldown = dino.move2_cooldown + 1
    elif move_num == 3:
        dino.move3_current_cooldown = dino.move3_cooldown + 1
 
    dino.last_move = move_name
 
    # Switch-after logic (U-Turn style) — side effect handled here silently
    if move_name in SWITCH_AFTER_MOVES and dino.alive and success:
        bench_options = [d for d in attacker_team if d.alive and not d.active]
        if bench_options:
            dm = await player.create_dm()
            view = _SwitchAfterView(attacker_team)
            await dm.send(
                embed=discord.Embed(
                    title="🔄 Switch Out!",
                    description=f"{dino.name} is pulling back — pick your next dinosaur! (30s)"
                ),
                view=view
            )
            await view.wait()
            if view.chosen_slot is not None:
                await execute_switch(player, dino, attacker_team, view.chosen_slot,
                                     challenger_dm, opponent_dm, channel)
            else:
                first_bench = bench_options[0]
                await dm.send("⏱️ No response — switching to next available dino.")
                await execute_switch(player, dino, attacker_team,
                                     attacker_team.index(first_bench) + 1,
                                     challenger_dm, opponent_dm, channel)
 
    return region, text


async def execute_switch(player, dino, team, new_slot, challenger_dm, opponent_dm, channel):
    """Switches the active dino for a team."""
    new_dino = team[new_slot - 1]
    if not new_dino.alive:
        await player.send("That dino has fainted!")
        return False
 
    dino.active = False
    dino.reset_stats()
    new_dino.active = True
    #Baton pass logic goes here
 
    await broadcast(
        discord.Embed(
            title="🔄 Switch",
            description=f"**{player.display_name}** switched from **{dino.name}** to **{new_dino.name}**!"
        ),
        challenger_dm, opponent_dm, channel, is_embed=True
    )
    return True
 
 
# ══════════════════════════════════════════════════════════════════════════════
# Main battle loop
# ══════════════════════════════════════════════════════════════════════════════
 
async def run_battle(ctx, challenger, opponent, team1, team2, channel):
    """
    Runs a full battle between challenger and opponent.
 
    Flow per turn:
      1. Show each player their dino embed + action UI (challenger first, then opponent).
         Both inputs are collected BEFORE anything resolves.
      2. Passives fire for the about-to-act dino.
      3. Determine order: compare priorities; break ties with speed.
      4. Execute both actions in order.
      5. Tick cooldowns, status effects, region, check win condition.
    """
    from battleaction import BattleActionView
 
    challenger_dm = await challenger.create_dm()
    opponent_dm   = await opponent.create_dm()
 
    team1[0].active = True
    team2[0].active = True
    turn = 0
 
    region = copy.deepcopy(regions[random.choice(list(regions.keys()))])
 
    while True:
        turn += 1
        if turn > 60:
            await broadcast("The battle has gone on too long — it's a draw!", challenger_dm, opponent_dm, channel)
            return
 
        active1 = get_active(team1)
        active2 = get_active(team2)
 
        # ── Step 1: Show status and collect BOTH inputs ───────────────────────
 
        # fainted_mid_turn is initialised here so region and passive checks can
        # also block replacement dinos before move resolution begins.
        fainted_mid_turn = set()
 
        # Region effect fires first — cold/weather damage can kill before anyone acts
        region_text, region = region_funcs[region["name"]](team1, team2, region)
        if region_text:
            await broadcast(
                build_event_embed(region["name"], region_text),
                challenger_dm, opponent_dm, channel, is_embed=True
            )
        # Check for faint caused by region damage
        battle_over, _ = await check_faint(team1, team2, fainted_mid_turn, challenger_dm, opponent_dm, channel)
        if battle_over:
            break
 
        # Show each player their dino
        active1 = get_active(team1)
        active2 = get_active(team2)
        await challenger_dm.send(embed=build_dino_embed(active1, active2))
        await opponent_dm.send(embed=build_dino_embed(active2, active1))
 
        # Collect challenger input
        view1 = BattleActionView(player=challenger, dino=active1, attacker=team1, opponent=active2)
        ch_msg = await challenger_dm.send(
            embed=discord.Embed(title="⚔️ Your Turn!", description="Choose your action. (45s)"),
            view=view1
        )
        # Collect opponent input concurrently
        view2 = BattleActionView(player=opponent, dino=active2, attacker=team2, opponent=active1)
        op_msg = await opponent_dm.send(
            embed=discord.Embed(title="⚔️ Your Turn!", description="Choose your action. (45s)"),
            view=view2
        )
 
        # Wait for both (concurrently)
        await asyncio.gather(view1.wait(), view2.wait())
 
        # Handle timeouts
        if view1.action is None:
            await challenger_dm.send("⏱️ Time's up — turn skipped.")
            view1.action, view1.priority = ("skip", None), 0
        if view2.action is None:
            await opponent_dm.send("⏱️ Time's up — turn skipped.")
            view2.action, view2.priority = ("skip", None), 0
 
        action1, data1 = view1.action
        action2, data2 = view2.action
 
        # ── Forfeit checks ────────────────────────────────────────────────────
        reward = random.randrange(250, 1001)
        if action1 == "forfeit":
            await broadcast(f"{challenger.display_name} forfeited! {opponent.display_name} wins! 🏆", challenger_dm, opponent_dm, channel)
            return
        if action2 == "forfeit":
            await broadcast(f"{opponent.display_name} forfeited! {challenger.display_name} wins! 🏆", challenger_dm, opponent_dm, channel)
            return
 
        # ── Step 2: Passives fire before resolution ───────────────────────────
        # Collect all passive events first, then send ONE combined embed.
        passives_fired = []
        for player, ateam, dteam, dm in [
            (challenger, team1, team2, challenger_dm),
            (opponent,   team2, team1, opponent_dm),
        ]:
            dino = get_active(ateam)
            dormant_text, region = check_dormant_passives(ateam, dteam, region)
            if dormant_text:
                passives_fired.append(("Dormant passive", dormant_text))
            if dino.passive and dino.passive in setpassives:
                passive_text, region = setpassives[dino.passive](ateam, dteam, region)
                if passive_text:
                    passives_fired.append((dino.passive, passive_text))
 
        passive_embed = build_passive_embed(passives_fired)
        if passive_embed:
            await broadcast(passive_embed, challenger_dm, opponent_dm, channel, is_embed=True)
 
        # Check for faint caused by passive damage before move resolution
        battle_over, _ = await check_faint(team1, team2, fainted_mid_turn, challenger_dm, opponent_dm, channel)
        if battle_over:
            break
 
        # ── Step 3: Determine resolution order ───────────────────────────────
        # Higher priority goes first.
        # Equal priority → faster dino goes first (weighted random).
        # Switches always have priority 7 (set in BattleActionView).
 
        p1, p2 = view1.priority, view2.priority
 
        if p1 != p2:
            # Clear priority difference
            challenger_first = p1 > p2
        else:
            # Same priority — use speed
            challenger_first = determine_speed_order(active1, active2) == 1
 
        if challenger_first:
            order = [(challenger, team1, team2, action1, data1, view1),
                     (opponent,   team2, team1, action2, data2, view2)]
        else:
            order = [(opponent,   team2, team1, action2, data2, view2),
                     (challenger, team1, team2, action1, data1, view1)]
 
        # ── Step 4: Execute actions in determined order ───────────────────────
        # Collect action results in order, then send ONE combined action embed.
        faint_queue = []
        action_log = []   # list of (dino, move_name_or_None, result_text)
 
        for idx, (player, ateam, dteam, action, data, view) in enumerate(order):
            dino = get_active(ateam)
            #Store when the dino moved
            dino.moved_in_order_this_turn = idx
 
            if not dino.alive:
                continue
 
            # Replacement just switched in — note it in the log but don't act
            if id(ateam) in fainted_mid_turn:
                continue
 
            if action == "use":
                move_map = {"1": dino.move1, "2": dino.move2, "3": dino.move3}
                move_name = move_map.get(data, "Strike")
                region, result_text = await execute_move_silent(
                    player, dino, ateam, dteam, data, region,
                    challenger_dm, opponent_dm, channel
                )
                action_log.append((dino, move_name, result_text))
 
            elif action == "switch":
                switched = await execute_switch(
                    player, dino, ateam, data,
                    challenger_dm, opponent_dm, channel
                )
                if switched:
                    new_active = get_active(ateam)
                    action_log.append((dino, None,
                        f"**{player.display_name}** switched **{dino.name}** out for **{new_active.name}**!"))
                else:
                    action_log.append((dino, None,
                        f"**{player.display_name}** tried to switch but failed."))
 
            elif action == "skip":
                action_log.append((dino, None,
                    f"**{dino.title} {dino.name}** skipped their turn."))
 
            # Check faint after each action
            battle_over, queued_faints = await check_faint(
                team1, team2, fainted_mid_turn,
                challenger_dm, opponent_dm, channel,
                send_now=False
            )

            faint_queue.extend(queued_faints)

            if battle_over:
                break
 
        # Send the combined action embed (always at least one entry)
        if action_log:
            await broadcast(build_action_embed(action_log), challenger_dm, opponent_dm, channel, is_embed=True)

        for emb in faint_queue:
            await broadcast(emb, challenger_dm, opponent_dm, channel, is_embed=True)
 
        # ── Step 5: End-of-turn ticks ─────────────────────────────────────────
 
        # Tick cooldowns for both active dinos
        for dino in [get_active(team1) if not all_dead(team1) else None,
                     get_active(team2) if not all_dead(team2) else None]:
            if dino is None:
                continue
            dino.move1_current_cooldown = max(0, dino.move1_current_cooldown - 1)
            dino.move2_current_cooldown = max(0, dino.move2_current_cooldown - 1)
            dino.move3_current_cooldown = max(0, dino.move3_current_cooldown - 1)
 
            # Status effects (bleed, heal, concussion, etc.)
            status_text = dino.update_status_effects()
            if status_text:
                await broadcast(
                    build_event_embed("Status effects", status_text, discord.Color.from_rgb(226, 75, 74)),
                    challenger_dm, opponent_dm, channel, is_embed=True
                )
 
            # Check if status killed the dino
            if dino.hp <= 0 and dino.alive:
                dino.hp    = 0
                dino.alive = False
                dino.active= False
                await broadcast(
                    build_faint_embed(dino, next((d for d in (team1 if dino in team1 else team2) if d.alive and not d.active), None)),
                    challenger_dm, opponent_dm, channel, is_embed=True
                )
                next_dino = next((d for d in (team1 if dino in team1 else team2) if d.alive), None)
                if next_dino:
                    next_dino.active = True
 
        # ── Win condition ─────────────────────────────────────────────────────
        reward = random.randrange(250, 1001)
        if all_dead(team1):
            await broadcast(f"**{opponent.display_name} wins!** 🏆 All of {challenger.display_name}'s dinos fainted.", challenger_dm, opponent_dm, channel)
            return
        if all_dead(team2):
            await broadcast(f"**{challenger.display_name} wins!** 🏆 All of {opponent.display_name}'s dinos fainted.", challenger_dm, opponent_dm, channel)
            return
 
        # Send end-of-turn status to both
        await broadcast(build_status_embed(team1, team2, region, turn), challenger_dm, opponent_dm, channel, is_embed=True)