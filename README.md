# Freelancers Union Discord Bot

FUBot is a Python Discord bot built for the Freelancers Union Discord.

## Commands

| Command | What it does | Who can use it |
|---|---|---|
| `/intro` | Sends you the intro message as a DM | Everyone |
| `/planetside lookup player` | Shows a PlanetSide 2 character | Everyone |
| `/planetside lookup outfit` | Shows a PlanetSide 2 outfit, by tag or name | Everyone |
| `/squad markup` | Shows the markup for colourful squad names | Everyone |
| `/arma get_server_info` | Shows what the Arma server is running | Everyone |
| `/arma add_mapping` | Links you to your Arma profile name | Everyone |
| `/arma get_mapping` | Lists who is linked to which Arma profile | "Arma Division Officer" role |
| `/arma get_players` | Lists who has played on the Arma server | "Arma Division Officer" role |
| `/arma upload_mission` | Uploads a `.pbo` mission file to the Arma server | "Arma Uploader" role |
| `/new_member_report` | Posts who joined recently in `#officers` | Anyone who can write in `#officers` |
| Add Reactions | Reacts to a message with every emoji in it. Right-click the message, then **Apps** | Anyone who can manage messages |

## What it does by itself

- Sends the intro to everyone who joins.
- Posts the new member report in `#officers` every Friday at 17:00 UTC.
- Updates the PlanetSide 2 leaderboard every 10 minutes.
- Tells the Arma officers when someone picks the "Arma 3" role, and helps them with the onboarding.
- Creates the leaderboard and Arma onboarding channels if they don't exist.

## Run it on your computer

You need [Python 3.13](https://www.python.org/downloads/) and your own test bot from the
[Discord developer portal](https://discord.com/developers/applications), with the "Server Members"
and "Message Content" intents switched on.

1. Install what it needs: `pip install -r src/requirements.txt -r requirements-dev.txt`
2. Copy [.env.example](.env.example) to `.env` and fill it in. Only `DISCORDTOKEN` is required.
   The features whose settings are empty just won't work.
3. Start it: `dotenv run -- python src/main.py`

Before you open a pull request, run `ruff check` and `pytest`. The tests don't connect to anything.
`ruff format` tidies up the layout of the code.

## Find your way around

| To change | Edit |
|---|---|
| A command, or what it says | Its file in `src/features/` |
| A role or channel name, or a setting | `src/config.py` |
| How we talk to an outside service | `src/services.py` |

To add a feature, create a file in `src/features/` and add it to the list in `src/main.py`.
[docs/architecture.md](docs/architecture.md) explains the rest.

## Deployment

Both bots run in Docker on our own server. Pushing to `develop` updates the dev bot, and pushing to
`master` updates the prod bot, once the tests pass. To deploy a branch again without a change, run the
**FUBot** workflow by hand from the Actions tab.

On the server, `docker logs fubot-dev` and `docker logs fubot-prod` show the logs.

A new setting goes in four places: `src/config.py`, `.env.example`, `docker-compose.yml` and
`.github/workflows/fubot.yml`.

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

## Maintainers

- Guthammer
- Karlish
- Deltadstroyer
