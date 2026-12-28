import io

import disnake

MESSAGE_LIMIT = 2000


async def send_text(inter: disnake.Interaction, text: str, filename: str):
    """
    Reply with some text, as an attached file if it's too long for a message

    Parameters
    ----------
    inter: The interaction to reply to
    text: The text to send
    filename: What to call the file, if one is needed
    """
    if len(text) <= MESSAGE_LIMIT:
        await inter.edit_original_message(content=text)
        return
    await inter.edit_original_message(
        content="The list is too long for a message, so here it is as a file.",
        file=disnake.File(io.BytesIO(text.strip("`").encode()), filename=filename),
    )
