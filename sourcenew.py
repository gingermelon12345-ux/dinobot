import discord
import os
import psycopg2
from discord.ext import commands, pages
from datetime import datetime
import asyncio
from discord.ui import Select, View, Button
from discord.ext.pages import Paginator, PaginatorButton
import sys
from PIL import Image
from regions import tutorial_pages
import math, random, copy, uuid
from battlestats import calculate_attack, calculate_defense, calculate_health, calculate_speed, Dinosaur, calculate_focus
from moves import moves as setmoves
from passives import passives as setpassives, check_dormant_passives as dormant_passives
from battleaction import BattleActionView
from battle import run_battle, initialize_teams, generate_random_team

admins = ['423108161105297408', '1252264130270986276']


#Connect to db...
conn = None
cur=None
try:
     conn = psycopg2.connect(host='localhost', dbname="newbot", user="postgres", password="Soham@2003", port=5432)
     cur = conn.cursor()

     conn.commit()

except Exception as error:
     print(error)

#BOT CONNECTION...
bot = discord.ext.bridge.Bot(command_prefix='.', intents=discord.Intents.all(), help_command=None)
TOKEN = 'MTM3OTc2MjM5MzEyMjQ3NjA4Mg.G1643B.HhKHH3LDhv9aoqJ89u2gXfO2WPiuYQhXn6vU4Y'
TOKEN2 = 'OTk5MjQ2ODMzNDA0NjEyNjg4.GUZ04r.Tvk_3_iqAE1KAlo1n621n-E-ZPqD_iC4L-avfE'
#-------------------------ADMIN COMMANDS------------------------------------------

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} commands globally.")
    except Exception as e:
        print(e)

        
@bot.command(name="adddna", description="Admin command")
async def adddna(ctx, user1: discord.User, dna: int):
        userid=user1.id
        if userid in admins:
            cur.execute('''
                UPDATE users SET dna = dna + %s WHERE user_id = %s''',(dna, userid))
            conn.commit()
            await ctx.respond(f"{dna} DNA🧬 added to {user1.mention}'s profile!")
        else:
            cur.execute('''
                UPDATE users SET dna = dna + %s WHERE user_id = %s''',(dna, userid))
            conn.commit()
            await ctx.respond(f"{dna} DNA🧬 added to {user1.mention}'s profile!")
    
        

@bot.command(description="Admin command")
async def addxp(ctx, user1: discord.User, xp: int):
        userid=user1.id
        if userid in admins:
            cur.execute('''SELECT dinosaur_id FROM users WHERE user_id=%s''',(userid,))
            dinoid=cur.fetchone()[0]
            cur.execute('''
                UPDATE player_dinosaurs SET xp = xp + %s WHERE player_dinosaur_id = %s''',(xp, dinoid))
            conn.commit()
            await ctx.respond(f"{xp} XP added to {user1.mention}'s dinosaur!")
        else:
            cur.execute('''SELECT dinosaur_id FROM users WHERE user_id=%s''',(userid,))
            dinoid=cur.fetchone()[0]
            cur.execute('''
                UPDATE player_dinosaurs SET xp = xp + %s WHERE player_dinosaur_id = %s''',(xp, dinoid))
            conn.commit()
            await ctx.respond(f"{xp} XP added to {user1.mention}'s dinosaur!")
    

















#------------------------------------HELP-----------------------------------------



@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if bot.user in message.mentions:
        ctx = await bot.get_context(message)
        await help(ctx)
    else:
        await bot.process_commands(message)


#----------------------------------COMMANDS--------------------------------------

# check_stats.py
# Slash/bridge command that shows base stats, moves, and passives for any dinosaur.
# Add this to your main bot file or cog with:
#   from check_stats import setup_check_stats
#   setup_check_stats(bot, get_db_connection)
# where get_db_connection() returns a live psycopg2 connection.

import discord
from discord.ext import bridge


# ── Faction colour map ────────────────────────────────────────────────────────
# Maps faction names to a Discord embed colour.
# Add/adjust entries as you define your factions.
FACTION_COLORS = {
    "Apex":       discord.Color.from_rgb(220, 50,  50),
    "Bastion":    discord.Color.from_rgb(80,  120, 200),
    "Skirmisher": discord.Color.from_rgb(50,  190, 120),
    "Ravager":    discord.Color.from_rgb(190, 60,  180),
    "Sentinel":   discord.Color.from_rgb(230, 180, 40),
    "Vanguard":   discord.Color.from_rgb(40,  180, 210),
    "Phantom":    discord.Color.from_rgb(100, 80,  180),
    "Colossus":   discord.Color.from_rgb(160, 100, 60),
    "Scavenger":  discord.Color.from_rgb(130, 160, 60),
}


# ── Embed builder ─────────────────────────────────────────────────────────────

def build_check_stats_embed(dino_name, faction, info_pic, stats, passives, desc, moves):
    """
    Builds the full stat embed for a dinosaur species.

    Parameters
    ----------
    dino_name : str
    faction   : str
    info_pic  : str   — image URL
    stats     : tuple — (hp, speed, focus,
                         head_attack, body_attack, tail_attack,
                         head_defense, body_defense, tail_defense)
    passives  : list[str]  — passive ability names
    moves     : list[str]  — move names
    """
    from factions import type_chart
    (
        hp, speed, focus,
        head_atk, body_atk, tail_atk,
        head_def, body_def, tail_def,
    ) = stats

    color = FACTION_COLORS.get(faction, discord.Color.greyple())
    icon_url = type_chart[faction]["address"]

    embed = discord.Embed(
        title=dino_name,
        color=color
    )

    # Faction badge in the description
    embed.description = f"**Faction · {faction}**"

    # Full-size dino image
    if info_pic:
        embed.set_image(url=info_pic)

    # ── Base stats ────────────────────────────────────────────────────────────
    embed.add_field(
        name="Base Stats",
        value=(
            "```\n"
            f"{'HP':<14} {hp}\n"
            f"{'Speed':<14} {speed}\n"
            f"{'Focus':<14} {focus}\n"
            "```"
        ),
        inline=False
    )

    # Attack and defense side by side
    embed.add_field(
        name="Attack",
        value=(
            "```\n"
            f"{'Head':<10} {head_atk}\n"
            f"{'Body':<10} {body_atk}\n"
            f"{'Tail':<10} {tail_atk}\n"
            "```"
        ),
        inline=True
    )
    embed.add_field(
        name="Defense",
        value=(
            "```\n"
            f"{'Head':<10} {head_def}\n"
            f"{'Body':<10} {body_def}\n"
            f"{'Tail':<10} {tail_def}\n"
            "```"
        ),
        inline=True
    )

    # ── Moves ─────────────────────────────────────────────────────────────────
    if moves:
        # Format as a clean numbered list
        move_text = "\n".join(f"{i}. {m}" for i, m in enumerate(moves, 1))
        embed.add_field(name=f"Moves", value=move_text, inline=False)
    else:
        embed.add_field(name="Moves", value="None on record.", inline=False)

    # ── Passives ──────────────────────────────────────────────────────────────
    if passives:
        passive_lines = []
        
        for i, passive in enumerate(passives):
            passive_desc = desc[i] if i < len(desc) else "No description available."
            passive_lines.append(f"**• {passive}**\n{passive_desc}")

        passive_text = "\n\n".join(passive_lines)

        embed.add_field(
            name=f"Passive Abilities",
            value=passive_text,
            inline=False
        )
    else:
        embed.add_field(
            name="Passive Abilities",
            value="None on record.",
            inline=False
        )

    embed.set_footer(text="Base stats shown — actual values scale with level and growth.")
    embed.set_thumbnail(url=icon_url)
    return embed


# ── DB fetch ──────────────────────────────────────────────────────────────────

def fetch_dino_data(conn, dino_name: str):
    """
    Fetches all data needed for the check_stats embed.
    Returns None if the dinosaur name isn't found.

    Returns
    -------
    dict with keys: faction, info_pic, stats (tuple), passives (list), moves (list)
    """
    cur = conn.cursor()
    print(dino_name)

    # 1. Basic info
    cur.execute(
        "SELECT dinosaur_id, faction, info_pic FROM dinosaurs WHERE LOWER(dinosaur_name) = LOWER(%s)",
        (dino_name,)
    )
    row = cur.fetchone()
    if not row:
        return None

    dinosaur_id, faction, info_pic = row

    # 2. Base stats
    cur.execute(
        """
        SELECT hp, speed, focus,
               head_attack, body_attack, tail_attack,
               head_defense, body_defense, tail_defense
        FROM base_pvp_stats
        WHERE dinosaur_id = %s
        """,
        (dinosaur_id,)
    )
    stats_row = cur.fetchone()
    
    stats = stats_row if stats_row else (0,) * 9

    # 3. Passives
    cur.execute(
        "SELECT name, description FROM passives WHERE dinosaur_id = %s ORDER BY name",
        (dinosaur_id,)
    )
    row = cur.fetchall()
    passives = [r[0] for r in row]
    desc = [r[1] for r in row]

    # 4. Moves
    cur.execute(
        "SELECT move_name FROM moves WHERE dinosaur_id = %s ORDER BY move_name",
        (dinosaur_id,)
    )
    moves = [r[0] for r in cur.fetchall()]

    return {
        "faction":  faction,
        "info_pic": info_pic,
        "stats":    stats,
        "passives": passives,
        "desc": desc,
        "moves":    moves,
    }


