"""New member report and the "Add Reactions" message command."""

import logging
from datetime import datetime, timedelta, timezone

import disnake
import emoji
from disnake.ext import commands, tasks

import config

REPORT_TITLE = "New Discord Member Report"


def last_report_time(now):
    """The most recent Friday at 17:00 UTC."""
    due = now.replace(hour=17, minute=0, second=0, microsecond=0)
    due -= timedelta(days=(now.weekday() - 4) % 7)  # Friday is weekday 4.
    return due if due <= now else due - timedelta(days=7)


def build_member_report(guild, days=7, until=None):
    """List the members who joined in the days before a time, grouped by game."""
    until = until or datetime.now(timezone.utc)
    since = until - timedelta(days=days)
    new_members = [m for m in guild.members if m.joined_at and since < m.joined_at <= until]
    planetside, arma, other = [], [], []
    for member in new_members:
        roles = [role.name for role in member.roles]
        if config.PLANETSIDE_ROLE in roles:
            planetside.append(member)
        if config.ARMA_ROLE in roles:
            arma.append(member)
        if config.PLANETSIDE_ROLE not in roles and config.ARMA_ROLE not in roles:
            other.append(member)

    report = disnake.Embed(
        title=REPORT_TITLE,
        color=0x9E0B0F,
        description=f"{len(new_members)} new members joined Discord in the last {days} days.\n",
    )
    for name, members in [
        ("PlanetSide 2", planetside),
        ("Arma 3", arma),
        ("Other roles", other),
    ]:
        names = "\n".join(str(member) for member in members)
        text = f"{len(members)}\n---------------\n{names}"
        if len(text) > 1024:  # The most that Discord allows here.
            text = text[:1020] + "\n..."
        report.add_field(name=name, value=text, inline=True)
    return report


def find_emojis(message):
    """List the emojis in a message and its embeds, in the order they appear."""
    texts = [message.content, *(embed.description or "" for embed in message.embeds)]
    found = []
    for text in texts:
        positions = {e["match_start"]: e["emoji"] for e in emoji.emoji_list(text)}
        for custom_emoji in map(str, message.guild.emojis):
            if custom_emoji in text:
                positions[text.find(custom_emoji)] = custom_emoji
        found += [positions[position] for position in sorted(positions)]
    return list(dict.fromkeys(found))  # Without repeats.


class Community(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.last_report = None  # The Friday whose report is done.
        self.last_failure = None  # The Friday whose report has failed so far.

    async def cog_load(self):
        self.weekly_report.start()

    def cog_unload(self):
        self.weekly_report.cancel()

    @tasks.loop(minutes=1)
    async def weekly_report(self):
        """Post the new member report every Friday at 17:00 UTC.

        If that isn't possible at the time, it's tried again every minute.
        """
        due = last_report_time(datetime.now(timezone.utc))
        if self.last_report == due:
            return
        try:
            await self.post_weekly_report(due)
            self.last_report = due
        except Exception:
            if self.last_failure != due:  # Only log the first failure.
                logging.exception("Could not post the weekly member report, will keep trying")
                self.last_failure = due

    async def post_weekly_report(self, due):
        """Post the report for the week that ended at the given time, unless it's there already."""
        channel = self.officers_channel()
        if channel is None:
            raise LookupError(f"There is no #{config.OFFICERS_CHANNEL} channel")
        if await self.is_posted(channel, due):
            return
        if not channel.guild.chunked:
            await channel.guild.chunk()  # Wait until Discord has sent every member.
        await channel.send(embed=build_member_report(channel.guild, until=due))

    @weekly_report.before_loop
    async def wait_until_ready(self):
        await self.bot.wait_until_ready()

    def officers_channel(self):
        """The officers' channel of the first server that has one."""
        for guild in self.bot.guilds:
            channel = disnake.utils.get(guild.text_channels, name=config.OFFICERS_CHANNEL)
            if channel:
                return channel
        return None

    async def is_posted(self, channel, due):
        """Whether the weekly report is already in the channel."""
        # Look back a bit further, in case this server's clock runs ahead.
        after = due - timedelta(hours=1)
        async for message in channel.history(limit=None, after=after):
            if (
                message.author == self.bot.user
                and message.embeds
                and message.embeds[0].title == REPORT_TITLE
                and not message.components  # Only /new_member_report has a button.
            ):
                return True
        return False

    @commands.slash_command(contexts=disnake.InteractionContextTypes(guild=True))
    async def new_member_report(self, inter: disnake.ApplicationCommandInteraction, days: int = 7):
        """
        Report of new Discord members.

        Parameters
        ----------
        Days: How many days in the past to search for new members
        """
        await inter.response.defer(ephemeral=True)
        channel = disnake.utils.get(inter.guild.channels, name=config.OFFICERS_CHANNEL)
        if channel is None:
            await inter.edit_original_message(
                "Impossible. Perhaps the Archives are incomplete.\n"
                f"I don't see a channel named `#{config.OFFICERS_CHANNEL}`"
            )
            return
        if not channel.permissions_for(inter.author).send_messages:
            await inter.edit_original_message(
                "Imitating the Captain, huh? Surely that violates some kind of Starfleet protocol.\n"
                "You don't have permissions to use this command"
            )
            return
        if not channel.permissions_for(inter.guild.me).send_messages:
            await inter.edit_original_message(
                "My lord, is that legal? \n "
                f"I don't have permission to send messages in {channel.mention}"
            )
            return
        await channel.send(
            embed=build_member_report(inter.guild, days),
            components=disnake.ui.Button(
                style=disnake.ButtonStyle.url,
                url=f"https://discord.com/developers/servers/{inter.guild.id}/analytics",
                label="Server Insights",
            ),
        )
        await inter.edit_original_message("Report posted to #officers channel")

    @commands.message_command(name="Add Reactions")
    @commands.default_member_permissions(manage_messages=True)
    async def add_reactions(
        self, inter: disnake.ApplicationCommandInteraction, message: disnake.Message
    ):
        await inter.response.defer(ephemeral=True)
        # Checked again here, because a server's settings can override the default.
        if not inter.channel.permissions_for(inter.author).manage_messages:
            await inter.edit_original_message(
                "You don't have the permissions to remove unneeded reactions or spam in "
                f"{inter.channel.mention}\n"
                "https://www.govloop.com/wp-content/uploads/2015/02/data-star-trek-request-denied.gif"
            )
            return
        if not inter.channel.permissions_for(inter.guild.me).add_reactions:
            await inter.edit_original_message(
                "My lord, is that legal? \n "
                f"I don't have permission to react in {inter.channel.mention}"
            )
            return

        emojis = find_emojis(message)
        for item in emojis:
            await message.add_reaction(item)
        await inter.edit_original_message(f"reacted with:{emojis}\nTo message:{message.jump_url}")


def setup(bot):
    bot.add_cog(Community(bot))
