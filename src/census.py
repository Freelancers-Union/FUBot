import os
import logging

import auraxium
from auraxium import ps2, Client


class Census(object):
    """
    Class to handle all census requests
    
    Attributes
    ----------
    CLIENT: auraxium Client
        Client to make requests with
    
    Methods
    -------
    get_online_outfit_members(outfit: ps2.Outfit) -> list[ps2.Character]
        Get a list of online members of an outfit
    
    get_outfit(outfit_tag: str, outfit_name: str) -> ps2.Outfit
        Get an outfit by tag or name
    
    get_character(character_name: str, character_id: int) -> ps2.Character
        Get a character by name or ID

    """

    CLIENT = Client(service_id=str(os.getenv("CENSUS_TOKEN")))

    @staticmethod
    async def get_online_outfit_members(outfit: ps2.Outfit) -> list[ps2.Character]:
        """Return the online friends of the given character."""
        query = outfit.query()
        query.show("outfit_id")

        member_join = query.create_join("outfit_member")
        member_join.set_inject_at("members")
        member_join.set_list(True)
        member_join.set_outer(False)
        member_join.show("character_id", "rank")

        character_join = member_join.create_join("character")
        character_join.set_inject_at("character")
        character_join.set_fields("character_id")
        character_join.set_outer(False)

        online_status_join = character_join.create_join("characters_online_status")
        online_status_join.set_inject_at("online_status")
        online_status_join.set_outer(False)
        online_status_join.show("online_status")

        # this filters out all members who aren't online
        world_join = online_status_join.create_join("world")
        world_join.set_inject_at("ignore")
        world_join.set_fields("online_status", "world_id")
        world_join.set_outer(False)
        world_join.show("world_id")

        data = await Census.CLIENT.request(query)

        online_members: list = []
        if data["outfit_list"]:
            members = data['outfit_list'][0]['members']
            online_members = [auraxium.ps2.Character(d["character"], Census.CLIENT) for d in members]

        return online_members

    @staticmethod
    async def get_outfit(outfit_name: str = None, outfit_tag: str = None, synchro: bool = False):
        outfit = None
        try:
            if outfit_tag is not None:
                if synchro is False:
                    logging.info(f"looking up PS2 Outfit details for: {outfit_tag}")
                outfit = await Census.CLIENT.get(ps2.Outfit, alias_lower=outfit_tag.lower())
            elif outfit_name is not None:
                if synchro is False:
                    logging.info(f"looking up PS2 Outfit details for: {outfit_name}")
                outfit = await Census.CLIENT.get(ps2.Outfit, name_lower=outfit_name.lower())
            else:
                return None
            if outfit is not None:
                return outfit
        except auraxium.errors.CensusError as e:
            raise e
            return None
        except Exception as e:
            raise e
            return None

    @staticmethod
    async def get_character(character_name: str = None, character_id: int = None):
        """
        Get a character by name or ID

        Parameters
        ----------
        character_name: name of character to get
        character_id: ID of character to get

        Returns
        -------
        character object
        """
        try:
            if character_name is not None:
                character = await Census.CLIENT.get_by_name(auraxium.ps2.Character, character_name)
                return character
            elif character_id is not None:
                character = await Census.CLIENT.get_by_id(ps2.Character, character_id)
                return character
            else:
                return None
        except auraxium.errors.CensusError as e:
            raise e
        except Exception as e:
            raise e