# ── Command registration ──────────────────────────────────────────────────────


@bot.bridge_command(
    name="check_stats",
    description="View base stats, moves, and passives for any dinosaur."
)
async def check_stats(ctx, dinosaur_name: str):
    await ctx.defer()   # gives us time to query the DB without timing out


    data = fetch_dino_data(conn, dinosaur_name)


    if data is None:
        await ctx.respond(
            embed=discord.Embed(
                description=f"No dinosaur named **{dinosaur_name}** was found.",
                color=discord.Color.from_rgb(226, 75, 74)
            )
        )
        return


    embed = build_check_stats_embed(
        dino_name=dinosaur_name.title(),
        faction=data["faction"],
        info_pic=data["info_pic"],
        stats=data["stats"],
        passives=data["passives"],
        desc=data["desc"],
        moves=data["moves"],
    )
    await ctx.respond(embed=embed)



class HelpView(View):
    def __init__(self, pages, ctx):
        super().__init__(timeout=60)
        self.pages = pages
        self.ctx = ctx
        self.current_page = 0

    def get_embed(self):
        page = self.pages[self.current_page]
        embed = discord.Embed(
            title=page["title"],
            color=discord.Color.green()
        )
        for name, desc in page["commands"]:
            embed.add_field(name=name, value=desc, inline=False)
        embed.set_footer(text=f"Page {self.current_page + 1} of {len(self.pages)}")
        return embed

    @discord.ui.button(label="⬅️ Prev", style=discord.ButtonStyle.secondary)
    async def previous(self, button, interaction: discord.Interaction):
        if interaction.user != self.ctx.author:
            return await interaction.response.send_message("This menu isn't yours.", ephemeral=False)
        self.current_page = (self.current_page - 1) % len(self.pages)
        await interaction.response.edit_message(embed=self.get_embed(), view=self)

    @discord.ui.button(label="➡️ Next", style=discord.ButtonStyle.secondary)
    async def next(self, button, interaction: discord.Interaction):
        if interaction.user != self.ctx.author:
            return await interaction.response.send_message("This menu isn't yours.", ephemeral=False)
        self.current_page = (self.current_page + 1) % len(self.pages)
        await interaction.response.edit_message(embed=self.get_embed(), view=self)

@bot.bridge_command(name="commands", description="Show all available commands categorized neatly.")
async def commands(ctx):
    pages = [
        {
            "title": "🦕 Getting Started",
            "commands": [
                ("/start", "Begin your dinosaur journey."),
                ("/choose_region", "Select a fossil formation region to explore."),
                ("/choose_dino", "Pick your starter dinosaur from your chosen region."),
                ("/profile", "View your player profile, level, DNA, and selected dino."),
            ]
        },
        {
            "title": "🧭 Exploration & Progression",
            "commands": [
                ("/explore", "Explore the map and encounter ambients.")
                
            ]
        },
        {
            "title": "📊 Dinosaur Management",
            "commands": [
                ("/dinosaurs", "View all your owned dinosaurs and their mutations."),
                ("/info", "View detailed info about your currently selected dinosaur."),
                ("/build_team", "Assign up to 3 dinosaurs to your team for battles."),
                ("/team", "See your active team’s stats, mutations, and moves."),
                ("/select", "Select one of your dinosaurs to interact with."),
            ]
        },
        {
            "title": "🧬 Mutations & Passives",
            "commands": [
                ("/mutations", "View all mutations available to your selected dinosaur."),
                ("/mutate", "Apply an unlocked mutation to your dinosaur."),
                ("/passives", "View all passive abilities for your dinosaur."),
                ("/set_passive", "Assign a passive ability if requirements are met."),
            ]
        },
        {
            "title": "🪓 Moves & Abilities",
            "commands": [
                ("/learn", "Learn a move in slot 1, 2, or 3 if requirements are met."),
                ("/moves", "See all available moves with level and mutation needs."),
            ]
        }
    ]

    view = HelpView(pages, ctx)
    await ctx.respond(embed=view.get_embed(), view=view)

@bot.slash_command(name="help", description="Learn how to play the bot!")
async def help(ctx):
    pages = tutorial_pages
    view = HelpView(pages, ctx)
    await ctx.respond(embed=view.get_embed(), view=view)


#-------------START----------------------------------------------
@bot.bridge_command(description="Get registered on the bot!")
async def start(ctx):
    user_id = ctx.author.id
    try:
        # Check if user already exists
        cur.execute("SELECT user_id FROM users WHERE user_id = %s", (user_id,))
        if cur.fetchone() is None:
            # Insert new user with default level 1 and NULL region & dinosaur
            cur.execute("INSERT INTO users (user_id, level, region_id, dinosaur_id, dna) VALUES (%s, %s, %s, %s, %s)",
                        (user_id, 1, None, None, 1000))
            conn.commit()
            await ctx.respond(f"Welcome, {ctx.author.name}! You have been registered. Use /choose_region and /choose_dino to begin your adventure!", ephemeral=False)
        else:
            await ctx.respond("You are already registered.", ephemeral=False)
    except Exception as e:
        await ctx.respond(f"Error registering user: {e}", ephemeral=False)

#------------------------------------------------------------------




#-----------------------SELECT REGION-------------------------------------- ALL DONE!


class RegionView(discord.ui.View):
    def __init__(self, ctx, regions):
        super().__init__(timeout=60)
        self.ctx = ctx
        self.regions = regions
        self.page = 0

    def make_embed(self):
        region = self.regions[self.page]
        region_id = region[0]
        region_name = region[1]
        region_link = region[2]
        region_desc = region[3]

        embed = discord.Embed(
            title="Choose Your Region",
            description=f"**{region_name}**",
            color=discord.Color.blue()
        )
        embed.add_field(name="Description: ",value=region_desc)
        embed.set_footer(text=f"Page {self.page + 1}/{len(self.regions)}")

        # Assuming each region has a corresponding image URL, e.g., stored or derived
        image_url = region_link
        embed.set_image(url=image_url)

        return embed

    @discord.ui.button(label="⏮️ Prev", style=discord.ButtonStyle.secondary)
    async def prev(self, button: discord.ui.Button, interaction: discord.Interaction):
        if self.page > 0:
            self.page -= 1
            embed = self.make_embed()
            await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Select", style=discord.ButtonStyle.success)
    async def select(self, button: discord.ui.Button, interaction: discord.Interaction):
        user_id = self.ctx.author.id
        region_id = self.regions[self.page][0]
        try:
            cur.execute(
                "UPDATE users SET region_id = %s WHERE user_id = %s",
                (region_id, user_id)
            )
            conn.commit()
            await interaction.response.send_message(
                f"Region set to **{self.regions[self.page][1]}**!", ephemeral=False
            )
        except Exception as e:
            await interaction.response.send_message(
                "Failed to update region. Try again later.", ephemeral=False
            )
        self.stop()

    @discord.ui.button(label="Next ⏭️", style=discord.ButtonStyle.secondary)
    async def next(self, button: discord.ui.Button, interaction: discord.Interaction):
        if self.page < len(self.regions) - 1:
            self.page += 1
            embed = self.make_embed()
            await interaction.response.edit_message(embed=embed, view=self)


