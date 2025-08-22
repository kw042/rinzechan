import discord
from discord import app_commands
from discord.ext import commands
import json
import os

# Cogクラスを定義します。commands.Cogを継承させます。
class CommandCog(commands.Cog):
    # Cogのコンストラクタ。Botのインスタンスを受け取ります。
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # '/rinze' という名前のスラッシュコマンドを定義します。
    # descriptionはDiscord上でのコマンドの説明文です。
    @app_commands.command(name="xhello", description="挨拶")
    async def hello(self, interaction: discord.Interaction):
        """スラッシュコマンド`/hello`に対する処理"""
        # interaction.response.send_message() でコマンド実行者に見える形で返信します。
        await interaction.response.send_message("はい...", ephemeral=False)

    # '/list' という名前のスラッシュコマンドを定義します。
    @app_commands.command(name="list", description="現在応募受付中のイベントを一覧表示")
    async def list_events(self, interaction: discord.Interaction):
        """現在応募受付中のイベントを一覧表示するコマンド"""
        try:
            # JSONファイルを読み込み
            json_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "asobi_ticket_data.json")
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # within_entry_periodのイベントを抽出
            active_events = []
            for booth in data.get("booths", []):
                for reception in booth.get("receptions", []):
                    if reception.get("entry_period_status") == "within_entry_period":
                        active_events.append({
                            "event_name": booth.get("name", "不明なイベント"),
                            "reception_name": reception.get("name", "不明な抽選")
                        })
            
            # メッセージを作成
            if not active_events:
                message = "受付中のイベントはございません..."
            else:
                message = "以下が受付中のイベントでございます...\n\n"
                for i, event in enumerate(active_events, 1):
                    message += f"{i}. **{event['event_name']}**\n"
                    message += f">> {event['reception_name']}\n\n"
                
                # リンクを追加
                message += "お申し込みはこちらより：\nhttps://asobiticket2.asobistore.jp/booths"
                
                # Discordのメッセージ長制限（2000文字）を考慮
                if len(message) > 1950:
                    message = message[:1947] + "..."
                
            
            await interaction.response.send_message(message, ephemeral=False)
            
        except FileNotFoundError:
            await interaction.response.send_message("データファイルが見つかりません。", ephemeral=True)
        except json.JSONDecodeError:
            await interaction.response.send_message("データファイルの読み込みに失敗しました。", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"エラーが発生しました: {str(e)}", ephemeral=True)

# CogをBotに登録するためのセットアップ関数です。
# Botの起動時に自動的に呼び出されます。
async def setup(bot: commands.Bot):
    await bot.add_cog(CommandCog(bot))