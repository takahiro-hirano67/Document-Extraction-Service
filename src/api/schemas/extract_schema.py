# src/api/schemas/extract_schema.py

"""テキスト抽出APIで使用するスキーマ定義

アップロードされたファイルからの抽出結果を定義します。
"""

from typing import Literal

from pydantic import BaseModel, Field

# 定数
type PDF_MODE = Literal["standard", "docling"]


# ==========================================
# レスポンスの型
# ==========================================


class ExtractTextResponse(BaseModel):
    """テキスト抽出APIのレスポンス"""

    status: str = Field("success", description="ステータス", examples=["success"])
    filename: str = Field(..., description="アップロードされたファイル名", examples=["document.pdf"])
    file_type: str = Field(..., description="判定されたファイル形式", examples=["pdf"])
    is_patent: bool = Field(default=False, description="特許公報PDFとして判定されたか")
    extracted_text: str = Field(..., description="抽出されたテキスト全文")