@bot.bridge_command(description="Select a region to play in!")
async def choose_region(ctx):

    # Get all regions
    cur.execute("""
        SELECT region_id, region_name, url, description
        FROM regions
        ORDER BY region_id
    """)
    region_rows = cur.fetchall()

    if not region_rows:
        await ctx.respond("No regions available.", ephemeral=False)
        return

    regions = []

    # For each region, fetch dinosaurs belonging to it
    for region_id, region_name, url, description in region_rows:

        cur.execute("""
            SELECT dinosaur_name
            FROM dinosaurs
            WHERE region_id = %s
            ORDER BY dinosaur_id
        """, (region_id,))

        dinos = cur.fetchall()

        # Convert rows into a list of names
        dinosaur_names = [dino[0] for dino in dinos]

        # Add dinosaur list into description
        if dinosaur_names:
            dino_text = "\n".join([f"• {name}" for name in dinosaur_names])
        else:
            dino_text = "No dinosaurs available."

        full_description = (
            f"{description}\n\n"
            f"**Available Dinosaurs:**\n{dino_text}"
        )

        regions.append((
            region_id,
            region_name,
            url,
            full_description
        ))

    print(regions)

    view = RegionView(ctx, regions)
    embed = view.make_embed()

    await ctx.respond(
        "Pick your region:",
        embed=embed,
        view=view,
        ephemeral=False
    )

#---------------------------SELECT DINO-------------------------------------------------




class DinoView(discord.ui.View):
    def __init__(self, ctx, dinos, user_id, user_dna):
        super().__init__(timeout=60)
        self.ctx      = ctx
        self.dinos    = dinos       # list of dicts built in choose_dino
        self.user_id  = user_id
        self.user_dna = user_dna
        self.page     = 0
        self.message  = None

    def current(self):
        return self.dinos[self.page]

    def make_embed(self):
        """Return the pre-built stats embed for the current page, with DNA cost appended."""
        dino  = self.current()
        embed = dino["embed"]       # already built by build_check_stats_embed in choose_dino

        # Remove any existing DNA field so we don't duplicate it on navigation
        embed.clear_fields()

        # Re-add all stat fields by rebuilding — simplest approach is to just
        # call fetch_dino_data again, but since we already have the embed built
        # with all fields, we only need to patch the DNA cost field.
        # Instead, store stats on the dict and rebuild cleanly here.
        data = dino["data"]         # raw fetch result stored by choose_dino


        fresh = build_check_stats_embed(
            dino_name=dino["dinosaur_name"].title(),
            faction=data["faction"],
            info_pic=data["info_pic"],
            stats=data["stats"],
            passives=data["passives"],
            desc=data["desc"],
            moves=data["moves"],
        )
        fresh.add_field(
            name="DNA Required",
            value=f"{dino['dna_cost']} 🧬  {'✅ Affordable' if self.user_dna >= dino['dna_cost'] else '❌ Not enough DNA'}",
            inline=False
        )
        fresh.set_footer(text=f"Page {self.page + 1}/{len(self.dinos)}  ·  Your DNA: {self.user_dna} 🧬")
        return fresh

    # ── Buttons ───────────────────────────────────────────────────────────────

    @discord.ui.button(label="⏮️ Prev", style=discord.ButtonStyle.secondary)
    async def prev(self, button: discord.ui.Button, interaction: discord.Interaction):
        if self.page > 0:
            self.page -= 1
        else:
            self.page = len(self.dinos) - 1   # wrap around
        await interaction.response.edit_message(embed=self.make_embed(), view=self)

    @discord.ui.button(label="✅ Select", style=discord.ButtonStyle.success)
    async def select(self, button: discord.ui.Button, interaction: discord.Interaction):
        dino = self.current()
        dino_id       = dino["dinosaur_id"]
        dinosaur_name = dino["dinosaur_name"]
        dna_cost      = dino["dna_cost"]

        if self.user_dna < dna_cost:
            await interaction.response.send_message(
                f"You don't have enough DNA! You need **{dna_cost} 🧬** but only have **{self.user_dna} 🧬**.",
                ephemeral=True
            )
            return

        try:
            # Fetch food type
            cur.execute("SELECT food_type FROM dinosaurs WHERE dinosaur_id = %s", (dino_id,))
            stats = cur.fetchone()
            if not stats:
                await interaction.response.send_message("Dino data missing!", ephemeral=True)
                return
            foodtype = stats[0]

            # Insert into player_dinosaurs
            cur.execute(
                """
                INSERT INTO player_dinosaurs (
                    user_id, dinosaur_id, dinosaur_name,
                    level, xp, growth_stage, mutation1_id, mutation2_id, mutation3_id,
                    food_type
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING player_dinosaur_id
                """,
                (self.user_id, dino_id, dinosaur_name, 1, 0, "Juvenile", None, None, None, foodtype)
            )
            new_player_dino_id = cur.fetchone()[0]

            # Fetch base stats for PvP
            cur.execute(
                """
                SELECT hp, speed, focus,
                       head_attack, body_attack, tail_attack,
                       head_defense, body_defense, tail_defense
                FROM base_pvp_stats WHERE dinosaur_id = %s
                """,
                (dino_id,)
            )
            base = cur.fetchone()
            if not base:
                await interaction.response.send_message("Base PvP stats missing!", ephemeral=True)
                return

            (
                base_hp, base_speed, base_focus,
                base_head_atk, base_body_atk, base_tail_atk,
                base_head_def, base_body_def, base_tail_def,
            ) = base

            level = 1
            momentum = 0

            # Insert PvP stats at level 1
            cur.execute(
                """
                INSERT INTO pvp_stats (
                    player_dinosaur_id, hp, speed, focus,
                    head_attack, body_attack, tail_attack,
                    head_defense, body_defense, tail_defense, slot
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0)
                """,
                (
                    new_player_dino_id,
                    calculate_health(base_hp, level),
                    calculate_speed(base_speed, level, momentum),
                    calculate_focus(base_focus, level),
                    calculate_attack(base_head_atk, level, momentum),
                    calculate_attack(base_body_atk, level, momentum),
                    calculate_attack(base_tail_atk, level, momentum),
                    calculate_defense(base_head_def, level, momentum),
                    calculate_defense(base_body_def, level, momentum),
                    calculate_defense(base_tail_def, level, momentum),
                )
            )

            # Deduct DNA and update selected dino
            cur.execute(
                "UPDATE users SET dinosaur_id = %s, dna = dna - %s WHERE user_id = %s",
                (new_player_dino_id, dna_cost, self.user_id)
            )
            conn.commit()

            await interaction.response.send_message(
                f"You selected **{dinosaur_name}**! Your dinosaur has been registered. 🦕",
                ephemeral=False
            )
            self.stop()

        except Exception as e:
            print("Error during dinosaur selection:", e)
            await interaction.response.send_message(
                "Something went wrong while registering your dinosaur.", ephemeral=True
            )

    @discord.ui.button(label="Next ⏭️", style=discord.ButtonStyle.secondary)
    async def next(self, button: discord.ui.Button, interaction: discord.Interaction):
        if self.page < len(self.dinos) - 1:
            self.page += 1
        else:
            self.page = 0   # wrap around
        await interaction.response.edit_message(embed=self.make_embed(), view=self)


# ── choose_dino command ───────────────────────────────────────────────────────

@bot.bridge_command(description="Select a dinosaur to play as!")
async def choose_dino(ctx):
    user_id = ctx.author.id

    try:
        cur.execute("SELECT region_id, dna FROM users WHERE user_id = %s", (user_id,))
        result = cur.fetchone()

        if result is None:
            await ctx.respond("You're not registered. Use `/start` first.")
            return

        region_id, user_dna = result

        cur.execute(
            """
            SELECT dinosaur_id, dinosaur_name, region_name, dna_cost, info_pic
            FROM dinosaurs
            WHERE region_id = %s
            """,
            (region_id,)
        )
        dinos_raw = cur.fetchall()

        if not dinos_raw:
            await ctx.respond("No dinosaurs available for your region.")
            return

        dinos = []
        for dino_id, dino_name, region_name, dna_cost, info_pic in dinos_raw:
            data = fetch_dino_data(conn, dino_name)

            if data is not None:
                embed = build_check_stats_embed(
                    dino_name=dino_name.title(),
                    faction=data["faction"],
                    info_pic=data["info_pic"],
                    stats=data["stats"],
                    passives=data["passives"],
                    desc=data["desc"],
                    moves=data["moves"],
                )
            else:
                embed = discord.Embed(
                    title=dino_name.title(),
                    description="No stats available.",
                    color=discord.Color.blurple()
                )
                if info_pic:
                    embed.set_image(url=info_pic)

            dinos.append({
                "dinosaur_id":   dino_id,
                "dinosaur_name": dino_name,
                "region_name":   region_name,
                "dna_cost":      dna_cost,
                "info_pic":      info_pic,
                "embed":         embed,
                "data":          data,   # kept so DinoView can rebuild without re-querying
            })

        view = DinoView(ctx, dinos, user_id, user_dna)

        await ctx.respond(
            embed=view.make_embed(),
            view=view,
        )

    except Exception as e:
        await ctx.respond("Something went wrong.")
        print("DB error in choose_dino:", e)




