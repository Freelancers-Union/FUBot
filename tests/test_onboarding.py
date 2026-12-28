"""Both features listen to every button press in Discord."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import disnake
import pytest

from fakes import FakeChannel, FakeInteraction, named
from features.arma_onboarding import ArmaOnboarding
from features.intro import Intro


@pytest.fixture
def guild():
    member = Mock(id=5, mention="<@5>", add_roles=AsyncMock(), remove_roles=AsyncMock())
    member.name = "Miller"
    private_channel = FakeChannel("onboarding-miller")
    announcements = FakeChannel("community-announcements")
    guild = Mock(
        channels=[private_channel, announcements],
        categories=[named("📜-ArmA-onboarding")],
        roles=[named("Member"), named("Guest"), named("Public player")],
        create_text_channel=AsyncMock(return_value=FakeChannel("new-channel")),
        get_member={5: member}.get,
        member=member,
        private_channel=private_channel,
        announcements=announcements,
    )
    member.guild = guild
    return guild


def press(custom_id, guild):
    embed = disnake.Embed(title="Request")
    embed.add_field("User:", "<@5>")
    return FakeInteraction(
        guild=guild, custom_id=custom_id, message=SimpleNamespace(embeds=[embed])
    )


def result(inter):
    """The embed and the IDs of the buttons after a press."""
    inter.send.assert_not_awaited()
    inter.response.edit_message.assert_awaited_once()
    options = inter.response.edit_message.await_args.kwargs
    return options["embed"], [button.custom_id for button in options.get("components") or []]


async def test_each_feature_ignores_the_buttons_of_the_other(guild):
    arma, intro = ArmaOnboarding(None).handle_button, Intro().handle_membership_button
    for listener, custom_ids in [
        (arma, ["assign", "accepted", "rejected", "1a2b3c4d", None]),
        (intro, ["a3onb-assign-5", "a3onb-accepted-5", "a3onb-rejected-5", "1a2b3c4d", None]),
    ]:
        for custom_id in custom_ids:
            inter = press(custom_id, guild)
            await listener(inter)
            inter.send.assert_not_awaited()
            inter.response.edit_message.assert_not_awaited()


async def test_arma_onboarding(guild):
    cog = ArmaOnboarding(None)

    inter = press("a3onb-assign-5", guild)
    await cog.handle_button(inter)
    embed, buttons = result(inter)
    assert buttons == ["a3onb-accepted-5", "a3onb-rejected-5"]
    options = guild.create_text_channel.await_args.kwargs
    assert options["name"] == "onboarding-miller"
    assert options["overwrites"][guild.default_role].view_channel is False
    assert options["overwrites"][guild.member].view_channel is True
    assert options["overwrites"][inter.author].view_channel is True

    for action, text in [("accepted", "has been onbarded"), ("rejected", "has Failed onboarding")]:
        guild.private_channel.delete.reset_mock()
        inter = press(f"a3onb-{action}-5", guild)
        await cog.handle_button(inter)
        embed, buttons = result(inter)
        assert embed.description == f"<@5> {text}"
        assert buttons == []
        guild.private_channel.delete.assert_awaited_once()


async def test_missing_onboarding_channels_are_created(guild):
    cog = ArmaOnboarding(None)
    guild.categories = []
    guild.fetch_channels = AsyncMock(return_value=[])
    guild.create_category = AsyncMock()

    await cog.create_channels(guild)  # This server has no Arma officers.
    guild.create_category.assert_not_awaited()

    officer_role = named("Arma Division Officer")
    guild.roles = [officer_role]
    await cog.create_channels(guild)
    permissions = guild.create_category.await_args.kwargs["overwrites"]
    assert permissions[guild.default_role].view_channel is False
    assert permissions[officer_role].view_channel is True
    guild.create_text_channel.assert_awaited_once_with(
        name="arma-on-board", category=guild.create_category.return_value
    )


async def test_arma_onboarding_of_someone_who_left(guild):
    inter = press("a3onb-assign-6", guild)
    await ArmaOnboarding(None).handle_button(inter)
    assert result(inter)[0].description == "Member not found"


async def test_officers_hear_about_new_arma_players(guild):
    channel = FakeChannel("arma-on-board")
    guild.text_channels = [channel]
    before = named("Miller", roles=[named("Guest")])
    after = named("Miller", id=5, mention="<@5>", guild=guild, roles=[named("Arma 3")])
    cog = ArmaOnboarding(None)

    await cog.notify_officers(before, after)
    channel.send.assert_awaited_once()
    assert channel.send.await_args.kwargs["components"].custom_id == "a3onb-assign-5"

    await cog.notify_officers(after, after)
    channel.send.assert_awaited_once()  # Still once: they already had the role.


async def test_membership_requests(guild):
    cog = Intro()
    inter = press("assign", guild)
    await cog.handle_membership_button(inter)
    assert result(inter)[1] == ["accepted", "rejected"]

    for action, role in [("accepted", "Member"), ("rejected", "Guest")]:
        guild.member.add_roles.reset_mock()
        inter = press(action, guild)
        await cog.handle_membership_button(inter)
        assert result(inter)[1] == []
        assert guild.member.add_roles.await_args.args[0].name == role
        assert guild.member.remove_roles.await_args.args[0].name == "Public player"
    assert guild.private_channel.delete.await_count == 2
    guild.announcements.send.assert_awaited_once()  # Only for the accepted one.
