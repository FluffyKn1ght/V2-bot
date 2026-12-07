import asyncio
import io
import random
import re
import json

from disnake.enums import TextInputStyle
from disnake.ext import commands
from disnake.ext.commands.cog import Cog
from disnake.ext.commands.params import Param
from disnake.file import File
from disnake.interactions import ApplicationCommandInteraction
from disnake.message import Attachment, Message, MessageReference
from disnake.ui.modal import Modal
from disnake.ui.text_input import TextInput
from disnake.user import User

import httpx
from typing_extensions import Any

from cogs.v2cog import V2BotCog
from main import V2Bot

MAX_ATTACHMENT_SIZE: int = 20 * 1024 * 1024

#REPLACE_RULES: dict[str, str] = {
#    "r": "w",
#    "l": "w",
#    "sp": "spw",
#    "this": "dis",
#    "that": "dat",
#}

NOISES: dict[str, list[str]] = {
    "fox": [
        "\\*yip\\*",
        "\\*yiiip\\*",
        "\\*yipyip\\*",
        "\\*yiiiyiiiyip\\*",
        "\\*whine\\*",
    ],
    "cat": [
        "\\*meow\\*",
        "\\*mrreow\\*",
        "\\*mrrr\\*",
        "\\*purr\\*",
        "\\*prreow\\*",
        "\\*mewo\\*",
    ],
    "dog": [
        "\\*woof\\*",
        "\\*woof woof\\*",
        "\\*awoof\\*",
        "\\*bark\\*",
        "\\*barkbarkbark\\*",
        "\\*whine\\*",
        "\\*awoooooo\\*",
        "\\*wawa\\*",  # wawa!!
    ],
    "protogen": [
        "\\*beep\\*",
        "\\*boop\\*",
        "\\*very bitcrushed meow\\*",
        "\\*very bitcrushed woof\\*",
        "\\*very bitcrushed yip\\*",
        "\\*coil whine\\*",
    ],
}

COLON_THREES: list[str] = [
    ":3",
    ":3c",
    ">:3",
    ">:3c",
    "OwO",
    "owo",
    "UwU",
    "qwq",
    "TwT",
    "o//w//o",
    ">w<",
    ">//w//<",
    ">m<",
    ">//m//<",
    "3:",
    "3:<",
    ":з",
    ">:з",
]