#-----------------------PROFILE---------------------------


@bot.bridge_command()
async def profile(ctx):
    # Execute the query
    cur.execute("""
        SELECT u.region_id, u.dinosaur_id, u.level, pd.dinosaur_name, r.region_name, u.dna
        FROM users u
        JOIN player_dinosaurs pd ON u.dinosaur_id = pd.player_dinosaur_id
        JOIN regions r ON u.region_id = r.region_id
        WHERE u.user_id = %s
    """, (ctx.author.id,))

    result = cur.fetchone()

    if result is None:
        await ctx.respond("You don't have a profile yet. Start your journey with `/start`!", ephemeral=False)
        return

    region_id, dinosaur_id, level, dinosaur_name, region_name, dna = result

    embed = discord.Embed(
        title=f"{ctx.author.display_name}'s Profile",
        color=discord.Color.green()
    )

    embed.set_thumbnail(url=ctx.author.avatar.url if ctx.author.avatar else discord.Embed.Empty)

    embed.add_field(name="🦖 Current Dinosaur", value=f"**{dinosaur_name}** (ID: {dinosaur_id})", inline=False)
    embed.add_field(name="🌍 Current Region", value=f"**{region_name}** (ID: {region_id})", inline=False)
    embed.add_field(name="📈 Level", value=f"**{level}**", inline=False)
    embed.add_field(name="🧬 DNA", value=f"**{dna}**", inline=False)

    await ctx.respond(embed=embed, ephemeral=False)


#---------------------------SELECTED DINO INFO----------------------------

@bot.bridge_command()
async def info(ctx, dino_id: int = None):
    if dino_id is not None:
        # Get dinosaur info and owner by player_dinosaur_id
        cur.execute("""
            SELECT pd.player_dinosaur_id, pd.level, pd.dinosaur_name, pd.xp,
                   m1.name, m2.name, m3.name,
                   pd.user_id,
                    d.info_pic, pd.growth_stage, d.xpmult
            FROM player_dinosaurs pd
            JOIN dinosaurs d ON d.dinosaur_id = pd.dinosaur_id
            LEFT JOIN mutations m1 ON pd.mutation1_id = m1.id
            LEFT JOIN mutations m2 ON pd.mutation2_id = m2.id
            LEFT JOIN mutations m3 ON pd.mutation3_id = m3.id
            WHERE pd.player_dinosaur_id = %s AND pd.user_id = %s
        """, (dino_id, ctx.author.id))
    else:
        # Use current equipped dinosaur
        cur.execute("""
            SELECT pd.player_dinosaur_id, pd.level, pd.dinosaur_name, pd.xp,
                   m1.name, m2.name, m3.name,
                   u.user_id,
                d.info_pic, pd.growth_stage, d.xpmult
                   
            FROM users u
            JOIN player_dinosaurs pd ON u.dinosaur_id = pd.player_dinosaur_id
            JOIN dinosaurs d ON d.dinosaur_id = pd.dinosaur_id
            LEFT JOIN mutations m1 ON pd.mutation1_id = m1.id
            LEFT JOIN mutations m2 ON pd.mutation2_id = m2.id
            LEFT JOIN mutations m3 ON pd.mutation3_id = m3.id
            
            WHERE u.user_id = %s
        """, (ctx.author.id,))

    result = cur.fetchone()
    print(result)

    if result is None:
        await ctx.respond("Dinosaur not found. Make sure the ID is correct or the dino belongs to you.", ephemeral=False)
        return

    (
        dinosaur_id, level, dinosaur_name, xp,
        mutation1, mutation2, mutation3,
        owner_id,
         img_url, growth, xpmult
    ) = result
    
    owner=None
    try:
        owner = ctx.guild.get_member(owner_id) if owner_id else None
    except:
        pass

    moves = None
    cur.execute('''
                    SELECT m1.move_name, m2.move_name, m3.move_name, p.passive
                FROM player_dinosaurs pd
                LEFT JOIN pvp_stats p ON p.player_dinosaur_id = pd.player_dinosaur_id
                LEFT JOIN moves m1 ON p.move1_id = m1.move_id
                LEFT JOIN moves m2 ON p.move2_id = m2.move_id
                LEFT JOIN moves m3 ON p.move3_id = m3.move_id
                WHERE pd.player_dinosaur_id = %s
                        ''',(dinosaur_id,))
    result = cur.fetchone()
    if result[0]:
        moves = result

    embed = discord.Embed(
        title=f"🦖 Dinosaur Info — {dinosaur_name}",
        description = (
            f"ID: `{dinosaur_id}` | "
            f"Level: **{level if level < 30 else 'Max Level!'}** | "
            f"XP: `{xp}"
            f"{' / ' + str(int(10*level*level*(1+xpmult)/20)) if level < 30 else ''}`"
        ),
        color=discord.Color.green()
    )

    embed.add_field(name="🧬 Mutation 1", value=mutation1 or "*None*", inline=True)
    embed.add_field(name="🧬 Mutation 2", value=mutation2 or "*None*", inline=True)
    embed.add_field(name="🧬 Mutation 3", value=mutation3 or "*None*", inline=True)

   
    

    if moves:
        embed.add_field(name="Move 1", value=moves[0] or "*None*", inline=True)
        embed.add_field(name="Move 2", value=moves[1] or "*None*", inline=True)
        embed.add_field(name="Move 3", value=moves[2] or "*None*", inline=True)
        embed.add_field(name="Passive", value=(moves[3] if moves[3] else "*None*"), inline=True)
    else:
        embed.add_field(name="Battle", value=f"Not registered for PvP", inline=False)
    embed.add_field(name="🌱 Growth", value=f"{growth}", inline=False)

    


    if owner:
        embed.set_footer(text=f"Owned by {owner.display_name}", icon_url=owner.avatar.url if owner.avatar else None)
    else:
        embed.set_footer(text="Owner unknown")
    embed.set_image(url=img_url)

    await ctx.respond(embed=embed)





#----------------------LIST OF DINOS---------------------------------------
@bot.bridge_command(name="dinosaurs", description="View your owned dinosaurs and their mutations.")
async def dinosaurs(ctx):
    user_id = ctx.author.id
    cur = conn.cursor()

    # Get user's dinosaurs
    cur.execute("""
    SELECT pd.player_dinosaur_id, pd.dinosaur_name, pd.level, 
           pd.mutation1_id, pd.mutation2_id, pd.mutation3_id, 
           u.dinosaur_id, d.info_pic
    FROM player_dinosaurs pd
    JOIN users u ON u.user_id = pd.user_id
    JOIN dinosaurs d ON d.dinosaur_id = pd.dinosaur_id
    WHERE pd.user_id = %s
    ORDER BY pd.level DESC
""", (user_id,))

    dinos = cur.fetchall()

    if not dinos:
        return await ctx.respond("You don't own any dinosaurs yet.", ephemeral=False)

    pages_list = []
    
    for dino in dinos:
        player_dino_id, name, level, m1, m2, m3, selected, img_url = dino

        # Get mutation names
        def get_mutation(mid):
            if mid:
                cur.execute("SELECT name FROM mutations WHERE id = %s", (mid,))
                res = cur.fetchone()
                return res[0] if res else "❓ Unknown"
            return "None"

        mut1 = get_mutation(m1)
        mut2 = get_mutation(m2)
        mut3 = get_mutation(m3)

        embed = discord.Embed(title=f"🦕 {name} (Level : {level if level<30 else 'Max Level!'})",
                      description=f"**ID:** `{player_dino_id}`\n{'✅ Selected' if (selected==player_dino_id) else ''}",
                      color=discord.Color.green())
        embed.add_field(name="Mutation 1", value=mut1, inline=True)
        embed.add_field(name="Mutation 2", value=mut2, inline=True)
        embed.add_field(name="Mutation 3", value=mut3, inline=True)
        embed.set_image(url=img_url)

        pages_list.append(embed)

    paginator = pages.Paginator(pages=pages_list, show_disabled=True, use_default_buttons=True)
    await paginator.respond(ctx, ephemeral=False)








#-------------------------BATTLE--------------------------------------------

