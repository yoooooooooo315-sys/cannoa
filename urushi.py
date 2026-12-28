"""漆畑（Yoo）個人の空き状況ストーリーズ（Instagram @cannoa_urushi_info）。

ホットペッパービューティーの CANNOA. の予約カレンダーを「漆畑を指名」した状態で読み取り、
CANNOA. と同じ形の画像を作って、個人アカウントのストーリーズに投稿する。
ご予約は LINE へ誘導する。

  python urushi.py render <画像パス> [morning|noon|auto]
      朝: 本日〜明後日の空き（3日とも満席なら終了コード 3）
      昼: 本日の空きが残っていれば「本日 空きがあります！」（なければ終了コード 3）
      どちらも、2週間分の空き状況を data/urushi/ に記録する
  python urushi.py post <画像の公開URL>
"""
import datetime as dt
import sys

from common import log_observation, md, mode_from_clock, now_jst, should_post, write_summary

DAYS = 3  # 本日・明日・明後日
STORE = "urushi"
ACCOUNT_KEYWORD = "urushi_info"  # 投稿先 Instagram（ページ名かユーザー名にこの文字を含むアカウント）
USER_ID_ENV = "IG_USER_ID_URUSHI"  # 決め打ちにしたいときの Secret（空なら上の文字で自動で探す）

BRAND = "漆畑 洋一"
SUBTITLE = "CANNOA. 草加"
FOOTER = ("ご予約はプロフィールのLINEから", "「漆畑の空き見ました」でスムーズです")
ACCENT = (194, 166, 121)  # ベージュ #c2a679


def summary_text(days, title):
    lines = [f"【{title}】"]
    for d in days:
        if d.get("holiday"):
            body = d["holiday"]
        elif d["blocks"]:
            body = " / ".join(f"{b['start']}〜{b['end']}（{b['menu']}までOK）" for b in d["blocks"])
        else:
            body = "満席"
        lines.append(f"{md(d['date'])} {body}")
    lines += ["", "ご予約はプロフィールのLINEから。空き状況は随時変わります。"]
    return "\n".join(lines)


def render(out, mode="auto"):
    from make_image import render as draw
    from slots import URUSHI_STYLIST_ID, availability, fetch_start_times, free_units

    now = now_jst()
    mode = mode_from_clock(now) if mode == "auto" else mode
    starts = fetch_start_times(stylist_id=URUSHI_STYLIST_ID)
    units = free_units(starts)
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
        if not should_post([d["date"] for d in days], any(d["blocks"] for d in days)):
            print("3日間とも満席（またはお休み）のため、今日は投稿しません")
            sys.exit(3)
        draw(days, out, updated_at=stamp, **style)
        write_summary(out, summary_text(days, "本日〜明後日の空き状況"))
    print(f"画像を作成: {out}")


def post(url):
    from post_instagram import post_story

    media_id = post_story(url, account_keyword=ACCOUNT_KEYWORD, user_id_env=USER_ID_ENV)
    print(f"投稿しました: media_id={media_id}")


if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "render":
        render(arg, sys.argv[3] if len(sys.argv) > 3 else "auto")
    else:
        post(arg)
