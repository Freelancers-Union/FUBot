"""Small things that more than one feature needs."""

import io
import logging

import disnake

MESSAGE_LIMIT = 2000


def has_role(member, role_name):
    """Whether the member has a role with this name. Always False in a DM."""
    return any(role.name == role_name for role in getattr(member, "roles", []))


async def ensure_channel(guild, name, category=None):
    """Find a text channel by name, or create it if the server doesn't have it."""
    # Ask Discord rather than the bot's own list: that's empty while a server is
    # unreachable, and the channel would be created a second time.
    channel = disnake.utils.get(await guild.fetch_channels(), name=name)
    if channel is None:
        logging.info("Creating channel %s in %s", name, guild.name)
        channel = await guild.create_text_channel(name=name, category=category)
    return channel


async def send_table(inter, headers, rows, footer, filename):
    """Reply with a table, as an attached file if it's too long for a message."""
    text = f"{format_table(headers, rows)}\n{footer}"
    message = f"```\n{text}```"
    if len(message) <= MESSAGE_LIMIT:
        await inter.edit_original_message(content=message)
    else:
        await inter.edit_original_message(
            content="The list is too long for a message, so here it is as a file.",
            file=disnake.File(io.BytesIO(text.encode()), filename=filename),
        )


def format_table(headers, rows):
    """Line up rows of values under their headers."""
    lines = [[str(value) for value in row] for row in [headers, *rows]]
    widths = [max(len(value) for value in column) for column in zip(*lines)]
    return "\n".join(
        " ".join(value.rjust(width) for value, width in zip(line, widths)) for line in lines
    )
