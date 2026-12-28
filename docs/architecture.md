# FUBot architecture proposal

**Status:** proposal, open for discussion. Nothing here is built yet.

## Goal

Keep every feature FUBot has today, and make the code easy to change without breaking the live bot. This is a restructure in place, done in small steps, not a rewrite.

## Why change

| Today | Effect |
|---|---|
| Role, channel and category names are written into the code | Renaming a channel in Discord breaks a feature |
| Discord code, web requests and text formatting share the same functions | Nothing can be tested without a live Discord server |
| Features load in `on_connect`, before Discord has sent the server's roles and channels | Startup checks can see an empty server and skip their work |
| Each command handles its own errors | Some failures are hidden: a failed mission upload is reported as successful |
| Five files are fully commented out, and two loggers import a `database` package that was removed | It is hard to tell what is live |
| No tests, and a push to `develop` or `master` deploys straight away | Mistakes are found by users |

## Proposed structure

```mermaid
flowchart TB
    discord(["Discord"])

    subgraph bot["FUBot"]
        core["<b>Core</b><br/>startup, settings,<br/>error handling"]

        subgraph features["Features: commands, buttons, scheduled jobs"]
            community["<b>community</b><br/>intro, member report,<br/>add reactions"]
            planetside["<b>planetside</b><br/>lookup, leaderboard,<br/>squad markup"]
            arma["<b>arma</b><br/>missions, players,<br/>server info, onboarding"]
        end

        subgraph clients["Clients: outside services, no Discord code"]
            census["census"]
            metabase["metabase"]
            armadb["arma_db"]
            armaserver["arma_server"]
            armafiles["arma_files"]
        end
    end

    config[/"<b>Config</b><br/>.env: secrets, addresses<br/>guilds.toml: roles, channels"/]

    subgraph outside["Outside services"]
        censusapi[("PS2 Census API")]
        metabaseapi[("Metabase")]
        armadbapi[("Arma attendance DB")]
        armahost[("Arma 3 server")]
    end

    discord <--> features
    config --> core
    core -->|"loads"| features
    planetside --> census & metabase
    arma --> armadb & armaserver & armafiles
    census --> censusapi
    metabase --> metabaseapi
    armadb -->|"REST"| armadbapi
    armaserver -->|"Steam query"| armahost
    armafiles -->|"SFTP"| armahost
```

There are three parts, with one rule between them: **features may use clients, but clients never import Discord code.**

- **Core** starts the bot, reads and checks the config, creates the clients, loads the features, and handles errors nobody else caught.
- **Features** are what members see: commands, buttons and scheduled posts. They are grouped by community area, so an Arma change stays in the Arma folder.
- **Clients** each talk to one outside service and return plain Python objects. They can be tested without Discord.

### Folder layout

```text
src/fubot/
  __main__.py            start the bot
  bot.py                 FUBot class: holds the config and clients, loads features
  settings.py            secrets and addresses from the environment
  guilds.py              reads guilds.toml
  errors.py              shared error types and the error handler
  discord_helpers.py     permission checks, splitting long messages
  features/
    community/           intro.py  member_report.py  reactions.py
    planetside/          lookup.py  leaderboard.py  squad_markup.py
    arma/                missions.py  players.py  server_info.py  onboarding.py
  clients/
    census.py  metabase.py  arma_db.py  arma_server.py  arma_files.py
config/guilds.toml
tests/
```

## Main decisions

### 1. Config lives in two places

- **Environment variables** hold secrets and addresses, as now. They are checked at startup. If a feature's settings are missing, that feature is switched off with a clear log line, and the rest of the bot still starts.
- **`config/guilds.toml`** holds each Discord server's roles and channels by ID, so renaming them is safe. The live and test servers each get a section.

```toml
[guilds.live]
id = 100000000000000000

[guilds.live.roles]
arma_player   = 100000000000000001
arma_officer  = 100000000000000002
arma_uploader = 100000000000000003

[guilds.live.channels]
officers        = 100000000000000004
arma_onboarding = 100000000000000005
ps2_leaderboard = 100000000000000006
```

