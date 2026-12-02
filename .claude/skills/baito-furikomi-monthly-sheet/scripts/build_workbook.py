#!/usr/bin/env python3
"""月次「現場別 + アルバイト口座」ブックを作る。

使い方:
  python3 -I build_workbook.py OUT.xlsx 太陽光1.xlsx メンテ1.xlsx [太陽光2.xlsx メンテ2.xlsx ...]

- 引数は「出力先」のあと、(太陽光, メンテナンス) の組を日付の早い順に並べる。
- 各元ファイルの「現場別」を含む名前のタブを、書式ごとコピーする。
- 同じファイルの、もう一方のタブ(アルバイト名・振込口座・口座名義・金額)を H列以降に貼る。
- 表示を読みやすくする(折り返し・列幅・行の高さ48px)。金額列にカンマを付ける。
- 元ファイルは読み取り専用で開くだけで、変更しない。
"""
import sys, copy
import openpyxl
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter

PASTE_COL = 8            # H列
ROW_HEIGHT_PT = 36       # 48px
WIDTHS_SUN = [110, 70, 100, 100, 80]     # A-E (太陽光は5列)。L〜O列まで画面に収まるよう狭めてある
WIDTHS_MNT = [110, 110, 100, 100]        # A-D (メンテナンスは4列)
WIDTHS_PASTE = {"F": 30, "G": 30, "H": 150, "I": 280, "J": 160, "K": 130}
COMMA = "#,##0"


def last(ws, fn):
    return max(fn(c) for row in ws.iter_rows() for c in row if c.value is not None)


def copy_cell(s, d):
    d.value = s.value
    if s.has_style:
        d.font = copy.copy(s.font)
        d.fill = copy.copy(s.fill)
        d.border = copy.copy(s.border)
        d.number_format = s.number_format
        d.alignment = Alignment(horizontal=s.alignment.horizontal, vertical="center", wrap_text=True)
    else:
        d.alignment = Alignment(vertical="center", wrap_text=True)


def build(out_path, files):
    out = openpyxl.Workbook()
    out.remove(out.active)
    for i, path in enumerate(files):
        kind_is_sun = (i % 2 == 0)
        wb = openpyxl.load_workbook(path)           # 元ファイルは変更しない
        site = [n for n in wb.sheetnames if "現場別" in n]
        acct = [n for n in wb.sheetnames if "現場別" not in n]
        if len(site) != 1 or len(acct) != 1:
            raise SystemExit(f"{path}: タブ構成が想定と違います {wb.sheetnames}")
        s, a = wb[site[0]], wb[acct[0]]
        ws = out.create_sheet(s.title[:31])
        sr, sc = last(s, lambda c: c.row), last(s, lambda c: c.column)
        ar, ac = last(a, lambda c: c.row), last(a, lambda c: c.column)
        for r in range(1, sr + 1):
            for c in range(1, sc + 1):
                copy_cell(s.cell(r, c), ws.cell(r, c))
        for r in range(1, ar + 1):
            for c in range(1, ac + 1):
                copy_cell(a.cell(r, c), ws.cell(r, PASTE_COL - 1 + c))
        widths = WIDTHS_SUN if kind_is_sun else WIDTHS_MNT
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(j)].width = w / 7
        for col, w in WIDTHS_PASTE.items():
            ws.column_dimensions[col].width = w / 7
        for r in range(1, max(sr, ar) + 1):
            ws.row_dimensions[r].height = ROW_HEIGHT_PT
        # 支払金額にカンマ: 現場別のD列、貼り付けた表のK列(見出し行は除く)
        for r in range(2, sr + 1):
            ws.cell(r, 4).number_format = COMMA
        for r in range(2, ar + 1):
            ws.cell(r, 11).number_format = COMMA
        print(f"{ws.title}: 現場別 {sr}行x{sc}列 / 貼付 {ar}行x{ac}列")
    out.save(out_path)


if __name__ == "__main__":
    if len(sys.argv) < 4 or (len(sys.argv) - 2) % 2:
        raise SystemExit(__doc__)
    build(sys.argv[1], sys.argv[2:])