#-------------------------BUILD TEAM----------------------------------------
@bot.bridge_command()
async def build_team(ctx, dino1_id: int, dino2_id: int = None, dino3_id: int = None):
    user_id = ctx.author.id

    # Only include non-None IDs
    dino_ids = [dino1_id] + ([dino2_id] if dino2_id is not None else []) + ([dino3_id] if dino3_id is not None else [])

    # 1. Check ownership
    placeholders = ','.join(['%s'] * len(dino_ids))
    ordering = ' '.join([f"WHEN %s THEN {i+1}" for i in range(len(dino_ids))])
    order_args = tuple(dino_ids)

    cur.execute(f"""
        SELECT player_dinosaur_id, level, dinosaur_id
        FROM player_dinosaurs
        WHERE user_id = %s AND player_dinosaur_id IN ({placeholders})
        ORDER BY CASE player_dinosaur_id {ordering} ELSE {len(dino_ids)+1} END
    """, (user_id, *dino_ids, *order_args))

    rows = cur.fetchall()
    if len(rows) != len(dino_ids):
        await ctx.respond("You do not own all the specified dinosaurs.", ephemeral=False)
        return

    # Reset previous team
    cur.execute("""
        UPDATE player_dinosaurs
        SET in_team = 0
        WHERE user_id = %s
    """, (user_id,))
    cur.execute("""
        UPDATE pvp_stats
        SET slot = 0
        WHERE player_dinosaur_id IN (
            SELECT player_dinosaur_id FROM player_dinosaurs WHERE user_id = %s
        )
    """, (user_id,))

    # Prepare embed
    embed = discord.Embed(title="Team Built Successfully", color=discord.Color.green())
    embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.display_avatar.url)

    # Process each dino
    for slot_index, row in enumerate(rows):
        player_dino_id, level, species_id = row
        slot_number = slot_index + 1

        # Fetch base stats
        cur.execute("""
            SELECT hp, speed, focus, 
                   head_attack, body_attack, tail_attack,
                   head_defense, body_defense, tail_defense
            FROM base_pvp_stats
            WHERE dinosaur_id = %s
        """, (species_id,))
        base = cur.fetchone()
        if not base:
            continue

        (base_hp, base_speed, base_focus, 
         base_head_attack, base_body_attack, base_tail_attack,
         base_head_def, base_body_def, base_tail_def) = base

        # Derived stats (momentum = 0)
        head_attack = calculate_attack(base_head_attack, level, 0)
        body_attack = calculate_attack(base_body_attack, level, 0)
        tail_attack = calculate_attack(base_tail_attack, level, 0)

        head_def = calculate_defense(base_head_def, level, 0)
        body_def = calculate_defense(base_body_def, level, 0)
        tail_def = calculate_defense(base_tail_def, level, 0)

        focus = calculate_focus(base_focus, level)



        hp = calculate_health(base_hp, level)
        speed = calculate_speed(base_speed, level, 0)

        # Insert/update PvP stats
        cur.execute("""
            INSERT INTO pvp_stats (
                player_dinosaur_id, hp, speed, focus, 
                head_attack, body_attack, tail_attack,
                head_defense, body_defense, tail_defense, slot
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (player_dinosaur_id) DO UPDATE SET
                hp = EXCLUDED.hp,
                speed = EXCLUDED.speed,
                focus = EXCLUDED.focus,
                head_attack = EXCLUDED.head_attack,
                body_attack = EXCLUDED.body_attack,
                tail_attack = EXCLUDED.tail_attack,
                head_defense = EXCLUDED.head_defense,
                body_defense = EXCLUDED.body_defense,
                tail_defense = EXCLUDED.tail_defense,
                slot = EXCLUDED.slot
        """, (
            player_dino_id, hp, speed, focus, 
            head_attack, body_attack, tail_attack,
            head_def, body_def, tail_def, slot_number
        ))

        # Mark dino as in team
        cur.execute("""
            UPDATE player_dinosaurs
            SET in_team = 1
            WHERE player_dinosaur_id = %s
        """, (player_dino_id,))

        embed.add_field(name=f"Dino ID: {player_dino_id}", value=f"Level: {level} (Slot {slot_number})", inline=False)

    conn.commit()
    await ctx.respond(embed=embed, ephemeral=False)





#----------------------------------------------------------VIEW TEAM-----------------------------------------------------------------------------
from discord.ui import View, Button
from discord import Embed, Interaction
from discord.ext import commands

class TeamPageView(View):
    def __init__(self, pages):
        super().__init__(timeout=300)  # 5 minutes
        self.pages = pages
        self.current = 0

        # Disable Prev on first page
        self.prev_button.disabled = True
        if len(self.pages) <= 1:
            self.next_button.disabled = True

    @discord.ui.button(label="Previous", style=discord.ButtonStyle.secondary)
    async def prev_button(self, button: Button, interaction: Interaction):
        self.current -= 1
        if self.current <= 0:
            self.prev_button.disabled = True
        self.next_button.disabled = False

        await interaction.response.edit_message(embed=self.pages[self.current], view=self)

    @discord.ui.button(label="Next", style=discord.ButtonStyle.primary)
    async def next_button(self, button: Button, interaction: Interaction):
        self.current += 1
        if self.current >= len(self.pages) - 1:
            self.next_button.disabled = True
        self.prev_button.disabled = False

        await interaction.response.edit_message(embed=self.pages[self.current], view=self)


@bot.bridge_command(name="team", description="View your current team and their stats.")
async def team(ctx):
    user_id = ctx.author.id
    cur = conn.cursor()

    # Get team dinosaurs
    cur.execute("""
        SELECT pd.player_dinosaur_id, pd.dinosaur_name, pd.level,
       ps.hp, ps.speed, ps.focus,
       ps.head_attack, ps.body_attack, ps.tail_attack,
       ps.head_defense, ps.body_defense, ps.tail_defense,
       ps.move1_id, ps.move2_id, ps.move3_id,
       pd.mutation1_id, pd.mutation2_id, pd.mutation3_id,
       d.info_pic, ps.passive
        FROM player_dinosaurs pd
        JOIN pvp_stats ps ON pd.player_dinosaur_id = ps.player_dinosaur_id
        JOIN dinosaurs d ON pd.dinosaur_id = d.dinosaur_id
        WHERE pd.user_id = %s AND pd.in_team = 1
        ORDER BY ps.slot
        LIMIT 3
    """, (user_id,))
    dinos = cur.fetchall()

    if not dinos:
        return await ctx.respond("You don’t have any dinosaurs in your team.", ephemeral=False)

    pages = []
    for dino in dinos:
        (
            dino_id, name, level, hp, speed, focus, 
            atk_head, atk_body, atk_tail, def_head, def_body, def_tail,
            move1_id, move2_id, move3_id,
            mut1_id, mut2_id, mut3_id, img_url, passive
        ) = dino

        # Get move names
        move_ids = [move1_id, move2_id, move3_id]
        moves = []
        for move_id in move_ids:
            cur.execute(f"""
                SELECT move_id, move_name FROM moves
                WHERE move_id = %s
            """, (move_id,))
            move = cur.fetchone()
            moves.append(move)
        

        # Get mutation names
        mut_ids = [mut1_id, mut2_id, mut3_id]
        mutations = []
        
        for mut_id in mut_ids:
                cur.execute(f"""
                    SELECT id, name FROM mutations
                    WHERE id = %s
                """, (mut_id,))
                mut = cur.fetchone()
                mutations.append(mut)

        embed = Embed(
            title=f"{name} (Level : {level if level<30 else 'Max Level!'}) | ID: {dino_id}",
            description=f"🦖 **Stats for PvP:**",
            color=discord.Color.green()
        )

        embed.add_field(name="Core Stats", value=(
            f"**HP:** {hp}\n**Speed:** {speed}\n**Focus:** {focus}\n"
        ), inline=True)

        embed.add_field(name="Attack", value=(
            f"Head: {atk_head}\nBody: {atk_body}\nTail: {atk_tail}"
        ), inline=True)

        embed.add_field(name="Defense", value=(
            f"Head: {def_head}\nBody: {def_body}\nTail: {def_tail}"
        ), inline=True)

        embed.add_field(name="Moves", value="\n".join(
            [f"{i+1}. {moves[i][1]}" for i in range(3)]
        ), inline=False)

        embed.add_field(
            name="Mutations",
            value="\n".join(
                f"{i+1}. {mutations[i][1] if mutations[i] else 'None'}"
                for i in range(3)
            ),
            inline=False
        )
        embed.set_image(url=img_url)
        embed.add_field(name="Passive Ability", value=passive or "None", inline=False)


        pages.append(embed)

    await ctx.respond(embed=pages[0], view=TeamPageView(pages), ephemeral=False)



#----------------------------------------------------------AVAILABLE MOVES-----------------------------------------------------------------------
from discord.ui import View, Button
from math import ceil

MOVES_PER_PAGE = 5