class Furrify(V2BotCog):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)

        self.furrylocks: dict[int, dict[int, dict[str, str]]] = {}

    @staticmethod
    def furrify_text(text: str, species: str) -> str:
        #for pattern in REPLACE_RULES:
        #    text = text.replace(pattern, REPLACE_RULES[pattern])

        # fresh from deepseek's a- output :333
        text = re.sub(r'(https?://\S+|www\.\S+)|([rl])', lambda m: m.group(1) if m.group(1) else ('W' if m.group(2).isupper() else 'w'), text, flags=re.I)

        text += f" {random.choice(NOISES[species])}"
        text += f" {random.choice(COLON_THREES)}"

        return text

    @Cog.listener("on_message")
    async def furrify_message_listener(self, msg: Message):
        if not msg.guild:
            return

        if msg.author.bot or msg.webhook_id is not None:
            return

        if not self.bot.can_j_in_channel(msg.channel.id):
            return

        #print(self.furrylocks)
        
        if msg.guild.id in self.furrylocks:
            if msg.author.id in self.furrylocks[msg.guild.id]:
                if self.furrylocks[msg.guild.id][msg.author.id]["species"]:
                    if "/gen" in msg.content:
                        return
                
                    channel = msg.channel  # type: ignore
                    name: str = msg.author.nick if msg.author.nick else msg.author.global_name  # type: ignore
                    avatar: str = msg.author.display_avatar.url
                    content: str = msg.content
                    guild_id: int = msg.guild.id
                    author_id: int = msg.author.id
                    ref: MessageReference | None = msg.reference

                    files = []
                    async with httpx.AsyncClient() as client:
                        for attach in msg.attachments:
                            if attach.size > MAX_ATTACHMENT_SIZE:
                                continue

                            try:
                                response = await client.get(attach.url, timeout=6.9)
                            except httpx.TimeoutException:
                                continue

                            data = await response.aread()

                            files.append(
                                File(io.BytesIO(data), filename=attach.filename)
                            )

                    await msg.delete()

                    furrified_content = await asyncio.to_thread(
                        self.furrify_text, content, self.furrylocks[guild_id][author_id]["species"]
                    )
                    
                    if ref:
                        if ref.resolved:
                            furrified_content = f"> -# Replying to [{ref.resolved.author.display_name}](<{ref.jump_url}>): {ref.resolved.content.replace("\n", " ")[:64]}{"..." if len(ref.resolved.content) > 64 else ""}\n" + furrified_content
                        else:
                            furrified_content = f"> -# Replying to {f"<{ref.jump_url}>" if ref.jump_url else "something"}\n" + furrified_content

                    if files:
                        await self.bot.send_as(
                            channel,
                            name,
                            avatar,
                            content=furrified_content,
                            files=files,
                        )
                    else:
                        await self.bot.send_as(
                            channel, name, avatar, content=furrified_content
                        )

    @commands.slash_command(
        name="furrify",
        description="makes you spweak much bettew, yip! :3 *cute tailwag* >w<",
    )
    async def furrify_slash_command(
        self,
        inter: ApplicationCommandInteraction,
        text: str = Param(desc="the text to fuwwify :3"),
        species: str = Param(
            desc="ur fuwsona spwecies, yip! >w< (default is random)",
            choices=list(NOISES.keys()),
            default="idfk",
        ),
    ):
        if species == "idfk":
            species = random.choice(list(NOISES.keys()))

        await inter.response.defer(ephemeral=True)

        furrified_text = await asyncio.to_thread(self.furrify_text, text, species)

        await inter.edit_original_response(furrified_text)

    @commands.slash_command(
        name="furrylock", description="injects someone with silly furry serum :33333"
    )
    async def furrylock(
        self,
        inter: ApplicationCommandInteraction,
        target: User = Param(desc="who to inject furry serum into"),
        species: str = Param(desc="fursona species", choices=list(NOISES.keys())),
    ):
        if not inter.guild:
            return

        if not str(inter.guild.id) in self.bot.config["furrylock"]["servers_policy"]:
            await inter.response.send_message(
                content="this command isn't configured for this server\nplease tell a server admin to contact @fluffykn1ght or @fgetcat in dms",
                ephemeral=True,
            )
            return

        if target.bot:
            await inter.response.send_message(
                content="how in the everliving FUCK am i supposed to inject furry serum into a ROBOT??!?!!!\n-# and i don't have a Suzy-Q:tm::r::c: cable to do fastboot flashing sry :<",
                ephemeral=True,
            )
            return

        if not inter.guild.id in self.furrylocks:
            self.furrylocks[inter.guild.id] = {}

        if target.id in self.furrylocks[inter.guild.id]:
            if not self.furrylocks[inter.guild.id][target.id]["species"]:
                await inter.response.send_message(
                    content=f"{target.mention} was unfurrylocked less than {self.bot.config["furrylock"]["cooldown_mins"]} minutes ago, leave them alone for a bit 3:< (cooldown)",
                    ephemeral=True,
                )
            else:
                await inter.response.send_message(
                    content=f"{target.mention} is already furrylocked{", use `/unfurrylock` to unlock them" if target.id != inter.user.id else ""}",
                    ephemeral=True,
                )
            return

        try:
            if not self.bot.data[f"{target.id}.furrylock_allow"]:
                await inter.response.send_message(
                    content=f"{target.mention} has specifically opted out of this command",
                    ephemeral=True,
                )
                return
        except KeyError:
            if not self.bot.config["furrylock"]["servers_policy"][str(inter.guild.id)]:
                await inter.response.send_message(
                    content=f"{target.mention} has not specifically opted into this command",
                    ephemeral=True,
                )
                return

        self.furrylocks[inter.guild.id][target.id] = {
            "species": species,
            "self": inter.user.id == target.id
        }
        
        print(
            f"[furrylock] @{inter.user.name} (UID {inter.user.id}) furrylocked @{target.name} (UID {target.id}) to {species}"
        )
        await inter.response.send_message(f"furrylocked {target.mention} >:3")

        await asyncio.to_thread(self.save)

    @commands.slash_command(
        description="uninjects someone with furry serum (how does dat even wowk?!?!? OwO)"
    )
    async def unfurrylock(self, inter: ApplicationCommandInteraction, target: User):
        if not inter.guild:
            return

        if target.id in self.furrylocks[inter.guild.id]:
            if self.furrylocks[inter.guild.id][target.id]:
                print(
                    f"[furrylock] @{inter.user.name} (UID {inter.user.id}) unfurrylocked @{target.name} (UID {target.id})"
                )
                await inter.response.send_message(
                    content=f"unfurrylocked {target.mention} :<"
                )
                
                self.furrylocks[inter.guild.id][target.id]["species"] = None

                if not self.furrylocks[inter.guild.id][target.id]["self"]:
                    await asyncio.to_thread(self.save)
                    await asyncio.sleep(self.bot.config["furrylock"]["cooldown_mins"] * 60)

                if not self.furrylocks[inter.guild.id][target.id]["species"]:
                    del self.furrylocks[inter.guild.id][target.id]
                    await asyncio.to_thread(self.save)
        else:
            await inter.response.send_message(
                content=f"{target.mention} isn't even furrylocked!! 3:<", ephemeral=True
            )

    @commands.slash_command(description="enables/disables /furrylock usage on you")
    async def furrylock_allow(self, inter: ApplicationCommandInteraction, allow: bool):
        self.bot.data[f"{inter.user.id}.furrylock_allow"] = allow

        await inter.response.send_message(
            content=f"set your furrylock preference to `{"allow" if allow else "prohibit"}`\n-# the default server policy is `{"allow" if self.bot.config["furrylock"]["servers_policy"][str(inter.guild.id)] else "prohibit"}`",
            ephemeral=True,
        )

        await asyncio.to_thread(self.save)
    
    def save(self):
        self.bot.data["global.furrylocks"] = json.dumps(self.furrylocks)
        self.bot.save_data()
    
    def reload(self):
        try:
            self.furrylocks = json.loads(self.bot.data["global.furrylocks"])
        except KeyError:
            self.furrylocks = {}
        
        # i love json /s ;_3
        furrylocks2 = {}
        for gid in self.furrylocks.keys():
            furrylocks2[int(gid)] = {}
            
            for uid in self.furrylocks[gid].keys():
                furrylocks2[int(gid)][int(uid)] = self.furrylocks[gid][uid]
        
        self.furrylocks = furrylocks2

def setup(bot: V2Bot):
    bot.add_cog(Furrify(bot))
