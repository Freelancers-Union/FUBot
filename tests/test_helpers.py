from types import SimpleNamespace
from unittest.mock import AsyncMock

import helpers
from fakes import FakeInteraction, named


def test_has_role():
    officer = named("someone", roles=[named("Arma Division Officer")])
    assert helpers.has_role(officer, "Arma Division Officer")
    assert not helpers.has_role(officer, "Arma Uploader")
    assert not helpers.has_role(named("someone in a DM"), "Arma Uploader")


async def test_short_table_is_a_message():
    inter = FakeInteraction()
    rows = [("Ann", 3), ("Robert", 12)]
    await helpers.send_table(inter, ("Name", "Missions"), rows, "Total: 2", "list.txt")
    assert inter.reply == "```\n  Name Missions\n   Ann        3\nRobert       12\nTotal: 2```"


async def test_table_becomes_a_file_at_the_message_limit():
    async def send(size):
        inter = FakeInteraction()
        await helpers.send_table(inter, ("x" * size,), [], "end", "list.txt")
        return inter

    # The code block, the line break and the footer take up the other 11.
    fits = await send(2000 - 11)
    assert len(fits.reply) == 2000
    assert "file" not in fits.edit_original_message.await_args.kwargs

    too_long = await send(2000 - 10)
    assert len(too_long.reply) < 2000
    file = too_long.edit_original_message.await_args.kwargs["file"]
    assert file.filename == "list.txt"
    assert file.fp.read().decode() == "x" * 1990 + "\nend"


async def test_ensure_channel_creates_only_what_is_missing():
    existing = named("leaderboard")
    guild = SimpleNamespace(
        name="FU",
        fetch_channels=AsyncMock(return_value=[existing]),
        create_text_channel=AsyncMock(),
    )
    assert await helpers.ensure_channel(guild, "leaderboard") is existing
    guild.create_text_channel.assert_not_awaited()

    await helpers.ensure_channel(guild, "on-board", "category")
    guild.create_text_channel.assert_awaited_once_with(name="on-board", category="category")
