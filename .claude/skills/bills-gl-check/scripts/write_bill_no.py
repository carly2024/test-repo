#!/usr/bin/env python3
"""Bills の Bill No を GL の列AJ「FA QB ref#」に書くための、対象行の洗い出しとリクエスト作成。

入力(Google Sheets コネクタの結果を保存したファイル):
  --bills  Bills タブ(get_spreadsheet の grid でも get_values でも可)
  --gl-ac  GL A1:C<最終行>   (A=取引No, B=取引日, C=勘定科目)
  --gl-o   GL O1:O<最終行>   (摘要)
  --gl-ahaj GL AH1:AJ<最終行> (AH=日付, AJ=FA QB ref#)
  --sheet-id GL タブの sheetId(数値)
  --plan   対象行を書き出すファイル(JSON: {"行番号": "26-xxxx"})
  --requests update_spreadsheet に渡す requests を書き出すファイル(repeatCell。GLによっては効かない)
  --values  update_values で書くための範囲と値を書き出すファイル(JSON: [{"range": "AJ5121:AJ5138", "values": [...]}])
            値のない行は null(update_values は null のセルを飛ばすので、既存の値は消えない)
  --verify 書き込み後に読み直した AJ1:AJ<最終行> のファイル(指定すると照合だけする)

きまり(依頼者に確認済み):
  - 取引No が同じ GL の行のうち、費用の行・未払金の行・仮払消費税の行に書く。
  - 材料仕入の行と、その消費税の行(摘要が同じ仮払消費税の行)には書かない。
  - 預金払いの取引の、普通預金・現金など預金・現金の行には書かない。
  - Bill No の頭は 26- でも 27- でもよい(数字2桁+ハイフン+取引No)。
  - 列AJ の「Team Louisa☆」「other expenses」は上書きしてよい。それ以外の値は書く前に依頼者に聞く。
  - 列AHが「対象外」の費用行と、それと摘要が同じ仮払消費税・未払金の行には書かない。
  - 1つの取引Noを複数のBill Noに分けたとき(例 26-49570 と 27-49570)は、全部を改行でつないで1つのセルに書く。
"""
import argparse, collections, json, re, sys


def load(path):
    d = json.load(open(path, encoding='utf-8'))
    if 'values' in d:
        return d['values']
    rows = d['content']['sheets'][0]['data'][0]['rowData']
    return [[v.get('formattedValue', '') for v in r.get('values', [])] for r in rows]


def cell(l, i, k):
    return l[i - 1][k] if i - 1 < len(l) and len(l[i - 1]) > k and l[i - 1][k] is not None else ''


