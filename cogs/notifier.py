import discord
from discord.ext import commands, tasks
import datetime
import json
import os
import subprocess
import sys
from typing import List, Dict, Any
from dotenv import load_dotenv

# 環境変数を読み込み
load_dotenv()

# 通知を送信したいチャンネルのIDを指定
TARGET_CHANNEL_ID = int(os.getenv('TARGET_CHANNEL_ID'))


# 日本時間(JST)を定義
JST = datetime.timezone(datetime.timedelta(hours=9), 'JST')


class Notifier(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.sent_notifications = set()  # 既に送信した通知を追跡
        self.deadline_check.start()  # 定期タスクを開始

    def cog_unload(self):
        #Cogがアンロードされる時に定期タスクを停止
        self.deadline_check.cancel()

    def load_ticket_data(self) -> Dict[str, Any]:
        #チケットデータを読み込む
        data_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'asobi_ticket_data.json')
        try:
            with open(data_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"データファイルが見つかりません: {data_path}")
            return {}
        except json.JSONDecodeError as e:
            print(f"JSONの読み込みエラー: {e}")
            return {}

    def parse_datetime(self, datetime_str: str) -> datetime.datetime:
        #文字列をdatetimeオブジェクトに変換
        # "2025-08-24 23:59:59 UTC+09:00" 形式の文字列をパース
        dt_str = datetime_str.replace(' UTC+09:00', '')
        dt = datetime.datetime.strptime(dt_str, '%Y-%m-%d %H:%M:%S')
        return dt.replace(tzinfo=JST)

    def check_upcoming_deadlines(self) -> List[Dict[str, Any]]:
        #申し込み期限が前日に迫った公演を確認
        data = self.load_ticket_data()
        if not data or 'booths' not in data:
            return []

        now = datetime.datetime.now(JST)
        today = now.date()
        tomorrow = today + datetime.timedelta(days=1)
        
        upcoming_deadlines = []

        for booth in data['booths']:
            booth_name = booth.get('name', '不明な公演')
            
            for reception in booth.get('receptions', []):
                # 申し込み期間中の受付のみチェック
                if reception.get('entry_period_status') != 'within_entry_period':
                    continue
                
                entry_period_ends_at = reception.get('entry_period_ends_at')
                if not entry_period_ends_at:
                    continue
                
                try:
                    deadline_dt = self.parse_datetime(entry_period_ends_at)
                    deadline_date = deadline_dt.date()
                    
                    # 締切が明日の場合に通知対象とする
                    if deadline_date == tomorrow:
                        notification_id = f"{booth['id']}_{reception['id']}"
                        
                        # 既に通知済みでない場合のみ追加
                        if notification_id not in self.sent_notifications:
                            upcoming_deadlines.append({
                                'booth_name': booth_name,
                                'reception_name': reception.get('name', '不明な受付'),
                                'deadline': deadline_dt,
                                'notification_id': notification_id,
                                'booth_id': booth['id']
                            })
                            
                except Exception as e:
                    print(f"日時解析エラー: {e} - {entry_period_ends_at}")
                    continue

        return upcoming_deadlines

    def create_deadline_embed(self, deadline_info: Dict[str, Any]) -> discord.Embed:
        #締切通知用のEmbedを作成
        embed = discord.Embed(
            title="締切通知",
            description=f"**{deadline_info['booth_name']}**\n{deadline_info['reception_name']}",
            color=discord.Color.blue()
        )
        
        deadline_str = deadline_info['deadline'].strftime('%m月%d日 %H:%M')
        embed.add_field(
            name="申し込み締切",
            value=f"明日 {deadline_str}",
            inline=False
        )
        
        embed.add_field(
            name="申し込み",
            value="申し込み締切が迫っております\n忘れずにお申し込みください\nお申し込みはこちらより\nhttps://asobiticket2.asobistore.jp/booths",
            inline=False
        )
        
        embed.set_footer(text="rinzechan")
        embed.timestamp = datetime.datetime.now(JST)
        
        return embed

    async def update_ticket_data(self):
        """スクレイパーを実行してチケットデータを更新"""
        try:
            scraper_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'scraper', 'asobi_ticket_scraper.py')
            
            print("チケットデータ更新中...")
            
            # スクレイパーを実行
            result = subprocess.run([
                sys.executable, scraper_path
            ], capture_output=True, text=True, timeout=300)  # 5分のタイムアウト
            
            if result.returncode == 0:
                print("チケットデータ更新完了")
                print("スクレイパー出力:", result.stdout[-500:] if len(result.stdout) > 500 else result.stdout)
            else:
                print(f"スクレイパー実行エラー (終了コード: {result.returncode})")
                print("エラー出力:", result.stderr)
                
        except subprocess.TimeoutExpired:
            print("スクレイパー実行がタイムアウトしました")
        except Exception as e:
            print(f"スクレイパー実行中にエラーが発生: {e}")

    @tasks.loop(time=datetime.time(hour=12, minute=0, tzinfo=JST))  # 毎日12:00に実行
    async def deadline_check(self):
        #定期的に締切をチェックして通知
        try:
            # まずデータを更新
            await self.update_ticket_data()
            
            # 更新されたデータで締切をチェック
            upcoming_deadlines = self.check_upcoming_deadlines()
            
            if not upcoming_deadlines:
                print("締切前日の公演はありません")
                return
            
            channel = self.bot.get_channel(TARGET_CHANNEL_ID)
            if not channel:
                print(f"指定されたチャンネル（ID: {TARGET_CHANNEL_ID}）が見つかりません")
                return
            
            for deadline_info in upcoming_deadlines:
                embed = self.create_deadline_embed(deadline_info)
                await channel.send(embed=embed)
                
                # 通知済みとしてマーク
                self.sent_notifications.add(deadline_info['notification_id'])
                print(f"締切通知を送信: {deadline_info['booth_name']} - {deadline_info['reception_name']}")
                
        except Exception as e:
            print(f"定期実行エラー: {e}")

    @deadline_check.before_loop
    async def before_deadline_check(self):
        #Botが起動するまで待機
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Notifier(bot))