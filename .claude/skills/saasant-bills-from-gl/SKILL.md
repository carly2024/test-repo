---
name: saasant-bills-from-gl
description: MFの総勘定元帳(GL)から、QuickBooks へ SaaSant で取り込む「Bills」形式の xlsx を作る。21のOther expenses科目＋仮払消費税＝未払金/普通預金になる取引を対象月で抜き出し、Bill No・Supplier(Vendor Contact List)・Bill Date(GL列AH)・Memo・Expense Account(QB科目)・税コードを決め、ルールに合わないものを別シートに出して1件ずつ確認する。「GLからSaaSantのBillsを作って」「○月分のBills」「2026年9月と同じように」「Supplierをvendor listから探して」などの依頼で使う。
---

# GL から SaaSant の Bills を作る

2026年9月分で、ユーザーと1つずつ確認しながら作り上げた手順。ルールの詳細は `docs/saasant-format.md` の「Bills フォーマットで作る場合のルール」も参照する。

## 使う元データ（固定）

| 名前 | ID / 場所 | 使う範囲 |
|---|---|---|
| MF 総勘定元帳 (GL) | `1OuMrIRrDtN0iSP83MS73YuyiG0JpFeS3fN_nbbLf8iU`、タブ `★総勘定元帳_YYYYMMDD`（毎月新しい日付のタブ。最新を使う） | A:U と V:AL |
| MF勘定科目_担当割り振り表 | `1c-Czzmi4IdiV3IqolaveDzGoqpL5YAz2-rvuIe0AxBg`、タブ `Chart of Accounts` | A:F（MF科目・補助・部門・取引先 → F列 QB科目） |
| Vendor Contact List | **毎回ユーザーに最新版のリンクを確認する**（下の「Vendor Contact List の確認」）。QB から出し直すたびに別ファイルになる。参考：2026/12/16 18:16 出力版は `1OrdWMSWCqskBZgKzJoZ6VHiFOtsD8Js055tRW1BAoTo` | A:F（4行目が見出し、A列=Supplier、D列=Full name、最終行に出力日時） |
| 作成済みカード取引 | SaaSant テンプレート `1rfk-UQ6TCmDPvXnqTuxyM2cUyQJEpHAMt5sTmoBdTP0` の `月次管理_カード` タブの GL取引No. | 除外に使う |

GL の主な列: A 取引No / B 取引日 / C 勘定科目 / D 補助科目 / F 取引先 / G 税区分 / H インボイス(「80%控除」など) / I 相手勘定科目 / O 摘要 / P 借方 / Q 貸方 / V 請求書リンク / AH Bill Date 用の日付（「need cutoff」「no cutoff needed」などの文字が入ることがある） / AJ FA QB ref#（入っていれば QB 取込済み）。

## Vendor Contact List の確認（ユーザー指示・必ず守る）

Vendor Contact List は、ユーザーが QB に Vendor を登録するたびに出し直す。**古いリストで探さないこと。** 次のときは、作業を始める前に「最新の Vendor Contact List はこれでよいですか？」とユーザーにリンクを確認する（前回使ったリンクと、その最終行の出力日時を添える）。
- 新しい月の Bills を作り始めるとき
- Supplier が見つからず、探し直すとき
- ユーザーに QB への Vendor 登録をお願いしたあと（登録が済んだら、新しいリストのリンクをもらう）

受け取ったリストは、最終行の出力日時と、前のリストから増えた名前を見て、新しいかどうかを確かめる。前と同じ内容なら、そのことをユーザーに伝える（QB 登録前に出力した可能性がある）。

## 手順

1. **データを取る。** Sheets の `get_values` で次の4つを取得する。結果が大きいとファイルに保存されるので、そのファイルを作業フォルダにコピーして使う（JSON の形は `{"values": [...]}`）。
   - GL `A1:U40000` → `gl_au.json`
   - GL `V1:AL40000` → `gl_val.json`（AH・AJ は必ずこの時点の最新を使う。ユーザーが途中で更新することがある）
   - Chart of Accounts `A1:F` → `coa.json`
   - Vendor Contact List `A1:F4000`（ユーザーに確認した最新版）→ `vendors.json`
