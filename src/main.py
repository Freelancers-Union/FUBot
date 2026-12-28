import os
import logging
from cron_jobs import init_cron_jobs
import disnake
from disnake.ext import commands
import helpers.discord_checks as dc
import emoji

logging.basicConfig(
    level=os.getenv("LOGLEVEL"),
    format="%(asctime)s - %(funcName)s - %(levelname)s - %(message)s",
)

EXTENSIONS = [
    "commands.new_discord_members",
    "commands.squad_markup",
    "commands.ps2_lookup",
    "commands.arma_cog",
    "send_intro",
    "services.a3_onboarding",
    "services.ps2_leader_messages",
]

# Discord Intents
intents = disnake.Intents.default()
intents.members = True
intents.message_content = True
intents.guilds = True

# Initialize the bot

discordClientToken = os.getenv("DISCORDTOKEN")
bot_description = "The serious bot for the casual Discord."

bot = commands.Bot(
    command_prefix=commands.when_mentioned_or("?"),
    description=bot_description,
    intents=intents,
    command_sync_flags=commands.CommandSyncFlags.default(),
)


@bot.event
async def on_connect():
    # Easierr to ask for forgiveness than permission
    # https://stackoverflow.com/a/610923
    try:
        if bot.first_time_connected:
            logging.info("Reconnected to Discord.")
            return
    except AttributeError:
        bot.first_time_connected = (
            True  # Used to prevent the bot from running the on_ready code on reconnects
        )
    # everything below here will only run on the first connect

    init_cron_jobs(bot)

    logging.info("Loading extensions...")
    for extension in EXTENSIONS:
        bot.load_extension(extension)


@bot.event
async def on_ready():
    logging.info("Logged in as " + str(bot.user) + " (ID: " + str(bot.user.id) + ")")
    logging.info("FUBot is ready!")


@bot.message_command(name="Add Reactions")
@commands.default_member_permissions(manage_messages=True)
async def add_reactions(
    inter: disnake.ApplicationCommandInteraction, message: disnake.Message
):
    await inter.response.defer(ephemeral=True)
    # Permission checks
    # this is as a catch just in case the default_members_permissions fail
    if not await dc.user_or_role_has_permission(
        inter=inter, manage_reactions=True, send_error=True
    ):
        return
    if not await dc.bot_has_permission(inter=inter, react=True, send_error=True):
        return

    emojis = []
    for _ in message.guild.emojis:
        e = str(_)
        if str(e) in message.content:
            emojis.append((e, 0, message.content.find(e)))
        else:
            if len(message.embeds) > 0:
                for index, embed in enumerate(message.embeds):
                    if e in (embed.description or ""):
                        emojis.append((e, index + 1, embed.description.find(e)))

    for e in emoji.emoji_list(message.content):
        emojis.append((e["emoji"], 0, e["match_start"]))

    if len(message.embeds) > 0:
        for index, embed in enumerate(message.embeds):
            for e in emoji.emoji_list(embed.description or ""):
                emojis.append((e["emoji"], index + 1, e["match_start"]))

    sorted_emojis = sorted(emojis, key=lambda i: (i[1], i[2]))
    sorted_list = []
    for e in sorted_emojis:
        if e[0] not in sorted_list:
            sorted_list.append(e[0])

    for item in sorted_list:
        await message.add_reaction(item)
    await inter.edit_original_message(
        "reacted with:" + str(sorted_list) + "\nTo message:" + message.jump_url
    )


if __name__ == "__main__":
    bot.run(discordClientToken)
