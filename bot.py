import os
import discord
from discord.ext import commands
from dotenv import load_dotenv

# .envファイルから環境変数を読み込みます。
load_dotenv()
TOKEN = os.getenv('DISCORD_BOT_TOKEN')
GUILD_ID = os.getenv('GUILD_ID')

MY_GUILD = discord.Object(id=int(GUILD_ID))

# Botのインスタンスを作成します。
# command_prefixはスラッシュコマンドでは不要ですが、記述しておくのが慣例です。
# intentsはBotが必要とする権限の設定です。
class MyBot(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix='!', 
            intents=discord.Intents.default()
        )

    # Botが起動したときに実行される処理です。
    async def on_ready(self):
        print(f'loggin: {self.user}')
        print('-------------------')

    # Cogを読み込むための処理です。
    async def setup_hook(self):
        # /cogsフォルダ内の.pyファイルをすべてCogとして読み込みます。
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py'):
                await self.load_extension(f'cogs.{filename[:-3]}')
        
        # 読み込んだスラッシュコマンドをDiscordに同期します。
        self.tree.copy_global_to(guild=MY_GUILD)
        await self.tree.sync(guild=MY_GUILD)

# Botのインスタンスを作成して実行します。
bot = MyBot()
bot.run(TOKEN)