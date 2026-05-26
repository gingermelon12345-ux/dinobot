# battleaction.py
# Discord UI for battle input.
# Added: ViewInfoButton — shows full stats + move descriptions + passive description
#        as an ephemeral message without stopping the view.

import discord
from discord.ui import View, Select, Button


# ── Placeholder description fetchers ─────────────────────────────────────────
# Replace these with real DB/dict lookups when you have descriptions ready.

def get_move_description(move_name: str) -> str:
    return f"*(Description for {move_name} goes here)*"

def get_passive_description(passive_name: str) -> str:
    return f"*(Description for {passive_name} goes here)*"


# ── ANSI colour helpers ───────────────────────────────────────────────────────

def _ansi(text, code):
    return f"\u001b[{code}m{text}\u001b[0m"

def _stat_line(label, current, base):
    """White = unchanged, green = buffed, red = nerfed."""
    if current > base:
        code = "1;32"
    elif current < base:
        code = "1;31"
    else:
        code = "0;37"
    return _ansi(f"{label:<16} {current}", code)


# ── ViewInfo ephemeral embed ──────────────────────────────────────────────────

def build_info_embed(dino) -> discord.Embed:
    """
    Full stat sheet shown only to the dino's owner via ephemeral reply.
    Stats are ANSI-coloured relative to base values (green = buffed, red = nerfed).
    HP bar is not shown here. Move and passive descriptions are placeholders.
    """
    embed = discord.Embed(
        title=f"{dino.title} {dino.name}  ·  Lv.{dino.level}",
        color=discord.Color.from_rgb(55, 138, 221)
    )

    # Stats block (ANSI coloured vs base values)
    lines = [
        _stat_line("Speed",        int(dino.speed),       int(dino.base_stats["speed"])),
        _stat_line("Focus",        int(dino.focus),       int(dino.base_stats["focus"])),
        "",
        _stat_line("Head Attack",  int(dino.attack["head"]),    int(dino.base_attack["head"])),
        _stat_line("Body Attack",  int(dino.attack["body"]),    int(dino.base_attack["body"])),
        _stat_line("Tail Attack",  int(dino.attack["tail"]),    int(dino.base_attack["tail"])),
        "",
        _stat_line("Head Defense", int(dino.defense["head"]),   int(dino.base_defense["head"])),
        _stat_line("Body Defense", int(dino.defense["body"]),   int(dino.base_defense["body"])),
        _stat_line("Tail Defense", int(dino.defense["tail"]),   int(dino.base_defense["tail"])),
        "",
        _stat_line("Momentum",     int(dino.momentum),    0),
        _stat_line("Evasion",      round(dino.evasion, 2), 1),
    ]
    stance_code = {"aggressive": "1;32", "defensive": "1;34", "braced": "1;34",
                   "hidden": "1;35", "neutral": "0;37"}.get(dino.stance, "0;37")
    lines.append(_ansi(f"{'Stance':<16} {dino.stance.capitalize()}", stance_code))

    embed.add_field(
        name="Stats",
        value="```ansi\n" + "\n".join(str(l) for l in lines) + "\n```",
        inline=False
    )

    # Moves block with descriptions
    move_slots = [
        (dino.move1, dino.move1_current_cooldown, dino.move1_priority, dino.move1_faction, dino.move1_info),
        (dino.move2, dino.move2_current_cooldown, dino.move2_priority, dino.move2_faction, dino.move2_info),
        (dino.move3, dino.move3_current_cooldown, dino.move3_priority, dino.move3_faction, dino.move3_info),
        ("Strike", 0, 0, "None", "A standard attack that deals damage."),
    ]
    move_lines = []
    for i, (name, cd, pr, fac, info) in enumerate(move_slots, 1):
        cd_str = f"CD: {cd}" if cd > 0 else ("Ready" + (f" · P{pr}" if pr else ""))
        move_lines.append(f"**{i}. {name}** `{cd_str}`\n**Faction: **{fac}\n{info}")

    embed.add_field(name="Moves", value="\n\n".join(move_lines), inline=False)

    # Passive block with description (omit field entirely if no passive)
    if dino.passive:
        embed.add_field(
            name=f"**Passive · {dino.passive}**",
            value=dino.passive_desc,
            inline=False
        )

    embed.set_footer(text="Green = buffed  ·  Red = nerfed  ·  White = unchanged")
    return embed


# ══════════════════════════════════════════════════════════════════════════════
# BattleActionView
# ══════════════════════════════════════════════════════════════════════════════

