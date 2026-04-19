# セットアップ手順書（ビギナー向け）

> 対象: nova_history ライブラリをこれから初めて動かす人
> 環境: Windows + Anaconda（Mac/Linux でもほぼ同じ）
> 所要時間: 合計 1〜1.5 時間

このライブラリを動かすためには、AWS 側の準備と、ローカル側の準備が必要です。1日 1〜2 ステップずつ進めれば OK です。

---

## チェックリスト（全体像）

- [ ] ステップ1: IAM ユーザーに Bedrock と S3 の権限を付ける
- [ ] ステップ2: アクセスキーを作成する
- [ ] ステップ3: AWS CLI をインストールする
- [ ] ステップ4: `aws configure` でアクセスキーを登録する
- [ ] ステップ5: S3 バケットを作る（会話履歴保存用）
- [ ] ステップ6: Bedrock で Nova のモデルアクセスを確認する
- [ ] ステップ7: Python パッケージをインストールする
- [ ] ステップ8: `.env` を作ってバケット名を書く
- [ ] ステップ9: Jupyter で動作確認

---

## 用語チートシート

| 用語 | 意味 |
|---|---|
| **IAM** | AWS のユーザー・権限管理の仕組み |
| **アクセスキー** | IAM ユーザーがプログラムから AWS を操作するための鍵（2つ1組） |
| **boto3** | Python から AWS を操作するためのライブラリ |
| **Bedrock** | AWS の生成 AI サービス。Nova もここから使う |
| **Nova** | Amazon が自社開発した生成 AI モデル（Micro/Lite/Pro） |
| **S3** | AWS のファイル保存サービス。バケット（箱）に入れる |

---

## ステップ1: IAM ユーザーに権限を追加する（所要 10分）

既存の IAM ユーザー（例：`obinata-admin`）に `AdministratorAccess` が付いていれば、このステップはスキップして OK です。

専用の最小権限ユーザーを作りたい場合は：

1. AWS マネジメントコンソールで「**IAM**」を開く
2. 左メニュー「**ユーザー**」 → 「**ユーザーを作成**」
3. ユーザー名: `nova-chat-app`（など分かりやすい名前）
4. 「ポリシーを直接アタッチする」で次の2つを付ける:
   - `AmazonBedrockFullAccess`
   - `AmazonS3FullAccess`（学習用。本番はバケット限定にする）
5. 「ユーザーを作成」をクリック

> 💡 **なぜ権限を分けるか**: 万が一アクセスキーが漏れても被害を最小化するためです。

---

## ステップ2: アクセスキーを作成する（所要 5分・超重要）

1. IAM → ユーザー一覧から、さきほど選んだユーザーをクリック
2. 「**セキュリティ認証情報**」タブ → 「**アクセスキーを作成**」
3. ユースケース: 「**ローカルコード**」を選択
4. チェックボックスを確認して「次へ」
5. 説明タグ（任意）: `nova-chat-dev`
6. 「アクセスキーを作成」

### ⚠️ 表示されたキーは必ずこの場で控える

| 項目 | 例 |
|---|---|
| アクセスキー ID | `AKIAIOSFODNN7EXAMPLE` |
| シークレットアクセスキー | `wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY` |

> **シークレットキーは二度と表示されません！** この画面を閉じる前に、安全な場所（パスワード管理アプリ）に保存してください。
>
> **絶対にやってはいけないこと**:
> - GitHub に push する
> - Slack / メール / チャットで共有する
> - スクリーンショットを SNS に上げる

---

## ステップ3: AWS CLI をインストールする（所要 10分）

### Windows の場合

1. 公式インストーラをダウンロード: <https://awscli.amazonaws.com/AWSCLIV2.msi>
2. ダブルクリックでインストール（既定設定で OK）
3. インストール後、**Anaconda Prompt** を**開き直して**（重要）、以下を実行:

```
aws --version
```

→ `aws-cli/2.xx.x` のように表示されれば成功。

### Mac の場合

```bash
brew install awscli
aws --version
```

---

## ステップ4: aws configure で認証情報を登録（所要 5分）

Anaconda Prompt で以下を実行:

```
aws configure
```

対話形式で4つ聞かれるので、ステップ2で作ったキーを使って入力:

```
AWS Access Key ID [None]: AKIAIOSFODNN7EXAMPLE
AWS Secret Access Key [None]: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
Default region name [None]: ap-northeast-1
Default output format [None]: json
```

### 動作確認

```
aws sts get-caller-identity
```

