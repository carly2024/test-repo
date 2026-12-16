#!/usr/bin/env python3
"""Bills タブを GL(総勘定元帳)と照合し、項目ごとに不一致を出す。

入力はすべて Google Sheets コネクタの結果をファイルに保存したもの(JSON)。
  get_values の結果   : {"range": ..., "values": [[...], ...]}
  get_spreadsheet の結果(includeGridData, formattedValue): {"content": {"sheets": [...]}}
どちらの形でも読める。

使い方:
  python3 -I check_bills.py \
    --gl-aj  GL_A1_J.json     (GL 列A〜J。get_values の範囲は A1:J<最終行>)
    --gl-oq  GL_O1_Q.json     (GL 列O〜Q)
    --gl-ah  GL_AH1_AH.json   (GL 列AHだけ)
    --bills  BILLS.json       (Bills ブックの対象タブ。grid なら複数タブ可)
    [--tabs  Bills_2026-07,Bills_2026-08]  (grid のとき対象タブを絞る)
    --vendors VENDORS.json    (Vendor Contact List Sheet1 の A:B 以上)
    --accounts ACCOUNTS.json  (担当割り振り タブの A:C 以上)
    > result.json
結果は JSON(項目ごとのリスト)。--text を付けると読みやすい文章で出す。
"""
import argparse, collections, json, re, sys

PAY = ('未払金', '普通預金', '預金', '当座預金', '外貨預金')
NON_EXPENSE = ('仮払消費税', '未払金', '普通預金', '預金', '当座預金', '外貨預金')


def load_tables(path):
    """{タブ名またはrange: [[行番号, 値...], ...]} を返す。行番号は1始まり。"""
    d = json.load(open(path, encoding='utf-8'))
    out = {}
    if 'values' in d:
        rng = d.get('range', '')
        m = re.search(r'![A-Z]+(\d+)', rng)
        start = int(m.group(1)) if m else 1
        name = rng.split('!')[0].strip("'")
        out[name] = [[start + i] + list(r) for i, r in enumerate(d['values'])]
        return out
    for sh in d['content']['sheets']:
        title = sh['properties']['title'] if 'properties' in sh else str(len(out))
        rows = []
        for blk in sh.get('data', []):
            sr = blk.get('startRow', 0)
            for i, r in enumerate(blk.get('rowData', [])):
                rows.append([sr + i + 1] + [v.get('formattedValue', '') for v in r.get('values', [])])
        out[title] = rows
    return out


def one(path):
    t = load_tables(path)
    return next(iter(t.values()))


def cell(r, k):
    return r[k] if k < len(r) and r[k] is not None else ''


def num(s):
    try:
        return float(str(s).replace(',', '').strip() or 0)
    except ValueError:
        return 0.0


def ymd(s):
    m = re.match(r'\s*(\d{4})[/-](\d{1,2})[/-](\d{1,2})', s or '')
    return (int(m[1]), int(m[2]), int(m[3])) if m else (s or '').strip()


norm = lambda s: re.sub(r'\s+', '', s or '')


def expected_tax(g, h):
    """GL の税区分(G)・インボイス(H)から、期待される Tax Code を返す。分からなければ None。"""
    g = norm(g)
    is80 = '80%控除' in norm(h)
    if g in ('対象外', '非仕', '不課税', '非課税') or g.startswith('非') or g.startswith('対象外'):
        return 'Tax rate 0%'
    if '10%' in g:
        return 'Tax rate 7.843%' if is80 else 'Tax rate 10%'
    if '8%' in g:
        return 'Tax rate 6.299%' if is80 else None
    return None


