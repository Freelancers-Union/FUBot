import threading

import pytest
from fakes import FakeInteraction, run

from commands import arma_cog
from commands.arma import server_query

OFFICER = "Arma Division Officer"


@pytest.fixture
def cog():
    return arma_cog.ArmACog(bot=None)


@pytest.mark.parametrize("command", ["get_players", "get_mapping"])
async def test_lists_are_for_officers_only(cog, monkeypatch, command):
    async def fake():
        return "```the list```"

    monkeypatch.setattr(arma_cog, command, fake)

    member = FakeInteraction(roles=["Arma 3"])
    await run(getattr(cog, command), cog, member)
    assert member.reply == "You do not have permission to run this command."

    officer = FakeInteraction(roles=[OFFICER])
    await run(getattr(cog, command), cog, officer)
    assert officer.reply == "```the list```"


async def test_long_list_is_sent_as_a_file(cog, monkeypatch):
    text = "\n".join(f"Player {number}" for number in range(500))

    async def fake():
        return f"```{text}```"

    monkeypatch.setattr(arma_cog, "get_players", fake)
    inter = FakeInteraction(roles=[OFFICER])
    await run(cog.get_players, cog, inter)

    assert len(inter.reply) <= 2000
    file = inter.edit_original_message.await_args.kwargs["file"]
    assert file.filename == "arma-players.txt"
    assert file.fp.read().decode() == text


async def test_server_query_does_not_block_the_bot(monkeypatch):
    threads = []

    class FakeQuery:
        def __init__(self, host, port):
            pass

        def query_server_info(self):
            threads.append(threading.current_thread())
            return {"players": 12, "description": "Op Night"}

    monkeypatch.setenv("ARMA_QUERY_PORT", "2303")
    monkeypatch.setattr(server_query, "SteamQuery", FakeQuery)

    message = await server_query.get_server_info()
    assert message == "**Player Count**: 12\n**Mission/Status**: Op Night"
    assert threads[0] is not threading.main_thread()
