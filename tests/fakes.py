"""Stand-ins for the parts of Discord that the features use."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock


def named(name, **attributes):
    """An object with a name, such as a role, channel or category."""
    return SimpleNamespace(name=name, **attributes)


class FakeInteraction:
    """A command or button press by a member with the given roles."""

    def __init__(self, roles=(), guild=None, custom_id=None, message=None):
        self.author = named(
            "officer", id=1, mention="<@1>", roles=[named(role) for role in roles]
        )
        self.guild = guild
        self.component = SimpleNamespace(custom_id=custom_id)
        self.message = message
        self.channel = Mock()
        self.response = AsyncMock()
        self.send = AsyncMock()
        self.edit_original_message = AsyncMock()

    @property
    def reply(self):
        """The text of the last reply."""
        call = self.edit_original_message.await_args
        return call.kwargs.get("content") or call.args[0]


async def run(command, cog, inter, **options):
    """Run a command the way Discord would, without its permission prompts."""
    await command.callback(cog, inter, **options)
