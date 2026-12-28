"""Stand-ins for the parts of Discord that the features use."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock


class Named(SimpleNamespace):
    __hash__ = object.__hash__  # So it can be the key of a channel's permissions.


def named(name, **attributes):
    """An object with a name, such as a member, role or category."""
    return Named(name=name, **attributes)


class FakeInteraction:
    """A command or button press by a member with the given roles."""

    def __init__(self, roles=(), guild=None, custom_id=None, message=None):
        self.author = named("Officer", id=1, mention="<@1>", roles=[named(role) for role in roles])
        self.guild = guild or Mock()
        self.channel = Mock()
        self.component = SimpleNamespace(custom_id=custom_id)
        self.message = message
        self.response = AsyncMock()
        self.send = AsyncMock()
        self.edit_original_message = AsyncMock()

    @property
    def reply(self):
        """The text of the last reply."""
        call = self.edit_original_message.await_args
        return call.kwargs["content"] if "content" in call.kwargs else call.args[0]


class FakeChannel:
    """A text channel that remembers what the bot does with it."""

    def __init__(self, name="channel", guild=None, messages=()):
        self.name = name
        self.guild = guild
        self.mention = f"#{name}"
        self.messages = list(messages)
        self.send = AsyncMock()
        self.delete = AsyncMock()
        self.permissions_for = Mock()

    async def history(self, limit, after=None):
        for message in self.messages:
            created_at = getattr(message, "created_at", None)
            if after is None or created_at is None or created_at > after:
                yield message


async def run(command, cog, inter, *arguments, **options):
    """Run a command the way Discord would."""
    await command.callback(cog, inter, *arguments, **options)