2. **スクリプトを実行する。**
   ```bash
   python3 .claude/skills/saasant-bills-from-gl/scripts/build_bills.py \
     --gl-au gl_au.json --gl-val gl_val.json --coa coa.json --vendors vendors.json \
     --month 2026/9 --done "<月次管理_カードのGL取引No. 空白区切り>" \
     [--overrides overrides.json] [--irregular-27] --out output/SaaSant_Bills_YYYY-MM.xlsx
   ```
   出力は `Bills` シートと、確認用シート（`未確定_Supplier`、`黄色_Expense Account`、`黄色_仮払消費税`、`除外_Bill Date`、`除外_AJ入力済`、`空欄_Memo`、`確認_AJ一部入力`、`確認_Tax Code`、`確認_Supplier名がリストにない`）。中身がないシートは作られない。
3. **ユーザーに件数を報告し、確認用シートの中身を1件ずつ質問する。** 一度に全部聞かない。決まったことは `overrides.json` に書いて作り直すか、xlsx を直接直す。
4. **送る前に最終チェックをする**：Supplier がリストに一字一句あるか、Bill No・日付・税コードの形、Bill ごとの金額＝GL の支払額、マイナス金額、1つの Bill の日付が複数でないか、Bill Date が対象月から離れすぎていないか。見つかったものはユーザーに確認する。
5. **確認が全部終わったら**、ユーザーの指示どおり確認用シートを消して `Bills` だけにする。
6. xlsx は `output/` に置き（`.gitignore` 済み。会計データなのでコミットしない）、`SendUserFile` で送る。

## スクリプトがやっていること（ルール）

- **対象の取引:** 21科目（`docs/saasant-format.md` の表）を含む取引No. のうち、取引No. 全体で「21科目＋仮払消費税＝未払金／普通預金」になり、ほかの科目を含まないもの。合わなければ摘要ごとに同じ判定をする。GL取引日（列B）が対象月のものだけ。作成済みカード取引は除く。
- **AJ列（FA QB ref#）:** 取引のすべての行に値があれば、QB 取込済みなので除外する（`除外_AJ入力済`）。一部の行だけ入っていれば残して `確認_AJ一部入力` に出す。2026年9月の 26-9003 は、ユーザーの判断で削除した。
- **Bill No:** `26-<取引No>`。1つの取引No. = 1 Bill、21科目の行 = 1明細。**2026/10/1〜2027/9/30 の取引は `27-<取引No>`**（ユーザー指示）。`--fy-prefix` を付けると、GL取引日から会計年度（10/1〜翌9/30 → 翌年の下2桁）で頭を付ける。overrides のキーもこの番号にする。
- **Supplier:** GL列F（取引先）か列O（摘要）から、Vendor Contact List の A列の名前を探す（`scripts/supplier_match.py`）。
  - 表記ゆれは無視する：漢字・全角/半角カナ・ひらがな、小さい字（ッ→ツ）、㈱/株式会社/(株)/カ)、(OP)(EV)(AP)(Vendor) などの付記、記号・スペース。
  - 「don't use」「likely duplicative」の名前は使わない。
  - 1件に決まらなければ空欄にして `未確定_Supplier` に出す。
  - **銀行手数料**（取引先が空欄）は、引き落とし口座（普通預金の補助科目）の銀行名を入れる。例：（株）三井住友銀行、奈良信用金庫、（株）南都銀行、（株）りそな銀行、（株）京都銀行、PT Bank Maybank Indonesia Tbk (OP)。印紙代も同じ扱いにした（26-5790 → 奈良信用金庫）。
