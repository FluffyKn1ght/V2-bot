import io
import os
import traceback
import sys
import json
from typing import Any, Callable

from disnake import Intents, Webhook
import disnake
from disnake.channel import DMChannel
from disnake.ext import commands
from disnake.ext.commands import InteractionBot

from disnake.interactions.application_command import ApplicationCommandInteraction
from disnake.message import Message

import tqdm


class V2Bot(InteractionBot):
    @staticmethod
    def read_file(fname: str) -> str:
        with open(fname, "r") as fp:
            return fp.read()

    @staticmethod
    def write_file(fname: str, data: str) -> None:
        with open(fname, "w") as fp:
            fp.write(data)

    def __init__(
        self, *args, config_file: str, secrets_file: str, data_file: str, **kwargs
    ) -> None:
        super().__init__(*args, **kwargs)

        print("Loading secrets.json...")
        self.secrets: dict[str, Any] = json.loads(self.read_file(secrets_file))

        print("Loading config.json...")
        self.config_file = config_file
        self.config = json.loads(self.read_file(config_file))

        print("Loading data.json...")
        self.data_file = data_file
        self.data: dict[str, Any]
        try:
            self.data = json.loads(self.read_file(data_file))
        except FileNotFoundError:
            self.data = {}
            print("data.json not found, gonna remake it")
            with open("data.json", "w") as fp:
                fp.write("{}")

        print("Detecting cogs...")
        cogs = []
        for fname in os.listdir("./cogs"):
            if fname.endswith(".py") and not "v2cog" in fname:
                cogs.append(fname.split(".")[0])
        
        print(f"Found {len(cogs)} cogs: {cogs}")
        
        print("Loading cogs...")
        for cog in tqdm.tqdm(cogs):
            self.load_extension(f"cogs.{cog}")

        self.reload_bot()

        self.selected_messages: dict[int, int] = {}
        self.srs_channels: set[int] = set()

        @self.event
        async def on_ready():
            print(f"Logged in as {self.user.display_name} ({self.user.id})")

        @self.event
        async def on_slash_command_error(
            inter: ApplicationCommandInteraction, e: Exception
        ):
            print(
                f"SLASH COMMAND ERROR in {inter.application_command.name}! {e.__class__.__name__}: {e}"
            )
            traceback.print_exc()

        @self.message_command(name="select meassg")
        async def select_message_message_command(
            inter: ApplicationCommandInteraction, message: Message
        ):
            self.selected_messages[inter.user.id] = message.id

            await inter.response.send_message(":+1:", ephemeral=True)

    def run_bot(self):
        self.run(self.secrets["discord_bot_token"])

    def reload_bot(self):
        self.config = json.loads(self.read_file(self.config_file))
        self.data = json.loads(self.read_file(self.data_file))

        self.get_cog("StatusManager").reload_status_config()  # type: ignore
        self.get_cog("Bully").reload_bully_types()  # type: ignore
        self.get_cog("KDEDragonSlashCommand").reload_catalogue()  # type: ignore
        self.get_cog("Furrify").reload() # type: ignore

    def save_data(self):
        try:
            self.write_file(self.data_file, json.dumps(self.data))
        except Exception as e:
            print(f"ERROR SAVING DATA: {e.__class__.__name__}: {e}")

    def can_j_in_channel(self, channel_id: int) -> bool:
        return not (
            channel_id in self.config["channel_blacklist"]
            or channel_id in self.srs_channels
        )

    async def send_as(self, channel: Any, name: str, avatar: str, **kwargs) -> bool:
        webhooks = await channel.webhooks()  # type: ignore
        webhook = disnake.utils.get(webhooks, user=self.user)

        if webhook is None:
            try:
                webhook = await channel.create_webhook(name="[V2] Custom Profile Hook")  # type: ignore
            except Exception as e:
                print(
                    f"Error when creating custom profile webhook: {e.__class__.__name__}: {e}"
                )
                return False

        await webhook.send(username=name, avatar_url=avatar, **kwargs)

        return True


if __name__ == "__main__":
    bot = V2Bot(
        config_file="config.json",
        secrets_file="secrets.json",
        data_file="data.json",
        intents=Intents.all(),
    )

    print('"uwu this collar fits so nicely on me" - V2 apparently idfk')
    
    try:
        bot.run_bot()
    except Exception as e:
        print("\n!!! UNHANDLED EXCEPTION FROM run_bot() !!!\n")
        traceback.print_exc()
        print(f"\n!!! BOT CRASHED/FAILED TO START !!! {e.__class__.__name__}: {e}\n")

        exit(1)
