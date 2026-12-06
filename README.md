# CANNOA. 空き状況ストーリーズ 自動投稿

毎朝 7:47（日本時間）ごろに、ホットペッパービューティーの予約カレンダーを読み取ります。
**本日・明日・明後日**の空き時間を画像にして、Instagram のストーリーズに自動で投稿します。

## 空き時間と案内するメニュー

| 空いている時間 | 画像に表示する内容 |
|---|---|
| 2時間30分以上 | カットカラースパまでOK |
| 2時間以上 | カラーカットまでOK |
| 1時間30分以上 | カットスパまでOK |
| 1時間以上 | カットまでOK |

- 3日間とも満席の日は投稿しません。
- アクセスは1日1回、2ページだけです。

## ファイル

| ファイル | 役割 |
|---|---|
| `slots.py` | 予約カレンダーから空き時間を計算する |
| `make_image.py` | ストーリーズ用の画像（1080×1920）を作る |
| `post_instagram.py` | Instagram Graph API で投稿する |
| `main.py` | 毎日の実行の入り口 |
| `.github/workflows/daily-story.yml` | GitHub Actions で毎日自動実行する設定 |

## 初回の設定

### 1. GitHub にリポジトリを作る
- GitHub（無料）にこのフォルダの中身を置いたリポジトリを作ります。
- **公開（Public）リポジトリにしてください。** Instagram は、インターネット上で公開されている画像のURLしか受け付けないためです。
- 公開されるのはプログラムと、どのみちストーリーズに出す画像だけです。アクセストークンは「Secrets」に入れるので公開されません。

### 2. Instagram のアクセストークンを用意する
1. https://developers.facebook.com/ で「アプリを作成」します。用途は「Instagram」または「その他 → ビジネス」を選び、CANNOA. のビジネスポートフォリオにつなげます。
2. アプリに **Instagram Graph API（Facebook ログインを使う方）** を追加します。
3. Meta ビジネス設定の「ユーザー → システムユーザー」で、管理者のシステムユーザーを作ります。
4. そのシステムユーザーに、CANNOA. の **Facebook ページ**、**Instagram アカウント**、**作ったアプリ**を割り当てます。
5. 「トークンを生成」で次の権限にチェックを入れます。有効期限は「なし」を選びます。
   - `instagram_basic`
   - `instagram_content_publish`
   - `pages_show_list`
   - `pages_read_engagement`
   - `business_management`
6. Instagram アカウントのID（数字）を調べます。グラフAPIエクスプローラで次を実行すると、`instagram_business_account.id` に出てきます。
   ```
   GET /me/accounts?fields=name,instagram_business_account
   ```

### 3. GitHub に Secrets を登録する
リポジトリの Settings → Secrets and variables → Actions → New repository secret で、次の2つを登録します。

| 名前 | 値 |
|---|---|
| `IG_USER_ID` | 手順2-6で調べた数字 |
| `IG_ACCESS_TOKEN` | 手順2-5で作ったトークン |

### 4. 試しに動かす
Actions タブ →「毎朝の空き状況ストーリーズ」→「Run workflow」を押すと、すぐに1回投稿されます。
うまくいけば、あとは毎朝自動で投稿されます。

## 調整したいとき

- **投稿時刻**: `daily-story.yml` の `cron`（UTC、日本時間から9時間引いた時刻）
- **何日分載せるか**: `main.py` の `DAYS`
- **メニューの基準時間**: `slots.py` の `MENUS`
- **色や文言**: `make_image.py` の上の方にまとめてあります

## 動かなくなったら

- **「予約カレンダーが見つかりません」**: ホットペッパーのページの作りが変わった可能性があります。`slots.py` の読み取り部分を直す必要があります。
- **「カット」メニューを消した、または作り直した**: `slots.py` の `CUT_MENU_ID` を、新しいカットメニューのIDに変えてください。予約ページの「空席確認・予約する」ボタンのリンクに含まれる `menuId=MN...` がIDです。
- **Instagram API エラー**: トークンの権限、または Instagram が Facebook ページとつながっているかを確認してください。

---

# 2店舗目：haircolorsalon STORY（かんざし予約）

- `story_salon.py` が、かんざしの予約ページをブラウザで開いてメニューを1つ選び、画面に出る**30分枠の空き**を読み取ります。
- **毎日 7:52 と 12:52（日本時間）ごろ**に、本日・明日・明後日の空き枠を STORY の Instagram ストーリーズに投稿します（`.github/workflows/story-salon.yml`）。
- 前回の投稿から新しく空いた枠は「NEW」として濃い色で表示し、タイトルが「キャンセルが出ました！」になります。前回の状態は `state/story_salon.json` に保存します。
- 3日間とも満席なら投稿しません。
- 投稿先は、トークンで管理しているアカウントのうち、名前に「story」を含むものです。決め打ちにしたいときは、Secret `IG_USER_ID_STORY` に Instagram アカウントのIDを登録してください。
- トークンは CANNOA. と同じ `IG_ACCESS_TOKEN` を使います。システムユーザーに STORY の Facebook ページと Instagram アカウントも割り当ててください。
