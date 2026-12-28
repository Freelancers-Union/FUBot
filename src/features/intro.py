"""The intro message: a few pages about the community, sent as a DM.

It's sent to everyone who joins, and to anyone who uses /intro.

This also handles the buttons on membership requests. The bot no longer sends
those, but the ones already in Discord still have to work.
"""

import logging
from datetime import datetime
from pathlib import Path

import disnake
from disnake.ext import commands

import config

ICONS = "https://fu-static-assets.s3.eu-west-1.amazonaws.com"
LOGO = Path(__file__).parents[2] / "assets/splash_art/fu/fu-logo.png"


def page(title, colour, icon, text):
    embed = disnake.Embed(title=title, description=text, colour=colour)
    return embed.set_thumbnail(url=f"{ICONS}/{icon}")


def intro_pages():
    """The pages of the intro message."""
    pages = [
        page(
            "Welcome to The Freelancers Union [FU]!",
            0x2F3136,
            "splash_art/fu/fu-logo.png",
            "This message is a quick start guide to help you get the most out of what FU has to offer.\n"
            "Use the buttons below to navigate through the pages.\n\n"
            "If you have any questions, feel free to ask in the [#general](https://discord.com/channels/282514718445273089/282514718445273089) channel.",
        ),
        page(
            "Schedule",
            0x452C32,
            "intro-icons/schedule.png",
            "FU is mostly EU based, Prime Time for us is:\n"
            "<t:1669921200:t> - <t:1667340000:t>\n"
            "(Handily converted to your timezone!)\n\n"
            "We run events almost everyday! Check the [#schedule](https://discord.com/channels/282514718445273089/539196000000000000/539196000000000000) channel for more info.",
        ),
        page(
            "Divisions",
            0x5C262D,
            "intro-icons/divisions.png",
            "FU is sub-divided based on the main games we play, but you'll find the same FU ethos and playstyle throughout.\n"
            ":white_small_square: **PlanetSide 2**\n"
            ":white_small_square: **Arma 3**",
        ),
        page(
            "Platforms",
            0x722129,
            "intro-icons/communication.png",
            "We use **Discord** as our main text forum, and **Teamspeak** for voice chat.",
        )
        .add_field(
            "Discord",
            "Discord is our main hub for chatting outside of games. Meet the community, grab roles for the games you want to play, and chat with fellow players in  the divisional channels:\n"
            "> [#role-menu](https://discordapp.com/channels/282514718445273089/983432774935531551)\n"
            "> [#ps2-general](https://discord.com/channels/282514718445273089/290929845788213249)\n"
            "> [#a3-general](https://discord.com/channels/282514718445273089/531220605391994892)\n"
            "** **",
            inline=False,
        )
        .add_field(
            "Teamspeak",
            "TeamSpeak is our main voice platform and the perfect place to get to know the community. With it, you'll be able to communicate with your teammates, plan strategy, and make new friends. \n\n"
            "Download it for free: [Download TeamSpeak3](https://www.teamspeak.com/en/downloads/)\n"
            "```\n"
            "Server: ts.fugaming.org \n"
            "Password: futs\n"
            "```",
            inline=False,
        ),
        page(
            "Leadership",
            0x891C25,
            "intro-icons/leadership.png",
            "There are two main categories of leadership in FU: \n"
            ":white_small_square: **Community Leadership**\n"
            ":white_small_square: **Game Leadership**\n"
            "(*they are similar but not the same*)",
        ),
        page(
            "Community Leadership",
            0x9F1620,
            "intro-icons/leadership.png",
            "*Leadership on a longer timespan*\n\n"
            ":white_small_square: **The Community**, with its sub-divisions, are led by **Officers**.\n"
            ":white_small_square: Officers cooperate to **create content** and **develop the community**. \n"
            ":white_small_square: An Officer contributes what is **within their reasonable limits**.\n"
            ":white_small_square: If you are interested to learn more about leadership contact Mordus#5149",
        ),
        page(
            "Game Leadership",
            0xB5111C,
            "intro-icons/leadership.png",
            "*Leadership on a short timespan*\n\n"
            ":white_small_square: **Game leadership** is **open to everyone**. It is not limited to Officers or even FU members.\n"
            ":white_small_square:  Whoever is the squad/platoon leader is the highest ranking in that context.\n"
            ":white_small_square: Your squad, your rules! \n"
            ":white_small_square:  The FU Ethos should always be followed.",
        ),
        page(
            "The FU Ethos",
            0xCC0B17,
            "intro-icons/ethos.png",
            ">  It's just a game and the first rule of the game is to deny that it is a game because it is, in fact, not just a game.\n\n"
            "*The FU Ethos refers to implicitly held values on what is considered as good practise when playing together.*\n\n"
            "In no specific order:\n\n"
            ":white_small_square: Welcome everyone! You are engaging with people, not numbers.\n"
            ":white_small_square: Do not use coercive methods to as a means to influence others.\n"
            ":white_small_square: It is voluntary to join an FU squad but if you do you commit to cooperate and follow the leaders instructions.\n"
            ":white_small_square: Our leadership ethos in FU is Service. A leader is there to provide the group and a direction for others to join.\n"
            ":white_small_square: Appreciate those who lead by the Ethos. Thank them for their effort when they step down. \n"
            ":white_small_square: Be mindful of how you speak of other players and groups. Maybe they cant hear you but we can.\n"
            ":white_small_square: Discuss problems but do not complain. Figure out improvements or ways to adapt.\n"
            "Use your initiative and step up when asked to volunteer.",
        ),
    ]
    for number, embed in enumerate(pages, start=1):
        dots = "⚪️" * number + "⚫️" * (len(pages) - number)
        embed.set_footer(
            text=f"{dots}\n\nIf this message stops responding, you can regenerate it "
            "using /intro in the FU server"
        )
    return pages


