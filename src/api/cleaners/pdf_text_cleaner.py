# src/api/cleaners/pdf_text_cleaner.py

"""PDFテキスト整形モジュール"""

import re
import unicodedata

from ..schemas.extract_schema import PDF_MODE
from .patent_cleaner import clean_patent_text

PATENT_PATTERN = r"【[^】]*請求項\d*[^】]*】"


def clean_pdf_text(text: str, pdf_mode: PDF_MODE) -> tuple[str, bool]:
    """抽出されたテキストを、LLMやフロントエンドが解釈しやすい形に整形する

    Args:
        text (str): 抽出された生のテキスト
        pdf_mode (PDF_MODE): PDF抽出モード

    Returns:
        tuple[str, bool]: 整形されたテキスト, 特許公報判定フラグ

    """
    # テキストの正規化 (文書の種類に関わらず共通)
    text = _normalize_pdf_text(text)
    # 特許公報かどうかの判定
    is_patent = False
    if re.search(PATENT_PATTERN, text):
        # 特許公報だった場合の整形処理
        is_patent = True
        text = clean_patent_text(text=text, pdf_mode=pdf_mode)
    # 3つ以上の空行を2つにまとめる - 改行数の調整
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip(), is_patent


def _normalize_pdf_text(text: str) -> str:
    """抽出されたテキストを正規化する"""
    # 1. 文字列正規化
    text = unicodedata.normalize("NFKC", text)
    # 2. すべての改行コードを「\n」に統一する
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text
