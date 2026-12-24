---
name: saasant-bills-from-gl
description: MFの総勘定元帳(GL)から、QuickBooks へ SaaSant で取り込む「Bills」形式の xlsx を作る。21のOther expenses科目＋仮払消費税＝未払金/普通預金になる取引を対象月で抜き出し、Bill No・Supplier(Vendor Contact List)・Bill Date(GL列AH)・Memo・Expense Account(QB科目)・税コードを決め、ルールに合わないものを別シートに出して1件ずつ確認する。「GLからSaaSantのBillsを作って」「○月分のBills」「9月・10月と同じように」「Supplierをvendor listから探して」などの依頼で使う。
---

# GL から SaaSant の Bills を作る

2026年9月分・10月分で、ユーザーと1つずつ確認しながら作り上げた手順。ルールの詳細は `docs/saasant-format.md` の「Bills フォーマットで作る場合のルール」も参照する。各月の決定は `overrides/YYYY-MM.json` に残してある。

## 使う元データ

| 名前 | ID / 場所 | 使う範囲 |
|---|---|---|
| MF 総勘定元帳 (GL) | **月ごとにユーザーがリンクを渡す。** 2026年9月：`1OuMrIRrDtN0iSP83MS73YuyiG0JpFeS3fN_nbbLf8iU` タブ `★総勘定元帳_20261202`。2026年10月：`1_8nHM9QT0Rcv_MLuEBGOxG_NpSnQAVDuAFujoUjwsg8`（総勘定元帳_Oct2026）タブ `総勘定元帳_20261211_1428` | A:U と V:AL |
| MF勘定科目_担当割り振り表 | `1c-Czzmi4IdiV3IqolaveDzGoqpL5YAz2-rvuIe0AxBg`、タブ `Chart of Accounts` | A:F（MF科目・補助・部門・取引先 → F列 QB科目） |
| Vendor Contact List | **毎回ユーザーに最新版のリンクを確認する**（下の「Vendor Contact List の確認」）。QB から出し直すたびに別ファイルになる。参考：2026/12/16 18:16 出力版は `1OrdWMSWCqskBZgKzJoZ6VHiFOtsD8Js055tRW1BAoTo` | A:F（4行目が見出し、A列=Supplier、D列=Full name、最終行に出力日時） |
| 作成済みカード取引 | SaaSant テンプレート `1rfk-UQ6TCmDPvXnqTuxyM2cUyQJEpHAMt5sTmoBdTP0` の `月次管理_カード` タブ C列（GL取引No.） | 除外に使う（全月分を `--done` に渡してよい） |

GL の主な列: A 取引No / B 取引日 / C 勘定科目 / D 補助科目 / F 取引先 / G 税区分 / H インボイス（「80%控除」「70%控除」） / I 相手勘定科目 / O 摘要 / P 借方 / Q 貸方 / V 請求書リンク / AH Bill Date 用の日付（10月のファイルでは見出し「請求書/摘要確認」。「need cutoff」「no cutoff needed」などの文字が入ることがある） / AJ FA QB ref#（入っていれば QB 取込済み）。

- 新しい GL ファイルを受け取ったら、まず1〜3行目の見出しを取り、列の並びが上と同じか確かめる。
- A:U と V:AL は別々に取るので、行がずれていないかを確かめる。AJ の「27-1234」などの番号が、同じ行の A列の取引No. と一致するかで見る。V:AL には GL より下の行に古いデータが残っていることがあるが、A:U の行数までしか使わない。

## Vendor Contact List の確認（ユーザー指示・必ず守る）

Vendor Contact List は、ユーザーが QB に Vendor を登録するたびに出し直す。**古いリストで探さないこと。** 次のときは、作業を始める前に「最新の Vendor Contact List はこれでよいですか？」とユーザーにリンクを確認する。前回使ったリンクと、その最終行の出力日時を添える。
- 新しい月の Bills を作り始めるとき
- Supplier が見つからず、探し直すとき
- ユーザーに QB への Vendor 登録をお願いしたあと（登録が済んだら、新しいリストのリンクをもらう）

受け取ったリストは、最終行の出力日時と、前のリストから増えた名前を見て、新しいかどうかを確かめる。前と同じ内容なら、そのことをユーザーに伝える（QB 登録前に出力した可能性がある）。

