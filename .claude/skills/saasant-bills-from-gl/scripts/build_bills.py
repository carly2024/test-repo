#!/usr/bin/env python3
"""MF総勘定元帳(GL)から SaaSant の Bills 取込用 xlsx を作る。

入力はすべて Google Sheets の get_values 結果を保存した JSON ({"values": [[...], ...]})。
  --gl-au    GL タブ A:U (取引No〜税込額)。1行目は見出し
  --gl-val   GL タブ V:AL (請求書リンク〜データパターン)。AH=index12, AJ=index14。1行目は見出し
  --coa      MF勘定科目_担当割り振り表 の Chart of Accounts タブ A:F
  --vendors  Vendor Contact List の Sheet1 A:F (4行目が見出し)
使い方は SKILL.md を参照。
"""
import argparse, collections, json, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from supplier_match import build, supplier  # noqa: E402

ACCTS = set("備品・消耗品費 保険料 会議費 雑損失 支払手数料 通信費 水道光熱費 広告宣伝費 旅費交通費 租税公課 車両費 "
            "荷造運賃 衛生費 諸会費 イベント費 福利厚生費 雑費 接待交際費 研修採用費 修繕費 新聞図書費".split())
PAY = {'未払金', '普通預金'}
DEFAULT = {'租税公課': '7000-1000-2600 Taxes and public duty', '荷造運賃': '7000-1000-2800 Shipping and handling',
           'イベント費': '7000-1000-3700 Event hosting fee', '研修採用費': '7000-1000-2400 Training recruitment fee'}
# 銀行手数料: 普通預金の補助科目に含まれる文字 → Vendor Contact List の Supplier 名
BANKS = [('三井住友', '（株）三井住友銀行'), ('奈良信用金庫', '奈良信用金庫'), ('南都', '（株）南都銀行'),
         ('Maybank', 'PT Bank Maybank Indonesia Tbk (OP)'), ('りそな', '（株）りそな銀行'),
         ('京都中央信用', '​京都中央信用金庫'), ('京都銀行', '（株）京都銀行')]
BANKFEE = re.compile(r'手数料|FB基本|EBサービス|WEBビジネス|Admin|残高証明|ATM|印紙|テスウリヨウ')
NOCUT = re.compile(r'not? cutoff needed', re.I)
HDR = ["Bill No", "Supplier", "Bill Date", "Mailing Address Line 1", "Memo", "Global Tax Calculation",
       "Expense Account", "Expense Description", "Expense Line Amount", "Expense Tax Code"]


def vals(p):
    d = json.load(open(p, encoding='utf-8'))
    return d['values'] if isinstance(d, dict) else d


def n(x):
    try:
        return int(str(x).replace(',', '') or 0)
    except ValueError:
        return 0


def pdate(s):
    m = re.fullmatch(r'(\d{4})/(\d{1,2})/(\d{1,2})', (s or '').strip())
    return f"{m.group(1)}/{int(m.group(2)):02d}/{int(m.group(3)):02d}" if m else None


# QB の税コード（ユーザーが QB の一覧で確認、2026/12）
TAXCODES = {('10', ''): 'Tax rate 10%', ('8', ''): 'Tax rate 8%',
            ('10', '80%控除'): 'Tax rate 7.843%', ('8', '80%控除'): 'Tax rate 6.299%',
            ('10', '70%控除'): 'Tax rate 6.976%', ('8', '70%控除'): 'Tax rate 5.469%'}


def taxcode(g, h):
    if g in ('対象外', '非仕') or g.startswith('輸仕'):
        return 'Tax rate 0%'
    m = re.fullmatch(r'課仕\s*(?:\(軽\))?\s*(10|8)%', g.strip())
    return TAXCODES.get((m.group(1), h.strip())) if m else None


