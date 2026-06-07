# SNS Auto Uploader

YouTube Shorts と Instagram Reels へ同じ動画を投稿する個人用CLIツールの雛形です。

## ディレクトリ構成

```text
sns_auto_uploader/
  input/
    video.mp4
    meta.json
  output/
    result.json
  src/
    main.py
    youtube_uploader.py
    instagram_uploader.py
    config.py
    models.py
  .env
  requirements.txt
  README.md
```

## セットアップ

Python 3.12 以上を想定しています。

このリポジトリ直下に `.venv` がある場合は、先にリポジトリ直下へ移動して有効化します。

```bash
cd ..
source .venv/bin/activate
cd sns_auto_uploader
pip install -r requirements.txt
```

`sns_auto_uploader` ディレクトリ内に新しく仮想環境を作る場合:

```bash
cd sns_auto_uploader
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`.env` に認証情報を設定します。

```env
YOUTUBE_CLIENT_SECRETS_FILE=client_secrets.json
YOUTUBE_TOKEN_FILE=token.json
INSTAGRAM_ACCESS_TOKEN=your_instagram_graph_api_access_token
INSTAGRAM_USER_ID=your_instagram_business_or_creator_user_id
INSTAGRAM_VIDEO_URL=https://example.com/video.mp4
INSTAGRAM_GRAPH_API_VERSION=v25.0
```

YouTube は Google Cloud Console で YouTube Data API v3 を有効化し、OAuth クライアントのJSONを `client_secrets.json` として配置してください。初回実行時にブラウザで認証し、`token.json` が保存されます。

Instagram Reels は Instagram Graph API の仕様上、ローカル動画ファイルを直接アップロードできません。`input/video.mp4` と同じ動画を公開HTTPS URLへ配置し、そのURLを `INSTAGRAM_VIDEO_URL` に設定してください。

## 入力ファイル

`input/video.mp4` を配置します。

`input/meta.json` を作成します。雛形は `input/meta.example.json` です。

```json
{
  "title": "Sample short video title",
  "description": "Sample description for YouTube and Instagram.",
  "hashtags": ["#shorts", "#reels", "#sample"],
  "privacy": "private",
  "publish_youtube": true,
  "publish_instagram": false
}
```

`privacy` は YouTube 用で、`private`, `public`, `unlisted` のいずれかを指定します。

## 実行

```bash
python src/main.py
```

詳細ログを出したい場合:

```bash
python src/main.py --verbose
```

投稿結果は `output/result.json` に保存されます。入力チェックやAPIエラーが起きた場合も、エラー内容を同じファイルへ保存します。

## 実装メモ

- `src/main.py`: 入力検証、`.env` 読み込み、投稿分岐、結果保存を担当します。
- `src/youtube_uploader.py`: YouTube Data API のOAuth認証と動画アップロードを担当します。
- `src/instagram_uploader.py`: Instagram Graph API の media container 作成、status確認、media_publish を担当します。
- `src/models.py`: `meta.json` のバリデーションを担当します。

まずは雛形として実API呼び出しを関数化しています。認証情報と動画URLを設定すれば、実際のAPIへリクエストする構成です。

## GitHub Pages で Privacy Policy を公開する

Meta for Developers の `Privacy Policy URL` には、GitHub Pages で公開した `docs/privacy.html` のURLを設定します。

公開前に `docs/privacy.html` の `your-email@example.com` を自分の連絡先メールアドレスへ変更してください。

GitHub Pages の公開元は以下を選びます。

```text
Branch: main
Folder: /docs
```

公開後のURL例:

```text
https://<github-user-name>.github.io/<repository-name>/privacy.html
```
