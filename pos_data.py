"""POS用ブロックアラート（Google Apps Script）が読む、漆畑指名の空き状況データを作る。

ホットペッパービューティーの CANNOA. の予約カレンダーを「漆畑を指名」した状態で、
約10週間分読み取り、data/pos/latest.json に保存する。投稿はしない。

GAS 側で Googleカレンダー「POS用」の予定と照らし合わせ、
予定の時間に予約が取れる状態の枠があればメールで知らせる。
（カレンダーの予定はこのリポジトリには入れない）

  python pos_data.py
"""
import datetime as dt
import json

from common import ROOT, now_jst
from slots import URUSHI_STYLIST_ID, fetch_start_times, free_units

WEEKS = [2, 4, 6, 8]  # 最初のページ（2週間分）に加えて読む週 → 約10週間分
DAYS = 70
OUT = ROOT / "data" / "pos" / "latest.json"


def main():
    now = now_jst()
    units = free_units(fetch_start_times(stylist_id=URUSHI_STYLIST_ID, weeks=WEEKS))
    until = now.date() + dt.timedelta(days=DAYS - 1)
    data = {
        "at": now.isoformat(timespec="minutes"),
        "until": until.isoformat(),
        # 空きのない日も [] で入れる（"until" までの全日）
        "dates": {(now.date() + dt.timedelta(days=i)).isoformat(): units.get(now.date() + dt.timedelta(days=i), [])
                  for i in range(DAYS)},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"保存しました: {OUT}（{until} まで、{sum(1 for v in data['dates'].values() if v)}日に空きあり）")


if __name__ == "__main__":
    main()
