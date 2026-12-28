# FUBot architecture

**FUBot should be simple to work with.** That comes before any saving in size or cost: being able to find and change things easily matters more than a smaller image on a server we already pay for.

## Structure

```mermaid
flowchart TB
    discord(["Discord"])

    subgraph bot["FUBot: one process on our own server"]
        subgraph features["features/: what members see"]
            intro["intro"]
            community["community<br/>member report,<br/>add reactions"]
            onboarding["arma_onboarding"]
            planetside["planetside<br/>lookup,<br/>squad markup"]
            arma["arma<br/>missions, players,<br/>server info"]
            leaderboard["leaderboard<br/>(will move out)"]
        end
        config["<b>config.py</b><br/>secrets, role and<br/>channel names"]
        services["<b>services.py</b><br/>calls to outside<br/>services, no<br/>Discord code"]
    end

    subgraph outside["Outside services"]
        census[("PS2 Census API")]
        armadb[("Arma attendance service")]
        armahost[("Arma 3 server")]
        metabase[("Metabase")]
    end

    discord <--> features
    config --> features
    planetside & arma --> services
    services --> census & armadb & armahost
    leaderboard --> metabase
```

```text
src/
  main.py              start the bot, load the features
  config.py            secrets from the environment, role and channel names
  helpers.py           role check, long lists, creating missing channels
  services.py          calls to outside services
  features/
    intro.py           intro message, buttons on old membership requests
    community.py       member report, add reactions
    planetside.py      player and outfit lookup, squad markup
    leaderboard.py     PlanetSide 2 leaderboard
    arma.py            missions, players, mapping, server info
    arma_onboarding.py
tests/                 run without Discord or any outside service
```

There is one rule: **`services.py` never imports Discord code**, so it can be tested without a Discord server.

The number of files isn't a target. If a file gets hard to follow, split it.

## Decisions

1. **Names in one file.** Role and channel names are in `config.py`. A rename in Discord is a one-line fix.
2. **No database.** The bot doesn't store anything itself. To know whether this week's member report is already posted, it looks in the channel.
3. **Missing channels are created.** The leaderboard and the Arma onboarding share `ensure_channel` in `helpers.py` for this.
4. **The attendance lists are for Arma officers.** `/arma get_players` and `/arma get_mapping` need the "Arma Division Officer" role, because they list members' Discord IDs. `/arma add_mapping` is open to everyone, because it only links the member who runs it.
5. **Few libraries.** `requirements.txt` lists only what the code imports.
6. **One workflow, one compose file.** Lint and tests run on every pull request, and have to pass before `develop` or `master` is deployed. This repository is public, so pull request code runs on GitHub's own runners, without secrets, and never on our server.
7. **Dev and prod can't touch each other.** They share one server, so the environment is part of the Docker project name, the container name and the image name.

## What comes next

**The leaderboard moves to the AWS bot.** Until then it's in one file. To remove it from this bot:

1. Delete `src/features/leaderboard.py` and `tests/test_leaderboard.py`.
2. Delete its line in `src/main.py` and its block in `src/config.py`.
3. Delete `METABASE_URL` and `METABASE_KEY` from `docker-compose.yml`, `.github/workflows/fubot.yml`, `.env.example` and the GitHub secrets.

This bot then no longer needs Metabase. Before switching Metabase off, check that nothing else uses it.

## Steps to do by hand

These need access to the server or to the settings of this repository.

**Before merging**

- [ ] In GitHub, under Settings → Actions → General, require approval for all external contributors. A pull request from a fork brings its own copy of the workflow, which could ask to run on `pug-a3`. This setting is what stops it.
- [ ] Optional, but recommended: add the secret `ARMA_SFTP_HOST_KEY`, so missions are only ever sent to the real Arma server. Get the key with `ssh-keyscan -t ed25519 -p PORT HOST` and leave out the host name, so it starts with `ssh-ed25519`. Until it's set, uploads work as before and the log has a warning.

**After both bots are deployed**

- [ ] Stop the Chartbrew, Postgres and MongoDB containers on any server that still runs them.
- [ ] Delete their data folders: `/var/lib/chartbrew/db`, `/var/lib/FUBot/mongodb` and `/var/lib/FUBot-dev/mongodb`. This can't be undone, so take a copy first if anyone might want the data.
- [ ] Delete the `CB_*` and `MONGO_*` secrets in GitHub.
- [ ] Remove the old Docker network: `docker network rm fubot_default`.

The old `fubot-dev` and `fubot-prod` containers need nothing: each deploy replaces its own.

## What it saved

The hosting bill changes by **0%**, because the bot shares a server we already pay for.

| | Before | Now | Change |
|---|---|---|---|
| Installed libraries | 43 packages | 25 packages | −42% |
| Disk used by libraries | 156 MB | 50 MB | −68% |
| Memory with every feature loaded | 120 MB | 80 MB | −33% |
| Python base image (download) | 407 MB | 43 MB | −89% |
| Pictures copied into the image | 58 MB | 0.1 MB | −99% |

Memory was measured without a connection to Discord, so the running bot uses more.
