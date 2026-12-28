"""Arma 3 commands: mission upload, player list, Discord mapping and server info."""

import logging

import disnake
from disnake.ext import commands

import config
import services
from helpers import has_role, send_table


class Arma(commands.Cog):
    @commands.slash_command()
    async def arma(self, inter):
        pass

    @arma.sub_command()
    async def upload_mission(
        self, inter: disnake.ApplicationCommandInteraction, mission: disnake.Attachment
    ):
        """
        Upload a map to the server.

        Parameters
        ----------
        mission: The mission's .pbo file.
        """
        await inter.response.defer()
        if not has_role(inter.author, config.ARMA_UPLOADER_ROLE):
            await inter.edit_original_message(
                "You do not have permission to upload missions.\n"
                "https://www.govloop.com/wp-content/uploads/2015/02/data-star-trek-request-denied.gif"
            )
            return

        await inter.edit_original_message("Uploading map to server...")
        try:
            await services.upload_mission(mission.filename, await mission.read())
        except services.BadMissionName as error:
            await inter.edit_original_message(f"Mission upload failed.\n{error}")
        except Exception:
            logging.exception("Mission upload failed")
            await inter.edit_original_message(
                "Mission upload failed, please try again. The details are in the bot's log."
            )
        else:
            await inter.edit_original_message(
                f"Mission `{mission.filename}` uploaded successfully."
            )

    @arma.sub_command()
    async def get_players(self, inter: disnake.ApplicationCommandInteraction):
        """
        Display a list of players that have played on the Arma server.
        """
        await inter.response.defer(ephemeral=True)
        if not has_role(inter.author, config.ARMA_OFFICER_ROLE):
            await inter.edit_original_message("You do not have permission to run this command.")
            return

        players = await services.get_arma_players()
        if not players:
            await inter.edit_original_message("No players found.")
            return
        rows = [
            (
                player["Profile_Name"],
                player["Missions_Attended"],
                player["Date_Of_Last_Mission"].split("T")[0],
                player.get("Discord_UID"),
            )
            for player in players
        ]
        await send_table(
            inter,
            headers=("Name", "Missions Attended", "Last Seen", "Discord UID"),
            rows=sorted(rows, key=lambda row: row[0].lower()),
            footer=f"Total Players Tracked: {len(rows)}",
            filename="arma-players.txt",
        )

    @arma.sub_command()
    async def get_mapping(self, inter: disnake.ApplicationCommandInteraction):
        """
        Display the Discord <--> Arma profile mapping.
        """
        await inter.response.defer(ephemeral=True)
        # The mapping lists members' Discord IDs, so it's for officers only.
        if not has_role(inter.author, config.ARMA_OFFICER_ROLE):
            await inter.edit_original_message("You do not have permission to run this command.")
            return

        mapping = await services.get_arma_mapping()
        if not mapping:
            await inter.edit_original_message("No records found.")
            return
        await send_table(
            inter,
            headers=("Username", "Discord ID", "Profile Name"),
            rows=[
                (user["Discord_Username"], user["Discord_ID"], user["Profile_Name"])
                for user in mapping
            ],
            footer=f"Total Players Mapped: {len(mapping)}",
            filename="arma-mapping.txt",
        )

    @arma.sub_command()
    async def add_mapping(self, inter: disnake.ApplicationCommandInteraction, profile_name: str):
        """
        Add a Discord <--> Arma profile mapping.

        Parameters
        ----------
        profile_name: The A3 profile name to add to the mapping.
        """
        await inter.response.defer(ephemeral=True)
        # Open to everyone, because it only ever links the member who runs it.
        name, discord_id = inter.author.name, str(inter.author.id)
        result = await services.save_arma_mapping(name, discord_id, profile_name)
        await inter.edit_original_message(
            f"Mapping for `{name} ({discord_id})` to `{profile_name}` {result}."
        )

    @arma.sub_command()
    async def get_server_info(self, inter: disnake.ApplicationCommandInteraction):
        """
        Display the server info.
        """
        await inter.response.defer()
        info = await services.get_arma_server_info()
        if info.get("error"):
            logging.error("The Arma server query failed: %s", info["error"])
            await inter.edit_original_message(
                "An error occurred while fetching Arma server info, is the server online?"
            )
            return
        await inter.edit_original_message(
            f"**Player Count**: {info['players']}\n**Mission/Status**: {info['description']}"
        )


def setup(bot):
    bot.add_cog(Arma())