class MovesPaginationView(View):
    def __init__(self, user_id, dino_name, moves):
        super().__init__(timeout=60)
        self.user_id = user_id
        self.dino_name = dino_name
        self.moves = moves
        self.page = 0
        self.total_pages = ceil(len(moves) / MOVES_PER_PAGE)

        self.update_buttons()

    def update_buttons(self):
        self.clear_items()
        if self.page > 0:
            self.add_item(Button(label="Previous", style=discord.ButtonStyle.primary, custom_id="prev"))
        if self.page < self.total_pages - 1:
            self.add_item(Button(label="Next", style=discord.ButtonStyle.primary, custom_id="next"))

    async def interaction_check(self, interaction):
        return interaction.user.id == self.user_id

    async def on_timeout(self):
        self.clear_items()
        self.stop()

    async def interaction_callback(self, interaction):
        if interaction.data["custom_id"] == "prev":
            self.page -= 1
        elif interaction.data["custom_id"] == "next":
            self.page += 1
        self.update_buttons()
        embed = self.build_embed()
        await interaction.response.edit_message(embed=embed, view=self)

    def build_embed(self):
        embed = discord.Embed(
            title=f"Available Moves for {self.dino_name} (Page {self.page + 1}/{self.total_pages})",
            color=discord.Color.teal()
        )
        start = self.page * MOVES_PER_PAGE
        end = start + MOVES_PER_PAGE
        for move in self.moves[start:end]:
            move_name, level_required, mutation_id, mutation_name, move_id, desc = move
            mutation_text = f"Mutation: **{mutation_name}**" if mutation_id else "No mutation required"
            embed.add_field(
                name=move_name+f" | ID: {move_id}",
                value=f"Level: **{level_required}**\n{mutation_text}\nDescription - {desc}\n",
                inline=False
            )
            embed.set_image(url="https://media.discordapp.net/attachments/1255081127560089600/1377383062517710969/8193165.png?ex=6838c370&is=683771f0&hm=3f5f2c1495eb0b9dcf09ba8d07009b7b79fe668604db610b5fe75fbf0d6f279d&=&format=webp&quality=lossless&width=559&height=559")
        return embed

@bot.bridge_command(name="moves", description="Show all moves associated with your selected dinosaur.")
async def moves(ctx):
    user_id = ctx.author.id
    cur = conn.cursor()

    # Get the user's selected dinosaur
    cur.execute("""
        SELECT pd.dinosaur_id, pd.dinosaur_name
        FROM player_dinosaurs pd
        JOIN users u ON u.dinosaur_id = pd.player_dinosaur_id
        WHERE u.user_id = %s

    """, (user_id,))
    selected = cur.fetchone()

    if not selected:
        return await ctx.respond("You don't have a selected dinosaur.", ephemeral=False)

    dino_id, dino_name = selected
    print (dino_id)

    # Fetch moves associated with the dinosaur
    cur.execute("""
        SELECT m.move_name, m.level, m.mutation_id, mut.name, m.move_id, m.info
        FROM moves m
        LEFT JOIN mutations mut ON m.mutation_id = mut.id
        WHERE m.dinosaur_id = %s
        ORDER BY m.move_id ASC
    """, (dino_id,))
    moves = cur.fetchall()

    if not moves:
        return await ctx.respond(f"{dino_name} has no associated moves.", ephemeral=False)

    view = MovesPaginationView(user_id, dino_name, moves)
    embed = view.build_embed()
    await ctx.respond(embed=embed, view=view, ephemeral=False)




#----------------------------------------------------------LEARN MOVE----------------------------------------------------------------------------
@bot.bridge_command()
async def learn(ctx, move_id: int, slot: int):
    if slot not in [1, 2, 3]:
        return await ctx.respond("Invalid move slot. Choose 1, 2, or 3.", ephemeral=False)

    user_id = ctx.author.id
    cur = conn.cursor()

    # Step 1: Get selected dinosaur
    cur.execute("""
    SELECT u.dinosaur_id, pd.dinosaur_id, pd.level, pd.mutation1_id, pd.mutation2_id, pd.mutation3_id
    FROM users u
    JOIN player_dinosaurs pd ON u.dinosaur_id = pd.player_dinosaur_id
    WHERE u.user_id = %s
""", (user_id,))

    dino = cur.fetchone()

    if not dino:
        return await ctx.respond("You don't have a selected dinosaur.", ephemeral=False)

    player_dino_id, species_id, level, mut1, mut2, mut3 = dino

    # Step 2: Check move eligibility
    cur.execute("""
        SELECT dinosaur_id, level, mutation_id
        FROM moves
        WHERE move_id = %s
    """, (move_id,))
    move = cur.fetchone()

    if not move:
        return await ctx.respond("Invalid move ID.", ephemeral=False)

    move_species_id, required_level, required_mutation_id = move

    if move_species_id != species_id and move_id!=0:
        return await ctx.respond("This move is not associated with your dinosaur species.", ephemeral=False)

    if level < required_level:
        return await ctx.respond(f"Your dinosaur must be at least level {required_level} to learn this move.", ephemeral=False)

    if required_mutation_id and required_mutation_id not in [mut1, mut2, mut3]:
        return await ctx.respond("Your dinosaur does not have the required mutation for this move.", ephemeral=False)

    # Step 3: Update pvp_stats with the move
    move_column = f"move{slot}_id"
    cur.execute(f"""
        UPDATE pvp_stats
        SET {move_column} = %s
        WHERE player_dinosaur_id = %s
    """, (move_id, player_dino_id))
    conn.commit()

    await ctx.respond(f"Move ID `{move_id}` successfully assigned to slot {slot}.")

#------------------------MOVE INFO----------------------------------------------------
@bot.bridge_command(name="move_info", description="Get detailed info about a move using its ID.")
async def move_info(ctx, move_name: str = None):
    cur = conn.cursor()
    if not move_name:
        return await ctx.respond("Please provide a valid move name!",ephemeral=False)

    # Fetch move info
    cur.execute("""
        SELECT move_name, level, info, mutation_id, cooldown, priority
        FROM moves
        WHERE REPLACE(move_name,' ','') ILIKE REPLACE(%s,' ','')
    """, (move_name,))
    result = cur.fetchone()

    if not result:
        return await ctx.respond("❌ No move found with that name.", ephemeral=False)

    move_name, level, description, mutation_id, cooldown, priority = result

    # Optional: fetch mutation name if applicable
    mutation_text = "None"
    if mutation_id:
        cur.execute("SELECT name FROM mutations WHERE id = %s", (mutation_id,))
        mut = cur.fetchone()
        if mut:
            mutation_text = mut[0]

    embed = discord.Embed(
        title=f"🦖 Move Info: {move_name}",
        color=discord.Color.orange()
    )
    embed.add_field(name="📈 Required Level", value=str(level), inline=True)
    embed.add_field(name="🧬 Mutation Required", value=mutation_text, inline=True)
    embed.add_field(name="📋 Description", value=description or "No description provided.", inline=False)
    embed.add_field(name="⌚ Cooldown", value=f'{cooldown} turns', inline=False)
    embed.add_field(name="⚡ Priority", value=f'{priority}', inline=False)

    await ctx.respond(embed=embed)
















#--------------------------DUEL COMMAND-----------------------------------------


# This assumes you have functions elsewhere to initialize teams, calculate speed, etc.



class BattleInviteView(View):
    def __init__(self, challenger, opponent):
        super().__init__(timeout=60)
        self.challenger = challenger
        self.opponent = opponent
        self.accepted = None

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success)
    async def accept(self, button: Button, interaction: discord.Interaction):
        if interaction.user != self.opponent:
            await interaction.response.send_message("You're not the one being challenged!", ephemeral=False)
            return
        self.accepted = True
        self.stop()
        await interaction.response.edit_message(content="Challenge accepted! Starting battle in DMs...", view=None)

    @discord.ui.button(label="Deny", style=discord.ButtonStyle.danger)
    async def deny(self, button: Button, interaction: discord.Interaction):
        if interaction.user != self.opponent:
            await interaction.response.send_message("You're not the one being challenged!", ephemeral=False)
            return
        self.accepted = False
        self.stop()
        await interaction.response.edit_message(content="Challenge denied.", view=None)










@bot.bridge_command()
async def duel(ctx, opponent: discord.User):
    if opponent.bot or opponent == ctx.author:
        return await ctx.respond("Invalid opponent.", ephemeral=False)

    embed = discord.Embed(title="PvP Challenge",
                          description=f"{ctx.author.mention} has challenged {opponent.mention} to a battle!",
                          color=discord.Color.orange())
    view = BattleInviteView(ctx.author, opponent)
    await ctx.respond(embed=embed, view=view)

    await view.wait()

    if not view.accepted:
        return

    try:
      

        await ctx.author.send("Battle starting! Prepare your moves.")
        await opponent.send("Battle starting! Prepare your moves.")
    except:
        return await ctx.send("Failed to start DMs with one or both players.")

    # Placeholder structure for active battle state
    #-------------------------BATTLE STARTS----------------------------------------
    team1, team2 = initialize_teams(conn, ctx.author.id, opponent.id)  # You define this function

    if not team1 or not team2:
        await ctx.send("One or both players have incomplete teams!")
        return
    await run_battle(ctx, ctx.author, opponent, team1, team2, ctx.channel)

