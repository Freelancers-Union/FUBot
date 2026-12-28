import json
import logging
import threading
from unittest.mock import AsyncMock

import pytest

import services
from fakes import FakeInteraction, named, run
from features.arma import Arma

OFFICER = "Arma Division Officer"
UPLOADER = "Arma Uploader"

PLAYER = {
    "Profile_Name": "Miller",
    "Missions_Attended": 7,
    "Date_Of_Last_Mission": "2026-05-01T18:00:00.000Z",
}
MAPPING = {"Discord_Username": "miller", "Discord_ID": "42", "Profile_Name": "Miller"}


@pytest.fixture
def cog():
    return Arma()


@pytest.fixture
def attendance(monkeypatch):
    """The answers of the attendance service."""
    monkeypatch.setattr(services, "get_arma_players", AsyncMock(return_value=[PLAYER]))
    monkeypatch.setattr(services, "get_arma_mapping", AsyncMock(return_value=[MAPPING]))
    return services


@pytest.mark.parametrize("command", ["get_players", "get_mapping"])
async def test_lists_are_for_officers_only(cog, attendance, command):
    for roles in [[], ["Arma 3", UPLOADER]]:
        inter = FakeInteraction(roles)
        await run(getattr(cog, command), cog, inter)
        assert inter.reply == "You do not have permission to run this command."
    attendance.get_arma_players.assert_not_awaited()
    attendance.get_arma_mapping.assert_not_awaited()

    inter = FakeInteraction([OFFICER])
    await run(getattr(cog, command), cog, inter)
    assert "Miller" in inter.reply


async def test_long_player_list_is_sent_as_a_file(cog, attendance):
    players = [PLAYER | {"Profile_Name": f"Player {number}"} for number in range(100)]
    attendance.get_arma_players.return_value = players
    inter = FakeInteraction([OFFICER])
    await run(cog.get_players, cog, inter)
    text = inter.edit_original_message.await_args.kwargs["file"].fp.read().decode()
    assert text.count("Player ") == 100
    assert text.endswith("Total Players Tracked: 100")


async def test_everyone_can_add_their_own_mapping(cog, monkeypatch):
    calls = []

    async def fake_arma_db(method, path, **options):
        calls.append((method, path, options))
        return existing if method == "GET" else {}

    monkeypatch.setattr(services, "arma_db", fake_arma_db)
    record = {"Discord_Username": "Officer", "Discord_ID": "1", "Profile_Name": "Miller"}

    existing = []
    inter = FakeInteraction()
    await run(cog.add_mapping, cog, inter, profile_name="Miller")
    assert inter.reply == "Mapping for `Officer (1)` to `Miller` added successfully."
    assert json.loads(calls[0][2]["params"]["q"]) == {"Discord_ID": "1"}
    assert calls[1] == ("POST", "mapping", {"json": record})

    existing = [record | {"_id": "abc", "Profile_Name": "Old name"}]
    await run(cog.add_mapping, cog, inter, profile_name="Miller")
    assert inter.reply == "Mapping for `Officer (1)` to `Miller` updated successfully."
    assert calls[3] == ("PUT", "mapping/abc", {"json": record})

    existing = [record | {"_id": "abc"}]
    await run(cog.add_mapping, cog, inter, profile_name="Miller")
    assert inter.reply == "Mapping for `Officer (1)` to `Miller` already exists."
    assert len(calls) == 5  # Nothing was written.


async def test_server_info_does_not_block_the_bot(cog, monkeypatch):
    threads = []

    class FakeQuery:
        def __init__(self, host, port):
            pass

        def query_server_info(self):
            threads.append(threading.current_thread())
            return answer

    monkeypatch.setattr(services, "SteamQuery", FakeQuery)
    inter = FakeInteraction()

    answer = {"players": 12, "description": "Op Night"}
    await run(cog.get_server_info, cog, inter)
    assert inter.reply == "**Player Count**: 12\n**Mission/Status**: Op Night"
    assert threads[0] is not threading.main_thread()

    answer = {"error": "Request timed out"}
    await run(cog.get_server_info, cog, inter)
    assert "is the server online?" in inter.reply


def mission(filename="op.Altis.pbo"):
    return named("mission", filename=filename, read=AsyncMock(return_value=b"mission data"))


async def test_upload_is_for_uploaders_only(cog, monkeypatch):
    upload = AsyncMock()
    monkeypatch.setattr(services, "upload_mission", upload)

    inter = FakeInteraction([OFFICER])
    await run(cog.upload_mission, cog, inter, mission=mission())
    assert "You do not have permission to upload missions." in inter.reply
    upload.assert_not_awaited()

    inter = FakeInteraction([UPLOADER])
    await run(cog.upload_mission, cog, inter, mission=mission())
    assert inter.reply == "Mission `op.Altis.pbo` uploaded successfully."
    upload.assert_awaited_once_with("op.Altis.pbo", b"mission data")


async def test_failed_upload_is_reported_as_failed(cog, monkeypatch, caplog):
    error = OSError("could not reach 10.0.0.1")
    monkeypatch.setattr(services, "upload_mission", AsyncMock(side_effect=error))
    inter = FakeInteraction([UPLOADER])
    with caplog.at_level(logging.ERROR):
        await run(cog.upload_mission, cog, inter, mission=mission())
    assert "Mission upload failed" in inter.reply
    assert "10.0.0.1" not in inter.reply  # Details stay in the log.
    assert "10.0.0.1" in caplog.text


async def test_upload_explains_a_bad_file(cog):
    inter = FakeInteraction([UPLOADER])
    await run(cog.upload_mission, cog, inter, mission=mission("virus.exe"))
    assert inter.reply == "Mission upload failed.\nThe file has to be a `.pbo` file."
