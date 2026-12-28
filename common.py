"""2店舗で共通に使う小さな部品。"""
import datetime as dt
import json
from pathlib import Path

JST = dt.timezone(dt.timedelta(hours=9))
WD = "月火水木金土日"
ROOT = Path(__file__).parent


# ---------- お店のお休み（全店舗共通） ----------
# (最初の日, 最後の日, 表示する言葉)。お休みが増えたらここに1行足すだけでOK
HOLIDAYS = [
    ("2026-12-31", "2027-01-04", "年末年始のお休み"),
]


def holiday_name(d):
    """その日がお店のお休みなら表示名を返す（なければ None）"""
    for a, b, name in HOLIDAYS:
        if dt.date.fromisoformat(a) <= d <= dt.date.fromisoformat(b):
            return name
    return None


def should_post(dates, has_free):
    """朝の投稿をするか: 空きがある、または今日は営業日で、この先にお休みがある（お休みのお知らせ）"""
    if has_free:
        return True
    return holiday_name(dates[0]) is None and any(holiday_name(d) for d in dates)


def now_jst():
    return dt.datetime.now(JST)


def md(d):
    """12/8(火)"""
    return f"{d.month}/{d.day}({WD[d.weekday()]})"


def to_min(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def to_hm(m):
    return f"{m // 60}:{m % 60:02d}"


def ranges(times, unit=30):
    """30分刻みの開始時刻 ["10:00","10:30","12:00"] → ["10:00〜11:00", "12:00〜12:30"]（終了は最後の枠の終わり）"""
    mins = sorted(to_min(t) for t in times)
    out = []
    for m in mins:
        if out and m - out[-1][1] == unit:
            out[-1][1] = m
        else:
            out.append([m, m])
    return [f"{to_hm(a)}〜{to_hm(b + unit)}" for a, b in out]


def mode_from_clock(now=None):
    """朝の実行か昼の実行か（11時より前なら朝）"""
    return "morning" if (now or now_jst()).hour < 11 else "noon"


# ---------- データ記録（レポート用） ----------

def log_observation(store, dates, kind):
    """空き状況を1回分記録する。
    dates: {date: [空いている30分枠の開始時刻...]}（確認できた日はすべて含める。空きゼロの日は []）
    """
    now = now_jst()
    path = ROOT / "data" / store / f"{now:%Y-%m}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    rec = {
        "at": now.isoformat(timespec="minutes"),
        "kind": kind,
        "dates": {d.isoformat(): sorted(v, key=to_min) for d, v in sorted(dates.items())},
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def load_observations(store):
    out = []
    for p in sorted((ROOT / "data" / store).glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
    return out


def write_summary(out_image, text):
    """画像の横に、Google 投稿などで使う文章を保存する"""
    Path(str(out_image) + ".txt").write_text(text, encoding="utf-8")
