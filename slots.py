"""ホットペッパービューティーの予約カレンダーから CANNOA. の空き時間を読み取る。

カット単品（50分＝1枠1時間扱い）のカレンダーで「◎」の付いた開始時刻を集め、
連続する開始時刻から「何時〜何時まで空いているか」を計算する。
（3時間メニューの実カレンダーと照合し、計算結果が一致することを確認済み）
"""
import datetime as dt
import http.cookiejar
import re
import time
import urllib.request
from collections import defaultdict

from common import holiday_name

STORE_ID = "H000436101"
CUT_MENU_ID = "MN00000003552315"  # お手入れ簡単似合わせカット（50分）
CUT_SPAN = 60  # カレンダー上でカットが占める時間（分）
BASE = "https://beauty.hotpepper.jp/CSP/bt/reserve"
URUSHI_STYLIST_ID = "T000529163"  # スタイリスト 漆畑 洋一
UA = "Mozilla/5.0 (CANNOA availability checker)"

# 空き時間の長さ（分）→ 案内するメニュー（長い順）
MENUS = [
    (150, "カットカラースパ"),
    (120, "カラーカット"),
    (90, "カットスパ"),
    (60, "カット"),
]

SLOT_RE = re.compile(
    r'class="openCell[^"]*"><a href="[^"]*rsvRequestDate1=(\d{8})&amp;rsvRequestTime1=(\d{4})"'
)


def _opener():
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    op.addheaders = [("User-Agent", UA)]
    return op


def fetch_start_times(weeks_pages=1, stylist_id=None, weeks=None):
    """{date: [開始可能時刻(分)...]} を返す。1ページ=2週間分。
    stylist_id を渡すと、そのスタイリストを指名したときの空きになる（例: 漆畑 = URUSHI_STYLIST_ID）。
    weeks を渡すと、その週番号（week=1 は1週間後から2週間分）のページも読む。例: [2, 4, 6, 8] で約10週間分。"""
    op = _opener()

    def get(url):
        with op.open(url, timeout=30) as r:
            return r.read().decode("utf-8", errors="ignore")

    if stylist_id:
        get(f"{BASE}/?storeId={STORE_ID}&stylistId={stylist_id}")  # 指名ありでセッション開始
    else:
        get(f"{BASE}/?storeId={STORE_ID}")  # セッション開始
    time.sleep(2)
    pages = [get(f"{BASE}/afterCoupon?storeId={STORE_ID}&menuId={CUT_MENU_ID}&addMenu=0&rootCd=10")]
    for w in (weeks if weeks is not None else range(1, weeks_pages)):
        time.sleep(2)
        if stylist_id:
            pages.append(get(f"{BASE}/schedule?storeId={STORE_ID}&stylistId={stylist_id}&week={w}"))
        else:
            pages.append(get(f"{BASE}/salonSchedule?storeId={STORE_ID}&week={w}"))

    starts = defaultdict(set)
    for html in pages:
        if "openCell" not in html and "closeCell" not in html:
            raise RuntimeError("予約カレンダーが見つかりません（ページの構造が変わった可能性があります）")
        for d, t in SLOT_RE.findall(html):
            starts[dt.datetime.strptime(d, "%Y%m%d").date()].add(int(t[:2]) * 60 + int(t[2:]))
    return {d: sorted(v) for d, v in starts.items()}


def free_blocks(start_times):
    """開始可能時刻のリスト → [(空き開始, 空き終了)]（分）"""
    blocks = []
    for m in start_times:
        if blocks and m - blocks[-1][1] == 30:
            blocks[-1][1] = m
        else:
            blocks.append([m, m])
    return [(a, b + CUT_SPAN) for a, b in blocks]


def best_menu(minutes):
    for need, name in MENUS:
        if minutes >= need:
            return name
    return None


def fmt(m):
    return f"{m // 60}:{m % 60:02d}"


def free_units(starts):
    """{date: [開始可能時刻(分)]} → {date: ["10:00", "10:30", ...]}（空いている30分枠）"""
    out = {}
    for d, st in starts.items():
        units = []
        for a, b in free_blocks(st):
            units += [fmt(m) for m in range(a, b, 30)]
        out[d] = units
    return out


def availability(days=3, today=None, starts=None, stylist_id=None):
    """今日から days 日分の空き:
    [{"date": date, "blocks": [{"start": "10:00", "end": "13:00", "minutes": 180, "menu": "カットカラースパ"}]}]
    """
    today = today or dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    starts = fetch_start_times(stylist_id=stylist_id) if starts is None else starts
    out = []
    for i in range(days):
        d = today + dt.timedelta(days=i)
        blocks = []
        holiday = holiday_name(d)
        for a, b in ([] if holiday else free_blocks(starts.get(d, []))):
            menu = best_menu(b - a)
            if menu:
                blocks.append({"start": fmt(a), "end": fmt(b), "minutes": b - a, "menu": menu})
        out.append({"date": d, "blocks": blocks, "holiday": holiday})
    return out


if __name__ == "__main__":
    WD = "月火水木金土日"
    for day in availability(days=14):
        d = day["date"]
        print(f"{d.month}/{d.day}({WD[d.weekday()]})")
        for b in day["blocks"] or [{"start": "", "end": "", "menu": "空きなし", "minutes": 0}]:
            print(f"   {b['start']}〜{b['end']}  {b['menu']}{'までOK' if b['minutes'] else ''}")
