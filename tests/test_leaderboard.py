from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from fakes import FakeChannel, named
from features import leaderboard

TITLES = ["Best SLs in 7 Days", "Best PLs in 7 Days"]


def fake_guild(name, messages=()):
    channel = FakeChannel("🏆-leaderboard", messages=messages)
    return named(
        name,
        me=None,  # As it is while the bot is reconnecting.
        categories=[],
        channel=channel,
        fetch_channels=AsyncMock(return_value=[channel]),
    )


@pytest.fixture
def metabase(monkeypatch):
    get_rows = AsyncMock(return_value=[["Miller", 42]])
    monkeypatch.setattr(leaderboard, "get_rows", get_rows)
    return get_rows


async def update(*guilds):
    bot = SimpleNamespace(user="the bot", guilds=guilds)
    await leaderboard.Leaderboard(bot).update_leaderboard()


async def test_every_server_gets_each_table_once(metabase):
    guilds = [fake_guild("one"), fake_guild("two"), fake_guild("three")]
    await update(*guilds)
    for guild in guilds:
        embeds = guild.channel.send.await_args.kwargs["embeds"]
        assert [embed.title for embed in embeds] == TITLES
        assert embeds[0].description == (
            "Updated every 10 minutes```  #  Ribbons Name\n  1.    42   Miller\n```"
        )


async def test_the_existing_message_is_updated(metabase):
    message = SimpleNamespace(author="the bot", edit=AsyncMock())
    guild = fake_guild("one", messages=[SimpleNamespace(author="someone"), message])
    await update(guild)
    message.edit.assert_awaited_once()
    guild.channel.send.assert_not_awaited()


async def test_problems_do_not_stop_the_rest(metabase, caplog):
    broken, fine = fake_guild("broken"), fake_guild("fine")
    broken.channel.send.side_effect = RuntimeError("no permission")
    await update(broken, fine)
    fine.channel.send.assert_awaited_once()
    assert "Could not update the leaderboard in broken" in caplog.text

    fine.channel.send.reset_mock()
    metabase.side_effect = RuntimeError("Metabase is down")
    await update(fine)
    fine.channel.send.assert_not_awaited()  # The last good table stays up.
