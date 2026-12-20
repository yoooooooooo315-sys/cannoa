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

---

# 追加機能

## スケジュール一覧
| いつ（日本時間ごろ） | 内容 | 設定ファイル |
|---|---|---|
| 毎朝 7:47 | CANNOA. 本日〜明後日の空き（ストーリーズ）＋ Googleマップ投稿 | `daily-story.yml` |
| 毎朝 7:52 | STORY 本日〜明後日の空き枠（ストーリーズ）＋ Googleマップ投稿 | `story-salon.yml` |
| 毎日 12:47 | CANNOA. 本日の空きが残っていれば「本日 空きがあります！」（なければ投稿なし） | `daily-story.yml` |
| 毎日 12:52 | STORY 本日の空きがあれば「本日 空きがあります！」、なければ3日分 | `story-salon.yml` |
| 毎週日曜 19:53 | 2店舗の「来週の空き状況」をフィードに投稿 ＋ 週次レポート | `weekly.yml` |

手動で試すときは、Actions の各ワークフローで「Run workflow」を押してください（朝・昼を選べます）。

## データの記録と週次レポート
- 確認のたびに空き状況を `data/cannoa/`、`data/story/` に記録します（1か月1ファイル）。
- 毎週日曜に `reports/日付.md` を作り、GitHub の **Issue** として登録します。GitHub から登録メールアドレスにお知らせが届きます。
- レポートでわかること：先週の「当日朝の空き」、曜日・時間帯ごとの埋まりにくさ、新しく空いた枠（キャンセルなど）の数、来週の空き。
- 2〜3週間分たまると、「◯曜日が埋まりにくい」といったアドバイスが出ます。

## Googleビジネスプロフィール（Googleマップ）への投稿の設定
毎朝、ストーリーズと同じ内容を文章にして「最新情報」として投稿します。「予約」ボタンも付きます。
**設定が済むまでは自動でスキップ**されるので、ほかの投稿には影響しません。

1. **APIの利用申請（審査あり）**
   - https://console.cloud.google.com/ でプロジェクトを作ります（例：`cannoa`）。
   - Google の「Business Profile API」利用申請フォームから申請します。承認まで数日〜数週間かかることがあります。
2. **API を有効にする**（承認されたら）
   - 「APIとサービス → ライブラリ」で次の3つを有効にします。
     - Google My Business API
     - My Business Account Management API
     - My Business Business Information API
3. **OAuth クライアントを作る**
   - 「APIとサービス → 認証情報 → OAuth クライアント ID」で、種類「ウェブアプリケーション」を選びます。
   - 承認済みのリダイレクトURIに `https://developers.google.com/oauthplayground` を追加します。
   - 同意画面は「外部」を選び、テストユーザーにお店の Google アカウントを追加します。
4. **リフレッシュトークンを取る**
   - https://developers.google.com/oauthplayground を開き、右上の歯車から「Use your own OAuth credentials」に3のIDとシークレットを入れます。
   - スコープに `https://www.googleapis.com/auth/business.manage` を入れ、お店の Google アカウントで許可します。
   - 「Exchange authorization code for tokens」を押すと、Refresh token が出ます。
5. **GitHub の Secrets に登録**：`GBP_CLIENT_ID`、`GBP_CLIENT_SECRET`、`GBP_REFRESH_TOKEN`
6. **お店のIDを調べる**
   - Actions の「（設定用）Googleビジネスプロフィールのお店IDを調べる」を実行します。
   - 表示された `accounts/…/locations/…` を、Secrets の `GBP_LOCATION_CANNOA`、`GBP_LOCATION_STORY` に登録します。

---

# 漆畑 個人（@cannoa_urushi_info）

- `urushi.py` が、ホットペッパーの CANNOA. 予約カレンダーを**スタイリスト「漆畑 洋一」指名**の状態で読み取ります（`slots.py` の `URUSHI_STYLIST_ID`）。
- **毎日 7:57 と 12:57（日本時間）ごろ**、漆畑の本日〜明後日の空き（昼は本日の空きがあるときだけ）を @cannoa_urushi_info のストーリーズに投稿します（`.github/workflows/urushi-story.yml`）。ご予約は LINE へ誘導する文言です。
- **毎週日曜 19:53 ごろ**、店舗と一緒に漆畑の「来週の空き状況」をフィードに投稿します（`weekly.yml`）。失敗しても店舗の投稿は止まりません。
- 空き状況は `data/urushi/` に記録し、週次レポートにも載ります。

## 初回の設定
1. @cannoa_urushi_info を **Facebook ページとつなげます**（Instagram API はページ経由でアカウントを探すため）。
2. Meta ビジネス設定で、システムユーザー **cannoa-bot** に、そのFacebookページと @cannoa_urushi_info を割り当て、「コンテンツ」の権限を付けます。トークンは今の `IG_ACCESS_TOKEN` をそのまま使います（作り直しは不要のはずですが、うまくいかなければトークンを再生成して Secret を更新）。
3. 任意: Secret `IG_USER_ID_URUSHI` に `17841441028042344` を登録すると、投稿先を決め打ちにできます。
4. Actions →「漆畑 個人の空き状況ストーリーズ（朝・昼）」→「Run workflow」で試します。

## POS用ブロックアラート（Google Apps Script）との連携
- インスタ投稿とは別のワークフロー `.github/workflows/pos-data.yml`（Actions の「POS用ブロックアラート用の空き状況データ」）です。
- **毎日 8:17 と 13:17（日本時間）ごろ**、`pos_data.py` が漆畑指名の空き状況を**約10週間分**読んで `data/pos/latest.json` に保存します（ホットペッパーへのアクセスは1回6ページ）。投稿はしません。
- Google Apps Script「POS用ブロックアラート」が毎日 9時台・14時台にこのファイルを読みます。Googleカレンダー「POS用」の予定の時間に予約が取れる状態の枠があれば、メールで知らせます。
- カレンダーの予定はこのリポジトリには入りません（照らし合わせは Google 側だけで行います）。
- すぐに更新したいとき: Actions →「POS用ブロックアラート用の空き状況データ」→「Run workflow」。