## 手順

1. **データを取る。** Sheets の `get_values` で次の4つを取得する。結果が大きいとファイルに保存されるので、そのファイルを作業フォルダにコピーして使う（JSON の形は `{"values": [...]}`）。
   - GL `A1:U40000` → `gl_au.json`
   - GL `V1:AL40000` → `gl_val.json`（AH・AJ は必ずこの時点の最新を使う。ユーザーが途中で更新することがある）
   - Chart of Accounts `A1:F3000` → `coa.json`
   - Vendor Contact List `A1:F4000`（ユーザーに確認した最新版）→ `vendors.json`
   - 月次管理_カード `A1:N200` の C列 → `--done` に渡す番号
2. **スクリプトを実行する。** 2026年10月以降の標準形：
   ```bash
   python3 .claude/skills/saasant-bills-from-gl/scripts/build_bills.py \
     --gl-au gl_au.json --gl-val gl_val.json --coa coa.json --vendors vendors.json \
     --month 2026/10 --done "<月次管理_カードのGL取引No. 空白区切り>" \
     --fy-prefix --include-no-cutoff \
     --overrides .claude/skills/saasant-bills-from-gl/overrides/2026-10.json \
     --out output/SaaSant_Bills_2026-10.xlsx
   ```
   - 新しい月は、overrides を空の `{}` から始め、決まったことを `overrides/YYYY-MM.json` に足して作り直す。
   - 2026年9月を作り直すときは `--month 2026/9 --irregular-27 --overrides overrides/2026-09.json` を使う（`--fy-prefix` と `--include-no-cutoff` は付けない）。
   - 出力は `Bills` シートと確認用シート。中身がないシートは作られない。

   | 確認用シート | 中身 |
   |---|---|
   | 未確定_Supplier | Supplier が1件に決まらない |
   | 黄色_Expense Account | QB 科目の候補が複数ある |
   | 黄色_仮払消費税 | 対応する経費の行がない仮払消費税 |
   | 確認_Tax Code | 税コードが決まらない |
   | 確認_Bill Date複数 | 1つの Bill に日付が複数ある |
   | 確認_マイナス金額 | Bill の合計がマイナスかゼロ |
   | 確認_Bill Date離れている | Bill Date が対象月から半年以上離れている |
   | 確認_AJ一部入力 | AJ 列が一部の行だけ入っている |
   | 確認_Supplier名がリストにない | Supplier 名がリストの表記と一字一句同じでない |
   | 除外_Bill Date | AH 列のせいで外した Bill |
   | 除外_AJ入力済 | QB 取込済みで外した Bill |
   | 空欄_Memo | 請求書リンクがない（空欄のままでよい） |
3. **ユーザーに件数を報告し、確認用シートの中身を1件ずつ質問する。** 一度に全部聞かない。決まったことは `overrides/YYYY-MM.json` に書いて作り直す。
4. **Supplier を目で見直す。** 自動判定が間違うことがある。全 Bill の「Supplier ／ GL の取引先 ／ 摘要の先頭」を並べて、明らかに違うものがないか確かめる。2026年10月に実際にあった間違い：
   - 中国の物流会社に銀行名や別会社が入った（摘要の綴りがリストと違った）
   - 資金移動の手数料に自社名が入った
   - (EV) 付きと付かない同名の Vendor の、付かないほうが選ばれた
5. **送る前に最終チェックをする。** 次の点を確かめ、見つかったものはユーザーに確認する。
   - Supplier がリストに一字一句あるか
   - Bill No・日付・税コードの形
   - Bill ごとの金額が GL の支払額と合っているか
   - マイナス金額がないか
   - 1つの Bill の日付が複数でないか
   - Bill Date が対象月から離れすぎていないか
6. **確認が全部終わったら**、ユーザーの指示どおり黄色を消し、確認用シートを消して `Bills` だけにする。
7. xlsx は `output/` に置き（`.gitignore` 済み。会計データなのでコミットしない）、`SendUserFile` で送る。
8. 新しく決めたこと（ルール・各月の判断）は、このスキルと `overrides/YYYY-MM.json` に書き足してコミットする。

