"""Load every feature without connecting to Discord."""

# Every command the bot registers, with its options.
COMMANDS = {
    "Add Reactions": [],
    "arma add_mapping": ["profile_name"],
    "arma get_mapping": [],
    "arma get_players": [],
    "arma get_server_info": [],
    "arma upload_mission": [],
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
    import main

    for extension in main.EXTENSIONS:
        main.bot.load_extension(extension)

    commands = {}
    for command in main.bot.application_commands:
        body = command.body.to_dict()
        commands.update(flatten(body["name"], body))
    assert commands == COMMANDS
