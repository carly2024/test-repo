# SaaSant フォーマット（QuickBooks 取込用テンプレート）

原本スプレッドシート: https://docs.google.com/spreadsheets/d/1rfk-UQ6TCmDPvXnqTuxyM2cUyQJEpHAMt5sTmoBdTP0/edit
タイトル: `SaasAnt_Excel_Transactions_Global_Template-Simple (original)`

## 主に使うタブ: `Journal Entries_YYYY-MM`（月ごとに1タブ）

| 列 | 見出し | 内容・例 |
|---|---|---|
| A | Journal No | 取引ごとの番号。同じ仕訳の行は同じ番号。例 `26-9696-1`（年2桁-カード下4桁-連番） |
| B | Journal Date | `YYYY/MM/DD` 例 `2026/09/10` |
| C | Memo | 証憑（明細PDF）の Google Drive リンク |
| D | Account | `勘定科目コード 英語科目名` 例 `7000-1000-1300 Consumable expense` |
| E | Debit Amount | 借方金額（数値、カンマなし） |
| F | Credit Amount | 貸方金額（数値、カンマなし） |
| G | Description | 摘要（明細の利用先表記をそのまま＋カード下4桁）例 `Ａｍａｚｏｎ．ｃｏ．ｊｐMinatoku 9696` |

仕訳の組み方（カード明細の例）:
- 費用行（借方）と `1000-2000-3000 Consumption tax receivable (input tax)`（仮払消費税・借方）をペアで並べる
- 最後にカード勘定（貸方）で合計を計上。例 `2000-2000-1105 UC Card`
- 1つの Journal No 内で借方合計＝貸方合計

## `月次管理_カード` タブ（照合管理）

列: 対象月 / カード / GL取引No. / GL税込（費用＋消費税） / GL消費税 / 明細件数 / 明細合計 / 差額 / SaasAnt 仕訳数 / SaasAnt カード計上額 / 状況 / 明細ファイル / SaasAnt タブ / 備考

- カード: パーチェシング / UCカード / Amex
- 差額 0 で状況「一致」。SaasAnt タブ欄に `Journal Entries_YYYY-MM` を書く

## その他のタブ（SaaSant 標準テンプレートの見出し）

- **Bills**: Bill No, Supplier, Bill Date, Mailing Address Line 1, Memo, Global Tax Calculation, Expense Account, Expense Description, Expense Line Amount, Expense Tax Code
- **Class**: Name, Parent Class
- **Items**: Name, Type, SKU, Price/Rate, Sales Description, Purchase Description, Cost, Income Account, Expense Account, Category, Inventory Asset Account, Initial Quantity On Hand, As Of Date, Sales Tax Included, Sales Tax Code, Purchase Tax Included, Purchase Tax Code
- **Purchase Orders**: PO No, Vendor, Purchase Order Date, Mailing Address Line 1, Shipping Address Line 1, Memo, Global Tax Calculation, Product/Service, Product/Service Description, Product/Service Quantity, Product/Service Rate, Product/Service Amount, Product/Service Tax Code
- **Bank Statement**: Date, Description, Payee, Account, Amount（出金はマイナス）
- **Receive Payment**: Ref No, Payment Date, Customer, Payment method, Deposit To Account Name, Invoice No, Amount
- **Refund Receipts**: Refund Receipt No, Customer, Refund Receipt date, Refunded From, Payment method, Billing Address Line 1, Memo, Message displayed on refund receipt, Email, Global Tax Calculation, Product/Service, Product/Service Description, Product/Service Quantity, Product/Service Rate, Product/Service Amount
- **Sales Receipts**: Sales Receipt No, Customer, Sales Receipt Date, Deposit To, Payment method, Billing Address Line 1, Shipping Address Line 1, Message displayed on sales receipt, Email, Global Tax Calculation, Product/Service, Product/Service Description, Product/Service Quantity, Product/Service Rate, Product/Service Amount, Product/Service Tax Code
- **Time Activities**: Name, Date, Hours, Minutes, Description, Service, Hourly Rate
- **Vendor Credits**: Ref No, Vendor, Mailing Address Line 1〜3, City, Postal Code, Country, Country Subdivision Code, Accounts Payable Account Name, Payment Date, Memo, Global Tax Calculation, Expense Account, Expense Description, Expense Line Amount, Expense Billable Status, Expense Markup Percent, Expense Customer, Expense Class, Expense Tax Code, Line Item, Line Item Description, Line Item Quantity, Line Item Rate, Line Item Amount, Line Item Billable Status, Line Item Tax Code, Line Item Markup Percent, Line Item Customer, Line Item Class, Location, Currency Code, Exchange Rate
- **Accounts**: Name, Account Type, Account Subtype, Account Number, Parent Account, Description, Opening Balance, Opening Balance Date, Currency Code
- **Vendors**: Display Name As, Title, First/Middle/Last Name, Suffix, Company, Print On Check As, Billing Address Line 1〜3, City, Postal Code, Country, Country Subdivision Code, Notes, Email, Phone, Mobile, Fax, Other, Website, Terms, Opening Balance, Account No, Tax ID, Currency Code
- **Employee**: Title, First/Middle/Last Name, Suffix, Display Name As, Print On Check As, Address Line 1〜3, City, Postal Code, Country, Country SubDivision Code, TSN, Employee No, Email, Phone, Mobile, Billable Time, Billing Rate, Gender, Hired Date, Released Date, Birth Date
- **Deposits**: Deposit No, Date, Deposit To Account, Received From, Global Tax Calculation, Line Account, Line Description, Line Payment Method, Line Ref No, Line Amount, Line Class, Line Tax Code, Line Tax Applicable On, Memo, Cash back goes to, Cash back memo, Cash back amount, Location, Currency Code, Exchange Rate, Linked Transaction Type, Linked Transaction Number

