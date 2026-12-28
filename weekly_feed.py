"""日曜の夜に「来週の空き状況」をフィードに投稿する（2店舗）。

  python weekly_feed.py render cannoa|story|urushi <画像パス>    画像とキャプション（<画像パス>.caption.txt）を作る
  python weekly_feed.py post   cannoa|story|urushi <画像の公開URL> <キャプションファイル>
"""
import datetime as dt
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from common import holiday_name, log_observation, md, now_jst, ranges
from make_image import font

W, H = 1080, 1350

STORES = {
    "cannoa": {
        "name": "CANNOA.",
        "keyword": "cannoa.hair_salon",
        "user_id_env": "IG_USER_ID",
        "bg": (246, 241, 234), "card": (255, 255, 255), "ink": (59, 47, 42),
        "sub": (140, 124, 112), "accent": (176, 138, 110),
        "tags": "#草加美容室 #草加 #草加駅 #美容室 #ヘアサロン #カノア #CANNOA",
        "note": "ご予約はプロフィールのリンクから",
    },
    "story": {
        "name": "haircolorsalon STORY",
        "keyword": "story",
        "user_id_env": "IG_USER_ID_STORY",
        "bg": (250, 243, 246), "card": (255, 255, 255), "ink": (64, 40, 52),
        "sub": (150, 120, 135), "accent": (186, 87, 126),
        "tags": "#越谷 #越谷美容室 #越谷ヘアカラー #ヘアカラー専門店 #白髪染め #ヘアカラー #STORY",
        "note": "1枠30分。ご予約はプロフィールのリンクから",
    },
    "urushi": {
        "name": "漆畑 洋一（CANNOA. 草加）",
        "keyword": "urushi_info",
        "user_id_env": "IG_USER_ID_URUSHI",
        "bg": (246, 241, 234), "card": (255, 255, 255), "ink": (59, 47, 42),
        "sub": (140, 124, 112), "accent": (194, 166, 121),
        "tags": "#草加美容室 #草加 #草加駅 #美容師 #白髪ぼかし #大人女性 #カノア #CANNOA",
        "note": "ご予約はプロフィールのLINEから",
    },
}


def next_week(today):
    monday = today + dt.timedelta(days=(7 - today.weekday()) or 7)
    return [monday + dt.timedelta(days=i) for i in range(7)]


def collect(store, today):
    """来週7日分 → [(date, ["10:00〜13:00", ...] or None(定休日))]"""
    week = next_week(today)
    if store in ("cannoa", "urushi"):
        from slots import URUSHI_STYLIST_ID, fetch_start_times, free_blocks, fmt, free_units

        # 本日から2週間分（urushi は漆畑指名の空き）
        starts = fetch_start_times(stylist_id=URUSHI_STYLIST_ID if store == "urushi" else None)
        units = free_units(starts)
        log_observation(store, {today + dt.timedelta(days=i): units.get(today + dt.timedelta(days=i), [])
                                   for i in range(14)}, "weekly")
        rows = [(d, [f"{fmt(a)}〜{fmt(b)}" for a, b in free_blocks(starts.get(d, []))]) for d in week]
    else:
        from story_salon import fetch_free_slots

        free, closed = fetch_free_slots(weeks=2)
        log_observation("story", free, "weekly")
        rows = [(d, None if d in closed else ranges(free.get(d, []))) for d in week]
    # お店のお休みは空きを出さず、お休みの名前を出す
    rows = [(d, holiday_name(d) or rs) for d, rs in rows]
    return week, rows


def draw(store, week, rows, out):
    c = STORES[store]
    img = Image.new("RGB", (W, H), c["bg"])
    d = ImageDraw.Draw(img)

    def center(y, text, f, fill):
        d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)

    center(70, c["name"], font("bold", 60), c["ink"])
    center(160, "来週の空き状況", font("bold", 56), c["accent"])
    center(240, f"{md(week[0])} 〜 {md(week[-1])}", font("regular", 34), c["sub"])

    y, row_h, margin = 310, 128, 60
    f_day, f_txt, f_none = font("bold", 42), font("bold", 34), font("regular", 34)
    for date, rs in rows:
        d.rounded_rectangle([margin, y, W - margin, y + row_h - 14], radius=28, fill=c["card"])
        wd_color = (200, 80, 80) if date.weekday() == 6 else ((70, 110, 190) if date.weekday() == 5 else c["ink"])
        d.text((margin + 36, y + 32), md(date), font=f_day, fill=wd_color)
        x0, maxw = margin + 290, W - margin - 36 - (margin + 290)
        if isinstance(rs, str):
            d.text((x0, y + 36), rs, font=f_txt, fill=c["accent"])
        elif rs is None:
            d.text((x0, y + 36), "定休日", font=f_none, fill=c["sub"])
        elif not rs:
            d.text((x0, y + 36), "満席", font=f_none, fill=c["sub"])
        else:
            # 1〜2行に収める
            lines, cur = [], ""
            for r in rs:
                nxt = f"{cur} / {r}" if cur else r
                if d.textlength(nxt, font=f_txt) <= maxw:
                    cur = nxt
                else:
                    lines.append(cur)
                    cur = r
            lines.append(cur)
            if len(lines) > 2:
                lines = [lines[0], lines[1] + " ほか"]
            ly = y + (36 if len(lines) == 1 else 14)
            for ln in lines:
                d.text((x0, ly), ln, font=f_txt, fill=c["ink"])
                ly += 46
        y += row_h

    center(H - 110, c["note"], font("bold", 32), c["ink"])
    center(H - 62, "空き状況は随時変わります", font("regular", 28), c["sub"])
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=92)


def caption(store, week, rows):
    c = STORES[store]
    lines = [f"【来週の空き状況】{md(week[0])}〜{md(week[-1])}", ""]
    for date, rs in rows:
        lines.append(f"{md(date)} " + (rs if isinstance(rs, str) else "定休日" if rs is None else (" / ".join(rs) if rs else "満席")))
    lines += ["", f"▼{c['note']}", "空き状況は随時変わります。お早めにどうぞ。", "", c["tags"]]
    return "\n".join(lines)


def render(store, out):
    week, rows = collect(store, now_jst().date())
    for r in rows:
        print(r)
    draw(store, week, rows, out)
    Path(out + ".caption.txt").write_text(caption(store, week, rows), encoding="utf-8")
    print(f"画像を作成: {out}")


def post(store, url, caption_file):
    from post_instagram import post_feed

    c = STORES[store]
    media_id = post_feed(url, Path(caption_file).read_text(encoding="utf-8"), c["keyword"], c["user_id_env"])
    print(f"フィードに投稿しました: media_id={media_id}")


if __name__ == "__main__":
    if sys.argv[1] == "render":
        render(sys.argv[2], sys.argv[3])
    else:
        post(sys.argv[2], sys.argv[3], sys.argv[4])