# Utility placeholders






    
#Random battle

@bot.bridge_command()
async def random_duel(ctx, opponent: discord.User):
    if opponent.bot or opponent == ctx.author:
        return await ctx.respond("Invalid opponent.", ephemeral=False)

    embed = discord.Embed(title="Random 3v3 PvP Challenge",
                          description=f"{ctx.author.mention} has challenged {opponent.mention} to a random battle!",
                          color=discord.Color.orange())
    view = BattleInviteView(ctx.author, opponent)
    await ctx.respond(embed=embed, view=view)

    await view.wait()

    if not view.accepted:
        return

    try:
      

        await ctx.author.send("Battle starting! Prepare your moves.")
        await opponent.send("Battle starting! Prepare your moves.")
    except:
        return await ctx.send("Failed to start DMs with one or both players.")

    # Placeholder structure for active battle state
    #-------------------------BATTLE STARTS----------------------------------------
    battle_active = True
    team1 = generate_random_team(conn, ctx.author.id, "Challenger")  # You define this function
    team2 = generate_random_team(conn, opponent.id, "Defender")  # You define this function

    if not team1 or not team2:
        await ctx.send("One or both players have incomplete teams!")
        return

   
    await run_battle(ctx, ctx.author, opponent, team1, team2, ctx.channel)



#------------------------------------MUTATION VIEWER-----------------------------------------
@bot.bridge_command(name="mutations", description="View available mutations for your selected dinosaur.")
async def mutations(ctx):
    # Step 1: Get species ID of the user's current dinosaur
    cur.execute("""
        SELECT pd.dinosaur_id
        FROM users u
        JOIN player_dinosaurs pd ON u.dinosaur_id = pd.player_dinosaur_id
        WHERE u.user_id = %s
    """, (ctx.author.id,))
    
    result = cur.fetchone()
    if not result:
        await ctx.respond("You don’t have a dinosaur selected.", ephemeral=False)
        return

    species_id = result[0]

    # Step 2: Get mutations available for that species
    cur.execute("""
        SELECT id, name, cost
        FROM mutations
        WHERE dinosaur_id = %s
    """, (species_id,))
    
    mutations = cur.fetchall()

    if not mutations:
        await ctx.respond("No mutations found for this species.", ephemeral=False)
        return

    # Step 3: Build the embed
    embed = discord.Embed(
        title="🧬 Available Mutations",
        description=f"Species ID: `{species_id}`",
        color=discord.Color.purple()
    )

    for mut_id, name, cost in mutations:
        embed.add_field(name=f"Mutation ID: `{mut_id}`", value=f"{name} | Cost - {cost} 🧬", inline=False)

    embed.set_image(url="https://media.discordapp.net/attachments/1255081127560089600/1377384091262910585/f70e1c18-3b67-44e1-9e8c-16e9d5a485ba_removalai_preview.png?ex=6838c465&is=683772e5&hm=b0f305da9cc248090f761c466bcfc3e280d12f23de8b4aeca93284f05cdf4c35&=&format=webp&quality=lossless&width=542&height=544")

    await ctx.respond(embed=embed, ephemeral=False)



#--------------------------------------MUTATION SELECTOR------------------------------------
@bot.bridge_command()
async def mutate(ctx, mutation_id: int):
    user_id = ctx.author.id
    cur = conn.cursor()

    # Step 1: Get currently selected dinosaur for this user
    cur.execute("""
            SELECT u.dinosaur_id, pd.dinosaur_id, pd.level,
                   pd.mutation1_id, pd.mutation2_id, pd.mutation3_id, u.dna
            FROM users u
            JOIN player_dinosaurs pd ON u.dinosaur_id = pd.player_dinosaur_id
            WHERE u.user_id = %s
        """, (ctx.author.id,))
    row = cur.fetchone()

    if not row:
        return await ctx.respond("You don't have any dinosaur selected.", ephemeral=False)

    player_dino_id, dino_species_id, level, mut1, mut2, mut3, dna = row

    # Step 2: Check if mutation is valid for this species
    cur.execute("SELECT cost FROM mutations WHERE id = %s AND dinosaur_id = %s", (mutation_id, dino_species_id))
    mutation = cur.fetchone()
    
    if not mutation:
        return await ctx.respond("This mutation is not compatible with your selected dinosaur.", ephemeral=False)

    if  mutation_id in [mut1, mut2, mut3]:
        return await ctx.respond("You have already applied that mutation!",ephemeral=False)
    # Step 3: Determine which slot is available and level-appropriate
    slot_to_use = None
    
    if level >= 25 and mut3 is None:
        slot_to_use = 'mutation3_id'
    elif level >= 15 and mut2 is None:
        slot_to_use = 'mutation2_id'
    elif level >= 5 and mut1 is None:
        slot_to_use = 'mutation1_id'

    if slot_to_use is None:
        return await ctx.respond("You either haven't reached the required level or all mutation slots are already used.", ephemeral=False)
    
    if mutation[0]>dna:
        return await ctx.respond("Not enough 🧬 to apply this mutation...")

    # Step 4: Assign the mutation
    cur.execute(f"""
        UPDATE player_dinosaurs
        SET {slot_to_use} = %s
        WHERE player_dinosaur_id = %s
    """, (mutation_id, player_dino_id))
    conn.commit()
    cur.execute('''
                    UPDATE users 
                SET dna = dna - %s
                WHERE user_id = %s
                    ''',(mutation[0], ctx.author.id))

    await ctx.respond(f"Mutation `{mutation_id}` has been successfully assigned to your dinosaur in slot {slot_to_use[-4]}.")
    conn.commit()


#------------------------------DINOSAUR SELECTION-------------------------------------------------
@bot.bridge_command()
async def select(ctx, new_dino_id: int):
    user_id = ctx.author.id
    cur = conn.cursor()

    # Check if the new dinosaur belongs to the user
    cur.execute("""
        SELECT player_dinosaur_id, dinosaur_id
        FROM player_dinosaurs
        WHERE user_id = %s AND player_dinosaur_id = %s
    """, (user_id, new_dino_id))
    result = cur.fetchone()

    if not result:
        return await ctx.respond("You do not own a dinosaur with this ID.", ephemeral=False)
    dinoid = result[1]
    cur.execute('''SELECT region_id FROM dinosaurs WHERE dinosaur_id = %s''',(dinoid,))
    regionid = cur.fetchone()[0]

    # Update current selected dinosaur (if any)
    cur.execute("""
        UPDATE users
        SET dinosaur_id = %s, region_id = %s
        WHERE user_id = %s
    """, (new_dino_id, regionid, user_id))

    conn.commit()

    await ctx.respond(f"Your selected dinosaur is now ID `{new_dino_id}`.")


