"""CANNOA.（ホットペッパービューティー）の実行用。

  python main.py render <画像パス> [morning|noon|auto]
      朝: 本日〜明後日の空き状況の画像を作る（3日とも満席なら終了コード 3）
      昼: 本日の空きが残っていれば「本日空きあります」の画像を作る（なければ終了コード 3）
      どちらも、2週間分の空き状況を data/cannoa/ に記録する
  python main.py post <画像の公開URL>   ストーリーズに投稿
"""
import datetime as dt
import sys

from common import log_observation, md, mode_from_clock, now_jst, should_post, write_summary

DAYS = 3  # 本日・明日・明後日
STORE = "cannoa"
BOOKING_URL = "https://beauty.hotpepper.jp/slnH000436101/"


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
    lines += ["", "ご予約はホットペッパービューティーから。空き状況は随時変わります。"]
    return "\n".join(lines)


def render(out, mode="auto"):
    from make_image import render as draw
    from slots import availability, fetch_start_times, free_units

    now = now_jst()
    mode = mode_from_clock(now) if mode == "auto" else mode
    starts = fetch_start_times()
    units = free_units(starts)
    log_observation(STORE, {now.date() + dt.timedelta(days=i): units.get(now.date() + dt.timedelta(days=i), [])
                            for i in range(14)}, mode)

    days = availability(days=DAYS, today=now.date(), starts=starts)
    for d in days:
        print(d["date"], [f"{b['start']}-{b['end']} {b['menu']}" for b in d["blocks"]])
    stamp = f"{now.month}/{now.day} {now.hour}:{now.minute:02d}"

    if mode == "noon":
        today = days[:1]
        if not today[0]["blocks"]:
            print("本日の空きはないため、昼の投稿はしません")
            sys.exit(3)
        draw(today, out, updated_at=stamp, title="本日 空きがあります！", labels=("本日",))
        write_summary(out, summary_text(today, "本日の空き状況"))
    else:
        if not should_post([d["date"] for d in days], any(d["blocks"] for d in days)):
            print("3日間とも満席（またはお休み）のため、今日は投稿しません")
            sys.exit(3)
        draw(days, out, updated_at=stamp)
        write_summary(out, summary_text(days, "本日〜明後日の空き状況"))
    print(f"画像を作成: {out}")


def post(url):
    from post_instagram import post_story

    media_id = post_story(url, account_keyword="cannoa.hair_salon")
    print(f"投稿しました: media_id={media_id}")


if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "render":
        render(arg, sys.argv[3] if len(sys.argv) > 3 else "auto")
    else:
        post(arg)
