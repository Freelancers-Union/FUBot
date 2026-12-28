import aiohttp
import aiofiles
import asyncssh
import logging
import os
import urllib.parse

async def upload_mission(url):
    """
    Uploads a mission file to the Arma server.
    Base of this function was written be @necronicalpug

    :param url: The url to the mission file.
    """
    host = os.getenv("ARMA_SFTP_HOST")
    port = int(os.getenv("ARMA_SFTP_PORT"))
    username = os.getenv("ARMA_SFTP_USERNAME")
    password = os.getenv("ARMA_SFTP_PASSWORD")
    map_path = os.getenv("ARMA_SFTP_MAP_PATH")
    if not (host and port and username and password):
        raise EnvironmentError("Missing configuration for Arma server.")

    # Parse the url to get the file name and check if it is a .pbo file i.e. exported mission file for A3.
    parsed_url = urllib.parse.urlparse(url)
    file_name = parsed_url.path.split("/")[-1]
    if not (file_name[-4:] == ".pbo"):
        raise Exception("File is not a .pbo file.")

    # Open asynchronous HTTP session and download the file from the provided url.
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            async with aiofiles.open(f"{file_name}", mode="wb") as f:
                await f.write(await response.read())

    # Open SSH connection to the server and upload the file to the correct directory.
    try:
        ssh_options = asyncssh.SSHClientConnectionOptions(
            username=username,
            password=password,
            known_hosts=known_hosts(),
            connect_timeout=15,
        )
        async with asyncssh.connect(host=host, port=port, options=ssh_options) as connection:
            async with connection.start_sftp_client() as sftp:
                await sftp.put(f"{file_name}", f"{map_path}/{file_name}")
        logging.info("Mission upload completed successfully.")
    finally:
        os.remove(file_name)


def known_hosts():
    """The host key to trust, or None to accept any server."""
    host_key = os.getenv("ARMA_SFTP_HOST_KEY")
    if not host_key:
        logging.warning(
            "ARMA_SFTP_HOST_KEY is not set, so the mission upload can't check "
            "that it's talking to the real Arma server."
        )
        return None
    return [asyncssh.import_public_key(host_key)], [], []
