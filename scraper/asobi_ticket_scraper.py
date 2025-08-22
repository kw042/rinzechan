#!/usr/bin/env python3
"""
Asobi Ticket APIスクレイパー
全ての公演（booth）と各公演のチケット受付情報（reception）を取得し、統合したJSONを出力する
"""

import json
import requests
import time
from typing import Dict, List, Any, Optional
from datetime import datetime


class AsobiTicketScraper:
    def __init__(self):
        self.base_url = "https://asobi-ticket.api.app.t-riple.com/api/v1/public"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'AsobiTicketScraper/1.0'
        })
    
    def get_booths(self, page: int = 1, per_page: int = 50) -> Dict[str, Any]:
        """公演リストを取得"""
        url = f"{self.base_url}/booths"
        params = {
            'page': page,
            'per_page': per_page
        }
        
        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"公演リスト取得エラー (page {page}): {e}")
            return {}
    
    def get_all_booths(self) -> List[Dict[str, Any]]:
        """全ての公演を取得"""
        all_booths = []
        page = 1
        
        while True:
            print(f"公演リスト取得中 - ページ {page}")
            data = self.get_booths(page=page)
            
            if not data or 'data' not in data:
                break
            
            booths = data['data']
            if not booths:
                break
            
            all_booths.extend(booths)
            page += 1
            
            # API負荷軽減のため少し待機
            time.sleep(0.5)
        
        print(f"総公演数: {len(all_booths)}")
        return all_booths
    
    def get_receptions(self, booth_slug: str) -> List[Dict[str, Any]]:
        """指定された公演のチケット受付情報を取得"""
        url = f"{self.base_url}/receptions"
        params = {
            'booth_slug': booth_slug
        }
        
        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get('data', [])
        except requests.RequestException as e:
            print(f"受付情報取得エラー (slug: {booth_slug}): {e}")
            return []
    
    def format_datetime(self, datetime_str: Optional[str]) -> Optional[str]:
        """日時文字列をフォーマット"""
        if not datetime_str:
            return None
        try:
            dt = datetime.fromisoformat(datetime_str.replace('Z', '+00:00'))
            return dt.strftime('%Y-%m-%d %H:%M:%S %Z')
        except:
            return datetime_str
    
    def extract_booth_info(self, booth: Dict[str, Any]) -> Dict[str, Any]:
        """公演情報を抽出・整形"""
        attributes = booth.get('attributes', {})
        
        return {
            'id': booth.get('id'),
            'slug': attributes.get('slug'),
            'name': attributes.get('name'),
            'status': attributes.get('status'),
            'main_body': attributes.get('main_body', '').strip()
        }
    
    def extract_reception_info(self, reception: Dict[str, Any]) -> Dict[str, Any]:
        """受付情報を抽出・整形"""
        attributes = reception.get('attributes', {})
        
        return {
            'id': reception.get('id'),
            'name': attributes.get('name'),
            'status': attributes.get('status'),
            'entry_type': attributes.get('entry_type'),  # 抽選方式
            'winning_type': attributes.get('winning_type'),
            'entry_period_status': attributes.get('entry_period_status'),
            'entry_period_starts_at': self.format_datetime(attributes.get('entry_period_starts_at')),
            'entry_period_ends_at': self.format_datetime(attributes.get('entry_period_ends_at')),
            'result_announcement_scheduled_at': self.format_datetime(attributes.get('result_announcement_scheduled_at')),
            'deposit_period_starts_at': self.format_datetime(attributes.get('deposit_period_starts_at')),
            'deposit_period_ends_at': self.format_datetime(attributes.get('deposit_period_ends_at')),
            'max_choices_count': attributes.get('max_choices_count'),
            'pre_companions_required': attributes.get('pre_companions_required'),
            'member_rank_authorization_required': attributes.get('member_rank_authorization_required')
        }
    
    def scrape_all_data(self) -> Dict[str, Any]:
        """全ての公演とチケット受付情報を取得し統合"""
        print("=== Asobi Ticket データ取得開始 ===")
        
        # 全公演を取得
        booths = self.get_all_booths()
        
        result = {
            'scraped_at': datetime.now().isoformat(),
            'total_booths': len(booths),
            'booths': []
        }
        
        # 各公演のチケット受付情報を取得
        for i, booth in enumerate(booths, 1):
            booth_info = self.extract_booth_info(booth)
            slug = booth_info['slug']
            
            print(f"[{i}/{len(booths)}] 受付情報取得中: {booth_info['name']}")
            
            receptions = self.get_receptions(slug)
            reception_list = [self.extract_reception_info(reception) for reception in receptions]
            
            booth_data = {
                **booth_info,
                'receptions_count': len(reception_list),
                'receptions': reception_list
            }
            
            result['booths'].append(booth_data)
            
            # API負荷軽減のため少し待機
            time.sleep(0.5)
        
        print("=== データ取得完了 ===")
        return result
    
    def save_to_file(self, data: Dict[str, Any], filename: str = "asobi_ticket_data.json"):
        """データをJSONファイルに保存"""
        filepath = f"/home/kajino/works/rinzechan/data/{filename}"
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"データを保存しました: {filepath}")
        except Exception as e:
            print(f"ファイル保存エラー: {e}")


def main():
    scraper = AsobiTicketScraper()
    
    # データを取得
    data = scraper.scrape_all_data()
    
    # 結果を表示
    print("\n=== 取得結果サマリー ===")
    print(f"総公演数: {data['total_booths']}")
    
    for booth in data['booths'][:5]:  # 最初の5件を表示
        print(f"公演: {booth['name']}")
        print(f"  受付数: {booth['receptions_count']}")
        for reception in booth['receptions']:
            print(f"    - {reception['name']} ({reception['entry_type']})")
        print()
    
    if len(data['booths']) > 5:
        print(f"... その他 {len(data['booths']) - 5} 件")
    
    # ファイルに保存
    scraper.save_to_file(data)
    
    return data


if __name__ == "__main__":
    main()
