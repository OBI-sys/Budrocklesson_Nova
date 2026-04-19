"""
nova_history.py
----------------
AWS Bedrock Amazon Nova と会話して、その履歴を S3 に保存・読み込みできる
シンプルなライブラリ。

使い方の最小例:

    from nova_history import NovaChat

    chat = NovaChat(bucket_name="your-bucket-name")
    chat.start_session()
    print(chat.say("こんにちは、Nova!"))
    print(chat.say("今日のおすすめの本は?"))
    chat.save()  # S3 に保存
    print("保存したセッションID:", chat.session_id)

作者: 小日向秀樹
目的: AWS Bedrock 学習 & ポートフォリオ
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from typing import Optional

import boto3
from botocore.exceptions import ClientError


# ----- 既定値（必要に応じて引数で上書き可能） -----

DEFAULT_REGION = "ap-northeast-1"                 # 東京リージョン
DEFAULT_MODEL_ID = "apac.amazon.nova-micro-v1:0"  # APAC クロスリージョン推論プロファイル (Nova Micro / 格安)
DEFAULT_PREFIX = "conversations/"                 # S3 上の保存先フォルダ

# 参考: ap-northeast-1 で使える Nova 系プロファイル
#   apac.amazon.nova-micro-v1:0   ... 格安・軽量テキスト
#   apac.amazon.nova-lite-v1:0    ... 中性能
#   apac.amazon.nova-pro-v1:0     ... 高性能
#   global.amazon.nova-2-lite-v1:0 ... 新世代 (Nova 2)
#   jp.amazon.nova-2-lite-v1:0     ... 日本特化の新世代 (Nova 2)


class NovaChat:
    """Nova との会話 & S3 への履歴保存を担当するクラス。"""

    def __init__(
        self,
        bucket_name: str,
        model_id: str = DEFAULT_MODEL_ID,
        region: str = DEFAULT_REGION,
        prefix: str = DEFAULT_PREFIX,
        system_prompt: Optional[str] = None,
    ) -> None:
        """
        Parameters
        ----------
        bucket_name : 会話履歴を保存する S3 バケット名
        model_id    : 使用する Bedrock のモデル ID（既定: Nova Micro）
        region      : AWS リージョン（既定: 東京）
        prefix      : S3 のキー（パス）の頭に付ける接頭辞
        system_prompt : Nova に与える役割設定（省略可）
        """
        self.bucket_name = bucket_name
        self.model_id = model_id
        self.region = region
        self.prefix = prefix.rstrip("/") + "/"
        self.system_prompt = system_prompt

        # AWS クライアントの初期化
        # 認証情報は環境変数 or ~/.aws/credentials から自動取得される
        self.bedrock = boto3.client("bedrock-runtime", region_name=region)
        self.s3 = boto3.client("s3", region_name=region)

        # セッション情報
        self.session_id: Optional[str] = None
        self.messages: list[dict] = []  # [{"role": "user"/"assistant", "content": [{"text": "..."}]}]
        self.created_at: Optional[str] = None

    # ----------------------------------------------------------------------
    # 公開メソッド（この5つを覚えれば使える）
    # ----------------------------------------------------------------------

    def start_session(self, session_id: Optional[str] = None) -> str:
        """新しい会話セッションを開始する。

        session_id を省略すると「日時 + ランダム文字列」で自動生成する。
        戻り値: session_id
        """
        if session_id is None:
            now = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            session_id = f"session_{now}_{uuid.uuid4().hex[:8]}"

        self.session_id = session_id
        self.messages = []
        self.created_at = datetime.now(timezone.utc).isoformat()
        return session_id

    def say(self, user_message: str) -> str:
        """ユーザーとしてメッセージを送り、Nova の返答文字列を受け取る。

        セッションが未開始の場合は自動で開始する。
        """
        if self.session_id is None:
            self.start_session()

        # 今回のユーザー発言を履歴に追加
        self.messages.append(
            {"role": "user", "content": [{"text": user_message}]}
        )

        # Bedrock Converse API を呼び出し
        kwargs = {
            "modelId": self.model_id,
            "messages": self.messages,
        }
        if self.system_prompt:
            kwargs["system"] = [{"text": self.system_prompt}]

        response = self.bedrock.converse(**kwargs)

        # 返答を履歴に追加して、本文テキストを返す
        assistant_message = response["output"]["message"]
        self.messages.append(assistant_message)

        # content は配列なので、text のあるブロックを連結して返す
        return "".join(
            block.get("text", "") for block in assistant_message.get("content", [])
        )

    def save(self) -> str:
        """現在のセッションを S3 に JSON として保存する。

        戻り値: 保存先の S3 URI (例: s3://my-bucket/conversations/session_xxx.json)
        """
        if self.session_id is None:
            raise ValueError("セッションが未開始です。start_session() を呼んでください。")

        payload = {
            "session_id": self.session_id,
            "model_id": self.model_id,
            "region": self.region,
            "system_prompt": self.system_prompt,
            "created_at": self.created_at,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "messages": self.messages,
        }

        key = f"{self.prefix}{self.session_id}.json"
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")

        try:
            self.s3.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=body,
                ContentType="application/json; charset=utf-8",
            )
        except ClientError as e:
            raise RuntimeError(f"S3 への保存に失敗しました: {e}") from e

        return f"s3://{self.bucket_name}/{key}"

    def load(self, session_id: str) -> dict:
        """S3 から過去のセッションを読み込み、現在のインスタンスに復元する。

        戻り値: 読み込んだ JSON の dict
        """
        key = f"{self.prefix}{session_id}.json"

        try:
            response = self.s3.get_object(Bucket=self.bucket_name, Key=key)
        except ClientError as e:
            raise RuntimeError(
                f"S3 からの読み込みに失敗しました (key={key}): {e}"
            ) from e

        data = json.loads(response["Body"].read().decode("utf-8"))

        # インスタンスの状態を復元
        self.session_id = data.get("session_id", session_id)
        self.messages = data.get("messages", [])
        self.created_at = data.get("created_at")
        self.model_id = data.get("model_id", self.model_id)
        self.system_prompt = data.get("system_prompt")

        return data

    def list_sessions(self, max_items: int = 100) -> list[dict]:
        """S3 に保存されているセッション一覧を返す（新しい順）。

        戻り値: [{"session_id": "...", "last_modified": "...", "size": 1234}, ...]
        """
        try:
            response = self.s3.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=self.prefix,
                MaxKeys=max_items,
            )
        except ClientError as e:
            raise RuntimeError(f"S3 の一覧取得に失敗しました: {e}") from e

        contents = response.get("Contents", [])
        items = []
        for obj in contents:
            key = obj["Key"]
            if not key.endswith(".json"):
                continue
            session_id = key[len(self.prefix):-len(".json")]
            items.append(
                {
                    "session_id": session_id,
                    "last_modified": obj["LastModified"].isoformat(),
                    "size": obj["Size"],
                }
            )
        # 新しい順に並べ替え
        items.sort(key=lambda x: x["last_modified"], reverse=True)
        return items

    # ----------------------------------------------------------------------
    # 便利メソッド（必須ではない）
    # ----------------------------------------------------------------------

    def print_history(self) -> None:
        """現在の会話履歴を人間が読みやすい形で標準出力に表示する。"""
        if not self.messages:
            print("(履歴はまだありません)")
            return

        for i, msg in enumerate(self.messages, start=1):
            role = msg.get("role", "?")
            text = "".join(
                block.get("text", "") for block in msg.get("content", [])
            )
            mark = "👤 あなた" if role == "user" else "🤖 Nova  "
            print(f"[{i}] {mark}: {text}")

    def reset(self) -> None:
        """現在のセッション情報をクリアする（S3 のデータには影響しない）。"""
        self.session_id = None
        self.messages = []
        self.created_at = None


# ----------------------------------------------------------------------
# モジュール単独実行時のスモークテスト
# ----------------------------------------------------------------------

if __name__ == "__main__":
    """
    直接 `python nova_history.py` と実行するとミニテストが走る。
    環境変数 NOVA_BUCKET にバケット名を入れておくこと。
    """
    bucket = os.getenv("NOVA_BUCKET")
    if not bucket:
        raise SystemExit(
            "環境変数 NOVA_BUCKET を設定してから実行してください。\n"
            "例) set NOVA_BUCKET=obinata-nova-logs-2026  (Windows)\n"
            "    export NOVA_BUCKET=obinata-nova-logs-2026  (Mac/Linux)"
        )

    chat = NovaChat(bucket_name=bucket)
    chat.start_session()
    print("セッションID:", chat.session_id)

    reply = chat.say("こんにちは! あなたはどんなモデル?")
    print("Nova:", reply)

    uri = chat.save()
    print("保存先:", uri)

    print("保存済み一覧:")
    for s in chat.list_sessions(max_items=5):
        print(" -", s)
