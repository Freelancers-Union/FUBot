"""Every call to an outside service.

Nothing here knows about Discord. If a call fails, it raises an exception.
The one exception to "every" is features/leaderboard.py, which will move out.
"""

import asyncio
import functools
import json
import logging

import aiohttp
import asyncssh
import auraxium
from auraxium import ps2
from steam import SteamQuery

import config

# --- PlanetSide 2 Census API ---


@functools.cache
def census():
    """The shared Census client. Made on first use, because it needs a running bot."""
    return auraxium.Client(service_id=config.CENSUS_TOKEN)


async def get_ps2_character(name):
    """Return a character, their outfit and their place in it.

    The character is None if nobody has that name, and the other two are None
    if they aren't in an outfit.
    """
    character = await census().get_by_name(ps2.Character, name)
    if character is None:
        return None, None, None
    outfit = await character.outfit()
    if outfit is None:
        return character, None, None
    return character, outfit, await character.outfit_member()


async def get_ps2_outfit(tag=None, name=None):
    """Return an outfit by its tag or its name, or None if there isn't one."""
    if tag:
        return await census().get(ps2.Outfit, alias_lower=tag.lower())
    if name:
        return await census().get(ps2.Outfit, name_lower=name.lower())
    return None


async def get_ps2_outfit_leader(outfit):
    """Return an outfit's leader and their faction."""
    leader = await census().get_by_id(ps2.Character, outfit.leader_character_id)
    return leader, await census().get_by_id(ps2.Faction, leader.faction_id)


async def count_online_members(outfit):
    """Return how many members of an outfit are in the game right now."""
    query = outfit.query()
    query.show("outfit_id")

    members = query.create_join("outfit_member")
    members.set_inject_at("members")
    members.set_list(True)
    members.set_outer(False)
    members.show("character_id", "rank")

    # This looks like a detour, but Census only filters the members through it.
    character = members.create_join("character")
    character.set_inject_at("character")
    character.set_fields("character_id")
    character.set_outer(False)

    status = character.create_join("characters_online_status")
    status.set_inject_at("online_status")
    status.set_outer(False)
    status.show("online_status")

    # An online member's status is the ID of the world they're on. Offline is 0,
    # which isn't a world, so this drops everyone who is offline.
    world = status.create_join("world")
    world.set_inject_at("ignore")
    world.set_fields("online_status", "world_id")
    world.set_outer(False)
    world.show("world_id")

    data = await census().request(query)
    return len(data["outfit_list"][0]["members"]) if data["outfit_list"] else 0


# --- Arma attendance service ---


async def arma_db(method, path, **options):
    """Call the attendance service and return its answer."""
    if not (config.ARMA_DB_HOST and config.ARMA_DB_TOKEN):
        raise RuntimeError("ARMA_DB_HOST and ARMA_DB_TOKEN have to be set.")
    headers = {
        "content-type": "application/json",
        "x-apikey": config.ARMA_DB_TOKEN,
        "cache-control": "no-cache",
    }
    url = f"https://{config.ARMA_DB_HOST}/rest/{path}"
    async with aiohttp.ClientSession(headers=headers, raise_for_status=True) as session:
        async with session.request(method, url, **options) as response:
            return await response.json()


async def get_arma_players():
    """Return everyone who has played on the Arma server."""
    return await arma_db("GET", "attendance")


async def get_arma_mapping():
    """Return which Discord user goes with which Arma profile."""
    return await arma_db("GET", "mapping")


async def save_arma_mapping(username, discord_id, profile_name):
    """Link a Discord user to their Arma profile, and return what was done."""
    record = {
        "Discord_Username": username,
        "Discord_ID": discord_id,
        "Profile_Name": profile_name,
    }
    search = json.dumps({"Discord_ID": discord_id}, separators=(",", ":"))
    existing = await arma_db("GET", "mapping", params={"q": search})
    if not existing:
        await arma_db("POST", "mapping", json=record)
        return "added successfully"
    if existing[0]["Profile_Name"] == profile_name:
        return "already exists"
    await arma_db("PUT", f"mapping/{existing[0]['_id']}", json=record)
    return "updated successfully"


# --- Arma 3 server ---


async def get_arma_server_info():
    """Ask the Arma server what it's running. The answer has "error" if it's down."""
    query = SteamQuery(config.ARMA_HOST, config.ARMA_QUERY_PORT)
    # The query blocks while it waits, so it runs in a thread to keep the bot going.
    return await asyncio.to_thread(query.query_server_info)


class BadMissionName(Exception):
    """The file isn't safe to put in the missions folder. The text says why."""


def check_mission_name(filename):
    if not filename.endswith(".pbo") or filename == ".pbo":
        raise BadMissionName("The file has to be a `.pbo` file.")
    if "/" in filename or "\\" in filename or not filename.isprintable():
        raise BadMissionName("The file name has characters that aren't allowed.")


async def upload_mission(filename, data):
    """Put a mission file in the Arma server's missions folder."""
    check_mission_name(filename)
    if not (
        config.ARMA_SFTP_HOST
        and config.ARMA_SFTP_USERNAME
        and config.ARMA_SFTP_PASSWORD
        and config.ARMA_SFTP_MAP_PATH
    ):
        raise RuntimeError("The ARMA_SFTP_* settings have to be set.")

    if config.ARMA_SFTP_HOST_KEY:
        host_key = asyncssh.import_public_key(config.ARMA_SFTP_HOST_KEY)
        known_hosts = ([host_key], [], [])
    else:
        logging.warning(
            "ARMA_SFTP_HOST_KEY is not set, so the mission upload can't check "
            "that it's talking to the real Arma server."
        )
        known_hosts = None  # Accept any server.

    async with asyncssh.connect(
        config.ARMA_SFTP_HOST,
        port=config.ARMA_SFTP_PORT,
        username=config.ARMA_SFTP_USERNAME,
        password=config.ARMA_SFTP_PASSWORD,
        known_hosts=known_hosts,
        connect_timeout=15,
    ) as connection:
        async with connection.start_sftp_client() as sftp:
            async with sftp.open(f"{config.ARMA_SFTP_MAP_PATH}/{filename}", "wb") as file:
                await file.write(data)
