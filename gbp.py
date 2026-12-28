"""Googleビジネスプロフィール（Googleマップのお店の情報）に「最新情報」を投稿する。

  python gbp.py post cannoa|story <文章ファイル>   投稿（設定が未登録なら何もしない）
  python gbp.py list                              アカウントとお店（location）の一覧を表示

必要な環境変数（GitHub の Secrets）:
  GBP_CLIENT_ID, GBP_CLIENT_SECRET, GBP_REFRESH_TOKEN   Google の OAuth 情報
  GBP_LOCATION_CANNOA, GBP_LOCATION_STORY              "accounts/123/locations/456" の形
"""
import os
import sys
from pathlib import Path

import requests

STORES = {
    "cannoa": {"env": "GBP_LOCATION_CANNOA", "url": "https://beauty.hotpepper.jp/slnH000436101/"},
    "story": {"env": "GBP_LOCATION_STORY", "url": "https://rwg.kanzashi.com/l/4SV8a09pFD/hair?merchant_id=hair-35337"},
}
AUTH = ("GBP_CLIENT_ID", "GBP_CLIENT_SECRET", "GBP_REFRESH_TOKEN")


def configured(store=None):
    keys = list(AUTH) + ([STORES[store]["env"]] if store else [])
    return all(os.environ.get(k, "").strip() for k in keys)


def access_token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["GBP_CLIENT_ID"].strip(),
        "client_secret": os.environ["GBP_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ["GBP_REFRESH_TOKEN"].strip(),
        "grant_type": "refresh_token",
    }, timeout=30)
    if not r.ok:
        raise RuntimeError(f"Google のトークン取得に失敗しました {r.status_code}: {r.text}")
    return r.json()["access_token"]


def post(store, text_file, image_url=None):
    if not configured(store):
        print(f"Googleビジネスプロフィールの設定が未登録のため、{store} の投稿はスキップします")
        return
    text = Path(text_file).read_text(encoding="utf-8")[:1500]
    location = os.environ[STORES[store]["env"]].strip()
    body = {
        "languageCode": "ja",
        "topicType": "STANDARD",
        "summary": text,
        "callToAction": {"actionType": "BOOK", "url": STORES[store]["url"]},
    }
    if image_url:
        body["media"] = [{"mediaFormat": "PHOTO", "sourceUrl": image_url}]
    r = requests.post(
        f"https://mybusiness.googleapis.com/v4/{location}/localPosts",
        json=body, headers={"Authorization": f"Bearer {access_token()}"}, timeout=60,
    )
    if not r.ok:
        raise RuntimeError(f"Googleビジネスプロフィールへの投稿に失敗しました {r.status_code}: {r.text}")
    print(f"Googleビジネスプロフィールに投稿しました: {r.json().get('name')}")


def list_locations():
    h = {"Authorization": f"Bearer {access_token()}"}
    accts = requests.get("https://mybusinessaccountmanagement.googleapis.com/v1/accounts", headers=h, timeout=30)
    accts.raise_for_status()
    for a in accts.json().get("accounts", []):
        print(f"{a['name']}  {a.get('accountName', '')}")
        locs = requests.get(
            f"https://mybusinessbusinessinformation.googleapis.com/v1/{a['name']}/locations",
            params={"readMask": "name,title", "pageSize": 100}, headers=h, timeout=30,
        )
        locs.raise_for_status()
        for l in locs.json().get("locations", []):
            print(f"   {a['name']}/{l['name']}  {l.get('title', '')}")


if __name__ == "__main__":
    if sys.argv[1] == "list":
        list_locations()
    else:
        post(sys.argv[2], sys.argv[3])