## SaaSant で入力する勘定科目（21科目）

出典: 「MF勘定科目_担当割り振り表」 https://docs.google.com/spreadsheets/d/1c-Czzmi4IdiV3IqolaveDzGoqpL5YAz2-rvuIe0AxBg/edit
→ `担当割り振り` タブで E列「Transaction Type」が **④ Other expenses** のもの。ただし **「未払金」「その他未払金」は除く**。
（担当: FA Owner = YS、10FF Owner = Louisa、候補 Louisa, Carly）

| 表No. | MF 勘定科目 | QB（SaaSant の Account 表記） | 備考（表で併用されている QB 科目） |
|---|---|---|---|
| 3 | 備品・消耗品費 | `7000-1000-1300 Consumable expense` | |
| 6 | 保険料 | `7000-1000-2500 Insurance fee` | |
| 7 | 会議費 | `7000-1000-3300 Conference expense` | |
| 14 | 雑損失 | `8000-3000-1100 Other losses` | |
| 23 | 支払手数料 | `7000-1000-4000 Other charges` | |
| 27 | 通信費 | `7000-1000-3000 Telecommunication` | |
| 28 | 水道光熱費 | `7000-1000-1200 Water and utility costs` | |
| 30 | 広告宣伝費 | `7000-1000-2700 Advertising expense` | |
| 31 | 旅費交通費 | `7000-1000-2900 Travelling expense` | |
| 35 | 租税公課 | `7000-1000-2600 Taxes and public duty` | 内容により `7000-1000-2700 Advertising expense` / `7000-1000-4000 Other charges` |
| 38 | 車両費 | `7000-1000-1400 Vehicle costs` | |
| 39 | 荷造運賃 | `7000-1000-2800 Shipping and handling` | EV の中国側輸出諸費用は `6000-1000-1703 Import charges - EV` |
| 45 | 衛生費 | `7000-1000-3200 Cleaning fee` | |
| 47 | 諸会費 | `7000-1000-2000 Membership expense` | |
| 48 | イベント費 | `7000-1000-3700 Event hosting fee` | スポーツイベントは `6000-1000-2900 Sport Events Cost` |
| 52 | 福利厚生費 | `7000-1000-1700 Welfare expense` | |
| 55 | 雑費 | `7000-1000-3900 Miscelleneous expense` | 綴りは QB 側のまま |
| 56 | 接待交際費 | `7000-1000-4300 Entertainment fee` | |
| 59 | 研修採用費 | `7000-1000-2400 Training recruitment fee` | 表では `7000-1000-1200 Water and utility costs` も併記 |
| 60 | 修繕費 | `7000-1000-2100 Repair costs` | |
| 97 | 新聞図書費 | `7000-1000-3500 Subscription fee` | |

**⚠ 要注意科目（租税公課・荷造運賃・イベント費）**
この3科目は MF の1科目に対して QB 科目が複数ありうる。機械的に既定の QB 科目にせず、明細・証憑の中身を見て振り分けること。判断がつかないものは確定させず、ユーザーに確認する。
- **租税公課**: 原則 `7000-1000-2600 Taxes and public duty`。中身によって `7000-1000-2700 Advertising expense` / `7000-1000-4000 Other charges` になる場合あり
- **荷造運賃**: 原則 `7000-1000-2800 Shipping and handling`。EV の中国側輸出諸費用は `6000-1000-1703 Import charges - EV`
- **イベント費**: 原則 `7000-1000-3700 Event hosting fee`。スポーツイベント関連は `6000-1000-2900 Sport Events Cost`

計上日の考え方（同ファイル `other expenses考え方` タブより）:
- 利用期間がある請求は期間の最終日で判断して計上月を決める。月をまたぐ場合は日割りで按分（例: 8/17〜10/15 の 4,642円 → 8/17〜9/30 分 4,642×45/60≒3,482、10/1〜10/15 分 4,642×15/60≒1,160）
- 税金（1期・2期分など）は支払期限ではなく実際に払った日で計上