Once connected, the bot checks that every ID exists and logs the ones that don't. It would no longer create missing channels by itself.

### 2. No database for now

FUBot has no database of its own today. Arma attendance and Discord mappings stay in the Arma attendance DB, reached through its client. Anything else that has to survive a restart can live in Discord:

- **Button state** goes in the button's ID. Arma onboarding already does this. The intro pages would do the same, so old intro messages keep working after a restart.
- **Mission upload** takes the file directly: `/arma upload_mission file:<mission.pbo>`. This replaces the current "reply within 10 minutes" step, which is lost if the bot restarts.

Account linking, an event editor or activity history would need a database. We should add one with the first feature that needs it.

### 3. Errors are handled in one place

Clients raise specific errors, such as "service unavailable" or "not found". One handler logs the details and shows the member a short message. Buttons and scheduled jobs go through the same handler. A command reports success only after the work has finished.

### 4. Nothing blocks the bot

The Arma server query currently freezes the whole bot while it waits for a reply. `python-a2s` does the same job without blocking. Scheduled posts move from `aiocron` to disnake's own task loops, so there is one way to schedule things.

### 5. Fewer, newer dependencies

| Change | Reason |
|---|---|
| Python 3.10 → 3.13 | 3.10 reached end of life in October 2026 |
| disnake 2.9 → 2.12, auraxium 0.2 → 0.5 | Current releases; auraxium 0.5 moves to pydantic 2 |
| Remove `motor`, `pymongo`, `lazy-model` | Left over from the removed database |
| Remove `pandas`, `numpy` | Only used to print two tables |
| Remove `requests`, `aiocron`, `asyncio` from PyPI | Unused, replaced, or already part of Python |
| `requirements.txt` → `pyproject.toml` and a lock file | Separates what we chose from what came along with it |

The new versions install together on Python 3.13. The bot itself has not been run on them yet.

### 6. Tests run before deploys

- **Every pull request:** lint, tests and a Docker build on GitHub's own runners. Pull request code should never run on `pug-a3`, because this repository is public.
- **`develop` and `master`:** the same checks, then the deploy to `pug-a3` as today, but only if they pass.
- **One compose file** replaces the two near-identical ones, with a separate project name for dev and live.

The first test should load every feature without connecting to Discord. That alone would catch broken imports.

## Migration plan

Each step is its own pull request and leaves the bot working.

1. **Safety net.** Add the checks and the loading test. Delete dead code; it stays in git history. Fix the bugs found while reading the code:
   - A failed mission upload is reported as successful.
   - The mission upload does not verify the server's SSH host key.
   - "Add Reactions" fails on embeds without a description when the server has custom emojis.
   - The Arma onboarding listener reacts to buttons that aren't its own and posts an error.
   - The Arma player and mapping lists fail once they pass Discord's 2,000-character limit.
2. **Core and config.** Add the new layout, settings and `guilds.toml`. Move startup out of `on_connect`.
3. **Upgrade** Python and the libraries.
4. **Arma.** Move first, because it has the most outside services and the most to gain.
5. **PlanetSide.**
6. **Community.**
7. **Clean up.** One compose file, updated README and `.env.example`.

New features wait until step 6 is done, or go straight into the new layout.

## Not included

- New features. The old branches (`feature/config_editor`, `teamspeak-integration`, `event-logging`, `AI-wiki`) are useful as reference, but too far behind to merge. In this layout, TeamSpeak would be one new client and one new feature folder.
- Splitting the bot into several services. One process is enough for one community.
- Changes to Chartbrew or Metabase.

## Questions to settle

1. **Is a config file enough, or should officers be able to edit settings from Discord?** Proposed: a file. Editing from Discord needs a database.
2. **Are PS2 account linking and event announcements coming back?** If so soon, we should plan the database now.
3. **Who should be able to run `/arma get_mapping`?** The code has no role check today, and the command lists members' Discord IDs. Proposed: Arma officers only, like `/arma get_players`.
4. **Is it fine for the bot to stop creating missing channels?** Proposed: yes, it logs what is missing instead.