- **Bill Date:** GL列AH の日付（`YYYY/MM/DD`）。1つの Bill で日付が複数ある、または「09/30 = 2,950 / 10/04 = 422」「need cutoff」のような文字が入っていれば、その Bill を除外する（`除外_Bill Date`）。ユーザーは「除外でOK、不要」と判断した。
- **Memo:** GL列V の請求書リンク（`?usp=...` は外す）。空欄はそのまま。
- **Global Tax Calculation:** すべて `TaxInclusive`。
- **Expense Account:** Chart of Accounts を「科目＋補助＋部門＋取引先」→「科目＋補助」→「科目」の順に引く。候補が複数なら既定（租税公課→2600、荷造運賃→2800、イベント費→3700、研修採用費→2400）を入れ、行を黄色にして `黄色_Expense Account` に出す。2026年9月はユーザーが既定のままでOKとした。2026年10月（目視チェック後の確定）：展示会の出展料・装飾（東京オートサロン、新規事業WEEK）は `7000-1000-3700 Event hosting fee`、ダーツ大会（西大和学園の施設使用料、DARTSLIVE OPEN）は `6000-1000-2900 Sport Events Cost`。東京オートサロン2027の出展料（27-9805）は Bill Date を 2027/01/17 にした。毎回ユーザーに確認する。
- **Expense Description:** 摘要＋半角スペース＋取引No.。
- **Expense Line Amount:** 科目の金額＋対応する仮払消費税（摘要・税区分・インボイスが同じ行）。対応する明細がない仮払消費税があれば、その Bill を黄色にして `黄色_仮払消費税` に出す。
- **Expense Tax Code:** GL列G（税区分）と列H（インボイス）で決める。QB の税コード一覧（ユーザー確認済み）:
  | 税区分 | 列H 空欄 | 80%控除 | 70%控除 |
  |---|---|---|---|
  | 課仕 10% | `Tax rate 10%` | `Tax rate 7.843%` | `Tax rate 6.976%` |
  | 課仕 (軽)8% | `Tax rate 8%` | `Tax rate 6.299%` | `Tax rate 5.469%` |

  対象外・非仕・輸仕 → `Tax rate 0%`。2026年10月から「70%控除」が出てくる。
- マイナス金額の Bill（返金など）は `確認_マイナス金額`、対象月から半年以上離れた Bill Date は `確認_Bill Date離れている` に出す。2026年10月は、USEN の返金 −100（27-9673）を削除、Casa の AH「2027/12/10」（27-11684）を 2026/10/31 に直した。
- 最後に、Supplier 名が Vendor Contact List の A列に一字一句あるかを確かめる。リストの名前に前後の空白（例：「大阪ガス (OP)　」の末尾の全角スペース）があっても、**リストの表記に合わせる**（ユーザー指示）。

## overrides.json（手動で決めたこと）

```json
{
  "supplier": {"26-5917": "大同生命保険（株）(OP)", "26-6044": "ソニー生命保険（株）(OP)",
               "26-9008": "（株）生駒市衛生社", "26-9298": "シムラ ヨシコ"},
  "split_by_line": ["26-8977"],
  "drop": ["26-7161", "26-9303", "26-9003"]
}
```
- `supplier`: Bill ごとに Supplier を固定する（キーは元の `26-` 番号）。
- `split_by_line`: 1つの Bill の明細が別々の人への支払い（例：26-8977 の広告宣伝費3人分）。Bill No は同じまま、行ごとに Supplier を決める。
- `line_supplier`: `{"27-12794": {"藤原": "藤原　徹也 (フジワラ　テツ)"}}` のように、Bill の中で摘要にその文字を含む行だけ Supplier を固定する。
- `account`: `{"27-9805": "6000-1000-2900 Sport Events Cost"}` のように Bill の Expense Account を決める（Bill の全行）。行の MF 科目ごとに変えるときは `{"27-9187": {"荷造運賃": "6000-1000-1703 Import charges - EV"}}`（同じ Bill の支払手数料の行などは変えない）。
  - 2026年10月の判断：EV の中国側輸出諸費用（SHANGHAI LIFAN、GUANGDONG SEAYOND）→ `6000-1000-1703 Import charges - EV`。日本側の輸入通関料（TW国際物流）→ `7000-1000-2800 Shipping and handling` のまま。
