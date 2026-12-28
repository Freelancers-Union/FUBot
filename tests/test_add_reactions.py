from types import SimpleNamespace
from unittest.mock import AsyncMock

import disnake
from fakes import FakeInteraction


async def test_embed_without_a_description():
    import main

    message = SimpleNamespace(
        content="Vote 👍",
        embeds=[disnake.Embed(title="No text"), disnake.Embed(description="or <:fu:1> 👎")],
        guild=SimpleNamespace(emojis=["<:fu:1>", "<:unused:2>"]),
        add_reaction=AsyncMock(),
        jump_url="https://discord.com/channels/1/2/3",
    )
    await main.add_reactions.callback(FakeInteraction(), message)
    reactions = [call.args[0] for call in message.add_reaction.await_args_list]
    assert reactions == ["👍", "<:fu:1>", "👎"]
