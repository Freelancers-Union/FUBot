"""Load every feature without connecting to Discord."""

import main

# Every command the bot registers, with its options.
COMMANDS = {
    "Add Reactions": [],
    "arma add_mapping": ["profile_name"],
    "arma get_mapping": [],
    "arma get_players": [],
    "arma get_server_info": [],
    "arma upload_mission": ["mission"],
    "intro": [],
    "new_member_report": ["days"],
    "planetside lookup outfit": ["outfit_tag", "outfit_name", "private"],
    "planetside lookup player": ["character_name", "private"],
    "squad markup": [],
}


def flatten(name, command):
    """List the sub-commands of a command, as {"group sub_command": [option names]}."""
    options = command.get("options", [])
    if not any(option["type"] in (1, 2) for option in options):
        return {name: [option["name"] for option in options]}
    commands = {}
    for option in options:
        commands.update(flatten(f"{name} {option['name']}", option))
    return commands


async def test_every_command_is_registered():
    bot = main.create_bot()
    commands = {}
    for command in bot.application_commands:
        body = command.body.to_dict()
        commands.update(flatten(body["name"], body))
    assert commands == COMMANDS
    for feature in main.FEATURES:
        bot.unload_extension(feature)  # Also stops its background tasks.
