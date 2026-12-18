"""記録した空き状況（data/<店舗>/*.jsonl）から週次レポート（Markdown）を作る。

  python report.py <出力ファイル.md>

集計の考え方（30分枠単位。CANNOA. はカット1時間が入る空き時間を30分ごとに数えた目安）
- 当日の空き: その日の朝に確認した時点で、当日まだ空いていた枠 → 埋まりにくい曜日・時間帯
- 新しく空いた枠: 前回の確認では埋まっていたのに、次の確認で空いていた枠 → キャンセルや枠の追加
- 来週の空き: 一番新しい確認での、来週1週間の空き枠
"""
import datetime as dt
import sys
from collections import defaultdict
from pathlib import Path

from common import WD, load_observations, md, now_jst, to_min

STORES = [("cannoa", "CANNOA."), ("story", "haircolorsalon STORY"), ("urushi", "漆畑 個人（指名）")]
BANDS = [("朝 〜12時", 0, 12 * 60), ("昼 12〜15時", 12 * 60, 15 * 60), ("夕方 15時〜", 15 * 60, 24 * 60)]


def hours(units):
    return f"{units * 0.5:g}時間"


def analyze(obs, today):
    for o in obs:
        o["_at"] = dt.datetime.fromisoformat(o["at"])
        o["_dates"] = {dt.date.fromisoformat(k): set(v) for k, v in o["dates"].items()}
    obs.sort(key=lambda o: o["_at"])

    week_ago = today - dt.timedelta(days=7)

    # 当日の空き（朝の確認）
    sameday = {}  # date -> set(times)
    for o in obs:
        if o["kind"] == "morning":
            d = o["_at"].date()
            if d in o["_dates"]:
                sameday[d] = o["_dates"][d]
    by_wd_all = defaultdict(list)
    band = defaultdict(int)
    band_days = defaultdict(int)
    for d, times in sameday.items():
        by_wd_all[d.weekday()].append(len(times))
        band_days[d.weekday()] += 1
        for t in times:
            for name, a, b in BANDS:
                if a <= to_min(t) < b:
                    band[(d.weekday(), name)] += 1
    last_week = sorted((d, len(t)) for d, t in sameday.items() if week_ago <= d < today)

    # 新しく空いた枠
    opened = defaultdict(int)       # 対象日の曜日 -> 枠数（全期間）
    opened_week = 0
    for prev, cur in zip(obs, obs[1:]):
        for d, times in cur["_dates"].items():
            if d < cur["_at"].date() or d not in prev["_dates"]:
                continue
            new = times - prev["_dates"][d]
            opened[d.weekday()] += len(new)
            if cur["_at"].date() >= week_ago:
                opened_week += len(new)

    # 来週の空き（最新の確認）
    monday = today + dt.timedelta(days=(7 - today.weekday()) or 7)
    nxt = [(monday + dt.timedelta(days=i)) for i in range(7)]
    latest = obs[-1]["_dates"] if obs else {}
    upcoming = [(d, len(latest[d]) if d in latest else None) for d in nxt]

    return {
        "n_obs": len(obs), "n_days": len(sameday), "last_week": last_week,
        "by_wd_all": by_wd_all, "band": band, "band_days": band_days,
        "opened": opened, "opened_week": opened_week, "upcoming": upcoming,
        "since": obs[0]["_at"].date() if obs else None,
    }


def section(name, r):
    L = [f"## {name}", ""]
    if not r["n_obs"]:
        return L + ["まだ記録がありません。", ""]
    L.append(f"記録 {r['n_obs']} 回（{md(r['since'])} から、当日朝の記録 {r['n_days']} 日分）")
    L.append("")

    L += ["### 先週の「当日朝の空き」", ""]
    if r["last_week"]:
        L += ["| 日付 | 当日朝の空き |", "|---|---|"]
        L += [f"| {md(d)} | {n}枠（{hours(n)}） |" for d, n in r["last_week"]]
        total = sum(n for _, n in r["last_week"])
        L += ["", f"合計 **{total}枠（{hours(total)}）** が当日朝の時点で空いていました。"]
    else:
        L.append("まだデータがありません。")
    L.append("")

    L += ["### 曜日・時間帯ごとの埋まりにくさ（全期間の平均）", "",
          "| 曜日 | 当日朝の空き（平均） | " + " | ".join(b[0] for b in BANDS) + " |",
          "|---|---|" + "---|" * len(BANDS)]
    for wd in range(7):
        vals = r["by_wd_all"].get(wd)
        if not vals:
            continue
        days = r["band_days"][wd]
        cells = [f"{r['band'][(wd, b[0])] / days:.1f}" for b in BANDS]
        L.append(f"| {WD[wd]} | {sum(vals) / len(vals):.1f}枠 | " + " | ".join(cells) + " |")
    L.append("")

    L += ["### 新しく空いた枠（キャンセルなど）", "",
          f"この1週間で **{r['opened_week']}枠** 新しく空きました。", ""]
    if any(r["opened"].values()):
        L += ["| 対象日の曜日 | 新しく空いた枠（全期間） |", "|---|---|"]
        L += [f"| {WD[wd]} | {r['opened'][wd]}枠 |" for wd in range(7) if r["opened"][wd]]
        L.append("")

    L += ["### 来週の空き（最新の確認時点）", "", "| 日付 | 空き枠 |", "|---|---|"]
    for d, n in r["upcoming"]:
        L.append(f"| {md(d)} | " + ("未確認" if n is None else f"{n}枠（{hours(n)}）") + " |")
    L.append("")
    return L


def hints(results):
    """データから一言アドバイス（十分なデータがあるときだけ）"""
    out = []
    for key, name in STORES:
        r = results[key]
        avg = {wd: sum(v) / len(v) for wd, v in r["by_wd_all"].items() if len(v) >= 2}
        if len(avg) >= 3:
            wd = max(avg, key=avg.get)
            out.append(f"- {name}: **{WD[wd]}曜日**が当日まで埋まりにくい傾向です（平均 {avg[wd]:.1f}枠）。"
                       f"{WD[wd]}曜限定のクーポンや、前日夜のストーリーズでの告知が効きそうです。")
    return out


def main(out):
    today = now_jst().date()
    results = {key: analyze(load_observations(key), today) for key, _ in STORES}
    L = [f"# 週次レポート {md(today)}", "",
         "毎日の自動確認で記録した空き状況のまとめです。枠は30分単位"
         "（CANNOA. はカット1時間が入る空き時間を30分ごとに数えた目安）です。", ""]
    h = hints(results)
    if h:
        L += ["## ひとことアドバイス", ""] + h + [""]
    else:
        L += ["> データが貯まってくると（2〜3週間ほど）、曜日ごとの傾向とアドバイスが出るようになります。", ""]
    for key, name in STORES:
        L += section(name, results[key])
    text = "\n".join(L)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1])
