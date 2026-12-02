#!/usr/bin/env python3
"""入出金明細PDF(りそな「入出金明細照会」)と、月次ブックの行を照合する。

使い方:
  python3 -I match_bank_statement.py statement.pdf URL rows.json [targets.json] > result.json

statement.pdf : 入出金明細のPDF(ローカル)
URL           : そのPDFのDriveリンク(N列に書く)
rows.json     : {"タブ名": [[行番号, "口座名義(J)", "金額(K)"], ...]}  タブ名に「M月D日」を含むこと
targets.json  : 省略可。{"タブ名": [行番号, ...]} 照合する行(L列が空の行)。省略すると全行。

照合のしかた(上から順に試す):
  1. 名前: 口座名義(J)が、明細の「摘要」に含まれ、勘定日がタブの日付と同じ  → method "name"
  2. 総振まとめ: 摘要が「ｿｳﾌﾘｾﾝﾀ-ｱﾂｶｲ(総振センター扱い)」で、勘定日がタブの日付と同じで、
     金額が「その日の全タブのK列の合計」と同じ  → method "lump"
     (総合振込は1回の出金にまとまり、個人名は摘要に出ない。名前では照合できない)

出力(JSON): updates[{tab,row,N(URL),O("p18 row13 No.041"),method}], unmatched, entry_count, day_totals
O の形式: p<ページ> row<そのページ内の行> No.<左に書かれた番号>
"""
import json, re, sys, unicodedata
import pypdf

ENT = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日\s*(\d{1,3}(?:,\d{3})*)(\d{3})\s+([\d,]+)\s*$")
TABDATE = re.compile(r"(\d{1,2})月(\d{1,2})日")
HEAD_END = "／支店名／支店名"


def norm(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s)))


def num(s):
    return int(re.sub(r"[^\d]", "", str(s)) or 0)


def parse_statement(path):
    """明細1件 = 「区分 摘要 … 勘定日 残高+番号 金額」の1行(摘要が長いと前の行に折り返される)。"""
    out = []
    for pno, page in enumerate(pypdf.PdfReader(path).pages, 1):
        buf, row = [], 0
        for line in (page.extract_text() or "").splitlines():
            line = line.rstrip()
            m = ENT.search(line)
            if not m:
                buf.append(line.strip())
                continue
            row += 1
            desc = " ".join(buf + [line[:m.start()]]).strip().split(HEAD_END)[-1].strip()
            out.append({"page": pno, "row": row, "no": m.group(5), "date": (int(m.group(2)), int(m.group(3))),
                        "amount": num(m.group(6)), "desc": desc})
            buf = []
    return out


def main(pdf, url, rows_path, targets_path=None):
    entries = parse_statement(pdf)
    rows = json.load(open(rows_path, encoding="utf-8"))
    targets = json.load(open(targets_path, encoding="utf-8")) if targets_path else None
    day_total = {}
    for tab, items in rows.items():
        d = TABDATE.search(tab)
        if d:
            key = (int(d.group(1)), int(d.group(2)))
            day_total[key] = day_total.get(key, 0) + sum(num(k) for _, _, k in items)
    res = {"entry_count": len(entries), "day_totals": {f"{m}/{d}": t for (m, d), t in day_total.items()},
           "updates": [], "unmatched": []}

    def fmt(e):
        return f"p{e['page']:02d} row{e['row']:02d} No.{e['no']}"

    for tab, items in rows.items():
        d = TABDATE.search(tab)
        date = (int(d.group(1)), int(d.group(2))) if d else None
        for row, name, amount in items:
            if targets is not None and row not in targets.get(tab, []):
                continue
            n, a = norm(name), num(amount)
            if not n or a == 0:
                continue
            by_name = [e for e in entries if e["date"] == date and n in norm(e["desc"])]
            lump = [e for e in entries if e["date"] == date and "ｿｳﾌﾘ" in e["desc"] and e["amount"] == day_total.get(date)]
            hit, method = (by_name, "name") if by_name else (lump, "lump")
            base = {"tab": tab, "row": row, "name": name, "amount": a}
            if len(hit) == 1:
                res["updates"].append({**base, "N": url, "O": fmt(hit[0]), "method": method})
            else:
                res["unmatched"].append({**base, "candidates": [fmt(e) for e in hit]})
    json.dump(res, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
