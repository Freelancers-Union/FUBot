"""Start FUBot."""

import logging

import disnake
from disnake.ext import commands

import config

FEATURES = [
    "features.intro",
    "features.community",
    "features.planetside",
    "features.leaderboard",
    "features.arma",
    "features.arma_onboarding",
]


def create_bot():
    """Build the bot with every feature loaded, without connecting to Discord."""
    intents = disnake.Intents.default()
    intents.members = True
    intents.message_content = True

    bot = commands.Bot(
        command_prefix=commands.when_mentioned_or("?"),
        description="The serious bot for the casual Discord.",
        intents=intents,
    )
    for feature in FEATURES:
        bot.load_extension(feature)

    @bot.event
    async def on_ready():
        logging.info("Logged in as %s (ID: %s)", bot.user, bot.user.id)

    @bot.event
    async def on_slash_command_error(inter, error):
        await report_error(inter, error)

    @bot.event
    async def on_message_command_error(inter, error):
        await report_error(inter, error)

    return bot


async def report_error(inter, error):
    """Log an error that a command didn't handle, and tell the member about it."""
    logging.error("%s failed", inter.application_command.qualified_name, exc_info=error)
    await inter.send("Uh oh - an error occurred! The details are in the bot's log.", ephemeral=True)


if __name__ == "__main__":
    logging.basicConfig(
        level=config.LOG_LEVEL,
        format="%(asctime)s - %(funcName)s - %(levelname)s - %(message)s",
    )
    create_bot().run(config.DISCORD_TOKEN)
