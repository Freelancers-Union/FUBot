"""Arma 3 onboarding: officers welcome members who pick the Arma role.

1. A member picks the role, and the officers get a message with "Assign to me".
2. The officer who presses it gets a private channel with the member.
3. "Accepted" or "Rejected" closes the request and deletes that channel.

The buttons carry their action and member in their ID: "a3onb-<action>-<member ID>".
Messages with these buttons are already on Discord, so the format can't change.
"""

import logging
from datetime import datetime, timezone

import disnake
from disnake.ext import commands

import config
import helpers

BUTTON_PREFIX = "a3onb-"


def button(label, style, action, member):
    return disnake.ui.Button(
        label=label, style=style, custom_id=f"{BUTTON_PREFIX}{action}-{member.id}"
    )


def onboarding_channel_name(member):
    return f"onboarding-{member.name.lower()}"


def utc_time():
    return f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC"


class ArmaOnboarding(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        await self.bot.wait_until_ready()
        for guild in self.bot.guilds:
            try:
                await self.create_channels(guild)
            except Exception:
                logging.exception("Could not create the onboarding channel in %s", guild.name)

    async def create_channels(self, guild):
        """Create the private category and channel for onboarding, if they're missing."""
        officer_role = disnake.utils.get(guild.roles, name=config.ARMA_OFFICER_ROLE)
        if officer_role is None:
            logging.warning("Role %s not found in %s", config.ARMA_OFFICER_ROLE, guild.name)
            return
        category = disnake.utils.get(guild.categories, name=config.ARMA_ONBOARDING_CATEGORY)
        if category is None:
            category = await guild.create_category(
                config.ARMA_ONBOARDING_CATEGORY,
                overwrites={
                    guild.default_role: disnake.PermissionOverwrite(view_channel=False),
                    officer_role: disnake.PermissionOverwrite(
                        view_channel=True,
                        send_messages=True,
                        manage_channels=True,
                        manage_messages=True,
                        read_message_history=True,
                    ),
                },
            )
        await helpers.ensure_channel(guild, config.ARMA_ONBOARDING_CHANNEL, category)

    @commands.Cog.listener("on_member_update")
    async def notify_officers(self, old: disnake.Member, new: disnake.Member):
        """Tell the officers when a member picks the Arma role."""
        if helpers.has_role(old, config.ARMA_ROLE) or not helpers.has_role(new, config.ARMA_ROLE):
            return
        channel = disnake.utils.get(new.guild.text_channels, name=config.ARMA_ONBOARDING_CHANNEL)
        if channel is None:
            logging.warning("No #%s channel to announce %s", config.ARMA_ONBOARDING_CHANNEL, new)
            return
        await channel.send(
            embed=disnake.Embed(
                title=f"New ArmA Player - {new.name}",
                description=f"Contact newly enlisted {new.mention} to get them on battle field! :military_helmet:",
                colour=0xE20613,
            ),
            components=button("Assign to me", disnake.ButtonStyle.success, "assign", new),
        )

    @commands.Cog.listener("on_button_click")
    async def handle_button(self, inter: disnake.MessageInteraction):
        custom_id = inter.component.custom_id or ""
        if not (custom_id.startswith(BUTTON_PREFIX) and inter.guild):
            return  # A button that belongs to another feature.
        try:
            _, action, member_id = custom_id.split("-")
            embed = inter.message.embeds[0]
            member = inter.guild.get_member(int(member_id))
            if member is None:
                embed.description = f"{embed.description or ''}\nMember not found".strip()
                await inter.response.edit_message(embed=embed)
            elif action == "assign":
                await self.assign(inter, embed, member)
            else:
                await self.close(inter, embed, member, accepted=action == "accepted")
        except Exception:
            logging.exception("The onboarding button %s failed", custom_id)
            await inter.send(
                "Something went wrong, you should check the user's roles, "
                f"and give Botanists this timestamp: {utc_time()}"
            )

    async def assign(self, inter, embed, member):
        """Create a private channel for the member and the officer who pressed the button."""
        can_talk = disnake.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True
        )
        channel = await inter.guild.create_text_channel(
            name=onboarding_channel_name(member),
            category=disnake.utils.get(
                inter.guild.categories, name=config.ARMA_ONBOARDING_CATEGORY
            ),
            overwrites={
                inter.guild.default_role: disnake.PermissionOverwrite(view_channel=False),
                member: can_talk,
                inter.author: can_talk,
            },
        )

        embed.add_field("Assigned To:", inter.author.mention, inline=False)
        embed.add_field("Onboarding Channel", channel.mention, inline=False)
        embed.set_footer(text=f"Communication initiated: {utc_time()}")
        embed.colour = 0xC2AB00
        await inter.response.edit_message(
            embed=embed,
            components=[
                button("Accepted", disnake.ButtonStyle.green, "accepted", member),
                button("Rejected", disnake.ButtonStyle.red, "rejected", member),
            ],
        )

    async def close(self, inter, embed, member, accepted):
        """Close the request and delete the private channel."""
        result = "has been onbarded" if accepted else "has Failed onboarding"
        embed.description = f"{member.mention} {result}"
        embed.colour = 0x118F00
        embed.add_field("Closed at:", utc_time(), inline=False)
        channel = disnake.utils.get(inter.guild.channels, name=onboarding_channel_name(member))
        if channel:
            await channel.delete()
        else:
            embed.add_field(
                "Error", "Onboarding channel not found. I can't delete it", inline=False
            )
        await inter.response.edit_message(embed=embed, components=None)


def setup(bot):
    bot.add_cog(ArmaOnboarding(bot))
