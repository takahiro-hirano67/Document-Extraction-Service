# src/api/extractors/pdf_extractor.py

"""PDFファイル(.pdf)からテキストを抽出するモジュール

実行モードに応じてDoclingかPypdfium2を利用します。

インメモリでのストリーム処理を行います。
"""

import io

import pypdfium2 as pdfium
from docling_core.types.io import DocumentStream

from src.core.model_state import model_state

from ..cleaners.pdf_text_cleaner import clean_pdf_text

# ==========================================
# Docling モード
# ==========================================


def extract_from_pdf_with_docling(file_stream: io.BytesIO) -> tuple[str, bool]:
    """アップロードされたファイルからDoclingを用いてMarkdownを抽出する

    Args:
        file_stream(io.BytesIO): PDF ファイルの BytesIO ストリーム

    Returns:
        tuple[str, bool]: 抽出・構造化されたMarkdownテキスト, 特許公報判定フラグ

    Raises:
        RuntimeError: Doclingのコンバーターが初期化されていない場合

    """
    if model_state.converter is None:
        raise RuntimeError("Docling converter is not initialized.")

    # --- 1. DoclingのDocumentStreamオブジェクトを生成 ---
    doc_stream = DocumentStream(name="input.pdf", stream=file_stream)

    # --- 2. Doclingによる抽出処理 ---
    conversion_result = model_state.converter.convert(doc_stream)

    # --- 3. Markdown形式での出力 ---
    markdown_text = conversion_result.document.export_to_markdown()

    # --- 4. Markdown出力の整形 ---
    markdown_text, is_patent = clean_pdf_text(markdown_text, pdf_mode="docling")

    return markdown_text.strip(), is_patent


# ==========================================
# Standard モード
# ==========================================


def extract_from_pdf_standard(file_stream: io.BytesIO) -> tuple[str, bool]:
    """アップロードされたファイルからDoclingを用いてMarkdownを抽出する

    Args:
        file_stream(io.BytesIO): PDF ファイルの BytesIO ストリーム

    Returns:
        tuple[str, bool]: 抽出されたテキスト, 特許公報判定フラグ

    """
    # --- 1. 抽出処理 ---
    extracted_text = _execute_extract_text(file_stream)
    # --- 2. テキストの整形 ---
    text, is_patent = clean_pdf_text(extracted_text, pdf_mode="standard")
    return text, is_patent


def _execute_extract_text(file_stream: io.BytesIO) -> str:
    """BytesIO の PDF ストリームからテキストを抽出する内部関数"""
    # ストリーム位置を先頭へ
    file_stream.seek(0)

    # バイト列として読み込み
    pdf_bytes = file_stream.read()

    # PDF読み込み
    pdf = pdfium.PdfDocument(pdf_bytes)

    all_text = []

    for page_index in range(len(pdf)):
        page = pdf[page_index]

        # テキストページ取得
        textpage = page.get_textpage()

        # テキスト抽出
        text = textpage.get_text_range()

        all_text.append(text)

        # リソース解放
        textpage.close()
        page.close()

    pdf.close()

    return "".join(all_text)
