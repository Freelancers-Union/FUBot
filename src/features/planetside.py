"""PlanetSide 2 commands: player and outfit lookup, and squad markup."""

import logging

import auraxium
import disnake
from disnake.ext import commands

import services

# In the order of the game's faction IDs: VS, NC, TR and NSO.
FACTION_LOGOS = [
    "https://census.daybreakgames.com/files/ps2/images/static/94.png",
    "https://census.daybreakgames.com/files/ps2/images/static/12.png",
    "https://census.daybreakgames.com/files/ps2/images/static/18.png",
    "https://wiki.planetside-universe.com/ps/images/3/3d/Logo_ns.png",
]
FACTION_COLORS = [0x440E62, 0x004B80, 0x9E0B0F, 0x5B5B5B]


def character_embed(character, outfit, membership):
    embed = disnake.Embed(
        title=f"__{character.name}:__",
        color=FACTION_COLORS[character.faction_id - 1],
        description=f"[Click here for Fisu Stats](https://ps2.fisu.pw/player/?name={character.name})",
    )
    embed.set_thumbnail(url=FACTION_LOGOS[character.faction_id - 1])
    times = character.times
    embed.add_field("Last Seen", str(times.last_save_date)[:16], inline=True)
    embed.add_field("Battle Rank", character.battle_rank.value, inline=False)
    embed.add_field("ASP", character.prestige_level, inline=False)
    embed.add_field("Created", str(times.creation_date)[:16], inline=True)
    embed.add_field("Playtime", f"{round(times.minutes_played / 60)} Hours", inline=True)
    if outfit:
        link = f"https://ps2.fisu.pw/outfit/?name={outfit.alias_lower}"
        embed.add_field("Outfit", f"[[{outfit.alias}]]({link}) {outfit.name}", inline=False)
        embed.add_field("Rank", membership.rank, inline=True)
        embed.add_field("Joined", str(membership.member_since_date)[:16], inline=True)
    return embed


def outfit_embed(outfit, leader, faction, online):
    embed = disnake.Embed(
        title=f"__[{outfit.alias}] {outfit.name}:__",
        color=FACTION_COLORS[leader.faction_id - 1],
        description=f"[Click here for Fisu Stats](https://ps2.fisu.pw/outfit/?name={outfit.alias_lower})",
    )
    embed.add_field("Faction", faction, inline=True)
    embed.add_field("Leader", leader.name, inline=False)
    embed.add_field("Members", outfit.member_count, inline=True)
    embed.add_field("Online", online, inline=True)
    embed.add_field("Founded", str(outfit.time_created_date)[:10], inline=False)
    return embed


async def show_lookup_error(inter, error):
    """Tell the member that a lookup failed, and whether it's the game's fault."""
    logging.error("PlanetSide 2 lookup failed", exc_info=error)
    if isinstance(error, auraxium.errors.MaintenanceError):
        text = "Census API Maintenance. 😕"
    elif isinstance(error, auraxium.errors.CensusError):
        text = "Census API Error. 😕"
    else:
        text = "Generic Error. 😕"
    await inter.edit_original_message(text)


class PlanetSide(commands.Cog):
    @commands.slash_command()
    async def planetside(self, inter):
        pass

    @planetside.sub_command_group()
    async def lookup(self, inter):
        pass

    @lookup.sub_command()
    async def player(
        self,
        inter: disnake.ApplicationCommandInteraction,
        character_name: str,
        private: bool = False,
    ):
        """
        Get information about a player

        Parameters
        ----------
        character_name: character name to search for
        private: whether to show the message as a private message (default: False)
        """
        await inter.response.defer(ephemeral=private)
        await inter.edit_original_message(f"Looking up {character_name}... :mag:")
        try:
            character, outfit, membership = await services.get_ps2_character(character_name)
            if character:
                embed = character_embed(character, outfit, membership)
            else:
                embed = disnake.Embed(
                    title="Character Not Found 😕",
                    description=f"Could not find {character_name}, please check spelling and try again.",
                )
            await inter.edit_original_message(content=None, embed=embed)
        except Exception as error:
            await show_lookup_error(inter, error)

    @lookup.sub_command()
    async def outfit(
        self,
        inter: disnake.ApplicationCommandInteraction,
        outfit_tag: str = None,
        outfit_name: str = None,
        private: bool = False,
    ):
        """
        Get information about an outfit

        Parameters
        ----------
        outfit_name: outfit name to search for
        outfit_tag: outfit tag to search for
        private: whether to show the message as a private message (default: False)
        """
        await inter.response.defer(ephemeral=private)
        await inter.edit_original_message("Looking up Outfit... :mag:")
        try:
            outfit = await services.get_ps2_outfit(tag=outfit_tag, name=outfit_name)
            if outfit:
                leader, faction = await services.get_ps2_outfit_leader(outfit)
                online = await services.count_online_members(outfit)
                embed = outfit_embed(outfit, leader, faction, online)
            else:
                embed = disnake.Embed(
                    title="Outfit Not Found 😕",
                    description="Could not find that outfit, please check spelling and try again.",
                )
            await inter.edit_original_message(content=None, embed=embed)
        except Exception as error:
            await show_lookup_error(inter, error)

    @commands.slash_command()
    async def squad(self, inter):
        pass

    @squad.sub_command()
    async def markup(self, inter: disnake.ApplicationCommandInteraction):
        """
        Print the markup for colourful squad names.
        """
        embed = disnake.Embed(
            title="Squad Markup",
            color=0x9E0B0F,
            description="Copy and paste the following into your squad description.",
        )
        for squad in ["Alpha", "Bravo", "Charlie", "Delta"]:
            text = f'`<font color="#ff0000">✵ FU {squad} Platoon/Voice Lead ✴</font>`'
            embed.add_field(f"{squad} Squad", text, inline=False)
        await inter.response.send_message(embed=embed, ephemeral=True)


def setup(bot):
    bot.add_cog(PlanetSide())
