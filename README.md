# Nova 会話履歴ライブラリ (nova_history)

> AWS Bedrock の **Amazon Nova** と会話して、その履歴を **Amazon S3** に自動で保存・読み込みできる、シンプルな Python ライブラリ。

---

## このライブラリで何ができるか

- Amazon Nova（Micro / Lite / Pro）と Python から対話できる
- 会話履歴を JSON 形式で S3 に保存できる
- 過去のセッションを ID 指定で読み戻して、続きから会話できる
- 保存済みセッションの一覧を取得できる
- System Prompt（役割設定）に対応

ビギナーでも扱えるように、覚える関数は **5つだけ** に絞ってあります。

---

## 必要環境

- Python 3.10 以上（Anaconda で OK）
- AWS アカウント
- S3 バケット（会話履歴保存用）
- Bedrock で Amazon Nova モデルへのアクセスが有効になっていること
- IAM ユーザーのアクセスキー（`aws configure` で設定済み）

詳しい準備手順は [`SETUP.md`](./SETUP.md) を見てください。

---

## インストール

```bash
# 1. このフォルダに移動
cd Budrocklesson_Nova

# 2. 必要パッケージをインストール
pip install -r requirements.txt

# 3. 環境変数テンプレをコピーして編集
copy .env.example .env    # Windows
# cp .env.example .env    # Mac/Linux

# .env をメモ帳などで開いて NOVA_BUCKET をあなたのバケット名に書き換える
```

---

## 使い方（最小コード）

```python
from dotenv import load_dotenv
import os
from nova_history import NovaChat

load_dotenv()
chat = NovaChat(bucket_name=os.getenv("NOVA_BUCKET"))

# 会話
chat.start_session()
print(chat.say("こんにちは、Nova!"))
print(chat.say("Python の変数って何ですか?"))

# S3 に保存
print("保存先:", chat.save())
print("セッションID:", chat.session_id)
```

---

## 覚える API はこの5つだけ

| メソッド | 役割 |
|---|---|
| `start_session(session_id=None)` | 新しい会話セッションを開始（省略時は自動採番） |
| `say(user_message)` | Nova に発言し、返答を受け取る |
| `save()` | 現在のセッションを S3 に JSON として保存 |
| `load(session_id)` | S3 から過去のセッションを読み戻す |
| `list_sessions(max_items=100)` | 保存済みセッションの一覧を取得 |

補助メソッド: `print_history()` / `reset()`

---

## S3 に保存される JSON のフォーマット

```
s3://your-bucket/conversations/session_20260419_133000_abcd1234.json
```

中身の例:

```json
{
  "session_id": "session_20260419_133000_abcd1234",
  "model_id": "apac.amazon.nova-micro-v1:0",
  "region": "ap-northeast-1",
  "system_prompt": null,
  "created_at": "2026-04-19T13:30:00+00:00",
  "saved_at": "2026-04-19T13:35:12+00:00",
  "messages": [
    {"role": "user", "content": [{"text": "こんにちは"}]},
    {"role": "assistant", "content": [{"text": "こんにちは! ご用件はなんでしょう?"}]}
  ]
}
```

---

## フォルダ構成

```
Budrocklesson_Nova/
├── README.md               ... このファイル
├── SETUP.md                ... AWS 側の準備手順（ビギナー向け）
├── requirements.txt        ... 必要パッケージ
├── .env.example            ... 環境変数テンプレ
├── .gitignore              ... Git 除外設定
├── nova_history.py         ... ライブラリ本体
└── example_notebook.ipynb  ... Jupyter 使用例
```

---

## Jupyter で動かす

```bash
jupyter notebook
```

ブラウザで `example_notebook.ipynb` を開いて、上から順に実行するだけで動作確認できます。

---

## セキュリティの注意

- `.env` は **絶対に** GitHub にコミットしないでください（`.gitignore` で除外済み）
- AWS アクセスキーは最小権限（S3 と Bedrock のみ）の IAM ユーザーで運用してください
- S3 バケットは **パブリックアクセスをブロック** したまま使ってください

---

## 料金の目安（参考）

- **Bedrock Nova Micro**: 約 $0.000035 / 1K input tokens ≒ 1000 回会話しても数十円レベル
- **S3**: 1セッション約 2KB → 1万セッション保存しても月 数円
- 合計で **月数十円〜100円程度** で運用可能（Budgets で上限監視推奨）

---

## 作者

**小日向 秀樹** — AWS Bedrock 学習ポートフォリオの一環として開発。

- Windows + Anaconda + Jupyter 環境で動作確認
- ライセンス: [MIT](./LICENSE)（自由に利用・改変可）

---

## 関連ドキュメント

- [`SETUP.md`](./SETUP.md) — AWS 側の準備手順（IAM・S3・Bedrock）
- [`example_notebook.ipynb`](./example_notebook.ipynb) — ステップ別の使用例
