from types import SimpleNamespace
from unittest.mock import AsyncMock

import auraxium
import pytest

import services
from fakes import FakeInteraction, named, run
from features.planetside import PlanetSide

CHARACTER = named(
    "Miller",
    faction_id=3,
    battle_rank=SimpleNamespace(value=94),
    prestige_level=2,
    times=SimpleNamespace(
        last_save_date="2026-03-17 20:39:01.0",
        creation_date="2012-11-20 19:14:01.0",
        minutes_played=600,
    ),
)
OUTFIT = named(
    "Freelancers Union",
    alias="FU",
    alias_lower="fu",
    member_count=329,
    time_created_date="2012-11-20 19:16:33.0",
)
MEMBERSHIP = SimpleNamespace(rank="Leader", member_since_date="2012-11-20 19:16:33.0")


async def look_up(command, **options):
    """Run a lookup, and return the text or the embed that it ends with."""
    cog = PlanetSide()
    inter = FakeInteraction()
    await run(getattr(cog, command), cog, inter, **options)
    call = inter.edit_original_message.await_args
    return call.kwargs.get("embed") or call.args[0]


def fields(embed):
    return {field.name: field.value for field in embed.fields}


async def test_player(monkeypatch):
    found = AsyncMock(return_value=(CHARACTER, OUTFIT, MEMBERSHIP))
    monkeypatch.setattr(services, "get_ps2_character", found)
    embed = await look_up("player", character_name="miller")
    assert embed.title == "__Miller:__"
    assert fields(embed) == {
        "Last Seen": "2026-03-17 20:39",
        "Battle Rank": "94",
        "ASP": "2",
        "Created": "2012-11-20 19:14",
        "Playtime": "10 Hours",
        "Outfit": "[[FU]](https://ps2.fisu.pw/outfit/?name=fu) Freelancers Union",
        "Rank": "Leader",
        "Joined": "2012-11-20 19:16",
    }

    found.return_value = (CHARACTER, None, None)
    assert "Outfit" not in fields(await look_up("player", character_name="miller"))

    found.return_value = (None, None, None)
    embed = await look_up("player", character_name="nobody")
    assert embed.title == "Character Not Found 😕"


async def test_outfit(monkeypatch):
    leader = (CHARACTER, "Terran Republic")
    monkeypatch.setattr(services, "get_ps2_outfit", AsyncMock(return_value=OUTFIT))
    monkeypatch.setattr(services, "get_ps2_outfit_leader", AsyncMock(return_value=leader))
    monkeypatch.setattr(services, "count_online_members", AsyncMock(return_value=3))
    embed = await look_up("outfit", outfit_tag="fu")
    assert embed.title == "__[FU] Freelancers Union:__"
    assert fields(embed) == {
        "Faction": "Terran Republic",
        "Leader": "Miller",
        "Members": "329",
        "Online": "3",
        "Founded": "2012-11-20",
    }


async def test_outfit_without_a_tag_or_name():
    assert (await look_up("outfit")).title == "Outfit Not Found 😕"


@pytest.mark.parametrize(
    ("error", "text"),
    [
        (auraxium.errors.MaintenanceError, "Census API Maintenance. 😕"),
        (auraxium.errors.CensusError, "Census API Error. 😕"),
        (KeyError, "Generic Error. 😕"),
    ],
)
async def test_lookup_errors(monkeypatch, error, text):
    failure = error.__new__(error)  # Some of these need details that don't matter here.
    monkeypatch.setattr(services, "get_ps2_character", AsyncMock(side_effect=failure))
    assert await look_up("player", character_name="miller") == text