class IntroMenu(disnake.ui.View):
    """The buttons that turn the pages."""

    def __init__(self):
        super().__init__(timeout=None)
        self.pages = intro_pages()
        self.index = 0
        self.update_buttons()

    def update_buttons(self):
        self.first_page.disabled = self.prev_page.disabled = self.index == 0
        self.last_page.disabled = self.next_page.disabled = self.index == len(self.pages) - 1

    async def show(self, inter, index):
        self.index = index
        self.update_buttons()
        await inter.response.edit_message(embed=self.pages[index], view=self)

    @disnake.ui.button(emoji="⏪", style=disnake.ButtonStyle.blurple)
    async def first_page(self, button, inter):
        await self.show(inter, 0)

    @disnake.ui.button(emoji="◀", style=disnake.ButtonStyle.secondary)
    async def prev_page(self, button, inter):
        await self.show(inter, self.index - 1)

    @disnake.ui.button(emoji="▶", style=disnake.ButtonStyle.secondary)
    async def next_page(self, button, inter):
        await self.show(inter, self.index + 1)

    @disnake.ui.button(emoji="⏩", style=disnake.ButtonStyle.blurple)
    async def last_page(self, button, inter):
        await self.show(inter, len(self.pages) - 1)


async def send_intro(member):
    menu = IntroMenu()
    await member.send(embed=menu.pages[0], view=menu)


class Intro(commands.Cog):
    @commands.Cog.listener()
    async def on_member_join(self, member):
        await send_intro(member)

    @commands.slash_command(contexts=disnake.InteractionContextTypes(guild=True))
    async def intro(self, inter: disnake.ApplicationCommandInteraction):
        """
        Send a DM of the intro message
        """
        await inter.response.send_message("Check your DMs!", ephemeral=True)
        await send_intro(inter.author)

    @commands.Cog.listener("on_button_click")
    async def handle_membership_button(self, inter: disnake.MessageInteraction):
        action = inter.component.custom_id
        if action not in ["assign", "accepted", "rejected"]:
            return  # A button that belongs to another feature.
        try:
            embed = inter.message.embeds[0]
            # The first field is a mention of the new member: "<@123>".
            member = inter.guild.get_member(int(embed.fields[0].value.strip("<@!>")))
            if action == "assign":
                await self.assign(inter, embed, member)
            elif action == "accepted":
                await self.accept(inter, embed, member)
            else:
                await self.reject(inter, embed, member)
        except Exception:
            logging.exception("The membership button %s failed", action)
            await inter.send("Something went wrong, you should check the user's roles")

    async def assign(self, inter, embed, member):
        """Create a private channel for the member and the officer who pressed the button."""
        can_talk = {"view_channel": True, "send_messages": True, "read_message_history": True}
        channel = await inter.guild.create_text_channel(
            name=f"onboarding-{member.name.lower()}",
            overwrites={
                inter.guild.default_role: disnake.PermissionOverwrite(view_channel=False),
                member: disnake.PermissionOverwrite(**can_talk),
                inter.author: disnake.PermissionOverwrite(**can_talk),
                inter.guild.me: disnake.PermissionOverwrite(
                    **can_talk, manage_channels=True, manage_messages=True
                ),
            },
        )
        embed.description = (
            f"Created private channel: {channel.mention}\n"
            "Channel will self-destruct once onboarding is complete."
        )
        embed.add_field("Assigned To:", inter.author.mention, inline=False)
        embed.colour = 0xC2AB00
        await self.update_request(
            inter,
            embed,
            components=[
                disnake.ui.Button(
                    label="Accepted", style=disnake.ButtonStyle.green, custom_id="accepted"
                ),
                disnake.ui.Button(
                    label="Rejected", style=disnake.ButtonStyle.red, custom_id="rejected"
                ),
            ],
        )

    async def accept(self, inter, embed, member):
        await self.swap_public_role(member, config.MEMBER_ROLE, "Accepted membership")
        embed.description = f"{member.mention} has accepted membership!"
        embed.colour = 0x118F00
        embed.clear_fields()
        await self.update_request(inter, embed, components=None)
        await self.delete_private_channel(member)

        channel = disnake.utils.get(inter.guild.channels, name=config.ANNOUNCEMENTS_CHANNEL)
        if channel is not None:
            announcement = disnake.Embed(
                title="New Member 🎉",
                description=f"{member.mention} has completed the Introduction Module and is now a Member of The Freelancers Union!",
                colour=0xE20613,
            )
            announcement.set_thumbnail(file=disnake.File(LOGO))
            await channel.send(embed=announcement)

    async def reject(self, inter, embed, member):
        await self.swap_public_role(member, config.GUEST_ROLE, "Rejected membership")
        embed.description = f"{member.mention} has declined membership."
        embed.colour = 0xE20613
        embed.clear_fields()
        await self.update_request(inter, embed, components=None)
        await self.delete_private_channel(member)

    async def update_request(self, inter, embed, components):
        embed.set_footer(text=f"Last updated: {datetime.now():%d/%m %H:%M}")
        await inter.response.edit_message(embed=embed, components=components)

    async def swap_public_role(self, member, new_role, reason):
        """Give the member a role instead of the one that everyone starts with."""
        roles = member.guild.roles
        await member.add_roles(disnake.utils.get(roles, name=new_role), reason=reason)
        await member.remove_roles(disnake.utils.get(roles, name=config.PUBLIC_ROLE), reason=reason)

    async def delete_private_channel(self, member):
        name = f"onboarding-{member.name.lower()}"
        channel = disnake.utils.get(member.guild.channels, name=name)
        if channel is not None:
            await channel.delete()


def setup(bot):
    bot.add_cog(Intro())