def main():
    ap = argparse.ArgumentParser()
    for a in ('--gl-aj', '--gl-oq', '--gl-ah', '--bills', '--vendors', '--accounts'):
        ap.add_argument(a, required=True)
    ap.add_argument('--tabs', default='')
    ap.add_argument('--prefix', default='26-', help='Bill No の頭(既定 26-)')
    ap.add_argument('--text', action='store_true')
    a = ap.parse_args()

    # ---- GL
    aj, oq, ah = one(a.gl_aj), one(a.gl_oq), one(a.gl_ah)
    idx_oq = {r[0]: r for r in oq}
    idx_ah = {r[0]: r for r in ah}
    by = collections.defaultdict(list)
    for r in aj:
        rn = r[0]
        if rn == 1 or not cell(r, 1):
            continue
        o, h = idx_oq.get(rn, [rn]), idx_ah.get(rn, [rn])
        row = {'row': rn, 'A': str(cell(r, 1)).strip()}
        for k, c in enumerate('BCDEFGHIJ'):
            row[c] = cell(r, k + 2)
        row['O'], row['P'], row['Q'] = cell(o, 1), cell(o, 2), cell(o, 3)
        row['AH'] = str(cell(h, 1)).strip()
        by[row['A']].append(row)

    # ---- Vendor list: 見出し「Supplier」の列を使う
    vrows = one(a.vendors)
    scol, hdr = None, None
    for r in vrows:
        for k in range(1, len(r)):
            if str(r[k]).strip() == 'Supplier':
                scol, hdr = k, r[0]
                break
        if scol:
            break
    if scol is None:
        sys.exit('Vendor Contact List に「Supplier」の見出しが見つからない')
    suppliers = set(str(cell(r, scol)) for r in vrows if r[0] > hdr and cell(r, scol))

    # ---- 担当割り振り: B=MF Account, C=QB account(複数行あり)
    acc = []
    for r in one(a.accounts):
        if r[0] == 1:
            continue
        b, c = str(cell(r, 2)).strip(), str(cell(r, 3))
        if b:
            acc.append((b, [norm(x) for x in c.split('\n') if x.strip()]))

    # ---- Bills
    tabs = load_tables(a.bills)
    want = [t for t in a.tabs.split(',') if t] or list(tabs)
    lines = []
    for t in want:
        for r in tabs[t]:
            if r[0] == 1 or not str(cell(r, 1)).strip():
                continue
            lines.append(dict(tab=t, rn=r[0], no=str(cell(r, 1)).strip(), sup=str(cell(r, 2)),
                              date=str(cell(r, 3)), acct=str(cell(r, 7)), desc=str(cell(r, 8)),
                              amt=cell(r, 9), tax=str(cell(r, 10)).strip()))

    res = collections.OrderedDict((k, []) for k in (
        'BillNo', 'Supplier', 'BillDate', 'ExpenseAccount', 'ExpenseDescription',
        'ExpenseDescription_空白のみ', 'ExpenseLineAmount', 'ExpenseTaxCode', '対応するGL行なし'))
    groups = collections.OrderedDict()
    for L in lines:
        groups.setdefault(L['no'], []).append(L)

    for no, Ls in groups.items():
        m = re.fullmatch(re.escape(a.prefix) + r'(\d+)', no)
        gid = m.group(1) if m else None
        rows = by.get(gid, []) if gid else []
        exp = [r for r in rows if r['AH'] and r['C'] not in NON_EXPENSE]
        used = set()
        for L in Ls:
            where = {'tab': L['tab'], 'row': L['rn'], 'bill_no': no}
            if not gid or not rows:
                res['BillNo'].append({**where, 'value': no, 'reason': f'「{a.prefix}取引No」の形でない、またはGLにその取引Noがない'})
            if L['sup'] not in suppliers:
                near = [s for s in suppliers if norm(s) == norm(L['sup'])]
                res['Supplier'].append({**where, 'value': L['sup'],
                                        'reason': ('空白の違いだけで一致: ' + near[0]) if near else 'Vendor Contact List にない'})
            if not rows:
                continue
            base = re.sub(r'\s*' + re.escape(gid) + r'\s*$', '', L['desc'])
            cand = [r for r in exp if r['row'] not in used and norm(r['O']) == norm(base)]
            g = cand[0] if cand else next((r for r in exp if r['row'] not in used), None)
            if not g:
                res['対応するGL行なし'].append({**where, 'value': L['desc'][:40],
                                           'reason': 'GLに列AHの入った費用行が残っていない'})
                continue
            used.add(g['row'])
            where['gl_row'] = g['row']
            if ymd(L['date']) != ymd(g['AH']):
                res['BillDate'].append({**where, 'value': L['date'], 'gl': g['AH'] or '(空欄)'})
            hits = [b for b, cs in acc if norm(L['acct']) in cs or any(c.startswith(norm(L['acct'])) for c in cs)]
            if not hits:
                res['ExpenseAccount'].append({**where, 'value': L['acct'], 'reason': '担当割り振りの列Cにない'})
            elif g['C'] not in hits:
                res['ExpenseAccount'].append({**where, 'value': L['acct'],
                                              'reason': f"担当割り振りの列B={'/'.join(hits)}、GLの列C={g['C']}"})
            want_desc = g['O'] + '\n ' + gid
            if L['desc'] != want_desc:
                key = 'ExpenseDescription_空白のみ' if norm(L['desc']) == norm(want_desc) else 'ExpenseDescription'
                res[key].append({**where, 'value': L['desc'], 'gl': want_desc})
            exp_tax = expected_tax(g['G'], g['H'])
            if exp_tax is None:
                res['ExpenseTaxCode'].append({**where, 'value': L['tax'], 'gl': f"{g['G']} / {g['H']}",
                                              'reason': '4パターンにない税区分。確認が必要'})
            elif L['tax'] != exp_tax:
                res['ExpenseTaxCode'].append({**where, 'value': L['tax'], 'gl': f"{g['G']} / {g['H'] or '(空欄)'}",
                                              'reason': f'期待値 {exp_tax}'})
        if rows:
            pay = sum(num(r['Q']) - num(r['P']) for r in rows if r['C'] in PAY)
            bsum = sum(num(L['amt']) for L in Ls)
            if abs(pay - bsum) > 0.5:
                why = []
                for r in rows:
                    if r['C'] in NON_EXPENSE:
                        if r['C'] == '仮払消費税' and num(r['Q']) > 0:
                            why.append(f"GL行{r['row']} 仮払消費税の貸方 {num(r['Q']):,.0f}(インボイス調整金など): {r['O'][:30]}")
                        continue
                    if not r['AH']:
                        why.append(f"GL行{r['row']} {r['C']} {num(r['P']):,.0f} は列AHが空欄でBill対象外: {r['O'][:30]}")
                    elif r['row'] not in used:
                        why.append(f"GL行{r['row']} {r['C']} {num(r['P']):,.0f}(列AH={r['AH']})がBillにない: {r['O'][:30]}")
                res['ExpenseLineAmount'].append({'tab': Ls[0]['tab'], 'row': Ls[0]['rn'], 'bill_no': no,
                                                 'bill_total': bsum, 'gl_payable': pay, 'why': why})

    if a.text:
        for k, v in res.items():
            print(f'## {k}: {len(v)}件')
            for x in v:
                print('  - ' + ' | '.join(f'{kk}={vv}' for kk, vv in x.items()))
    else:
        json.dump(res, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
