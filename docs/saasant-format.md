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
