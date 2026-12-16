import unicodedata,re,collections
SMALL=str.maketrans('ァィゥェォッャュョヮヵヶ','アイウエオツヤユヨワカケ')
def kana(s):
    s=unicodedata.normalize('NFKC',s or '')
    return ''.join(chr(ord(c)+0x60) if 'ぁ'<=c<='ゖ' else c for c in s)
CORP=['株式会社','有限会社','合同会社','合資会社','一般社団法人','公益社団法人','一般財団法人','公益財団法人','特定非営利活動法人','NPO法人']
TAGS=r"\((OP|AP|EV|VENDOR|相|株|有|同|カ|ユ|ド|シヤ|ザイ)\)|- ?DON'T USE|(カ|ユ|ド|シヤ|ザイ)\)|\((カ|ユ|ド|シヤ|ザイ)|カブシキガイシヤ|ユウゲンガイシヤ|ゴウドウガイシヤ|^カ\.|^ユ\."
GENERIC={'広告宣伝費','業務委託'}
def norm(s,drop_paren=False):
    s=kana(s).upper().replace('㈱','').replace('㈲','')
    for c in CORP: s=s.replace(c,'')
    s=re.sub(TAGS,'',s)
    if drop_paren: s=re.sub(r'\([^)]*\)','',s)
    s=s.translate(SMALL).replace('ヂ','ジ').replace('ヅ','ズ')
    return re.sub(r"[\s・\-ー‐－―\.,、。'\"()「」【】\[\]/]",'',s)
def build(ven):
    A=collections.defaultdict(set); D=collections.defaultdict(set)
    for r in ven:
        r=r+['']*5; nm=r[0]  # Vendor Contact List の表記そのまま（前後の空白も含む）を Supplier に使う
        if not nm.strip() or 'テンフィールズファクトリー' in nm or "don't use" in nm.lower() or 'duplicative' in nm.lower() or norm(nm) in GENERIC: continue
        for k in {norm(nm),norm(nm,True)}-{''}: A[k].add(nm)
        for k in {norm(r[3]),norm(r[3],True)}-{''}: D[k].add(nm)
        # 例「㈱Like fit (ライクフィット) (Vendor)」: カッコ内のカナ読みも名前として使う
        for inner in re.findall(r'[(（]([^()（）]*)[)）]',kana(nm)):
            k=norm(inner)
            if len(k)>=5 and re.fullmatch(r'[ァ-ヶ]+',k): A[k].add(nm)
    return A,D
def strip_tags(x):
    x=kana(x); x=re.sub(r"\((OP|AP|EV|VENDOR)\)|- ?DON'T USE",'',x,flags=re.I)
    return re.sub(r'\s','',x)
def pick(c,partner,desc):
    c=sorted(set(c))
    if len(c)<=1: return c
    # EV の紹介料などは (EV) の付いた名前を優先する
    if re.search(r'EV|ＥＶ',desc or ''):
        ev=[x for x in c if re.search(r'\(EV\)',x)]
        if len(ev)==1: return ev
    for t in (partner,desc):
        if not t: continue
        tt=re.sub(r'\s','',kana(t))
        ex=[x for x in c if strip_tags(x) and strip_tags(x) in tt]
        if len(ex)==1: return ex
    return c
def lookup(idx,partner,desc):
    p=norm(partner); dd=norm(desc)
    if p and p in idx: return list(idx[p])
    def sub(mn,ascii_ok=True):
        for s in ([p] if p else [])+[dd]:
            hits=[k for k in idx if len(k)>=mn and (ascii_ok or not k.isascii()) and k in s]
            if hits:
                L=max(map(len,hits)); return [nm for k in hits if len(k)==L for nm in idx[k]]
        return []
    r=sub(4)
    if r: return r
    d0=re.sub(r'^(出金|入金|振込|振替)?\s*(IB|EB|PE|NS|DF\.?)?\s*\d*\s*','',kana(desc).strip())
    first=re.split(r'[\s（(]',d0)[0] if d0 else ''
    toks=[norm(t) for t in (kana(partner),first) if len(norm(t))>=6 and not norm(t).isdigit()]
    best=[];bl=5
    for t in toks:
        for k in idx:
            l=0
            for a,b in zip(t,k):
                if a!=b: break
                l+=1
            if l>bl: best=list(idx[k]); bl=l
            elif l==bl and l>5: best+=list(idx[k])
    if best and len(set(best))==1: return best
    # 英字の長い社名は綴りの違いを許す（例: FORWORDING / FORWARDING、GUANDONG / GUANGDONG）
    import difflib
    run=re.sub(r'\d','',dd)
    best_r=0; hit=[]
    for k in idx:
        if not (k.isascii() and len(k)>=12): continue
        L=len(k); r_=0
        for st in range(0,max(1,len(run)-L+1)):
            if run[st:st+L][:2]!=k[:2]: continue
            r_=max(r_,difflib.SequenceMatcher(None,run[st:st+L],k).ratio())
        if r_>=0.9:
            if r_>best_r: best_r=r_; hit=list(idx[k])
            elif r_==best_r: hit+=list(idx[k])
    if hit: return hit
    if best: return best
    return sub(3,False)
def supplier(A,D,partner,desc):
    c=lookup(A,partner,desc) or lookup(D,partner,desc)
    return pick(c,partner,desc)