## スクリプトがやっていること（ルール）

- **対象の取引:** 21科目（`docs/saasant-format.md` の表）を含む取引No. が対象。取引No. 全体で「21科目＋仮払消費税＝未払金／普通預金」になり、ほかの科目を含まないものだけを使う。合わなければ摘要ごとに同じ判定をする。GL取引日（列B）が対象月のものだけで、作成済みカード取引は除く。
- **「other expenses」の意味（ユーザー指示、2026/12）:** 「other expenses」＝ SaaSant で入力する21科目のこと。GL の AJ 列に「other expenses」と書いてある月（2026年5月）もあるが、**書いていないこともある**。「other expenses の SaaSant データを作って」と言われたら、AJ の文字があるかどうかではなく21科目で判定する（AJ に「other expenses」の印がある月は `--select-aj "other expenses"` も使える）。
- **AJ列（FA QB ref#）:** 取引のすべての行に値があれば、QB 取込済みなので除外する（`除外_AJ入力済`）。一部の行だけ入っていれば残して `確認_AJ一部入力` に出す（2026年9月の 26-9003 はユーザーの判断で削除）。
- **Bill No:** 1つの取引No. = 1 Bill、21科目の行 = 1明細。
  - 基本は `26-<取引No>`。
  - **2026/10/1〜2027/9/30 の取引は `27-<取引No>`**（ユーザー指示）。`--fy-prefix` を付けると、GL取引日から会計年度で頭を付ける（10/1〜翌9/30 → 翌年の下2桁）。
  - overrides のキーもこの番号にする。
- **Supplier:** GL列F（取引先）か列O（摘要）から、Vendor Contact List の A列の名前を探す（`scripts/supplier_match.py`）。
  - 表記ゆれは無視する：漢字・全角/半角カナ・ひらがな、小さい字（ッ→ツ）、㈱/株式会社/(株)/カ)、(OP)(EV)(AP)(Vendor) などの付記、記号・スペース。
  - カッコ内のカナ読み（例：「㈱Like fit (ライクフィット) (Vendor)」のライクフィット）でも探す。
  - 英字の長い社名は、綴りが少し違っても探す（例：摘要の FORWORDING / GUANDONG → リストの FORWARDING / GUANGDONG）。
  - 摘要に EV があり、(EV) 付きと付かない同名の Vendor があるときは (EV) 付きを選ぶ。
  - 自社（テンフィールズファクトリー）と、「don't use」「likely duplicative」の名前は使わない。
  - **名前はリストの表記そのまま**を入れる。前後の空白も含む（例：「大阪ガス (OP)　」の末尾の全角スペース。ユーザー指示）。
  - 1件に決まらなければ空欄にして `未確定_Supplier` に出す。
  - **銀行手数料**は、引き落とし口座（普通預金の補助科目）の銀行名を Supplier にする。対象は、取引先が空欄で、科目が支払手数料（または租税公課）、摘要が手数料・FB/EB・WEBビジネス・Admin・残高証明・ATM・印紙・テスウリヨウなどの行。紹介手数料は除く。
    - 銀行名の例：（株）三井住友銀行、奈良信用金庫、（株）南都銀行、（株）りそな銀行、（株）京都銀行、京都中央信用金庫、PT Bank Maybank Indonesia Tbk (OP)
    - 印紙代も同じ扱い（26-5790 → 奈良信用金庫）
    - 水道光熱費など手数料以外の行には使わない（27-11270 の水道料金は「名古屋市上下水道局 (OP)」）
- **Bill Date:** GL列AH の日付（`YYYY/MM/DD`）。
  - 1つの Bill で日付が複数ある、または「09/30 = 2,950 / 10/04 = 422」「need cutoff」「need to check」のような文字が入っていれば、その Bill を除外する（`除外_Bill Date`）。ユーザーは「除外でOK、不要」と判断した。
  - 例外は下の「no cutoff needed」。
- **Memo:** GL列V の請求書リンク（`?usp=...` は外す。リンクが2つあれば半角スペースでつなぐ）。空欄はそのまま。
- **Global Tax Calculation:** すべて `TaxInclusive`。
- **Expense Account:** Chart of Accounts を「科目＋補助＋部門＋取引先」→「科目＋補助」→「科目」の順に引く。
  - 候補が複数なら既定（租税公課→2600、荷造運賃→2800、イベント費→3700、研修採用費→2400）を入れ、行を黄色にして `黄色_Expense Account` に出す。
  - 毎回ユーザーに確認する。下の「各月の判断」も参照。
