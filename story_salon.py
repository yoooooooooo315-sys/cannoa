"""haircolorsalon STORY（かんざし予約）の空き枠ストーリーズ。

予約ページをブラウザ（Playwright）でお客さんと同じように開き、メニューを1つ選んだときに
画面へ表示される「30分枠の空き状況」を読み取って画像にする。

  python story_salon.py render <画像パス> [morning|noon|auto]
      朝: 本日〜明後日の空き枠（3日とも満席なら終了コード 3）
      昼: 本日の空きが残っていれば「本日空きあります」、なければ朝と同じ3日分
      どちらも1週間分の空き状況を data/story/ に記録する
  python story_salon.py post <画像の公開URL>
"""
import datetime as dt
import json
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from common import WD, holiday_name, log_observation, md, mode_from_clock, now_jst, ranges, should_post, write_summary
from make_image import center, font

BOOKING_URL = "https://rwg.kanzashi.com/l/4SV8a09pFD/hair?merchant_id=hair-35337"
SALON_NAME = "haircolorsalon STORY"
STORE = "story"
ACCOUNT_KEYWORD = "story"  # 投稿先 Instagram（ページ名かユーザー名にこの文字を含むアカウント）
DAYS = 3  # 本日・明日・明後日
STATE = Path(__file__).parent / "state" / "story_salon.json"

# 色（かんざしの店舗テーマカラー #ba577e に合わせる）
THEME = (186, 87, 126)
BG = (250, 243, 246)
INK = (64, 40, 52)
SUB = (150, 120, 135)
CHIP = (244, 226, 234)
WHITE = (255, 255, 255)


# ---------- 空き枠の読み取り ----------

def fetch_free_slots(weeks=1):
    """({date: ["10:00", ...]}, {定休日の date}) を返す（30分枠で予約できる開始時刻）。
    weeks=2 なら「次の週へ」を押して翌週分も読む。"""
    from playwright.sync_api import sync_playwright

    captured = []
    with sync_playwright() as p:
        kw = {}
        if os.environ.get("CHROMIUM_PATH"):
            kw["executable_path"] = os.environ["CHROMIUM_PATH"]
        if os.environ.get("HTTPS_PROXY"):
            kw["proxy"] = {"server": os.environ["HTTPS_PROXY"]}
        browser = p.chromium.launch(**kw)
        page = browser.new_context(locale="ja-JP", ignore_https_errors=bool(kw.get("proxy"))).new_page()

        def on_response(r):
            if "remaining-counts" in r.url and "operation_time=30" in r.url and r.status == 200:
                captured.append(r.json())

        def wait_for(n):
            for _ in range(30):
                if len(captured) >= n:
                    return
                page.wait_for_timeout(500)
            raise RuntimeError("予約ページから空き状況を読み取れませんでした（ページの作りが変わった可能性があります）")

        page.on("response", on_response)
        page.goto(BOOKING_URL, wait_until="networkidle", timeout=90_000)
        # メニューを1つ選ぶと、30分枠の空きが表示される
        page.get_by_text("選択する", exact=True).first.click()
        wait_for(1)
        for w in range(1, weeks):
            page.get_by_text("次の週へ").first.click()
            wait_for(w + 1)
        browser.close()

    free, closed = {}, set()
    for data in captured:
        for day in data:
            d = dt.datetime.strptime(day["date"], "%Y/%m/%d").date()
            free[d] = [c["time"][1:] if c["time"].startswith("0") else c["time"]
                       for c in day["counts"] if c["count"] > 0]
            if day.get("non_work_day") or day.get("is_holiday"):
                closed.add(d)
    return free, closed


# ---------- 前回との比較（新しく空いた枠 = キャンセル枠） ----------

def load_prev():
    if STATE.exists():
        return set(json.loads(STATE.read_text(encoding="utf-8"))["slots"])
    return None


def save_state(slots):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"slots": sorted(slots)}, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------- 画像 ----------

