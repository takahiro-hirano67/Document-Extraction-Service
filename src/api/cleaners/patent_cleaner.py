# src/api/cleaners/patent_cleaner.py

"""特許公報テキストの整形モジュール"""

import re

from ..schemas.extract_schema import PDF_MODE


def clean_patent_text(text: str, pdf_mode: PDF_MODE) -> str:
    """抽出されたPDFの特許公報テキストを、LLMやフロントエンドが解釈しやすい形に整形する

    Args:
        text (str): 特許公報テキスト
        pdf_mode (PDF_MODE): PDF抽出モード

    Returns:
        str: 整形されたテキスト

    """
    if pdf_mode == "docling":
        text = _patent_hedding_line_cleaner(text)  # 行頭文字調整
    text = _patent_initial_layout_cleaner(text)  # 特許公報PDF特有のレイアウト整形
    text = _patent_second_layout_cleaner(text)  # PDF抽出特有のレイアウト整形
    text = _patent_hedding_line_adjaster(text)  # 【見出し】を起点とした改行調整
    return text


def _patent_initial_layout_cleaner(text: str) -> str:
    """特許公報PDF特有のレイアウトを除去する"""
    # --- 特許公報PDF特有のレイアウトを除去 ---
    text = re.sub(r"フロントページの続き.*", "", text, flags=re.DOTALL)  # 該当テキスト以降を全て除去
    # 文書ヘッダー除去パターン定義
    header_line_pattern = r"JP[\s\xa0]+\d+[\s\xa0]+[A-Z]\d*[\s\xa0]+\d{4}\.\d{1,2}\.\d{1,2}"
    header_hyphen_pattern = r"JP[\s\xa0]+\d+-\d+[\s\xa0]+[A-Z]\d*[\s\xa0]+\d{4}\.\d{1,2}\.\d{1,2}"
    # 1. 行頭から始まる「数字 + (カッコ数字) + JP」のヘッダー行を除去
    text = re.sub(r"(?m)^\d+(?:\(\d+\))?[\s\xa0]+JP.*$", "", text)
    # 2. 既存の行番号やカッコの除去
    text = re.sub(r"(?m)^\d+\s*$", "", text, flags=re.MULTILINE)  # 行番号除去 例)10\n20\n30\n40\n50
    text = re.sub(r"\(\d+\)", "", text)  # (50)のような表記を除去
    # 3. 残った通常のヘッダー（行の途中にあるものなど）を綺麗に除去
    text = re.sub(header_line_pattern, "", text)  # ヘッダーの文書番号を除去
    text = re.sub(header_hyphen_pattern, "", text)  # ヘッダーの文書番号を除去
    # --- Doclingによる抽出特有のテキストを除去 ---
    text = re.sub(r"̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶̶", "", text)  # 区切り線を除去
    text = re.sub(r"```", "", text)  # コードブロックを除去
    text = re.sub(r"<!-- image -->", "", text)  # 画像の位置表示を除去
    # --- Pypdfium2による抽出固有のテキストを除去 ---
    text = re.sub(r"—{10,}.*", "", text)  # 区切り線を除去
    return text


def _patent_second_layout_cleaner(text: str) -> str:
    r"""PDF抽出特有の文字列の配置を調整する

    正規表現パターンメモ:
        [^\x00-\x7f]  -> 「非ASCII文字（全角文字など）」

    """
    # --- 1. 事前整形 ---
    # 1-1. 行頭の半角スペース（1つ以上連続）を削除
    text = re.sub(r"(?m)^ +", "", text)
    # --- 2. 英単語に対する処理 ---
    # 2-1. 単語の「途中」での改行は、完全に結合する (Sy`\n`stem -> System) -> ※次が小文字 [a-z] で始まっている場合
    text = re.sub(r"([a-zA-Z]) *\n *([a-z])", r"\1\2", text)
    # 2-2. 単語間の「境界（スペース）」での改行は、半角スペースを挟んで結合する (Real`\n`Time -> Real Time) -> ※次が大文字 [A-Z] で始まっている場合
    text = re.sub(r"([a-zA-Z]) *\n *([A-Z])", r"\1 \2", text)
    # --- 3. 文字間の不自然なスペースに対する処理 ---
    # 3-1. 全角 — 全角 に挟まれたスペースを除去
    text = re.sub(r"(?<=[^\x00-\x7F]) +(?=[^\x00-\x7F])", "", text)
    # 3-2. 半角 — 全角 に挟まれたスペースを除去
    text = re.sub(r"(?<=[\x00-\x7F]) +(?=[^\x00-\x7F])", "", text)
    # 3-3. 全角 — 半角 に挟まれたスペースを除去
    text = re.sub(r"(?<=[^\x00-\x7F]) +(?=[\x00-\x7F])", "", text)
    # 3-4. 半角大文字 — 半角大文字 に挟まれたスペースを除去
    text = re.sub(r"(?<=[A-Z]) +(?=[A-Z])", "", text)
    # --- 4. 改行調整 ---
    # 4-1. 句読点「、。」以外での改行を結合
    text = re.sub(r"([^、。\n]) *\n", r"\1", text)
    # 4-2. 「。」の直後が、半角または全角の閉じカッコではない場合のみ改行を挿入
    text = re.sub(r"。(?![)）])", "。\n", text)
    # 4-3. 改行（\n）が2つ以上連続している箇所を1つの改行に置換する
    text = re.sub(r"\n{2,}", "\n", text)
    return text


def _patent_hedding_line_adjaster(text: str) -> str:
    """【見出し】に対して改行を加えて調整する"""
    text = re.sub(r"【", "\n\n【", text)  # 【見出し】の前に改行を挿入
    text = re.sub(r"】", "】\n\n", text, flags=re.MULTILINE)  # 【見出し】の後に改行を挿入
    text = re.sub(r"\n{3,}", "\n\n", text)  # 3つ以上の空行を2つにまとめる (改行数の調整)
    return text


def _patent_hedding_line_cleaner(text: str) -> str:
    """Doclingの抽出時に付与された不要な行頭文字を除去"""
    cleaned_lines = []
    for line in text.splitlines():
        # 行のどこかに見出し括弧がある場合
        if "【" in line and "】" in line:
            line = line.lstrip(" \t#-")
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)
