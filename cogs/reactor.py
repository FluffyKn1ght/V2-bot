import random
import re

from disnake import RawMessageUpdateEvent
from disnake.errors import HTTPException, NotFound
from disnake.ext import commands
from disnake.ext.commands.cog import Cog
from disnake.ext.commands.params import Param
from disnake.interactions import ApplicationCommandInteraction
from disnake.message import Message
from disnake.user import User

from cogs.v2cog import V2BotCog
from main import V2Bot


class Reactor(V2BotCog):
    @commands.slash_command(
        name="react_to_msg", description="makes the bot react to a selected message"
    )
    async def react_to_msg_slash_command(
        self,
        inter: ApplicationCommandInteraction,
        emojis_or_rule: str = Param(
            desc='emojis (one or multiple split by ","s) or react rule name'
        ),
    ):
        if not inter.user.id in self.bot.selected_messages.keys():
            await inter.response.send_message(
                "you havent selected a message vro :wilted_rose:", ephemeral=True
            )
            return

        await inter.response.defer(ephemeral=True)

        try:
            msg = await inter.channel.fetch_message(
                self.bot.selected_messages[inter.user.id]
            )
        except Exception:
            await inter.response.send_message(
                "the message is in the wrong channel you orange cat :wilted_rose:",
                ephemeral=True,
            )
            return

        # TODO: Fix this not being as advanced as run_message_react_rules

        if emojis_or_rule in self.bot.config["rules"].keys():
            reacts = self.bot.config["rules"][emojis_or_rule]["reactions"]
            random.shuffle(reacts)

            for react in reacts:
                await msg.add_reaction(react)
        else:
            for emoji in emojis_or_rule.split(","):
                try:
                    await msg.add_reaction(emoji)
                except Exception:
                    await inter.response.send_message(
                        f"okay vro wtf is `{emoji}` :wilted_rose:", ephemeral=True
                    )
                    return

        await inter.edit_original_response("okiiii i weacted to da meassg :3")

    @Cog.listener("on_message")
    async def on_message_event(self, msg: Message):
        await self.run_message_react_rules(msg)

    @Cog.listener("on_raw_message_edit")
    async def on_raw_message_edit_event(self, event: RawMessageUpdateEvent):
        if not event.guild_id:
            return

        guild = await self.bot.fetch_guild(event.guild_id)
        channel = await guild.fetch_channel(event.channel_id)
        await self.run_message_react_rules(await channel.fetch_message(event.message_id))  # type: ignore

    async def run_message_react_rules(self, msg: Message):
        if not self.bot.can_j_in_channel(msg.channel.id):
            return

        if msg.author.bot or msg.webhook_id is not None:
            return

        reacts = []
        rules = []

        for rule_name in self.bot.config["rules"]:
            rule = self.bot.config["rules"][rule_name]

            match_found = False
            for expr in rule["keywords"]:
                result = re.search(expr, msg.content.lower())
                if result:
                    match_found = True
                    rules.append(rule)
                    break

            try:
                if rule["keep_order"]:
                    continue
            except KeyError:
                pass

            if match_found:
                for bully_type in self.bot.config["bully"]:
                    bully_rule = self.bot.config["bully"][bully_type]
                    if (
                        msg.author.id in bully_rule["uids"]
                        and bully_rule["rule"] == rule_name
                    ):
                        await self.bot.get_cog("Bully").bully(bully_rule, msg.channel.guild.id, msg.channel, msg)  # type: ignore

                reacts += rule["reactions"]

        random.shuffle(reacts)

        for rule in rules:
            try:
                if rule["keep_order"]:
                    reacts += rule["reactions"]
            except KeyError:
                continue

        for react in reacts:
            try:
                if type(react) is str:
                    await msg.add_reaction(react)
                elif type(react) is list:
                    await msg.add_reaction(random.choice(react))
            except NotFound:
                return
            except HTTPException:
                print(f"invalid react {react}")


def setup(bot: V2Bot):
    bot.add_cog(Reactor(bot))