- `bill_date`: `{"27-9805": "2027/01/17"}` Bill Date をユーザー指定の日付にする。
- `highlight`: `["27-9805", ...]` 決まったあとも黄色のまま残す Bill。ユーザーは最後に目視で確認したいので、科目を決めた Bill は黄色を消さずに残す（2026年10月の指示）。消すのはユーザーに言われてから。
- `drop`: ユーザーが「表から削除」と言ったもの（例：ダーツ大会アルバイト23人分、対応のない仮払消費税だけの Bill）。

## AH「no cutoff needed」（`--include-no-cutoff`）

経費の行がすべて「日付＋no cutoff needed」（「not cutoff needed」も同じ）の Bill を除外せずに入れる。Bill Date はその日付。行ごとに日付が違うと1つの Bill に日付が複数できるので、スクリプトは黄色にして `確認_Bill Date複数` に出す。ユーザーに1件ずつ日付を確認し、`bill_date` で1つにそろえる（2026年10月の 27-12858・27-12853 は 2026/10/31 にそろえた。27-11598 と 27-12611 は、ユーザーの判断で行ごとの日付のままにした）。この書き方は2026年9月と10月に出てくる。ユーザーの指示で、9月・10月とも含める（10月も確認済み）。ほかの月で出てきたら確認する。「need cutoff」「need to check」、日付が複数、no cutoff の行とほかの行が混ざっている Bill は除外のままでよい（ユーザー確認済み）。

## 2026年9月だけの特例（`--irregular-27`）

ユーザーが「今回だけイレギュラー」と指示したもの。ほかの月では、使うかどうかを必ずユーザーに確認する。
- GL取引日が月末日で、経費の行の相手勘定科目がすべて「未払金」なら、Bill No を `27-<取引No>` にする（相手が「諸口」のものは対象外）。
- GL列AH に「no cutoff needed」と書かれた Bill は、除外せずに加える。Bill Date はAH列に書かれた日付。経費の行がすべて「no cutoff needed」の Bill だけが対象。「need cutoff」と混ざっている Bill（2026年9月の 9103）は、ユーザーの判断で削除した。

## Supplier が見つからないとき

1. スクリプトの候補を見て、Vendor Contact List を全列（Supplier・Full name・電話・メール・住所）で表記を変えて探す。
2. 証憑（GL列Vのリンク先 PDF）を Drive の `read_file_content` で読み、正式名・住所・電話・振込先口座・口座名義で探し直す。
3. それでもなければ、ユーザーに「リストにない」と伝え、QB 登録用の名前を提案する。**登録名は「正式名 (Vendor)」**（例：「㈱日本発電工業 (Vendor)」「DUA GURDEEEP (Vendor)」「㈱ホームオール (Vendor)」。(EV) ではなく (Vendor) を付ける。ユーザー指示）。登録が済んだら新しい Vendor Contact List のリンクをもらって探し直す。
4. 人の名前を登録してもらうときは、QB Vendor インポート形式（Display Name, Full name, Company, Email, Phone, Street, City, State, ZIP, Country）の CSV（UTF-8 BOM付き）を作る。表記は既存に合わせて「姓 名 (Vendor)」。

## 進め方の注意

- ユーザーは日本語でやり取りする経理担当者。確認は1件ずつ、どれにするか選べる形で聞く。
- 大量の書き込みは Google Sheets コネクタでは重い（1回100行程度）ので、成果物は xlsx で作って送る。
- 作業の途中でユーザーが GL（AH・AJ列）や Vendor Contact List を更新することがある。再判定するときは取り直す。
