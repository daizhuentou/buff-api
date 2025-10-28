import aiohttp
import asyncio
import json
import time
from urllib.parse import quote
import io
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import datetime
from difflib import SequenceMatcher
class BuffClient:
    def __init__(self):

        self.app_id = ""
        self.token = ""
        self.sid = '你的sid，可根据浏览器登录点击网站的小锁获取，形式应为1-大写英文字母开头'

        self.user_info = None

    def best_match_goods_id(self,suggestions: dict, target_str: str) -> str:
        """
        从 suggestions 中找到与 target_str 匹配度最高的 option，并返回对应的 goods_ids
        :param suggestions: 搜索建议的 JSON 数据
        :param target_str: 目标匹配字符串
        :return: 匹配度最高的 goods_ids
        """
        max_ratio = 0
        best_goods_id = None
        for item in suggestions.get('data', {}).get('suggestions', []):
            option = item['option']
            ratio = SequenceMatcher(None, option, target_str).ratio()
            if ratio > max_ratio:
                max_ratio = ratio
                best_goods_id = item['goods_ids']
        return best_goods_id
    async def get_goods_info(self, goods_id, game: str = "csgo"):
        """
        获取指定商品信息
        :param goods_id: 商品 ID
        :param game: 游戏名称，默认 "csgo"
        :return: JSON 响应
        """
        url = f"https://buff.163.com/api/market/goods/info?goods_id={goods_id}"
        timestamp = time.time()
        headers = self._build_headers(timestamp, seed="")
        if self.sid:
            headers["cookie"] = f"session={self.sid}; game={game}"

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as resp:
                return await resp.json()

    async def login(self):
        url = "https://buff.163.com/account/api/app/login"
        timestamp = time.time()
        headers = self._build_headers(timestamp, seed="")
        data = {"app_id": self.app_id, "token": self.token}

        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=json.dumps(data)) as resp:
                resp_json = await resp.json()

        self.sid = resp_json.get("data", {}).get("sid", self.sid)
        self.user_info = resp_json.get("data", {}).get("user", {})
        return resp_json

    async def search_suggest(self, game: str, text: str):
        url = f"https://buff.163.com/api/market/search/suggest?game={game}&text={quote(text)}"
        timestamp = time.time()
        headers = self._build_headers(timestamp, seed="")
        if self.sid:
            headers["cookie"] = f"session={self.sid}; game={game}"

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as resp:
                return await resp.json()

    async def get_goods_price_history(self, game: str, goods_id: int, currency: str = "CNY",
                                      with_sell_num: bool = False, buff_price_type: int = 2):
        url = (f"https://buff.163.com/api/market/goods/price_history/buff"
               f"?game={game}&goods_id={goods_id}&currency={currency}"
               f"&with_sell_num={'true' if with_sell_num else 'false'}"
               f"&buff_price_type={buff_price_type}")

        timestamp = time.time()
        headers = self._build_headers(timestamp, seed="74965da970a259aaf93f4c016ec74eda")
        if self.sid:
            headers["cookie"] = f"session={self.sid}; game={game}"

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as resp:
                return await resp.json()

    # -------------------------
    # 下面函数保持同步
    # -------------------------
    def format_suggestions(self, data: dict) -> str:
        suggestions = data.get("data", {}).get("suggestions", [])
        lines = [f"{item['option']} - {item['goods_ids']}" for item in suggestions]
        return "\n".join(lines)

    def render_img(self, data):
        plt.rcParams['font.sans-serif'] = ['SimHei']
        plt.rcParams['axes.unicode_minus'] = False

        timestamps = [item[0] for item in data['data']['price_history']]
        prices = [item[1] for item in data['data']['price_history']]
        dates = [datetime.datetime.fromtimestamp(ts / 1000) for ts in timestamps]

        min_index = prices.index(min(prices))

        fig, ax = plt.subplots(figsize=(14, 7), dpi=150)
        fig.patch.set_facecolor('#1e1e1e')
        ax.set_facecolor('#1e1e1e')

        ax.plot(dates, prices, color='#4e8cff', linewidth=2, marker='o', markersize=2)

        for i, (x, y) in enumerate(zip(dates, prices)):
            if i % 3 == 0 or i == min_index:
                ax.text(x, y + 0.03, f"{y:.2f}", color='white', fontsize=9, ha='center', va='bottom')



        ax.grid(True, color='#3a3a3a', linestyle='-', linewidth=0.8)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))
        fig.autofmt_xdate(rotation=0)

        ax.tick_params(colors='white')
        for spine in ['bottom', 'left']:
            ax.spines[spine].set_color('white')
        ax.spines['top'].set_color('#1e1e1e')
        ax.spines['right'].set_color('#1e1e1e')

        ax.set_title(data['data']['name'], fontsize=16, color='white')
        ax.set_xlabel('日期', fontsize=12, color='white')
        ax.set_ylabel('价格', fontsize=12, color='white')
        plt.tight_layout()

        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
        plt.close(fig)
        buffer.seek(0)
        return buffer.getvalue()

    def _build_headers(self, timestamp, seed):
        return {
    "app-version": "1901",
    "app-version-code": "2.107.1.0",
    "channel": "Official",
    "network": "WIFI-METERED/",
    "product": "Lange",
    "resolution": "1080x1920",
    "rom": "V417IR release-keys",
    "rom-id": "V417IR",
    "screen-density": "280.00",
    "system-type": "Android",
    "system-version": "32",
    "timestamp": str(timestamp),
    "timezone": "China Standard Time",
    "timezone-offset": "28800000",
    "timezone-offset-dst": "28800000",
    "locale": "zh_CN",
    "locale-supported": "zh-Hans",
    "Accept-Encoding": "gzip"
}


# -------------------------
# 异步示例使用
# -------------------------
async def main():


    client = BuffClient()
    print("登录 SID:", client.sid)

    suggest_result = await client.search_suggest(game="csgo", text="蓝钢")

    goods_id=client.best_match_goods_id(suggest_result,'蓝钢')
    price_history = await client.get_goods_price_history(game="csgo", goods_id=goods_id)

    goods_info=await client.get_goods_info(goods_id)
    price_history['data']['name'] = goods_info.get('data').get('name')
    img_buff = client.render_img(price_history)
    with open("price_chart.png", "wb") as f:
        f.write(img_buff)

if __name__ == "__main__":
    asyncio.run(main())
