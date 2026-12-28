from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from fakes import named

from services.ps2_leader_messages import PS2LeaderBoaed


def fake_guild(name):
    channel = named("🏆-leaderboard", send=AsyncMock(), permissions_for=Mock())
    channel.history = Mock(return_value=SimpleNamespace(flatten=AsyncMock(return_value=[])))
    return named(name, me=object(), channels=[channel])


async def test_each_server_gets_each_table_once():
    guilds = [fake_guild("one"), fake_guild("two")]
    leaderboard = PS2LeaderBoaed(SimpleNamespace(guilds=guilds))
    leaderboard.response_to_text = AsyncMock(return_value="the table")
    await leaderboard.update_leader_message()

    for guild in guilds:
        embeds = guild.channels[0].send.await_args.kwargs["embeds"]
        assert [embed.title for embed in embeds] == [
            "Best SLs in 7 Days",
            "Best PLs in 7 Days",
        ]
        assert embeds[0].description == "Updated every 10 minutes```the table```"