def match(gl):
    """取引No単位(だめなら摘要単位)で 21科目+仮払消費税 = 未払金/普通預金 になるものを返す"""
    def calc(gr):
        E = sum(n(r[15]) - n(r[16]) for _, r in gr if r[2] in ACCTS)
        T = sum(n(r[15]) - n(r[16]) for _, r in gr if r[2] == '仮払消費税')
        P = sum(n(r[16]) - n(r[15]) for _, r in gr if r[2] in PAY)
        O = {r[2] for _, r in gr if r[2] not in ACCTS | PAY | {'仮払消費税'}}
        return E, T, P, O
    s = collections.defaultdict(list)
    for i, r in enumerate(gl[1:], start=2):
        r = r + [''] * (21 - len(r))
        s[r[0]].append((i, r))
    out = []
    for no, rs in s.items():
        if not any(r[2] in ACCTS for _, r in rs):
            continue
        E, T, P, O = calc(rs)
        if not O and P != 0 and E + T == P:
            out.append(dict(no=no, rows=[i for i, _ in rs], P=P))
            continue
        g = collections.defaultdict(list)
        for i, r in rs:
            g[r[14]].append((i, r))
        for gr in g.values():
            if any(r[2] in ACCTS for _, r in gr):
                e, t, p, o = calc(gr)
                if not o and p != 0 and e + t == p:
                    out.append(dict(no=no, rows=[i for i, _ in gr], P=p))
    return out


def select_aj(gl, gv, marker, include=None):
    """GL 列AJ に marker（例 other expenses）と書かれた経費行を取引No単位で集める。
    rows = 印の付いた経費行 + 同じ摘要・税区分・インボイスの仮払消費税行 + 支払側の行（未払金・普通預金・預り金など）。
    印の付いていない経費行（工事原価など）は入れない。"""
    mk = marker.lower()
    s = collections.defaultdict(list)
    for i, r in enumerate(gl[1:], start=2):
        r = r + [''] * (21 - len(r))
        s[r[0]].append((i, r))
    out = []
    for no, rs in s.items():
        aj = lambda i: ((gv[i - 1] if i - 1 < len(gv) else []) + [''] * 17)[14].strip().lower()
        exp = [(i, r) for i, r in rs if mk in aj(i)]
        if not exp:
            continue
        extra = (include or {}).get(no, [])  # 印はないが一緒に入れる科目（例 材料仕入）
        exp += [(i, r) for i, r in rs if r[2] in extra and (i, r) not in exp]
        keys = {(r[14], r[6], r[7]) for _, r in exp}
        tax = [i for i, r in rs if r[2] == '仮払消費税' and (r[14], r[6], r[7]) in keys]
        other = [i for i, r in rs if r[2] in PAY | {'預り金'}]
        out.append(dict(no=no, rows=sorted({i for i, _ in exp} | set(tax) | set(other)), exp=[i for i, _ in exp],
                        dexp=[i for i, r in exp if mk in aj(i)], P=0))
    return out


