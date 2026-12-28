"""PlanetSide 2 leaderboard: a message with the best squad and platoon leaders.

This feature will move to the AWS bot. To remove it from here, delete this file
and tests/test_leaderboard.py, its line in main.py, and its block in config.py.
The METABASE_* settings can then go from the compose file and the workflow too.

That's also why it calls Metabase itself instead of using services.py.
"""

import logging
from datetime import datetime, timezone

import aiohttp
import disnake
from disnake.ext import commands, tasks

import config
import helpers

# The title of each table, and the ID of the Metabase question it comes from.
TABLES = [("Best SLs in 7 Days", 4), ("Best PLs in 7 Days", 5)]


async def get_rows(card_id):
    """Run a saved Metabase question. Each row is a name and a number of ribbons."""
    url = f"{config.METABASE_URL}/api/card/{card_id}/query"
    question = {"ignore_cache": True, "collection_preview": False, "parameters": []}
    headers = {"x-api-key": config.METABASE_KEY or ""}
    async with aiohttp.ClientSession(headers=headers, raise_for_status=True) as session:
        async with session.post(url, json=question) as response:
            return (await response.json())["data"]["rows"]


async def build_embeds():
    """Build one embed per table. A table that can't be loaded is left out."""
    embeds = []
    for title, card_id in TABLES:
        try:
            table = "  #  Ribbons Name\n"
            for place, row in enumerate(await get_rows(card_id), start=1):
                table += f"{place:>3}.{row[1]:>6}   {row[0]}\n"
        except Exception:
            logging.exception("Could not load the table %s", title)
            continue
        embeds.append(
            disnake.Embed(
                title=title,
                description=f"Updated every 10 minutes```{table}```",
                color=0xFF0000,
                timestamp=datetime.now(timezone.utc),
            )
        )
    return embeds


class Leaderboard(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.update_leaderboard.start()

    def cog_unload(self):
        self.update_leaderboard.cancel()

    @tasks.loop(minutes=10)
    async def update_leaderboard(self):
        embeds = await build_embeds()
        if not embeds:
            return  # Leave the last good leaderboard up.
        for guild in self.bot.guilds:
            try:
                await self.post(guild, embeds)
            except Exception:
                logging.exception("Could not update the leaderboard in %s", guild.name)

    @update_leaderboard.before_loop
    async def wait_until_ready(self):
        await self.bot.wait_until_ready()

    async def post(self, guild, embeds):
        """Update the bot's message in the leaderboard channel, or post a new one."""
        category = disnake.utils.get(guild.categories, name=config.LEADERBOARD_CATEGORY)
        channel = await helpers.ensure_channel(guild, config.LEADERBOARD_CHANNEL, category)
        async for message in channel.history(limit=100):
            if message.author == self.bot.user:
                await message.edit(embeds=embeds)
                return
        await channel.send(embeds=embeds)


def setup(bot):
    bot.add_cog(Leaderboard(bot))