- **Expense Description:** 摘要＋半角スペース＋取引No.。
- **Expense Line Amount:** 科目の金額＋対応する仮払消費税（摘要・税区分・インボイスが同じ行）。対応する明細がない仮払消費税（インボイス調整金など）があれば、その Bill を黄色にして `黄色_仮払消費税` に出す。これまではユーザーの判断で Bill ごと削除した（26-9303、27-12856）。
- **Expense Tax Code:** GL列G（税区分）と列H（インボイス）で決める。QB の税コード一覧（ユーザー確認済み）は次のとおり。

  | 税区分 | 列H 空欄 | 80%控除 | 70%控除 |
  |---|---|---|---|
  | 課仕 10% | `Tax rate 10%` | `Tax rate 7.843%` | `Tax rate 6.976%` |
  | 課仕 (軽)8% | `Tax rate 8%` | `Tax rate 6.299%` | `Tax rate 5.469%` |

  対象外・非仕・輸仕 → `Tax rate 0%`。2026年10月から「70%控除」が出てくる。
- **その他のチェック:** マイナス金額の Bill（返金など）、対象月から半年以上離れた Bill Date、1つの Bill に日付が複数あるものは、黄色にするか確認用シートに出す。

## AH「no cutoff needed」（`--include-no-cutoff`）

経費の行がすべて「日付＋no cutoff needed」（「not cutoff needed」も同じ）の Bill は、除外せずに入れる。Bill Date はその日付。
- この書き方は2026年9月と10月に出てくる。ユーザーの指示で、9月・10月とも含めた。ほかの月で出てきたら確認する。
- 行ごとに日付が違うと、1つの Bill に日付が複数できる。スクリプトは黄色にして `確認_Bill Date複数` に出すので、ユーザーに1件ずつ確認し、`bill_date` で1つにそろえる。
- 「need cutoff」「need to check」、日付が複数、no cutoff の行とほかの行が混ざっている Bill は、除外のままでよい（ユーザー確認済み）。

## overrides（手動で決めたこと）

`overrides/YYYY-MM.json` に月ごとに残す。キーは Bill No（その月の番号。9月は `26-`、10月以降は `27-`）。

| キー | 例 | 意味 |
|---|---|---|
| `supplier` | `{"27-11578": "（株）生駒市衛生社"}` | Bill の Supplier を固定する |
| `split_by_line` | `["27-12794"]` | 明細が別々の人・会社への支払い。Bill No は同じまま、行ごとに Supplier を決める |
| `line_supplier` | `{"27-12858": {"アイ・ステーション": "㈱アイ・ステーション (EV)"}}` | 摘要にその文字を含む行だけ Supplier を固定する |
| `account` | `{"27-9805": "7000-1000-3700 Event hosting fee"}` | Bill の全行の Expense Account を決める |
| `account`（MF科目ごと） | `{"27-9187": {"荷造運賃": "6000-1000-1703 Import charges - EV"}}` | その MF 科目の行だけ変える（同じ Bill の支払手数料の行などは変えない） |
| `bill_date` | `{"27-12853": "2026/10/31"}` | Bill Date を指定の日付にする |
| `highlight` | `["27-9805"]` | 決まったあとも黄色のまま残す。ユーザーは最後に目視で確認したいので、科目を決めた Bill は黄色を消さない。消すのはユーザーに言われてから |
| `drop` | `["27-9673"]` | ユーザーが「表から削除」と言ったもの |

## 各月の判断（同じ取引が出てきたら参考にし、ユーザーに確認する）

**2026年9月**（`overrides/2026-09.json`）
- Supplier の固定：
  - 26-5917 → 大同生命保険（株）(OP)
  - 26-6044 → ソニー生命保険（株）(OP)
  - 26-9008 → （株）生駒市衛生社
  - 26-9298 → シムラ ヨシコ（GL は志村 芳子）
