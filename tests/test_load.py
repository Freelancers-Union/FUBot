"""Load every feature without connecting to Discord."""

import asyncio
from pathlib import Path

import pytest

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


@pytest.fixture
async def bot():
    bot = main.create_bot()
    yield bot
    for feature in main.FEATURES:
        bot.unload_extension(feature)  # Also stops its background tasks.


def test_every_feature_is_loaded():
    files = Path(main.__file__).parent.glob("features/*.py")
    assert sorted(main.FEATURES) == sorted(f"features.{file.stem}" for file in files)


async def test_every_command_is_registered(bot):
    commands = {}
    for command in bot.application_commands:
        body = command.body.to_dict()
        commands.update(flatten(body["name"], body))
    assert commands == COMMANDS


async def test_background_tasks_start(bot):
    await asyncio.sleep(0)  # Let the features start them.
    assert bot.cogs["Community"].weekly_report.is_running()
    assert bot.cogs["Leaderboard"].update_leaderboard.is_running()
