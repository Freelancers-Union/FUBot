from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import disnake
import pytest

from fakes import FakeChannel, FakeInteraction, named, run
from features import community
from features.community import Community

FRIDAY = datetime(2026, 5, 1, 17, 0, tzinfo=timezone.utc)


def test_last_report_time():
    minute, week = timedelta(minutes=1), timedelta(days=7)
    assert community.last_report_time(FRIDAY) == FRIDAY
    assert community.last_report_time(FRIDAY - minute) == FRIDAY - week
    assert community.last_report_time(FRIDAY + timedelta(days=6)) == FRIDAY
    assert community.last_report_time(FRIDAY + week - minute) == FRIDAY
    assert community.last_report_time(FRIDAY + week) == FRIDAY + week


@pytest.fixture
def server(monkeypatch):
    """A server with an officers channel, on a Friday at 17:00."""
    guild = named("FU", members=[], chunked=True, chunk=AsyncMock())
    officers = FakeChannel("officers", guild)
    guild.text_channels = [FakeChannel("general", guild), officers]
    bot = SimpleNamespace(user="the bot", guilds=[named("Other", text_channels=[]), guild])

    async def send(embed, components=()):
        officers.messages.append(
            SimpleNamespace(
                author=bot.user, embeds=[embed], components=components, created_at=clock.due
            )
        )

    clock = SimpleNamespace(due=FRIDAY)
    officers.send.side_effect = send
    monkeypatch.setattr(community, "last_report_time", lambda now: clock.due)
    return SimpleNamespace(bot=bot, officers=officers, clock=clock)


async def test_weekly_report_is_posted_once_a_week(server):
    cog = Community(server.bot)
    for _ in range(3):
        await cog.weekly_report()
    assert len(server.officers.messages) == 1

    server.clock.due += timedelta(days=7)
    for _ in range(3):
        await cog.weekly_report()
    assert len(server.officers.messages) == 2


async def test_restart_does_not_repeat_the_weekly_report(server):
    await Community(server.bot).weekly_report()
    await Community(server.bot).weekly_report()
    assert len(server.officers.messages) == 1


async def test_restart_does_not_skip_the_weekly_report(server):
    # Someone else's message, and a report from the command, which has a button.
    report = disnake.Embed(title=community.REPORT_TITLE)
    server.officers.messages = [
        SimpleNamespace(author="someone", embeds=[report], components=[]),
        SimpleNamespace(author=server.bot.user, embeds=[report], components=["button"]),
        SimpleNamespace(author=server.bot.user, embeds=[], components=[]),
    ]
    await Community(server.bot).weekly_report()
    server.officers.send.assert_awaited_once()


async def test_weekly_report_is_tried_again_after_an_error(server, caplog):
    cog, send = Community(server.bot), server.officers.send.side_effect
    server.officers.send.side_effect = RuntimeError("Discord is down")
    for _ in range(3):
        await cog.weekly_report()
    assert caplog.text.count("Could not post the weekly member report") == 1  # Not every minute.

    server.officers.send.side_effect = send
    for _ in range(3):
        await cog.weekly_report()
    assert len(server.officers.messages) == 1


async def test_weekly_report_waits_for_the_officers_channel(server):
    cog, guilds = Community(server.bot), server.bot.guilds
    server.bot.guilds = []  # The server isn't available yet.
    await cog.weekly_report()
    server.bot.guilds = guilds
    await cog.weekly_report()
    assert len(server.officers.messages) == 1


async def test_weekly_report_is_not_repeated_if_discord_posted_it_after_all(server):
    cog, send = Community(server.bot), server.officers.send.side_effect

    async def post_but_fail(**message):
        await send(**message)
        raise TimeoutError

    server.officers.send.side_effect = post_but_fail
    for _ in range(3):
        await cog.weekly_report()
    assert len(server.officers.messages) == 1


async def test_late_weekly_report_covers_the_week_it_belongs_to(server):
    def member(name, joined_at):
        return named(name, roles=[], joined_at=joined_at)

    hour, week = timedelta(hours=1), timedelta(days=7)
    guild = server.officers.guild
    guild.members = [
        member("previous report", FRIDAY - week - hour),
        member("first hour", FRIDAY - week + hour),
        member("last hour", FRIDAY - hour),
        member("next report", FRIDAY + hour),
    ]
    await Community(server.bot).weekly_report()
    report = server.officers.messages[0].embeds[0]
    assert report.description.startswith("2 new members")


async def test_weekly_report_waits_for_the_whole_member_list(server):
    guild = server.officers.guild
    guild.chunked = False

    async def chunk():
        guild.members = [named("late", roles=[], joined_at=FRIDAY - timedelta(days=1))]

    guild.chunk.side_effect = chunk
    await Community(server.bot).weekly_report()
    assert server.officers.messages[0].embeds[0].description.startswith("1 new members")


def test_member_report_groups_by_game():
    now = datetime.now(timezone.utc)

    class Member(SimpleNamespace):
        def __str__(self):
            return self.name

    def member(name, roles, days_ago):
        joined = now - timedelta(days=days_ago)
        return Member(name=name, roles=[named(role) for role in roles], joined_at=joined)

    guild = SimpleNamespace(
        members=[
            member("both", ["Planetside 2", "Arma 3"], 1),
            member("none", ["Guest"], 6),
            member("old", ["Arma 3"], 8),
        ]
        + [member(f"wave {number}", [], 2) for number in range(300)]
    )
    report = community.build_member_report(guild)
    planetside, arma, other = report.fields
    assert report.description.startswith("302 new members joined Discord in the last 7 days.")
    assert planetside.value == arma.value == "1\n---------------\nboth"
    assert other.value.startswith("301\n---------------\nnone\nwave 0\n")
    assert len(other.value) <= 1024


def reaction_message():
    return SimpleNamespace(
        content="Vote 👍",
        embeds=[
            disnake.Embed(title="No description"),
            disnake.Embed(description="or <:fu:1> 👎 👍"),
        ],
        guild=SimpleNamespace(emojis=["<:unused:2>", "<:fu:1>"]),
        add_reaction=AsyncMock(),
        jump_url="https://discord.com/channels/1/2/3",
    )


async def test_add_reactions_in_order():
    message = reaction_message()
    inter = FakeInteraction()
    await run(Community.add_reactions, Community(None), inter, message)
    reactions = [call.args[0] for call in message.add_reaction.await_args_list]
    assert reactions == ["👍", "<:fu:1>", "👎"]
    assert "reacted with:" in inter.reply


async def test_add_reactions_needs_manage_messages():
    message = reaction_message()
    inter = FakeInteraction()
    inter.channel.permissions_for.return_value.manage_messages = False
    await run(Community.add_reactions, Community(None), inter, message)
    message.add_reaction.assert_not_awaited()
    assert "You don't have the permissions" in inter.reply