def coa_lookup(coa):
    z = lambda x: '' if x in ('0', None) else x.strip()
    k4, k2, k1 = (collections.defaultdict(set) for _ in range(3))
    for r in coa[1:]:
        r = r + [''] * 6
        if not r[0] or not r[5]:
            continue
        a, b, c, d = z(r[0]), z(r[1]), z(r[2]), z(r[3])
        q = r[5].strip()
        k4[(a, b, c, d)].add(q); k2[(a, b)].add(q); k1[a].add(q)
    ns = lambda s: re.sub(r'\s+', '', s)

    def qb(r):
        a, b, c, d = (x.strip() for x in r[2:6])
        if (a, b, c, d) in k4:
            return sorted(k4[(a, b, c, d)])
        if (a, b) in k2:
            return sorted(k2[(a, b)])
        for (x, y), s in k2.items():
            if x == a and ns(y) == ns(b):
                return sorted(s)
        return sorted(k1.get(a, []))
    return qb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gl-au', required=True); ap.add_argument('--gl-val', required=True)
    ap.add_argument('--coa', required=True); ap.add_argument('--vendors', required=True)
    ap.add_argument('--month', required=True, help='GL取引日の年月 例 2026/9')
    ap.add_argument('--done', default='', help='作成済みカード取引の GL取引No (空白区切り)')
    ap.add_argument('--overrides', help='手動の決定(JSON)。SKILL.md 参照')
    ap.add_argument('--irregular-27', action='store_true',
                    help='2026年9月だけの特例: 取引日=月末かつ相手=未払金なら Bill No 27-, AH の no cutoff needed 行を追加')
    ap.add_argument('--fy-prefix', action='store_true',
                    help='Bill No の頭を会計年度にする (10/1〜翌9/30 → 翌年。例 2026/10/1〜2027/9/30 は 27-)')
    ap.add_argument('--include-no-cutoff', action='store_true',
                    help='経費の行がすべて AH「日付+no(t) cutoff needed」の Bill を除外せずに入れる')
    ap.add_argument('--select-aj', help='GL 列AJ にこの文字（例 "other expenses"）がある経費行だけで作る。取引日の月・AJ空欄の条件は使わない')
    ap.add_argument('--only', help='この GL取引No. だけで作る (空白区切り)')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    gl = vals(a.gl_au); gv = vals(a.gl_val); qb = coa_lookup(vals(a.coa))
    ven = [r for r in vals(a.vendors)[4:] if r and r[0].strip() and not r[0].startswith(' ')]
    SA, SD = build(ven)
    vnames = {r[0] for r in ven}
    ov = json.load(open(a.overrides, encoding='utf-8')) if a.overrides else {}
    ov_sup, split, drop = ov.get('supplier', {}), set(ov.get('split_by_line', [])), set(ov.get('drop', []))
    ov_acct = ov.get('account', {})  # {Bill No: QB科目} ユーザーが決めた Expense Account
    ov_line = ov.get('line_supplier', {})
    ov_hl = set(ov.get('highlight', []))
    ov_date = ov.get('bill_date', {})  # {Bill No: 'YYYY/MM/DD'} ユーザーが決めた Bill Date  # 最後に目視で確認したい Bill（黄色のまま残す）  # {Bill No: {摘要に含まれる文字: Supplier}}
    done = set(a.done.split())
    G = lambda i: gl[i - 1] + [''] * 21
    W = lambda i: (gv[i - 1] if i - 1 < len(gv) else []) + [''] * 17
    y, m = a.month.split('/')
    pre = f'{int(y)}/{int(m)}/'

    B, Y = [], []           # 明細行, 黄色にするか
    L = collections.defaultdict(list)
    inc = {k.split('-', 1)[1]: v for k, v in ov.get('include_accounts', {}).items()}
    cands = select_aj(gl, gv, a.select_aj, inc) if a.select_aj else match(gl)
    if a.only:
        cands = [x for x in cands if x['no'] in set(a.only.split())]
    for x in sorted(cands, key=lambda x: (G(x['rows'][0])[1], int(x['no']))):
        no = x['no']; R = x['rows']
        bn = f'26-{no}'
        if a.fy_prefix:  # 会計年度 10/1〜翌9/30 → 翌年の下2桁
            yy, mm = (int(t) for t in G(R[0])[1].split('/')[:2])
            bn = f'{(yy + (1 if mm >= 10 else 0)) % 100:02d}-{no}'
        if no in done or bn in drop or (not a.select_aj and not G(R[0])[1].startswith(pre)):
            continue
        aj = [W(i)[14].strip() for i in R]
        if a.select_aj:
            pass
        elif all(aj):
            L['除外_AJ入力済'].append([bn, ' / '.join(sorted(set(aj))), G(R[0])[14]]); continue
        if any(aj) and not a.select_aj:
            L['確認_AJ一部入力'].append([bn, ' / '.join(f'{i}:{v or "空欄"}' for i, v in zip(R, aj)), G(R[0])[14]])
        exp = x.get('exp') or [i for i in R if G(i)[2] in ACCTS]
        tax = [i for i in R if G(i)[2] == '仮払消費税']
        dexp = x.get('dexp') or exp  # Bill Date は印の付いた行の AH で決める（一緒に入れた材料仕入などは AH が空欄）
        ahs = {W(i)[12].strip() for i in dexp}
        ds = {pdate(h) for h in ahs}
        rows_dates = None
        if bn in ov_date:  # ユーザーが決めた日付があれば AH は見ない
            rows_dates = {i: ov_date[bn] for i in exp}
        elif len(ds) == 1 and None not in ds:
            rows_dates = {i: ds.copy().pop() for i in exp}
        elif (a.irregular_27 or a.include_no_cutoff) and all(NOCUT.search(W(i)[12]) for i in dexp):
            rows_dates = {i: pdate(W(i)[12].split('\n')[0]) for i in exp}
        if not rows_dates or None in rows_dates.values():
            L['除外_Bill Date'].append([bn, G(R[0])[1], ' / '.join(sorted(ahs)) or '(空欄)', G(exp[0])[14]]); continue
        # Supplier
        bankfee = (not any(G(i)[5] for i in exp) and all(G(i)[2] in ('支払手数料', '租税公課') for i in exp)
                   and all(BANKFEE.search(G(i)[14]) and '紹介' not in G(i)[14] for i in exp))
        bank = next((v for k, v in BANKS if k in next((G(i)[3] for i in R if G(i)[2] == '普通預金'), '')), '')
        if bn in ov_sup:
            sup = ov_sup[bn]
        elif bankfee and bank:
            sup = bank  # 銀行手数料: 引き落とし口座の銀行
        elif bn in split:
            sup = None  # 明細行ごとに決める
        else:
            per = [set(supplier(SA, SD, G(i)[5], G(i)[14])) for i in exp]
            nz = [q for q in per if q]
            c = set.intersection(*nz) if nz else set()
            c = c or set().union(*per)
            sup = c.pop() if len(c) == 1 else ''
            if not sup:
                L['未確定_Supplier'].append([bn, ' / '.join(sorted({G(i)[5] for i in exp if G(i)[5]})) or '(取引先空欄)',
                                             G(exp[0])[14], ' / '.join(sorted(c))[:300] or '(候補なし)'])
        memo = re.sub(r'\?usp=\w+', '', next((' '.join(W(i)[0].split()) for i in R if W(i)[0].startswith('http')), ''))
        if not memo:
            L['空欄_Memo'].append([bn, G(exp[0])[14]])
        rename = a.irregular_27 and G(R[0])[1] == pre + str(31 if int(m) in (1,3,5,7,8,10,12) else 30 if int(m) != 2 else 28) \
            and all(G(i)[8] == '未払金' for i in exp)
        out_bn = ('27-' + no) if rename else bn
        used = set()
        for i in exp:
            r = G(i); amt = n(r[15]) - n(r[16]); tx = 0
            for k in tax:
                if k not in used and G(k)[14] == r[14] and G(k)[6] == r[6] and G(k)[7] == r[7]:
                    used.add(k); tx = n(G(k)[15]) - n(G(k)[16]); break
            q = qb(r); acct = q[0] if len(q) == 1 else DEFAULT.get(r[2], '')
            oa = ov_acct.get(bn)
            if isinstance(oa, dict):  # {MF科目: QB科目} その科目の行だけ変える
                oa = oa.get(r[2])
            if oa:
                acct = oa; q = [acct]
            if len(q) != 1:
                L['黄色_Expense Account'].append([out_bn, f'{r[2]} {r[5]}', r[14], ' / '.join(q) + ' → ' + acct])
            tc = taxcode(r[6], r[7])
            if not tc:
                L['確認_Tax Code'].append([out_bn, f'{r[6]} / {r[7] or "(空欄)"}', r[14], amt])
            lsup = sup
            fixed = next((v for k, v in ov_line.get(bn, {}).items() if k in r[14]), None)
            if fixed:
                lsup = fixed
            elif sup is None:  # 人ごとに分ける Bill: 行の摘要から1件に決まれば使う
                c = supplier(SA, SD, r[5] if len({G(j)[5] for j in exp}) == len(exp) else '', r[14])
                lsup = c[0] if len(c) == 1 else ''
                if not lsup:
                    L['未確定_Supplier'].append([out_bn, r[5] or '(取引先空欄)', r[14], ' / '.join(c) or '(候補なし)'])
            B.append([out_bn, lsup, ov_date.get(bn, rows_dates[i]), '', memo, 'TaxInclusive', acct, f'{r[14].strip()} {no}', amt + tx, tc or ''])
            Y.append(len(q) != 1 or bn in ov_hl)
        sp = ov.get('amount_split', {}).get(bn)
        if sp:  # 1行を期間などで分ける {Bill No: [{"label": 摘要に足す文字, "amount": 税込額}, ...]}
            j = next(j for j in range(len(B)) if B[j][0] == out_bn)
            base, yl = B.pop(j), Y.pop(j)
            if sum(p['amount'] for p in sp) != base[8]:
                L['確認_分割金額不一致'].append([out_bn, base[8], sum(p['amount'] for p in sp)])
            for k2, p in enumerate(sp):
                nb = [p.get('bill_no', base[0]), base[1], p.get('date', base[2])] + base[3:7]  # 期間ごとに Bill No・Bill Date を変えられる
                B.insert(j + k2, nb + [f"{base[7]} {p['label']}", p['amount'], base[9]])
                Y.insert(j + k2, yl or bn in ov_hl)
        for k in tax:
            if k not in used:
                L['黄色_仮払消費税'].append([out_bn, G(k)[14], n(G(k)[15]) - n(G(k)[16])])
                for j in range(len(B)):
                    if B[j][0] == out_bn: Y[j] = True
    dd = collections.defaultdict(set)
    for b in B:
        dd[b[0]].add(b[2])
    for k, v in dd.items():  # no cutoff needed の行ごとの日付で、1つの Bill に日付が複数できたもの
        if len(v) > 1:
            L['確認_Bill Date複数'].append([k, ' / '.join(sorted(v))])
            for j in range(len(B)):
                if B[j][0] == k: Y[j] = True
    tot = collections.Counter()
    for b in B:
        tot[b[0]] += b[8]
    for k, v in tot.items():  # マイナスの Bill（返金など）は SaaSant の Bill で取り込めない可能性
        if v <= 0:
            L['確認_マイナス金額'].append([k, v])
    for b in B:  # 対象月から大きく離れた Bill Date（AH の入力ミスの可能性）
        if b[2] and abs((int(b[2][:4]) * 12 + int(b[2][5:7])) - (int(y) * 12 + int(m))) > 6:
            L['確認_Bill Date離れている'].append([b[0], b[2]])
    bad = sorted({b[1] for b in B if b[1] and b[1] not in vnames})
    if bad:
        L['確認_Supplier名がリストにない'] = [[s] for s in bad]

    import openpyxl
    from openpyxl.styles import PatternFill, Font
    fill = PatternFill('solid', fgColor='FFFF00')
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Bills'; ws.append(HDR)
    for row, yl in zip(B, Y):
        ws.append(row)
        if yl:
            for c in ws[ws.max_row]: c.fill = fill
    for name, rows in L.items():
        s = wb.create_sheet(name[:31]); s.append(['Bill No', '内容1', '内容2', '内容3'])
        for c in s[1]: c.font = Font(bold=True)
        for r in rows: s.append(r)
    wb.save(a.out)
    print(f'Bills {len({b[0] for b in B})}件 {len(B)}行 合計 {sum(b[8] for b in B):,}')
    for k, v in L.items(): print(f'  {k}: {len(v)}')


if __name__ == '__main__':
    main()
