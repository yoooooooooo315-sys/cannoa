"""Instagram Graph API でストーリーズに画像を投稿する。

必要な環境変数:
  IG_USER_ID       Instagram ビジネスアカウントのID（数字）
  IG_ACCESS_TOKEN  instagram_content_publish 権限のあるアクセストークン
  GRAPH_VERSION    任意（既定 v24.0）
"""
import os
import time

import requests


def post_story(image_url):
    ig_user = os.environ.get("IG_USER_ID", "").strip()
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    missing = [n for n, v in (("IG_USER_ID", ig_user), ("IG_ACCESS_TOKEN", token)) if not v]
    if missing:
        raise RuntimeError(
            f"GitHub の Secrets が空です: {', '.join(missing)}\n"
            "Settings → Secrets and variables → Actions の「Repository secrets」に登録してください"
        )
    base = f"https://graph.facebook.com/{os.environ.get('GRAPH_VERSION', 'v24.0')}"

    def call(method, path, **params):
        params["access_token"] = token
        r = requests.request(method, f"{base}/{path}", params=params, timeout=60)
        if not r.ok:
            raise RuntimeError(f"Instagram API エラー {r.status_code}: {r.text}")
        return r.json()

    # 1. 投稿用コンテナを作る（Instagram 側が image_url の画像を取りに来る）
    creation_id = call("POST", f"{ig_user}/media", image_url=image_url, media_type="STORIES")["id"]

    # 2. 準備完了を待つ
    for _ in range(30):
        status = call("GET", creation_id, fields="status_code").get("status_code")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"画像の処理に失敗しました: {status}")
        time.sleep(5)
    else:
        raise RuntimeError("画像の処理がタイムアウトしました")

    # 3. 公開
    media_id = call("POST", f"{ig_user}/media_publish", creation_id=creation_id)["id"]
    return media_id
