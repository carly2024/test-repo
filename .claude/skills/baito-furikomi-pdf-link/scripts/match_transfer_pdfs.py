#!/usr/bin/env python3
"""総合振込の内容確認PDFと、シートの「口座名義(J)+金額(K)」を照合する。

使い方:
  python3 -I match_transfer_pdfs.py pdfs.json rows.json > result.json

pdfs.json : [{"path": "/絶対パス/xxx.pdf", "url": "https://drive.google.com/file/d/ID/view", "title": "ファイル名"}, ...]
rows.json : {"タブ名": [[行番号, "口座名義(J)", "金額(K)"], ...], ...}
            金額は "80,600" のようなカンマ付き文字列でも数値でもよい。行番号はシート上の行(1始まり)。

出力(JSON):
  updates   : [{"tab","row","L"(PDFのURL),"M"("p01 row03")}]   一意に合ったものだけ
  unmatched : [{"tab","row","name","amount"}]                  どのPDFにも合わなかったもの
  ambiguous : [{"tab","row","name","amount","candidates":[...]}] 複数に合ったもの(自動では書かない)
  date_mismatch : [{"tab","row","name","amount","file","pdf_date"}]  名前と金額は合うが、PDFの振込指定日が
                  タブの日付(タブ名の「M月D日」)と違うもの。偶然の一致の可能性があるので自動では書かない。

ページ・行の数え方: ページ番号は帳票の「n / N ページ」のn。行は、そのページ内の
明細(受取人)の上から何番目か(1始まり)。表示は p01 row03 の形式。
"""
import json, re, sys, unicodedata
import pypdf

AMT = re.compile(r"^顧客２：－\s*([\d,]+)\s+0\s+([\d,]+)\s+(\d{3})(\d{7})$")


_SMALL = str.maketrans("ャュョッァィゥェォヲ", "ヤユヨツアイウエオオ")


def norm(s):
    """NFKC・空白除去に加え、小さいかな(ャュョッァィゥェォ)を大きいかなに、ヲをオにそろえる。
    銀行の半角カナ表記は小さい文字を大きい文字で書く(例: ﾋﾖｳﾄﾞｳ)ので、そろえないと合わない。"""
    s = unicodedata.normalize("NFKC", str(s))
    return re.sub(r"\s+", "", s).translate(_SMALL)


def num(s):
    return int(re.sub(r"[^\d]", "", str(s)) or 0)


DATE = re.compile(r"振込指定日[^\d]*(\d{4})年(\d{1,2})月(\d{1,2})日")
TABDATE = re.compile(r"(\d{1,2})月(\d{1,2})日")


def parse_pdf(path):
    """返り値: [{"page","row","reg","recipient","amount","date"}]  date は振込指定日 (月, 日)"""
    out = []
    reader = pypdf.PdfReader(path)
    first = (reader.pages[0].extract_text() or "").replace("\n", " ")
    dm = DATE.search(first)
    pdf_date = (int(dm.group(2)), int(dm.group(3))) if dm else None
    for pno, page in enumerate(reader.pages, 1):
        lines = [l.strip() for l in (page.extract_text() or "").splitlines() if l.strip()]
        row = 0
        for i, l in enumerate(lines):
            m = AMT.match(l)
            if not m or i < 5:
                continue
            row += 1
            # 明細1件 = 登録名 / 受取人名 / 金融機関 / 支店 / 「普通 顧客１：－」 / 金額行
            out.append({"page": pno, "row": row, "reg": lines[i - 5], "recipient": lines[i - 4],
                        "amount": num(m.group(2)), "date": pdf_date})
    return out


def main(pdfs_path, rows_path):
    pdfs = json.load(open(pdfs_path, encoding="utf-8"))
    rows = json.load(open(rows_path, encoding="utf-8"))
    entries = []
    for p in pdfs:
        for e in parse_pdf(p["path"]):
            e.update(url=p["url"], title=p["title"])
            entries.append(e)
    res = {"updates": [], "unmatched": [], "ambiguous": [], "date_mismatch": [],
           "pdf_entry_counts": {p["title"]: sum(1 for e in entries if e["title"] == p["title"]) for p in pdfs}}
    for tab, items in rows.items():
        for row, name, amount in items:
            n, a = norm(name), num(amount)
            if not n or a == 0:
                continue
            tm = TABDATE.search(tab)
            tab_date = (int(tm.group(1)), int(tm.group(2))) if tm else None
            hits = [e for e in entries if e["amount"] == a and n in (norm(e["reg"]), norm(e["recipient"]))]
            base = {"tab": tab, "row": row, "name": name, "amount": a}
            same = [e for e in hits if not (tab_date and e["date"] and tab_date != e["date"])]
            if hits and not same:
                for e in hits:
                    res["date_mismatch"].append({**base, "file": e["title"], "pdf_date": e["date"]})
                continue
            hits = same
            if len(hits) == 1:
                e = hits[0]
                res["updates"].append({"tab": tab, "row": row, "L": e["url"],
                                       "M": f"p{e['page']:02d} row{e['row']:02d}", "file": e["title"]})
            elif not hits:
                res["unmatched"].append(base)
            else:
                res["ambiguous"].append({**base, "candidates": [f"{e['title']} p{e['page']:02d} row{e['row']:02d}" for e in hits]})
    json.dump(res, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
