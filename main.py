"""毎日1回の実行用。

  python main.py render stories/20261208.jpg   空き状況を読んで画像を作る（空きゼロなら終了コード 3）
  python main.py post <画像の公開URL>            ストーリーズに投稿
"""
import datetime as dt
import sys

DAYS = 3  # 本日・明日・明後日

JST = dt.timezone(dt.timedelta(hours=9))


def render(out):
    from make_image import render as draw
    from slots import availability

    now = dt.datetime.now(JST)
    days = availability(days=DAYS)
    total = sum(len(d["blocks"]) for d in days)
    for d in days:
        print(d["date"], [f"{b['start']}-{b['end']} {b['menu']}" for b in d["blocks"]])
    if total == 0:
        print("3日間とも満席のため、今日は投稿しません")
        sys.exit(3)
    draw(days, out, updated_at=f"{now.month}/{now.day} {now.hour}:{now.minute:02d}")
    print(f"画像を作成: {out}")


def post(url):
    from post_instagram import post_story

    media_id = post_story(url, account_keyword="cannoa")
    print(f"投稿しました: media_id={media_id}")


if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    {"render": render, "post": post}[cmd](arg)
