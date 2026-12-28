"""Settings: secrets from the environment, and the Discord names the bot looks for.

If a role or channel is renamed in Discord, change it here.
"""

import os


def env(name, default=None):
    """Read a setting. Docker Compose passes unset ones as empty text."""
    return os.getenv(name) or default


LOG_LEVEL = env("LOGLEVEL", "INFO")
DISCORD_TOKEN = env("DISCORDTOKEN")

# PlanetSide 2
CENSUS_TOKEN = env("CENSUS_TOKEN", "s:example")

# Arma attendance service
ARMA_DB_HOST = env("ARMA_DB_HOST")
ARMA_DB_TOKEN = env("ARMA_DB_TOKEN")

# Arma 3 server
ARMA_HOST = env("ARMA_HOST")
ARMA_QUERY_PORT = int(env("ARMA_QUERY_PORT", 2303))
ARMA_SFTP_HOST = env("ARMA_SFTP_HOST")
ARMA_SFTP_PORT = int(env("ARMA_SFTP_PORT", 22))
ARMA_SFTP_USERNAME = env("ARMA_SFTP_USERNAME")
ARMA_SFTP_PASSWORD = env("ARMA_SFTP_PASSWORD")
ARMA_SFTP_MAP_PATH = env("ARMA_SFTP_MAP_PATH")
ARMA_SFTP_HOST_KEY = env("ARMA_SFTP_HOST_KEY")

# Roles
MEMBER_ROLE = "Member"
PUBLIC_ROLE = "Public player"
GUEST_ROLE = "Guest"
PLANETSIDE_ROLE = "Planetside 2"
ARMA_ROLE = "Arma 3"
ARMA_OFFICER_ROLE = "Arma Division Officer"
ARMA_UPLOADER_ROLE = "Arma Uploader"

# Channels and categories
OFFICERS_CHANNEL = "officers"
ANNOUNCEMENTS_CHANNEL = "community-announcements"
ARMA_ONBOARDING_CHANNEL = "arma-on-board"
ARMA_ONBOARDING_CATEGORY = "📜-ArmA-onboarding"

# PlanetSide 2 leaderboard. Delete this block with features/leaderboard.py.
METABASE_URL = env("METABASE_URL", "http://host.docker.internal:3000")
METABASE_KEY = env("METABASE_KEY")
LEADERBOARD_CHANNEL = "🏆-leaderboard"
LEADERBOARD_CATEGORY = "═【 Planetside 2 】═"
