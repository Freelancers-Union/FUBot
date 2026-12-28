# FUBot architecture proposal

**Status:** proposal, open for discussion. Nothing here is built yet.

## Goal

Make FUBot simpler and cheaper to run, and keep every feature members use today.

- **Simpler:** fewer files, fewer libraries, fewer moving parts.
- **Cheaper:** no new servers, services or subscriptions, and less memory and disk on the server we have.

## Cost check

**The hosting bill changes by 0% from this work alone.** The bot shares a server we already pay for, so the savings below free up room on it. They only lower the bill if they let us move to a smaller server or switch something off.

What we pay for:

| | Today | Proposed | Change in cost |
|---|---|---|---|
| Server | Shared with the Arma server | Same | 0% |
| Database | None of its own | None | 0% |
| Outside services | Census, Metabase, Arma attendance DB | Same, called no more often | 0% |
| Test runs | None | GitHub's standard runners, [free for public repositories](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | 0% |

What the bot uses:

| | Today | Proposed | Change |
|---|---|---|---|
| Installed libraries | 43 packages | 25 packages | −42% |
| Disk used by libraries | 156 MB | 50 MB | −68% |
| Memory used by libraries, for each running bot | About 124 MB | About 81 MB | −35% |
| Python base image (download) | 407 MB | 43 MB | −89% |
| Pictures copied into the image, almost all unused today | 58 MB | Under 1 MB | −98% or more |

Library sizes and memory were measured with the libraries loaded on their own, not with the bot running, so the running bot's total memory will likely drop by less than 35%. The current set was measured on Python 3.12, because 3.10 wasn't available.

Two rules keep it this way:

1. Tests run only on GitHub's standard runners. Larger runners cost money, even for public repositories.
2. A new paid service, server or database container needs its own discussion first.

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
        armadb[("Arma attendance DB")]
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

That is 9 source files instead of 24. There is one rule: **`services.py` never imports Discord code**, so it can be tested without a Discord server.

## Decisions

1. **Names in one file.** Role and channel names move from the features into `config.py`. A rename in Discord becomes a one-line fix.
2. **No database.** If a future feature needs to store something, start with SQLite: one file on the same server, nothing extra to run or pay for.
3. **Mission upload in one step.** `/arma upload_mission` takes the file directly. This removes the "reply within 10 minutes" step and the code that waits for it.
4. **The server query stops freezing the bot.** Today the whole bot stops while it waits for the Arma server. Running the same query in the background fixes that with one line and no new library.
5. **Fewer libraries.** `requirements.txt` lists only what we use directly: `disnake`, `aiohttp`, `auraxium`, `asyncssh`, `emoji` and `SteamQuery`. This drops `pandas` and `numpy` (used to print two tables), the leftover database libraries, `aiocron`, `aiofiles` and `requests`.
6. **Python 3.13 on the slim image.** Python 3.10 reached end of life in October 2026.
7. **One workflow, one compose file.** Lint and the load test run on every pull request. The same checks must pass before `develop` or `master` deploys to `pug-a3`. Pull request code never runs on `pug-a3`, because this repository is public.

## Plan

Three pull requests, each leaving the bot working.

1. **Clean up.** Delete dead code, unused pictures and unused libraries. Add the load test and the single workflow. Fix these bugs:
   - A failed mission upload is reported as successful.
   - The mission upload does not verify the server's SSH host key.
   - "Add Reactions" fails on embeds without a description when the server has custom emojis.
   - The Arma onboarding listener reacts to buttons that aren't its own and posts an error.
   - The Arma player and mapping lists fail once they pass Discord's 2,000-character limit.
2. **Restructure** into the layout above, including the one-step mission upload.
3. **Upgrade** to Python 3.13, the slim image and current libraries.

Deleted code stays in git history.

## Possible further savings

These are the changes that could lower the bill. They depend on what else uses them, so they need an answer from someone who knows the server. A percentage for them also needs the current monthly costs, which aren't in this repository.

- **Metabase.** The bot only uses it for two leaderboard queries. If nothing else needs it, the bot could read that data directly and Metabase could be switched off. This is probably the biggest saving available.
- **Chartbrew.** This repository still has files for Chartbrew and its Postgres database, and the upgrade workflow's command is not valid. If nobody uses it, stop both containers and delete the files.
- **AWS storage.** The bot loads its logo and a few intro icons from an S3 bucket. If the bucket holds nothing else, the icons could live in this repository.

## Left out on purpose

An earlier version of this proposal had more parts. These were dropped because a bot with about 1,700 lines of live code doesn't need them: a separate client module per service, a `guilds.toml` file with IDs for every role and channel, a settings library, a lock file, and Docker builds on every pull request.

## Questions to settle

1. **Does anything besides the leaderboard use Metabase?**
2. **Is Chartbrew still running, and does anyone use it?**
3. **Who should be able to run `/arma get_mapping`?** The code has no role check today, and the command lists members' Discord IDs. Proposed: Arma officers only, like `/arma get_players`.
4. **Can the bot stop creating missing channels by itself?** Proposed: yes, it logs what is missing instead. That is less code to maintain.
