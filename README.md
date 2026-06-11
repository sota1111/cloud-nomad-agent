# Cloud Nomad Agent

アプリ要件から GCP / AWS / Azure / Cloudflare を比較し、推奨クラウドを提示するMVPアプリ。

## Features

- アプリ種別・利用規模を入力してクラウド候補を比較
- ルールベースの選定ロジック（料金API不要）
- サンプル4件でデモ可能
- 認証情報なしでローカル起動可能

## Quick Start

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000

## Sample Apps

| App | 期待推奨 |
|-----|---------|
| kindle-sale-monitor | GCP |
| shrine-stair-trainer | Cloudflare |
| toddler-nas-photo-indexer | AWS |
| toddler-private-rag | Azure |

## Secret Management

本番デプロイ時は以下の方法でシークレットを管理してください：
- GCP: Secret Manager
- AWS: Secrets Manager / Parameter Store
- Azure: Azure Key Vault
- Cloudflare: Cloudflare Workers Secrets

`.env` ファイルはコードにコミットしないこと（.gitignore 設定済み）。

## Tech Stack

- FastAPI + Jinja2
- SQLAlchemy + SQLite
- Rule-based cloud selector (no external APIs)