#--------------------------------VIEW PASSIVE---------------------------------------------------
@bot.bridge_command(name="passives", description="View all passives available for your selected dinosaur.")
async def passives(ctx):
    user_id = ctx.author.id
    cur = conn.cursor()

    # Get selected dinosaur
    cur.execute("""
        SELECT pd.dinosaur_id, pd.dinosaur_name
        FROM users u
        JOIN player_dinosaurs pd ON u.dinosaur_id = pd.player_dinosaur_id
        WHERE u.user_id = %s
    """, (user_id,))
    selected = cur.fetchone()

    if not selected:
        return await ctx.respond("You don't have a selected dinosaur.", ephemeral=False)

    dino_species_id, dino_name = selected

    # Fetch all passives for this species
    cur.execute("""
        SELECT passive_id, name, dna_cost, description
        FROM passives
        WHERE dinosaur_id = %s
        ORDER BY dna_cost ASC
    """, (dino_species_id,))
    passives = cur.fetchall()

    if not passives:
        return await ctx.respond(f"No passives available for **{dino_name}**.", ephemeral=False)

    # Pagination setup
    items_per_page = 5
    pages = [passives[i:i + items_per_page] for i in range(0, len(passives), items_per_page)]
    total_pages = len(pages)

    def create_embed(page_index):
        embed = discord.Embed(
            title=f"🧬 Available Passives for {dino_name}",
            color=discord.Color.purple(),
            description=f"Page {page_index + 1} of {total_pages}"
        )
        for pid, name, cost, desc in pages[page_index]:
            embed.add_field(
                name=f"🧪 {name} (ID: {pid})",
                value=f"DNA Cost: **{cost}**\n{desc}",
                inline=False
            )
        embed.set_image(url="https://media.discordapp.net/attachments/1255081127560089600/1377392471775903844/3361927.png?ex=6838cc33&is=68377ab3&hm=2e447e09f82a8ac323336cc1fa2d691ec48a3a2ecdd9e303c3328ce8c0c24ef3&=&format=webp&quality=lossless&width=559&height=559")
        return embed

    current_page = 0
    embed = create_embed(current_page)
    message = await ctx.respond(embed=embed, ephemeral=False)
    msg = await message.original_response()

    # Add navigation buttons
    class PassiveView(discord.ui.View):
        def __init__(self):
            super().__init__(timeout=60)

        @discord.ui.button(label="◀️ Previous", style=discord.ButtonStyle.secondary)
        async def previous(self, button, interaction):
            nonlocal current_page
            if interaction.user.id != user_id:
                return await interaction.response.send_message("This isn't your menu.", ephemeral=True)

            if current_page > 0:
                current_page -= 1
                await interaction.response.edit_message(embed=create_embed(current_page), view=self)

        @discord.ui.button(label="▶️ Next", style=discord.ButtonStyle.secondary)
        async def next(self, button, interaction):
            nonlocal current_page
            if interaction.user.id != user_id:
                return await interaction.response.send_message("This isn't your menu.", ephemeral=True)

            if current_page < total_pages - 1:
                current_page += 1
                await interaction.response.edit_message(embed=create_embed(current_page), view=self)

    await msg.edit(view=PassiveView())


#-------------------------------SET PASSIVE-----------------------------------------------------
@bot.bridge_command(name="set_passive", description="Assign a passive ability to your selected dinosaur.")
async def set_passive(ctx, passive_id: int):
    user_id = ctx.author.id
    cur = conn.cursor()

    # Get selected dinosaur's player_dinosaur_id and species (dinosaur_id)
    cur.execute("""
        SELECT u.dinosaur_id, pd.dinosaur_id
        FROM users u
        JOIN player_dinosaurs pd ON u.dinosaur_id = pd.player_dinosaur_id
        WHERE u.user_id = %s
    """, (user_id,))
    selected = cur.fetchone()

    if not selected:
        return await ctx.respond("You don't have a selected dinosaur.", ephemeral=False)

    player_dino_id, species_id = selected

    # Check if passive already assigned in pvp_stats
    cur.execute("""
        SELECT passive FROM pvp_stats WHERE player_dinosaur_id = %s
    """, (player_dino_id,))
    existing_passive = cur.fetchone()

    if existing_passive and existing_passive[0] and user_id in admins:
        embed = discord.Embed(
            title="Passive Already Assigned",
            description=f"Your selected dinosaur already has a passive: **{existing_passive[0]}**",
            color=discord.Color.red()
        )
        return await ctx.respond(embed=embed, ephemeral=False)

    # Check if the passive exists and is valid for this dinosaur
    cur.execute("""
        SELECT name, dna_cost, dinosaur_id FROM passives WHERE passive_id = %s
    """, (passive_id,))
    passive_data = cur.fetchone()

    if not passive_data:
        return await ctx.respond("Invalid passive ID provided.", ephemeral=False)

    passive_name, dna_cost, passive_species_id = passive_data

    if passive_species_id != species_id:
        return await ctx.respond("This passive is not compatible with your selected dinosaur.", ephemeral=False)

    # Check if user has enough DNA
    cur.execute("SELECT dna FROM users WHERE user_id = %s", (user_id,))
    dna = cur.fetchone()[0]

    if dna < dna_cost:
        return await ctx.respond(
            f"Not enough DNA. Required: **{dna_cost}**, You have: **{dna}**",
            ephemeral=False
        )

    # Deduct DNA and set passive in pvp_stats
    cur.execute("UPDATE users SET dna = dna - %s WHERE user_id = %s", (dna_cost, user_id))
    cur.execute("UPDATE pvp_stats SET passive = %s WHERE player_dinosaur_id = %s", (passive_name, player_dino_id))
    conn.commit()

    embed = discord.Embed(
        title="✅ Passive Assigned!",
        description=f"🧬 **{passive_name}** has been applied to your dinosaur.\nDNA used: **{dna_cost}**",
        color=discord.Color.green()
    )
    await ctx.respond(embed=embed)




stat_dict = {
    "hattk": "Head Attack",
    "battk": "Body Attack",
    "tattk": "Tail Attack",
    "hdef": "Head Defense",
    "bdef": "Body Defense",
    "tdef": "Tail Defense",
    "speed": "Speed",
    "hp": "Health",
    "focus": "Focus",

}
#NEW XP SYSTEM________
async def handle_message_xp(message):
    if message.author.bot:
        return
    
    user_id = message.author.id
    cur.execute("SELECT user_id, dinosaur_id FROM users WHERE user_id=%s",(user_id,))

    row=cur.fetchone()
    if row:
        dinosaur=row[1]
        
        cur.execute("SELECT * FROM player_dinosaurs WHERE player_dinosaur_id=%s",(dinosaur,))
        dino_data = cur.fetchone()
        dinosaur_id=dino_data[2]
        level=dino_data[3]
        xp=dino_data[4]
        cur.execute("SELECT xpmult, dinosaur_name FROM dinosaurs WHERE dinosaur_id=%s",(dinosaur_id,))
        row=cur.fetchone()
        xpmult=row[0]
        dino_name=row[1]

        text=""

        #ADD XP AND CHECK LEVEL
        xpgain = random.randint(10, 20)
        levelchange = False
        xp+=xpgain
        print(xp)

        #Update level if applicable
        while True:
            if level!= 30:
                if (xp >= int(10*level*level*(1+xpmult)/20)):
                    xp -= int(10*level*level*(1+xpmult)/20)
                    level += 1
                    levelchange = True
                else:
                    break
            else:
                break
            
        

        cur.execute("""
            UPDATE player_dinosaurs
            SET xp = %s, level = %s
            WHERE player_dinosaur_id = %s
        """, (xp, level, dinosaur))
        conn.commit()
        if levelchange:
            text = f"Congratulations! {dino_name} reached level {level}!"

            





            #ADD DNA
            if (random.choice([True, False])):
                dna = random.randint(10, 15)
                cur.execute("UPDATE users SET dna=dna+%s WHERE user_id=%s",(dna,user_id))
                conn.commit()

                text+=f"You also gained {dna}🧬!"

            
            

        from psycopg2 import sql

        # Growth milestones: level requirement -> (slot column, stage name)
        milestones = [
            (8, "gr1", "Adolescent"),
            (16, "gr2", "Sub-Adult"),
            (24, "gr3", "Adult")
        ]

        # Default stage (keep current unless upgraded)
        stage = None

        for req_level, slot, stage_name in milestones:
            if level >= req_level:
                # Check if this growth slot is still NULL
                cur.execute(
                    f"""
                    SELECT {slot}
                    FROM player_dinosaurs
                    WHERE player_dinosaur_id = %s
                    """,
                    (dinosaur,)
                )
                result = cur.fetchone()

                if result and result[0] is None:
                    # Assign random stat boost
                    stat = random.choice([
                        "hattk", "battk", "tattk",
                        "hdef", "bdef", "tdef",
                        "hp", "speed", "focus"
                    ])

                    query = sql.SQL("""
                        UPDATE player_dinosaurs
                        SET {slot} = %s,
                            growth_stage = %s
                        WHERE player_dinosaur_id = %s
                    """).format(
                        slot=sql.Identifier(slot)
                    )

                    cur.execute(query, (stat, stage_name, dinosaur))
                    conn.commit()

                    text += (
                        f"\nYour {dino_name} grew to the next stage, {stage_name}! "
                        f"It gained a boost in its {stat_dict[stat]} stat!"
                    )

                # Always update stage if level qualifies
                stage = stage_name

        # If no new slot unlocked but stage should still update
        if stage:
            cur.execute("""
                UPDATE player_dinosaurs
                SET growth_stage = %s
                WHERE player_dinosaur_id = %s
            """, (stage, dinosaur))
            conn.commit()

        if text:
            await message.channel.send(text)


@bot.bridge_command()
async def ded(ctx):
    await ctx.respond("Hello <:ILY:1041432591951212718>")

@bot.event
async def on_message(message):
    await handle_message_xp(message)
    await bot.process_commands(message)





bot.run(TOKEN)