自分の IAM ユーザー情報が返ってくれば成功です。

> 💡 認証情報は `C:\Users\<あなた>\.aws\credentials` に保存されます。このファイル自体も秘密情報なので、共有フォルダに置かないよう注意。

---

## ステップ5: S3 バケットを作成する（所要 10分）

会話履歴を保存する箱を作ります。

1. AWS コンソールで「**S3**」を開く → 「**バケットを作成**」
2. 設定:

| 項目 | 値 |
|---|---|
| バケット名 | `obinata-nova-logs-2026` など **世界で唯一** の名前 |
| リージョン | 東京（ap-northeast-1） |
| オブジェクト所有者 | ACL 無効（推奨） |
| **パブリックアクセスをすべてブロック** | **オン（絶対）** |
| バージョニング | 無効（コスト削減のため） |
| 暗号化 | デフォルトのまま（SSE-S3） |

3. 「バケットを作成」

> 💡 ポートフォリオ案件のバケットとは**別物**を作ってください（用途が違うため）。
>
> 💡 バケット名は後で `.env` に書く値になるので、メモっておいてください。

---

## ステップ6: Bedrock の Nova モデルアクセスを確認（所要 5分）

すでに「格安プラン」を登録済みとのことなので、確認だけ：

1. AWS コンソールで「**Bedrock**」を開く
2. リージョンが「**東京（ap-northeast-1）**」になっていることを確認
3. 左メニュー「**モデルアクセス**」
4. `Amazon Nova Micro`（または Lite / Pro）の状態が「**アクセスが付与されました**」になっていれば OK

> ⚠️ リージョンごとに個別に申請が必要です。東京リージョンで「申請中」のままだと API 呼び出しが失敗します。

---

## ステップ7: Python パッケージをインストール（所要 5分）

Anaconda Prompt でこのフォルダに移動してから:

```
cd <このリポジトリを置いたパス>\Budrocklesson_Nova
pip install -r requirements.txt
```

例）`cd C:\Users\<あなた>\projects\Budrocklesson_Nova`  
実際のパスは環境に合わせて変更してください。

---

## ステップ8: .env を作成する（所要 2分）

テンプレをコピーして編集します。

```
copy .env.example .env
```

`.env` をメモ帳などで開き、次の行を自分のバケット名に書き換え:

```
NOVA_BUCKET=obinata-nova-logs-2026
```

（`AWS_ACCESS_KEY_ID` などは `aws configure` 済みなら書かなくて OK）

---

## ステップ9: Jupyter で動作確認（所要 10分）

```
jupyter notebook
```

ブラウザで Jupyter が開いたら `example_notebook.ipynb` を開き、セルを上から順に `Shift+Enter` で実行してください。

### 成功の目安

- ステップ2 のセルで Nova の返答が表示される
- ステップ5 のセルで `s3://...` という保存先 URI が表示される
- AWS コンソールで S3 バケットを見ると、`conversations/session_...json` が増えている

---

## トラブルシューティング

| 症状 | 原因 / 対処 |
|---|---|
| `NoCredentialsError` | `aws configure` が済んでいない。ステップ4 をやり直す |
| `AccessDeniedException` on Bedrock | IAM 権限 or モデルアクセスが未承認。ステップ1, 6 を確認 |
| `NoSuchBucket` | `.env` のバケット名のタイポ。S3 コンソールで正式名を確認 |
| `The security token included in the request is invalid` | アクセスキーの入力ミス、または無効化済み。再作成する |
| Jupyter で `ModuleNotFoundError: boto3` | `pip install -r requirements.txt` が済んでいない |
| Jupyter で日本語が文字化け | ファイル保存時のエンコーディングを UTF-8 に |

---

## 運用上の注意（過去の失敗から）

- 使わなくなったアクセスキーは **必ず無効化→削除**（IAM → 認証情報で操作）
- 月次で Billing Dashboard を確認、想定外の料金が出ていないか見る
- Budgets の通知が来たら即座に原因を確認
- `.env` / `.aws/credentials` は **絶対にクラウド同期・GitHub に上げない**

---

## 次のステップ（ライブラリが動いたら）

1. **GitHub に公開** （`.gitignore` 済みなのでキーは漏れません）
2. **README にスクリーンショットを追加** （ポートフォリオ映えする）
3. **Nova Lite / Pro で比較実験** （モデル ID を切り替えるだけ）
4. **System Prompt を活用** して用途別チャット（勉強用 / 翻訳用 など）

お疲れさまでした！ 🎉