費用以外で使う科目（参考）:
- `1000-2000-3000 Consumption tax receivable (input tax)` 仮払消費税
- `1000-5000-3002 Amount due from employee` 従業員立替金
- `2000-2000-1104 Platinum Business American Express Card` Amex
- `2000-2000-1105 UC Card` UCカード

## GL から SaaSant 仕訳を作る手順（抽出ルール）

元データ: MF 総勘定元帳（例「総勘定元帳_JulAugSep2026」の `★総勘定元帳_YYYYMMDD` タブ）。GL は1仕訳が「費用科目行・仮払消費税行・相手科目行」に分かれて並ぶ。

1. 対象: 上記21科目のどれかを含む 取引No.
2. 取引No. 単位で「21科目の金額（借方−貸方）＋ 仮払消費税（借方−貸方）＝ 未払金／普通預金（貸方−借方）」が一致し、ほかの科目（現金・売掛金・材料仕入など）を含まないものだけを採用。取引No. 全体で合わなければ摘要ごとに同じ判定をする
3. 作成済みのカード取引（`月次管理_カード` に載っている GL取引No.）は除く
4. 科目変換は「MF勘定科目_担当割り振り表」の `Chart of Accounts` タブ（勘定科目＋補助科目＋部門＋取引先 → QB code）を使う
   - 普通預金: 補助科目の先頭3桁の口座番号で `1000-1000-20xx` を引く
   - 未払金（カード以外の取引先）: `2000-1000-1000 Account payable`
   - 仮払消費税: `1000-2000-3000 Consumption tax receivable (input tax)`
5. Journal No は `26-<取引No>`、Memo は GL の「請求書」列のリンク、Description は摘要
6. 要注意科目・QB 候補が複数・口座が見つからない・FA IMPORT 欄に記載あり（取込済みの可能性）は、別シート「要確認」に出す

## Bills フォーマットで作る場合のルール（2026年9月分で確定）

対象: GL 列B（取引日）が対象月のもの。抽出条件は上の「GL から SaaSant 仕訳を作る手順」と同じ。1つの取引No. = 1つの Bill、21科目の行 = 1明細。

| 列 | 入れる値 |
|---|---|
| Bill No | `26-<GL取引No>` |
| Supplier | Vendor Contact List（https://docs.google.com/spreadsheets/d/1G4SJrSGVnWjCfS8Od05yGqirobVt68p3kKOLHdEZeLY/edit）の列A「Supplier」の名前。GL 列F（取引先）か列O（摘要）で確定する。漢字・全角/半角カナ・ひらがな、㈱/株式会社/(株)/カ) などの表記ゆれ、(OP)(EV)(AP) などの付記を無視して照合。"don't use" と "likely duplicative" の付いた名前は使わない |
| Bill Date | GL 列AH の日付。1つの Bill で日付が複数ある、または「09/30 = 2,950 / 10/04 = 422」「need cutoff」のような文字が入っているものは **Bill ごと除外** して別リストに出す |
| Memo | GL 列V（請求書リンク）。空欄はそのまま |
| Global Tax Calculation | すべて `TaxInclusive` |
| Expense Account | 21科目の QB 科目。候補が複数あるものは行を黄色にする |
| Expense Description | 摘要（列O）＋半角スペース＋取引No. |
| Expense Line Amount | 科目の金額＋それに対応する仮払消費税（同じ摘要・税区分・インボイスの行） |
| Expense Tax Code | 課仕 10%＋列H空欄 → `Tax rate 10%`／課仕 10%＋列H「80%控除」→ `Tax rate 7.843%`／対象外・非仕・輸仕 → `Tax rate 0%` |

銀行手数料（振込手数料・EB/FB手数料・WEBビジネス・銀行管理手数料・海外送金手数料など、取引先が空欄のもの）は、引き落とし口座（普通預金の補助科目）の銀行名を Vendor Contact List の表記で Supplier に入れる（例: （株）三井住友銀行、奈良信用金庫、（株）南都銀行、PT Bank Maybank Indonesia Tbk (OP)、（株）りそな銀行）。

どの明細にも対応しない仮払消費税がある Bill は、行を黄色にする。Supplier が決まらないものは空欄にして別リストに出す。

手順とスクリプトはスキル `.claude/skills/saasant-bills-from-gl/` にまとめてある。Vendor Contact List はユーザーがそのつど最新版を渡す（2026/12時点: https://docs.google.com/spreadsheets/d/1JH0wot68rZnYzX71-6IUsyaenHLQUnDKaYprvqTfb5Y/edit ）。GL列AJ（FA QB ref#）が入っている取引は QB 取込済みなので除外する。
