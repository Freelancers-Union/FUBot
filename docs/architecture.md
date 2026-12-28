# FUBot architecture proposal

**Status:** proposal, open for discussion. Nothing here is built yet.

## Goal

**FUBot should be simple to work with.** That comes before any saving in size or cost: the bot is self-hosted, so a smaller image matters far less than being able to find and change things easily.

Every feature members use today stays.

In practice, there is one obvious place for each change:

| To change | Edit |
|---|---|
| A command, or what it says | Its file in `features/` |
| A role or channel name | `config.py` |
| How we talk to an outside service | `services.py` |

## Structure

```mermaid
flowchart TB
    discord(["Discord"])

    subgraph bot["FUBot: one process, on the same server as today"]
        subgraph features["features/: what members see"]
            intro["intro"]
            community["community<br/>member report,<br/>add reactions"]
            planetside["planetside<br/>lookup, leaderboard,<br/>squad markup"]
            arma["arma<br/>missions, players,<br/>server info"]
            onboarding["arma_onboarding"]
        end
        config["<b>config.py</b><br/>secrets, role and<br/>channel names"]
        services["<b>services.py</b><br/>all calls to<br/>outside services,<br/>no Discord code"]
    end

    subgraph outside["Outside services: same as today"]
        census[("PS2 Census API")]
        metabase[("Metabase")]
        armadb[("Arma attendance service")]
        armahost[("Arma 3 server")]
    end

    discord <--> features
    config --> features
    planetside & arma --> services
    services --> census & metabase & armadb & armahost
```

```text
src/
  main.py              start the bot, load the features
  config.py            secrets from the environment, role and channel names
  helpers.py           permission checks, error messages, splitting long messages
  services.py          every call to an outside service
  features/
    intro.py
    community.py       member report, add reactions
    planetside.py      lookup, leaderboard, squad markup
    arma.py            missions, players, server info
    arma_onboarding.py
tests/
  test_load.py         loads every feature without connecting to Discord
```

There is one rule: **`services.py` never imports Discord code**, so it can be tested without a Discord server.

The number of files isn't a target. If a file gets hard to follow, split it.

## Decisions

1. **Names in one file.** Role and channel names move from the features into `config.py`. A rename in Discord becomes a one-line fix.
2. **No database.** The bot doesn't store anything itself, and nothing in this repository runs or connects to a database server. Everything left over from the old ones is deleted, as listed below.
3. **Mission upload in one step.** `/arma upload_mission` takes the file directly. This removes the "reply within 10 minutes" step and the code that waits for it.
4. **The server query stops freezing the bot.** Today the whole bot stops while it waits for the Arma server. Running the same query in the background fixes that with one line and no new library.
5. **Fewer libraries to keep up to date.** `requirements.txt` lists only what we use directly: `disnake`, `aiohttp`, `auraxium`, `asyncssh`, `emoji` and `SteamQuery`. This drops `pandas` and `numpy` (used to print two tables), the leftover database libraries, `aiocron`, `aiofiles` and `requests`.
6. **Python 3.13 on the slim image.** Python 3.10 reached end of life in October 2026.
7. **One workflow, one compose file.** Lint and the load test run on every pull request. The same checks must pass before `develop` or `master` deploys to `pug-a3`. Pull request code never runs on `pug-a3`, because this repository is public. Tests use GitHub's standard runners, which are free for public repositories.

## Database leftovers to delete

None of this is used by the running bot.

| What | Where |
|---|---|
| Chartbrew and its Postgres database | `chartbrew-compose.yml`, `.github/workflows/chartbrew.yml` |
| MongoDB settings (`MONGO_*`) | `.env.example`, both compose files, both deploy workflows |
| MongoDB packages | `motor`, `pymongo` and `lazy-model` in `requirements.txt` |
| Code that is never loaded | `commands/link_ps2_discord.py`, `commands/role_added.py`, `helpers/sync_commands.py`, everything in `loggers/` |
| Commented-out database startup | `main.py` |
| MongoDB mentions | `README.md` |

Some of it is outside this repository, so someone with access has to do it by hand:

- Stop the Chartbrew, Postgres and MongoDB containers on any server that still runs them.
- Delete their data folders: `/var/lib/chartbrew/db`, `/var/lib/FUBot/mongodb` and `/var/lib/FUBot-dev/mongodb`. This can't be undone, so take a copy first if anyone might want the data.
- Delete the `CB_*` and `MONGO_*` secrets in GitHub.

Two outside services stay for now, because live features depend on them. The bot calls both over the web and doesn't run either one:

- **Arma attendance service** (`ARMA_DB_*`): used by `/arma get_players`, `/arma get_mapping` and `/arma add_mapping`.
- **Metabase:** used by the PlanetSide 2 leaderboard.

## Plan

Three pull requests, each leaving the bot working.

1. **Clean up.** Delete the database leftovers above, other dead code, unused pictures and unused libraries. Add the load test and the single workflow. Update the README, which lists commands that no longer exist and none of the Arma ones. Fix these bugs:
   - A failed mission upload is reported as successful.
   - The mission upload does not verify the server's SSH host key.
   - "Add Reactions" fails on embeds without a description when the server has custom emojis.
   - The Arma onboarding listener reacts to buttons that aren't its own and posts an error.
   - The Arma player and mapping lists fail once they pass Discord's 2,000-character limit.
2. **Restructure** into the layout above, including the one-step mission upload.
3. **Upgrade** to Python 3.13, the slim image and current libraries.

Deleted code stays in git history.

## What it saves

This is a side effect, not the goal. The hosting bill changes by **0%** from this work alone, because the bot shares a server we already pay for.

| | Today | Proposed | Change |
|---|---|---|---|
| Installed libraries | 43 packages | 25 packages | −42% |
| Disk used by libraries | 156 MB | 50 MB | −68% |
| Memory used by libraries | About 124 MB | About 81 MB | −35% |
| Python base image (download) | 407 MB | 43 MB | −89% |
| Pictures copied into the image | 58 MB | Under 1 MB | −98% or more |

Library figures were measured with the libraries loaded on their own, not with the bot running. The current set was measured on Python 3.12, because 3.10 wasn't available.

Two later changes would also leave fewer things to look after:

- **Metabase.** If only the leaderboard needs it, the bot could read that data directly and Metabase could be switched off.
- **AWS storage.** The bot loads its logo and a few intro icons from an S3 bucket. If the bucket holds nothing else, the icons could live in this repository.

## Left out on purpose

An earlier version of this proposal had more parts. These were dropped because a bot with about 1,700 lines of live code doesn't need them: a separate client module per service, a `guilds.toml` file with IDs for every role and channel, a settings library, a lock file, and Docker builds on every pull request.

## Questions to settle

1. **Does "no database" include the Arma attendance service?** Proposed: no, keep it. Removing it would also remove `/arma get_players`, `/arma get_mapping` and `/arma add_mapping`.
2. **Does anything besides the leaderboard use Metabase?**
3. **Who should be able to run `/arma get_mapping`?** The code has no role check today, and the command lists members' Discord IDs. Proposed: Arma officers only, like `/arma get_players`.
4. **Can the bot stop creating missing channels by itself?** Proposed: yes, it logs what is missing instead. That is less code to maintain.

**Settled:** Chartbrew is no longer used and will be removed.
