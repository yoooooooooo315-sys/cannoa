"""お休みなどのお知らせを、インスタのフィードと Googleビジネスプロフィールに流す（手動実行用）。

  python notice.py render <出力フォルダ>            各アカウントの画像・キャプション・Google用の文章を作る
  python notice.py post-feed <store> <画像URL> <キャプションファイル>
  python notice.py post-gbp <store> <文章ファイル> [画像URL]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from make_image import font

W, H = 1080, 1350

TITLE = "年末年始休業のお知らせ"
PERIOD = "12/31（木）〜 1/4（月）"
LINES = [
    "誠に勝手ながら、上記の期間は",
    "お休みをいただきます。",
    "",
    "1/5（火）以降は通常どおり営業いたします",
    "（定休日を除く）",
    "",
    "本年も大変お世話になりました。",
    "来年もどうぞよろしくお願いいたします。",
]

STORES = {
    "cannoa": {
        "name": "CANNOA.", "sub": "カノア 草加",
        "bg": (246, 241, 234), "card": (255, 255, 255), "ink": (59, 47, 42), "muted": (140, 124, 112),
        "accent": (176, 138, 110),
        "keyword": "cannoa.hair_salon", "user_id_env": "IG_USER_ID",
        "booking": "ご予約はプロフィールのリンクから",
        "tags": "#草加美容室 #草加 #草加駅 #美容室 #年末年始 #カノア #CANNOA",
    },
    "story": {
        "name": "haircolorsalon STORY", "sub": "ヘアカラー専門店 越谷",
        "bg": (250, 243, 246), "card": (255, 255, 255), "ink": (64, 40, 52), "muted": (150, 120, 135),
        "accent": (186, 87, 126),
        "keyword": "story", "user_id_env": "IG_USER_ID_STORY",
        "booking": "ご予約はプロフィールのリンクから",
        "tags": "#越谷 #越谷美容室 #越谷ヘアカラー #ヘアカラー専門店 #年末年始 #STORY",
    },
    "urushi": {
        "name": "漆畑 洋一", "sub": "CANNOA. 草加",
        "bg": (246, 241, 234), "card": (255, 255, 255), "ink": (59, 47, 42), "muted": (140, 124, 112),
        "accent": (194, 166, 121),
        "keyword": "urushi_info", "user_id_env": "IG_USER_ID_URUSHI",
        "booking": "ご予約はプロフィールのLINEから",
        "tags": "#草加美容室 #草加 #美容師 #年末年始 #カノア #CANNOA",
    },
}


def draw(store, out):
    c = STORES[store]
    img = Image.new("RGB", (W, H), c["bg"])
    d = ImageDraw.Draw(img)

    def center(y, text, f, fill):
        d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)

    center(90, c["name"], font("bold", 64), c["ink"])
    center(175, c["sub"], font("regular", 32), c["muted"])
    d.rounded_rectangle([70, 260, W - 70, H - 170], radius=40, fill=c["card"])
    center(320, TITLE, font("bold", 60), c["accent"])
    d.line([(W / 2 - 70, 415), (W / 2 + 70, 415)], fill=c["accent"], width=4)
    center(455, PERIOD, font("bold", 64), c["ink"])
    y = 590
    for ln in LINES:
        if ln:
            center(y, ln, font("regular", 36), c["ink"] if not ln.startswith("（") else c["muted"])
        y += 58 if ln else 30
    center(H - 120, c["booking"], font("bold", 34), c["ink"])
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=92)


def caption(store):
    c = STORES[store]
    return "\n".join([
        f"【{TITLE}】", "",
        f"{PERIOD}は、お休みをいただきます🙇",
        "1/5（火）以降は通常どおり営業いたします（定休日を除く）。", "",
        "本年も大変お世話になりました✨",
        "来年もどうぞよろしくお願いいたします🎍", "",
        f"▼{c['booking']}", "", c["tags"],
    ])


def gbp_text(store):
    return "\n".join([
        f"【{TITLE}】",
        f"{PERIOD}は、お休みをいただきます。",
        "1/5（火）以降は通常どおり営業いたします（定休日を除く）。",
        "",
        "本年も大変お世話になりました。来年もどうぞよろしくお願いいたします。",
    ])


def render(outdir):
    for s in STORES:
        img = Path(outdir) / f"{s}.jpg"
        draw(s, img)
        Path(str(img) + ".caption.txt").write_text(caption(s), encoding="utf-8")
        Path(str(img) + ".gbp.txt").write_text(gbp_text(s), encoding="utf-8")
        print(f"作成: {img}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "render":
        render(sys.argv[2])
    elif cmd == "post-feed":
        from post_instagram import post_feed
        c = STORES[sys.argv[2]]
        mid = post_feed(sys.argv[3], Path(sys.argv[4]).read_text(encoding="utf-8"), c["keyword"], c["user_id_env"])
        print(f"フィードに投稿しました: media_id={mid}")
    elif cmd == "post-gbp":
        import gbp
        gbp.post(sys.argv[2], sys.argv[3], image_url=sys.argv[4] if len(sys.argv) > 4 else None)