- 26-8977（広告宣伝費3人分）は人ごとに分けた。
- 削除したもの：
  - 26-7161（ダーツ大会アルバイト23人分）
  - 26-9303（インボイス調整金のみの仮払消費税）
  - 26-9003（AJ一部入力）
  - 9103（need cutoff と混在）
- イベント費などの候補が複数ある科目は、既定のままでよいとされた。
- 特例 `--irregular-27`（9月だけ）：
  - GL取引日が月末で、経費の行の相手科目がすべて未払金 → Bill No を `27-`（相手が「諸口」のものは対象外）
  - 「no cutoff needed」の Bill を入れる
- 送ったあとで、27-9305 が「アイ・ステーション」になっていたことに気づいた（正しくは「㈱アイ・ステーション (EV)」）。アップロード済みなので、ユーザーが自分で対応する。

**2026年10月**（`overrides/2026-10.json`）
- Bill No は `27-`。「no cutoff needed」は含めた。
- 9月の判断をそのまま使ったもの：
  - 生駒市衛生社 → （株）生駒市衛生社
  - 志村 芳子 → シムラ ヨシコ
  - 広告宣伝費の個人分（27-12794）は人ごとに分けた（藤原 徹也 → 「藤原 徹也 (フジワラ テツ)」）
- 27-12858 は2社分を行ごとに分けた：㈱エス・コンサルタント (EV)、㈱アイ・ステーション (EV)。
- 新しく QB に登録してもらったもの：DUA GURDEEEP (Vendor)、㈱ホームオール (Vendor)、㈱コスモベンダーエステート (Vendor)。
- イベント費（目視チェック後に確定）：
  - 展示会の出展料・装飾（東京オートサロン、新規事業WEEK）→ `7000-1000-3700 Event hosting fee`
  - ダーツ大会（西大和学園の施設使用料、DARTSLIVE OPEN）→ `6000-1000-2900 Sport Events Cost`
- 荷造運賃：
  - EV の中国側輸出諸費用（SHANGHAI LIFAN、GUANGDONG SEAYOND）→ `6000-1000-1703 Import charges - EV`
  - 日本側の輸入通関料（TW国際物流）→ `7000-1000-2800` のまま
- Bill Date：
  - 27-9805 → 2027/01/17
  - 27-12858・27-12853・27-11684 → 2026/10/31（27-11684 の AH は「2027/12/10」だった）
  - 27-11598・27-12611 は行ごとの日付のまま
- 削除したもの：
  - 27-12856（インボイス調整金のみの仮払消費税）
  - 27-9673（USEN の返金 −100）
- 結果：143件・222行・58,477,665円。

## Supplier が見つからないとき

1. スクリプトの候補を見て、Vendor Contact List を全列（Supplier・Full name・電話・メール・住所）で、表記を変えて探す。
2. 証憑（GL列Vのリンク先 PDF）を Drive の `read_file_content` で読み、正式名・住所・電話・振込先口座・口座名義で探し直す。
3. それでもなければ、ユーザーに「リストにない」と伝え、QB 登録用の名前を提案する。
   - **登録名は「正式名 (Vendor)」**（例：「㈱日本発電工業 (Vendor)」「DUA GURDEEEP (Vendor)」「㈱ホームオール (Vendor)」）。(EV) ではなく (Vendor) を付ける（ユーザー指示）。
   - 登録が済んだら、新しい Vendor Contact List のリンクをもらって探し直す。
4. 人の名前を登録してもらうときは、QB Vendor インポート形式の CSV（UTF-8 BOM付き）を作る。
   - 列：Display Name, Full name, Company, Email, Phone, Street, City, State, ZIP, Country
   - 表記は既存に合わせて「姓 名 (Vendor)」。

## 進め方の注意

- ユーザーは日本語でやり取りする経理担当者。確認は1件ずつ、どれにするか選べる形で聞く。
- 「問題ないよね？」と聞かれたら、手順4・5のチェックを実際にかけてから答える。見落としがあれば正直に伝える。
- 大量の書き込みは Google Sheets コネクタでは重い（1回100行程度）ので、成果物は xlsx で作って送る。
- 作業の途中でユーザーが GL（AH・AJ列）や Vendor Contact List を更新することがある。再判定するときは取り直す。
