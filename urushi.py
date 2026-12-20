"""漆畑（Yoo）個人の空き状況ストーリーズ（Instagram @cannoa_urushi_info）。

ホットペッパービューティーの CANNOA. の予約カレンダーを「漆畑を指名」した状態で読み取り、
CANNOA. と同じ形の画像を作って、個人アカウントのストーリーズに投稿する。
ご予約は LINE へ誘導する。

  python urushi.py render <画像パス> [morning|noon|auto]
      朝: 本日〜明後日の空き（3日とも満席なら終了コード 3）
      昼: 本日の空きが残っていれば「本日 空きがあります！」（なければ終了コード 3）
      どちらも、2週間分の空き状況を data/urushi/ に記録する
  python urushi.py post <画像の公開URL>
  python urushi.py data
      空き状況の長期データ（約10週間分）だけを data/urushi/latest.json に保存する（投稿はしない）

latest.json は Google Apps Script「POS用ブロックアラート」が読み、
POS用カレンダーの予定の時間に漆畑指名の予約が取れる状態になっていないかを確認する。
"""
import datetime as dt
import json
import sys

from common import ROOT, log_observation, md, mode_from_clock, now_jst, write_summary

DAYS = 3  # 本日・明日・明後日
STORE = "urushi"
ACCOUNT_KEYWORD = "urushi_info"  # 投稿先 Instagram（ページ名かユーザー名にこの文字を含むアカウント）
USER_ID_ENV = "IG_USER_ID_URUSHI"  # 決め打ちにしたいときの Secret（空なら上の文字で自動で探す）

BRAND = "漆畑 洋一"
SUBTITLE = "CANNOA. 草加"
FOOTER = ("ご予約はプロフィールのLINEから", "「漆畑の空き見ました」でスムーズです")
ACCENT = (194, 166, 121)  # ベージュ #c2a679
LONG_WEEKS = [2, 4, 6, 8]  # 長期データ用に追加で読む週（最初のページと合わせて約10週間分）
LONG_DAYS = 70


def fetch_with_long(stylist_id):
    """約10週間分の開始時刻を読む。追加ページが読めなければ、いつもの2週間分だけにする（投稿は止めない）。"""
    from slots import fetch_start_times

    try:
        return fetch_start_times(stylist_id=stylist_id, weeks=LONG_WEEKS), True
    except Exception as e:  # noqa: BLE001
        print(f"長期データの読み取りに失敗（いつもの2週間分で続けます）: {e}")
        return fetch_start_times(stylist_id=stylist_id), False


def save_latest(units, now, long_ok):
    """POS用ブロックアラート（GAS）が読む最新の空き状況。空きのない日も [] で入れる。"""
    days = LONG_DAYS if long_ok else 14
    until = now.date() + dt.timedelta(days=days - 1)
    data = {
        "at": now.isoformat(timespec="minutes"),
        "until": until.isoformat(),
        "dates": {(now.date() + dt.timedelta(days=i)).isoformat(): units.get(now.date() + dt.timedelta(days=i), [])
                  for i in range(days)},
    }
    path = ROOT / "data" / STORE / "latest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"長期データを保存: {path}（{until} まで）")


def summary_text(days, title):
    lines = [f"【{title}】"]
    for d in days:
        if d["blocks"]:
            body = " / ".join(f"{b['start']}〜{b['end']}（{b['menu']}までOK）" for b in d["blocks"])
        else:
            body = "満席"
        lines.append(f"{md(d['date'])} {body}")
    lines += ["", "ご予約はプロフィールのLINEから。空き状況は随時変わります。"]
    return "\n".join(lines)


def render(out, mode="auto"):
    from make_image import render as draw
    from slots import URUSHI_STYLIST_ID, availability, free_units

    now = now_jst()
    mode = mode_from_clock(now) if mode == "auto" else mode
    starts, long_ok = fetch_with_long(URUSHI_STYLIST_ID)
    units = free_units(starts)
    save_latest(units, now, long_ok)
    log_observation(STORE, {now.date() + dt.timedelta(days=i): units.get(now.date() + dt.timedelta(days=i), [])
                            for i in range(14)}, mode)

    days = availability(days=DAYS, today=now.date(), starts=starts)
    for d in days:
        print(d["date"], [f"{b['start']}-{b['end']} {b['menu']}" for b in d["blocks"]])
    stamp = f"{now.month}/{now.day} {now.hour}:{now.minute:02d}"
    style = dict(brand=BRAND, subtitle=SUBTITLE, footer=FOOTER, accent=ACCENT)

    if mode == "noon":
        today = days[:1]
        if not today[0]["blocks"]:
            print("本日の空きはないため、昼の投稿はしません")
            sys.exit(3)
        draw(today, out, updated_at=stamp, title="本日 空きがあります！", labels=("本日",), **style)
        write_summary(out, summary_text(today, "本日の空き状況"))
    else:
        if not any(d["blocks"] for d in days):
            print("3日間とも満席のため、今日は投稿しません")
            sys.exit(3)
        draw(days, out, updated_at=stamp, **style)
        write_summary(out, summary_text(days, "本日〜明後日の空き状況"))
    print(f"画像を作成: {out}")


def data_only():
    from slots import URUSHI_STYLIST_ID, free_units

    now = now_jst()
    starts, long_ok = fetch_with_long(URUSHI_STYLIST_ID)
    save_latest(free_units(starts), now, long_ok)


def post(url):
    from post_instagram import post_story

    media_id = post_story(url, account_keyword=ACCOUNT_KEYWORD, user_id_env=USER_ID_ENV)
    print(f"投稿しました: media_id={media_id}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    arg = sys.argv[2] if len(sys.argv) > 2 else ""
    if cmd == "data":
        data_only()
    elif cmd == "render":
        render(arg, sys.argv[3] if len(sys.argv) > 3 else "auto")
    else:
        post(arg)
