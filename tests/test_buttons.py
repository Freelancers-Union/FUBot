"""The intro and the Arma onboarding both listen to every button press."""

from fakes import FakeInteraction

from send_intro import SendIntro
from services.a3_onboarding import OnboardA3Member


async def test_arma_onboarding_ignores_other_buttons():
    for custom_id in ["assign", "accepted", "rejected", "1a2b3c4d"]:
        inter = FakeInteraction(guild=object(), custom_id=custom_id)
        await OnboardA3Member(bot=None).onboard_listener(inter)
        inter.send.assert_not_awaited()
        inter.response.edit_message.assert_not_awaited()


async def test_intro_ignores_other_buttons():
    for custom_id in ["a3onb-assign-5", "a3onb-accepted-5", "1a2b3c4d"]:
        inter = FakeInteraction(guild=object(), custom_id=custom_id)
        await SendIntro(bot=None).onboard_listener(inter)
        inter.send.assert_not_awaited()
        inter.response.edit_message.assert_not_awaited()
