"""Mission upload, against a small SFTP server on this machine."""

import asyncssh
import pytest

from commands.arma import upload_map


class PasswordServer(asyncssh.SSHServer):
    def password_auth_supported(self):
        return True

    def validate_password(self, username, password):
        return (username, password) == ("arma", "secret")


@pytest.fixture
async def server(tmp_path, monkeypatch):
    """An SFTP server that keeps its files in tmp_path/server."""
    root = tmp_path / "server"
    (root / "mpmissions").mkdir(parents=True)
    server_key = asyncssh.generate_private_key("ssh-ed25519")
    listener = await asyncssh.listen(
        "127.0.0.1",
        0,
        server_factory=PasswordServer,
        server_host_keys=[server_key],
        sftp_factory=lambda channel: asyncssh.SFTPServer(channel, chroot=str(root)),
    )
    monkeypatch.setenv("ARMA_SFTP_HOST", "127.0.0.1")
    monkeypatch.setenv("ARMA_SFTP_PORT", str(listener.get_port()))
    monkeypatch.setenv("ARMA_SFTP_USERNAME", "arma")
    monkeypatch.setenv("ARMA_SFTP_PASSWORD", "secret")
    monkeypatch.setenv("ARMA_SFTP_MAP_PATH", "/mpmissions")
    monkeypatch.setenv("ARMA_SFTP_HOST_KEY", public_key(server_key))
    monkeypatch.chdir(tmp_path)
    yield root / "mpmissions"
    listener.close()


def public_key(key):
    return key.export_public_key().decode().strip()


@pytest.fixture
def download(monkeypatch):
    """Serve the mission file without a network."""

    class FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *error):
            pass

        def get(self, url):
            return self

        async def read(self):
            return b"mission data"

    monkeypatch.setattr(upload_map.aiohttp, "ClientSession", FakeSession)


URL = "https://example.com/files/op.Altis.pbo?signature=1"


async def test_upload_reaches_the_server(server, download, caplog):
    await upload_map.upload_mission(URL)
    assert (server / "op.Altis.pbo").read_bytes() == b"mission data"
    assert "ARMA_SFTP_HOST_KEY" not in caplog.text


async def test_failed_upload_raises(server, download, monkeypatch):
    monkeypatch.setenv("ARMA_SFTP_MAP_PATH", "/no-such-folder")
    with pytest.raises(asyncssh.SFTPError):
        await upload_map.upload_mission(URL)


async def test_wrong_host_key_is_refused(server, download, monkeypatch):
    other_key = asyncssh.generate_private_key("ssh-ed25519")
    monkeypatch.setenv("ARMA_SFTP_HOST_KEY", public_key(other_key))
    with pytest.raises(asyncssh.HostKeyNotVerifiable):
        await upload_map.upload_mission(URL)
    assert list(server.iterdir()) == []


async def test_missing_host_key_still_uploads_with_a_warning(
    server, download, monkeypatch, caplog
):
    monkeypatch.setenv("ARMA_SFTP_HOST_KEY", "")
    await upload_map.upload_mission(URL)
    assert (server / "op.Altis.pbo").exists()
    assert "ARMA_SFTP_HOST_KEY is not set" in caplog.text