class BattleActionView(View):
    """
    Shown to a player each turn alongside their dino embed.

    Layout:
      Row 0 — MoveSelect   (use a move)
      Row 1 — SwitchSelect (switch dino, disabled if no bench alive)
      Row 2 — Skip | Forfeit | View Info
    """

    def __init__(self, *, player, dino, attacker, opponent):
        super().__init__(timeout=45)
        self.player   = player
        self.dino     = dino
        self.attacker = attacker
        self.opponent = opponent

        self.action   = None   # ("use"/"switch"/"skip"/"forfeit", data)
        self.priority = 0

        self.add_item(MoveSelect(dino, opponent))
        self.add_item(SwitchSelect(dino, attacker))
        self.add_item(SkipButton())
        self.add_item(ForfeitButton())
        self.add_item(ViewInfoButton(dino))

from factions import type_chart

class MoveSelect(Select):
    """Dropdown — three moves with cooldown and priority shown in the label."""

    def __init__(self, dino, opponent):
        
        
        def label(cd, pr, clade):
            opp_fac = opponent.faction
            eff_text = ""
            
            if opp_fac in type_chart[clade]["strong"]:
                eff_text = f"Super Effective"
            elif opp_fac in type_chart[clade]["weak"]:
                eff_text = f"Not Very Effective"
            else:
                eff_text = f"Effective"
            cd_str   = f"Cooldown: {cd} |" if cd > 0 else "Ready |"
            prio_str = f" ⚡Priority : {pr} |"   if pr != 0 else ""
            cl_str = f" Faction : {clade} | "
            return f"{cd_str}{prio_str}{cl_str}{eff_text}"

        options = [
            discord.SelectOption(label=dino.move1, value="1", description=label(dino.move1_current_cooldown, dino.move1_priority, dino.move1_faction)),
            discord.SelectOption(label=dino.move2, value="2", description=label(dino.move2_current_cooldown, dino.move2_priority, dino.move2_faction)),
            discord.SelectOption(label=dino.move3, value="3", description=label(dino.move3_current_cooldown, dino.move3_priority, dino.move3_faction)),
            discord.SelectOption(label="Strike", value="4", description=label(0, 0, "Neutral")),
        ]
        super().__init__(placeholder="🎯 Use a Move", min_values=1, max_values=1, options=options, row=0)

    async def callback(self, interaction: discord.Interaction):
        view: BattleActionView = self.view
        slot = self.values[0]
        dino = view.dino

        cd_map = {"1": (dino.move1_current_cooldown, dino.move1_priority),
                  "2": (dino.move2_current_cooldown, dino.move2_priority),
                  "3": (dino.move3_current_cooldown, dino.move3_priority),
                  "4": (0, 0)}
        cooldown, priority = cd_map[slot]

        if cooldown > 0:
            await interaction.response.send_message(f"On cooldown — {cooldown} turn(s) left!", ephemeral=True)
            return

        view.action   = ("use", slot)
        view.priority = priority
        view.stop()
        await interaction.response.defer()


class SwitchSelect(Select):
    """Dropdown — alive bench dinos. Disabled if none available."""

    def __init__(self, current_dino, attacker):
        options = [
            discord.SelectOption(label=f"{i}. {d.name} (HP: {d.hp})", value=str(i))
            for i, d in enumerate(attacker, 1)
            if d.alive and not d.active
        ]
        super().__init__(
            placeholder="🔄 Switch Dinosaur",
            min_values=1, max_values=1,
            options=options if options else [discord.SelectOption(label="No dinos available", value="none")],
            disabled=not options,
            row=1
        )

    async def callback(self, interaction: discord.Interaction):
        view: BattleActionView = self.view
        if self.values[0] == "none":
            await interaction.response.send_message("No valid dinos to switch to!", ephemeral=True)
            return
        view.action   = ("switch", int(self.values[0]))
        view.priority = 7
        view.stop()
        await interaction.response.defer()


class SkipButton(Button):
    def __init__(self):
        super().__init__(label="⏳ Skip", style=discord.ButtonStyle.secondary, row=2)

    async def callback(self, interaction: discord.Interaction):
        view: BattleActionView = self.view
        view.action = ("skip", None); view.priority = 0
        view.stop(); await interaction.response.defer()


class ForfeitButton(Button):
    def __init__(self):
        super().__init__(label="🏳️ Forfeit", style=discord.ButtonStyle.danger, row=2)

    async def callback(self, interaction: discord.Interaction):
        view: BattleActionView = self.view
        view.action = ("forfeit", None); view.priority = 0
        view.stop(); await interaction.response.defer()


class ViewInfoButton(Button):
    """
    Sends the full stat sheet as an ephemeral reply — only the player sees it.
    Does NOT stop the view, so the player can still pick a move afterwards.
    """
    def __init__(self, dino):
        super().__init__(label="📋 View Info", style=discord.ButtonStyle.primary, row=2)
        self._dino = dino

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=build_info_embed(self._dino), ephemeral=True)