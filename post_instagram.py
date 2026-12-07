"""Instagram Graph API でストーリーズに画像を投稿する。

必要な環境変数:
  IG_USER_ID       Instagram ビジネスアカウントのID（数字）。空ならトークンから店名で自動で探す
  IG_ACCESS_TOKEN  instagram_content_publish 権限のあるアクセストークン
  GRAPH_VERSION    任意（既定 v24.0）
"""
import os
import time

import requests


def find_ig_user(call, keyword):
    """トークンで管理している Facebook ページから、keyword を名前に含む Instagram アカウントのIDを探す"""
    pages = call(
        "GET", "me/accounts", fields="name,instagram_business_account{id,username}", limit=100
    ).get("data", [])
    found = [
        (p["name"], p["instagram_business_account"].get("username", ""), p["instagram_business_account"]["id"])
        for p in pages
        if p.get("instagram_business_account")
    ]
    for name, user, ig in found:
        print(f"候補: ページ「{name}」/ Instagram @{user} → {ig}")
    hit = [f for f in found if keyword.lower() in (f[0] + " " + f[1]).lower()]
    if len(hit) != 1:
        raise RuntimeError(
            f"「{keyword}」に当てはまる Instagram アカウントが {len(hit)} 件です（1件である必要があります）。"
            "システムユーザーに、そのお店の Facebook ページと Instagram アカウントが割り当てられているか確認してください"
        )
    print(f"投稿先: @{hit[0][1]}（{hit[0][0]}）")
    return hit[0][2]


def _publish(media_params, account_keyword, user_id_env):
    ig_user = os.environ.get(user_id_env, "").strip()
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "GitHub の Secrets が空です: IG_ACCESS_TOKEN\n"
            "Settings → Secrets and variables → Actions の「Repository secrets」に登録してください"
        )
    base = f"https://graph.facebook.com/{os.environ.get('GRAPH_VERSION', 'v24.0')}"

    def call(method, path, **params):
        params["access_token"] = token
        if method == "POST":
            r = requests.post(f"{base}/{path}", data=params, timeout=60)
        else:
            r = requests.get(f"{base}/{path}", params=params, timeout=60)
        if not r.ok:
            raise RuntimeError(f"Instagram API エラー {r.status_code}: {r.text}")
        return r.json()

    if not ig_user:
        ig_user = find_ig_user(call, account_keyword)

    # 1. 投稿用コンテナを作る（Instagram 側が image_url の画像を取りに来る）
    creation_id = call("POST", f"{ig_user}/media", **media_params)["id"]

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
    return call("POST", f"{ig_user}/media_publish", creation_id=creation_id)["id"]


def post_story(image_url, account_keyword, user_id_env="IG_USER_ID"):
    """ストーリーズに投稿"""
    return _publish({"image_url": image_url, "media_type": "STORIES"}, account_keyword, user_id_env)


def post_feed(image_url, caption, account_keyword, user_id_env="IG_USER_ID"):
    """フィードに投稿（キャプション付き）"""
    return _publish({"image_url": image_url, "caption": caption}, account_keyword, user_id_env)
