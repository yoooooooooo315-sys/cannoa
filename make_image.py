"""空き状況からインスタのストーリーズ用画像（1080x1920）を作る。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
BG = (246, 241, 234)
CARD = (255, 255, 255)
INK = (59, 47, 42)
SUB = (140, 124, 112)
ACCENT = (176, 138, 110)
CHIP = (238, 227, 214)
WD = "月火水木金土日"

FONT_CANDIDATES = {
    "bold": [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
        "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
    ],
    "regular": [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
        "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
    ],
}


def font(weight, size):
    for p in FONT_CANDIDATES[weight]:
        if Path(p).exists():
            # .ttc の index=0 は JP
            return ImageFont.truetype(p, size, index=0)
    raise RuntimeError("日本語フォントが見つかりません（fonts-noto-cjk を入れてください）")


def center(draw, y, text, f, fill):
    w = draw.textlength(text, font=f)
    draw.text(((W - w) / 2, y), text, font=f, fill=fill)


DEFAULT_FOOTER = ("ご予約はプロフィールのリンクから", "ホットペッパービューティーで「カノア 草加」")


def render(days, out_path, updated_at=None, title="ご予約の空き状況", labels=("本日", "明日", "明後日"),
           brand="CANNOA.", subtitle=None, footer=DEFAULT_FOOTER, accent=None):
    ACCENT = accent or globals()["ACCENT"]
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # ヘッダー
    center(d, 150, brand, font("bold", 96), INK)
    if subtitle:
        center(d, 90, subtitle, font("regular", 36), SUB)
    center(d, 270, title, font("bold", 58), INK)
    d.line([(W / 2 - 60, 365), (W / 2 + 60, 365)], fill=ACCENT, width=4)
    if updated_at:
        center(d, 385, f"{updated_at} 時点", font("regular", 34), SUB)

    # 日ごとのカード
    y = 470
    if len(days) == 1:
        y = 720
        center(d, 600, "当日のご予約もお待ちしています", font("bold", 44), ACCENT)
    margin = 70
    f_date = font("bold", 52)
    f_time = font("bold", 46)
    f_menu = font("regular", 34)
    f_none = font("regular", 40)
    bottom_limit = H - 330

    for i, day in enumerate(days):
        blocks = day["blocks"]
        rows = max(len(blocks), 1)
        card_h = 120 + rows * 96
        if y + card_h > bottom_limit:
            break
        d.rounded_rectangle([margin, y, W - margin, y + card_h], radius=36, fill=CARD)
        dd = day["date"]
        label = labels[i] if i < len(labels) else ""
        d.text((margin + 50, y + 34), f"{dd.month}/{dd.day}（{WD[dd.weekday()]}）", font=f_date, fill=INK)
        if label:
            lw = d.textlength(label, font=f_menu)
            d.rounded_rectangle([W - margin - 50 - lw - 40, y + 40, W - margin - 50, y + 92], radius=26, fill=ACCENT)
            d.text((W - margin - 50 - lw - 20, y + 45), label, font=f_menu, fill=(255, 255, 255))

        ry = y + 120
        if not blocks:
            d.text((margin + 60, ry + 10), day.get("holiday") or "満席となりました", font=f_none,
                   fill=ACCENT if day.get("holiday") else SUB)
        for b in blocks:
            d.text((margin + 60, ry + 8), f"{b['start']}〜{b['end']}", font=f_time, fill=INK)
            chip = f"{b['menu']}までOK"
            cw = d.textlength(chip, font=f_menu)
            x2 = W - margin - 50
            d.rounded_rectangle([x2 - cw - 44, ry + 6, x2, ry + 66], radius=30, fill=CHIP)
            d.text((x2 - cw - 22, ry + 14), chip, font=f_menu, fill=INK)
            ry += 96
        y += card_h + 36

    # フッター
    center(d, H - 300, footer[0], font("bold", 44), INK)
    center(d, H - 230, footer[1], font("regular", 36), SUB)
    center(d, H - 180, "※ 空き状況は随時変わります", font("regular", 30), SUB)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=92)
    return out_path


if __name__ == "__main__":
    import datetime as dt
    import sys

    from slots import availability

    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    days = availability(days=3)
    out = sys.argv[1] if len(sys.argv) > 1 else "out/story.jpg"
    print(render(days, out, updated_at=f"{now.month}/{now.day} {now.hour}:{now.minute:02d}"))