CASH = ('現金', '小口現金')
OK_OVERWRITE = ('Team Louisa☆', 'other expenses')  # 依頼者が上書きを認めた値
norm = lambda s: re.sub(r'\s+', '', s or '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bills'); ap.add_argument('--gl-ac'); ap.add_argument('--gl-o'); ap.add_argument('--gl-ahaj')
    ap.add_argument('--sheet-id', type=int); ap.add_argument('--plan'); ap.add_argument('--requests')
    ap.add_argument('--verify'); ap.add_argument('--values')
    a = ap.parse_args()

    if a.verify:
        plan = {int(k): v for k, v in json.load(open(a.plan)).items()}
        new = load(a.verify)
        bad = [(r, v, cell(new, r, 0)) for r, v in sorted(plan.items()) if cell(new, r, 0) != v]
        print(f'対象 {len(plan)}行のうち一致 {len(plan) - len(bad)}行')
        if a.gl_ahaj:  # 書き込み前の AH:AJ と比べて、対象外の行が変わっていないか
            old = load(a.gl_ahaj)
            n = max(len(old), len(new))
            changed = [r for r in range(2, n + 1) if r not in plan and cell(old, r, 2) != cell(new, r, 0)]
            print(f'対象外で値が変わった行: {len(changed)} {changed[:20]}')
        if bad:
            print('不一致:', bad[:20])
        return

    bills = load(a.bills)
    nos = sorted(set(str(r[0]).strip() for r in bills[1:] if r and str(r[0]).strip()))
    ac, oo, hj = load(a.gl_ac), load(a.gl_o), load(a.gl_ahaj)
    by = collections.defaultdict(list)
    for i in range(2, len(ac) + 1):
        if cell(ac, i, 0):
            by[str(cell(ac, i, 0)).strip()].append(i)
    bad_fmt = [x for x in nos if not re.fullmatch(r'\d\d-\d+', x)]
    missing = [x for x in nos if not re.fullmatch(r'\d\d-\d+', x) or not by.get(x[3:])]
    plan, skipped, cash, kinds, dates, no_ah, excl = {}, [], [], collections.Counter(), collections.Counter(), [], []
    nos_by_id = collections.defaultdict(list)  # 1つの取引Noを複数のBill Noに分けたもの(例 26-49570 と 27-49570)
    for no in nos:
        if no not in missing:
            nos_by_id[no[3:]].append(no)
    multi = {k: v for k, v in nos_by_id.items() if len(v) > 1}
    for gid, bnos in nos_by_id.items():
        val = '\n'.join(sorted(bnos))
        rs = by[gid]
        mat_o = set(norm(cell(oo, r, 0)) for r in rs if cell(ac, r, 2) == '材料仕入')
        is_exp = lambda r: cell(ac, r, 2) not in ('未払金', '仮払消費税', '材料仕入') and cell(ac, r, 2) not in CASH and '預金' not in cell(ac, r, 2)
        # 列AHが「対象外」の費用行はBillの対象外。摘要が同じ仮払消費税・未払金の行も書かない(Billに入る費用行と摘要が同じものは書く)
        out_o = set(norm(cell(oo, r, 0)) for r in rs if is_exp(r) and str(cell(hj, r, 0)).strip() == '対象外')
        in_o = set(norm(cell(oo, r, 0)) for r in rs if is_exp(r) and str(cell(hj, r, 0)).strip() != '対象外')
        out_o -= in_o
        for r in rs:
            c = cell(ac, r, 2)
            dates[cell(ac, r, 1)] += 1
            if c == '材料仕入' or (c == '仮払消費税' and norm(cell(oo, r, 0)) in mat_o):
                skipped.append((val, r, c))
                continue
            if c in CASH or '預金' in c:
                cash.append((val, r, c))
                continue
            if (is_exp(r) and str(cell(hj, r, 0)).strip() == '対象外') or \
               (c in ('未払金', '仮払消費税') and norm(cell(oo, r, 0)) in out_o):
                excl.append((val, r, c))
                continue
            if is_exp(r) and not cell(hj, r, 0):
                no_ah.append((val, r, c))
            plan[r] = val
            kinds['費用' if is_exp(r) else c] += 1
    existing = [(r, plan[r], cell(hj, r, 2)) for r in sorted(plan) if cell(hj, r, 2) and cell(hj, r, 2) != plan[r]]
    ok_over = [x for x in existing if str(x[2]).strip() in OK_OVERWRITE]
    ask_over = [x for x in existing if str(x[2]).strip() not in OK_OVERWRITE]
    same = sum(1 for r in plan if cell(hj, r, 2) == plan[r])
    bill_lines = sum(1 for r in bills[1:] if r and str(r[0]).strip())

    print(f'Billの行 {bill_lines} / Bill No {len(nos)}件')
    print('形式が「数字2桁-取引No」でないBill No:', bad_fmt)
    print('GLに取引Noがない:', missing)
    print('対象行の取引日:', dict(dates))
    print(f'書く行 {len(plan)}:', dict(kinds), f'(費用の行がBillの行数 {bill_lines} と同じか確認)')
    print('書かない行(材料仕入とその消費税):', skipped)
    print(f'書かない行(預金・現金) {len(cash)}行:', collections.Counter(c for _, _, c in cash))
    print('列AHが空欄の費用行(要確認):', no_ah)
    print(f'書かない行(列AHが「対象外」の費用行と、摘要が同じ消費税・未払金) {len(excl)}行:', excl)
    print('複数のBill Noに分けた取引No(改行でつないで書く):', multi)
    print(f'すでに同じ値: {same}行')
    print(f'上書きしてよい値の行 {len(ok_over)}:', collections.Counter(v for _, _, v in ok_over))
    print(f'別の値が入っている行(書く前に依頼者に聞く) {len(ask_over)}:', ask_over)

    json.dump({str(k): v for k, v in plan.items()}, open(a.plan, 'w'), ensure_ascii=False)
    reqs, rs = [], sorted(plan)
    i = 0
    while i < len(rs):
        j = i
        while j + 1 < len(rs) and rs[j + 1] == rs[j] + 1 and plan[rs[j + 1]] == plan[rs[i]]:
            j += 1
        reqs.append({'repeatCell': {'range': {'sheetId': a.sheet_id, 'startRowIndex': rs[i] - 1, 'endRowIndex': rs[j],
                                              'startColumnIndex': 35, 'endColumnIndex': 36},
                                    'cell': {'userEnteredValue': {'stringValue': plan[rs[i]]}},
                                    'fields': 'userEnteredValue'}})
        i = j + 1
    if a.requests:
        json.dump(reqs, open(a.requests, 'w'), ensure_ascii=False)
        print(f'requests {len(reqs)}件を {a.requests} に書いた')
    if a.values:  # 間が40行より空いたら分ける
        groups = [[rs[0]]]
        for r in rs[1:]:
            (groups.append([r]) if r - groups[-1][-1] > 40 else groups[-1].append(r))
        out = [{'range': f'AJ{g[0]}:AJ{g[-1]}',
                'values': [[plan[r]] if r in plan else [None] for r in range(g[0], g[-1] + 1)]} for g in groups]
        json.dump(out, open(a.values, 'w'), ensure_ascii=False)
        print(f'update_values {len(out)}回分を {a.values} に書いた')


if __name__ == '__main__':
    main()
