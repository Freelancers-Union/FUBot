"""Mission upload, against a small SFTP server on this machine."""

import os

import asyncssh
import pytest

import config
import services


class PasswordServer(asyncssh.SSHServer):
    def password_auth_supported(self):
        return True

    def validate_password(self, username, password):
        return (username, password) == ("arma", "secret")


def public_key(key):
    return key.export_public_key().decode().strip()


@pytest.fixture
async def missions(tmp_path, monkeypatch):
    """Start an SFTP server, and return the folder where missions should arrive."""
    folder = tmp_path / "server" / "mpmissions"
    folder.mkdir(parents=True)
    server_key = asyncssh.generate_private_key("ssh-ed25519")
    server = await asyncssh.listen(
        "127.0.0.1",
        0,
        server_factory=PasswordServer,
        # The second key checks that the bot asks for the one it knows.
        server_host_keys=[asyncssh.generate_private_key("ecdsa-sha2-nistp256"), server_key],
        sftp_factory=lambda channel: asyncssh.SFTPServer(channel, chroot=str(folder.parent)),
    )
    monkeypatch.setattr(config, "ARMA_SFTP_HOST", "127.0.0.1")
    monkeypatch.setattr(config, "ARMA_SFTP_PORT", server.get_port())
    monkeypatch.setattr(config, "ARMA_SFTP_USERNAME", "arma")
    monkeypatch.setattr(config, "ARMA_SFTP_PASSWORD", "secret")
    monkeypatch.setattr(config, "ARMA_SFTP_MAP_PATH", "/mpmissions")
    monkeypatch.setattr(config, "ARMA_SFTP_HOST_KEY", public_key(server_key))
    (tmp_path / "bot").mkdir()
    monkeypatch.chdir(tmp_path / "bot")
    yield folder
    server.close()


async def test_mission_arrives_complete(missions, caplog):
    data = os.urandom(3_000_000)
    await services.upload_mission("op.Altis.pbo", data)
    assert (missions / "op.Altis.pbo").read_bytes() == data
    assert "ARMA_SFTP_HOST_KEY" not in caplog.text
    assert os.listdir() == []  # Nothing is left behind next to the bot.


async def test_failed_upload_raises(missions, monkeypatch):
    monkeypatch.setattr(config, "ARMA_SFTP_MAP_PATH", "/no-such-folder")
    with pytest.raises(asyncssh.SFTPError):
        await services.upload_mission("op.Altis.pbo", b"mission data")


async def test_wrong_host_key_is_refused(missions, monkeypatch):
    other_key = asyncssh.generate_private_key("ssh-ed25519")
    monkeypatch.setattr(config, "ARMA_SFTP_HOST_KEY", public_key(other_key))
    with pytest.raises(asyncssh.HostKeyNotVerifiable):
        await services.upload_mission("op.Altis.pbo", b"mission data")
    assert list(missions.iterdir()) == []


async def test_without_a_host_key_it_uploads_with_a_warning(missions, monkeypatch, caplog):
    monkeypatch.setattr(config, "ARMA_SFTP_HOST_KEY", None)
    await services.upload_mission("op.Altis.pbo", b"mission data")
    assert (missions / "op.Altis.pbo").exists()
    assert "ARMA_SFTP_HOST_KEY is not set" in caplog.text


@pytest.mark.parametrize(
    "filename",
    ["../op.pbo", "folder/op.pbo", "folder\\op.pbo", "op.pbo\0", "a\n.pbo", "op.exe", ".pbo", ""],
)
async def test_unsafe_file_names_are_refused(missions, filename):
    with pytest.raises(services.BadMissionName):
        await services.upload_mission(filename, b"mission data")
    assert list(missions.iterdir()) == []