def render_image(days, new_keys, out_path, updated_at, title=None, labels=("本日", "明日", "明後日")):
    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    center(d, 140, SALON_NAME, font("bold", 70), INK)
    title = title or ("キャンセルが出ました！" if new_keys else "空き枠のお知らせ")
    center(d, 245, title, font("bold", 64), THEME)
    d.line([(W / 2 - 60, 345), (W / 2 + 60, 345)], fill=THEME, width=4)
    center(d, 365, f"{updated_at} 時点 ／ 1枠30分", font("regular", 34), SUB)

    margin, y = 60, 450
    if len(days) == 1:
        y = 720
        center(d, 600, "当日のご予約もお待ちしています", font("bold", 44), THEME)
    f_date, f_chip, f_new, f_none = font("bold", 50), font("bold", 40), font("bold", 22), font("regular", 40)
    cols, chip_w, chip_h, gap = 4, 210, 82, 22
    grid_x0 = (W - (cols * chip_w + (cols - 1) * gap)) / 2
    bottom = H - 300

    for i, (date, times) in enumerate(days):
        rows = max(1, -(-len(times) // cols))
        card_h = 120 + rows * (chip_h + gap) + 20
        if y + card_h > bottom:
            # 入りきらないときは行数を詰める
            rows = max(1, int((bottom - y - 140) // (chip_h + gap)))
            times = times[: rows * cols]
            card_h = 120 + rows * (chip_h + gap) + 20
            if rows <= 0 or y + card_h > bottom:
                break
        d.rounded_rectangle([margin, y, W - margin, y + card_h], radius=36, fill=WHITE)
        d.text((margin + 50, y + 34), f"{date.month}/{date.day}（{WD[date.weekday()]}）", font=f_date, fill=INK)
        if i < len(labels):
            lab = labels[i]
            lw = d.textlength(lab, font=font("regular", 34))
            d.rounded_rectangle([W - margin - 50 - lw - 40, y + 40, W - margin - 50, y + 92], radius=26, fill=THEME)
            d.text((W - margin - 50 - lw - 20, y + 45), lab, font=font("regular", 34), fill=WHITE)

        cy = y + 120
        if not times:
            hol = holiday_name(date)
            d.text((margin + 60, cy + 10), hol or "満席となりました", font=f_none, fill=THEME if hol else SUB)
        for k, t in enumerate(times):
            r, c = divmod(k, cols)
            x = grid_x0 + c * (chip_w + gap)
            yy = cy + r * (chip_h + gap)
            is_new = f"{date.isoformat()} {t}" in new_keys
            d.rounded_rectangle([x, yy, x + chip_w, yy + chip_h], radius=24,
                                fill=THEME if is_new else CHIP)
            tw = d.textlength(t, font=f_chip)
            d.text((x + (chip_w - tw) / 2, yy + 14), t, font=f_chip, fill=WHITE if is_new else INK)
            if is_new:
                d.rounded_rectangle([x + chip_w - 64, yy - 14, x + chip_w + 8, yy + 20], radius=14, fill=INK)
                d.text((x + chip_w - 52, yy - 13), "NEW", font=f_new, fill=WHITE)
        y += card_h + 32

    if new_keys:
        center(d, H - 330, "濃い色の枠が、新しく空いた枠です", font("regular", 32), SUB)
    center(d, H - 270, "ご予約はプロフィールのリンクから", font("bold", 44), INK)
    center(d, H - 200, "空き状況は随時変わります", font("regular", 32), SUB)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=92)


# ---------- 実行 ----------

def summary_text(days, title):
    lines = [f"【{SALON_NAME} {title}】"]
    for d, times in days:
        lines.append(f"{md(d)} " + (holiday_name(d) or (" / ".join(ranges(times)) if times else "満席")))
    lines += ["", "1枠30分。ご予約はWEBから。空き状況は随時変わります。"]
    return "\n".join(lines)


def render(out, mode="auto"):
    now = now_jst()
    mode = mode_from_clock(now) if mode == "auto" else mode
    free, closed = fetch_free_slots()
    log_observation(STORE, free, mode)

    days = [(now.date() + dt.timedelta(days=i), free.get(now.date() + dt.timedelta(days=i), [])) for i in range(DAYS)]
    days = [(d, [] if holiday_name(d) else times) for d, times in days]  # お店のお休みは空きを出さない
    current = {f"{d.isoformat()} {t}" for d, times in days for t in times}
    prev = load_prev()
    new = (current - prev) if prev is not None else set()
    for d, times in days:
        print(d, times)
    print(f"新しく空いた枠: {sorted(new)}")
    save_state(current)
    stamp = f"{now.month}/{now.day} {now.hour}:{now.minute:02d}"

    if mode == "noon" and days[0][1]:
        # 昼に本日の空きが残っていたら「本日空きあります」に絞る
        render_image(days[:1], new, out, stamp, title="本日 空きがあります！", labels=("本日",))
        write_summary(out, summary_text(days[:1], "本日の空き枠"))
    else:
        if not should_post([d for d, _ in days], bool(current)):
            print("3日間とも満席（またはお休み）のため、今回は投稿しません")
            sys.exit(3)
        render_image(days, new, out, stamp)
        write_summary(out, summary_text(days, "本日〜明後日の空き枠"))
    print(f"画像を作成: {out}")


def post(url):
    from post_instagram import post_story

    media_id = post_story(url, account_keyword=ACCOUNT_KEYWORD, user_id_env="IG_USER_ID_STORY")
    print(f"投稿しました: media_id={media_id}")


if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "render":
        render(arg, sys.argv[3] if len(sys.argv) > 3 else "auto")
    else:
        post(arg)
