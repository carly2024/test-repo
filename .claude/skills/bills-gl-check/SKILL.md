---
name: bills-gl-check
description: QuickBooks取込用のBillsタブ(例「Bills_2026-07」「Bills_2026-08」)の各行を、GL(総勘定元帳)・Vendor Contact List・MF勘定科目_担当割り振り表と照合し、Bill No・Supplier・Bill Date・Expense Account・Expense Description・Expense Line Amount・Expense Tax Code の7項目について、合わない行を項目ごとにリストアップする。「Billsタブをチェックして」「BillsをGLと照合して」「前回と同じ確認をして」などの依頼で使う。参照先の場所と、照合のきまり(Tax Codeの4パターンなど)を定めている。
---

# BillsタブのGL照合チェック

## 何をするか
Billsブックの指定タブ(例:`Bills_2026-07`、`Bills_2026-08`)の全行を、GLなどと照合する。合わない行は**項目ごとに分けて**リストアップする(まずBill Dateだけで合わないもの、次にSupplierだけで合わないもの、…)。
- 不明点があれば、**1つずつ**質問する。
- シートは読むだけにする。ハイライトや修正は、依頼されたときだけ行う(下記「依頼があったときの作業」)。

## 参照先(固定)
| 名前 | リンク | 使う列 |
|---|---|---|
| GL 5月 | https://docs.google.com/spreadsheets/d/1AmmIhJFZEVT53D-XeFnWKSDd-f5IGPWV1UWjBmeKYMU/edit | タブ「★総勘定元帳」(sheetId `282431555`)。列AHは「請求書/摘要確認」で、Billの対象外の行には「対象外」と入っている |
| GL 6月 | https://docs.google.com/spreadsheets/d/1zZUk5fn0EDTywn9ehfeRJE3X1gQA6XBMjLI5hr0KfNE/edit | タブ「★総勘定元帳」(sheetId `2113735525`)。「総勘定元帳（使用しない）」タブは使わない |
| GL 7〜9月 | https://docs.google.com/spreadsheets/d/1OuMrIRrDtN0iSP83MS73YuyiG0JpFeS3fN_nbbLf8iU/edit | タブ「★総勘定元帳_YYYYMMDD」(2026年12月時点は「★総勘定元帳_20261202」、sheetId `2131811920`) |
| GL 10月 | https://docs.google.com/spreadsheets/d/1_8nHM9QT0Rcv_MLuEBGOxG_NpSnQAVDuAFujoUjwsg8/edit | タブ「総勘定元帳_20261211_1428」(sheetId `1109977570`)。列AHは「請求書/摘要確認」で、日付のあとに改行+`not cutoff needed` などのメモが付くことがある |
| Vendor Contact List | https://docs.google.com/spreadsheets/d/1G4SJrSGVnWjCfS8Od05yGqirobVt68p3kKOLHdEZeLY/edit | Sheet1の見出し「Supplier」の列(実際は**列A**。依頼文では「列B」と書かれることがある) |
| MF勘定科目_担当割り振り表 | https://docs.google.com/spreadsheets/d/1c-Czzmi4IdiV3IqolaveDzGoqpL5YAz2-rvuIe0AxBg/edit | タブ「担当割り振り」の列B(MF Account)・列C(QB account) |
| Billsブック(2026年の例) | https://docs.google.com/spreadsheets/d/12gwyRWTFh6bTbQpHiCUMRq4Fy34GZ2XS-jnqGG9TJUk/edit | タブ「Bills_YYYY-MM」 |

- Billsタブの月に合わせて、GLのブックを選ぶ(7月・8月のBillsなら「GL 7〜9月」)。GLのブック名やタブ名が更新されていることがあるので、`get_spreadsheet`(`fields: ["sheets.properties"]`)でタブを確かめる。
- GLの列:A=取引No、B=取引日、C=勘定科目、G=税区分、H=インボイス、O=摘要、P=借方金額、Q=貸方金額、AH=日付(Bill Dateの照合先)。

## 確認するところ(7項目)
| 項目 | 合っている条件 |
|---|---|
| Bill No | 「26-」+GLの取引No(列A)の形で、GLにその取引Noがある |
| Supplier | Vendor Contact Listの「Supplier」列にある(完全一致) |
| Bill Date | 対応するGLの費用行の**列AH**の日付と同じ(`2026/07/31` と `2026/7/31` は同じとみなす) |
| Expense Account | 「担当割り振り」の**列C**にその科目がある。さらに、その行の**列B**がGLの**列C**(勘定科目)と同じ。列Cのセルは複数行に分かれていて、同じ科目が複数の行にある(例:7000-1000-4000は支払手数料にも租税公課にもある)ので、どれか1行で合えばよい |
| Expense Description | GLの**列O(摘要)+改行+半角スペース+取引No**(例:`…7月分` + `\n 3229`) |
| Expense Line Amount | Bill Noごとの合計が、GLの同じ取引Noの**未払金(または預金)**の額と同じ |
| Expense Tax Code | 下の4パターンのとおり |

### Expense Tax Code の4パターン(依頼者に確認済み)
| GL 列G(税区分) | GL 列H | Bills の Tax Code |
|---|---|---|
| 課仕 10% | (空欄) | Tax rate 10% |
| 課仕 10% | 80%控除 | Tax rate 7.843% |
| 対象外 | | Tax rate 0% |
| 非仕 | | Tax rate 0% |

- 7.843% または 6.299% のときは、GLの列Hに必ず「80%控除」がある(6.299%は (軽)8% の80%控除)。
- 材料仕入(食材など)は消費税8%のことがある。GLの仮払消費税がちょうど8%で、列Hが空欄なら **Tax rate 8%** で正しい(2026年10月分で確認)。QBには「Tax rate 5.469%」(8%の70%控除)もあるが、列Hに控除の記載がなければ使わない。
- この4パターン(と6.299%)にない税区分が出たら、勝手に判定せず依頼者に聞く。

## Billsの行とGLの行の対応づけ
- 1つのBill Noに複数行あるときは、GLの同じ取引Noのうち、**列AHに日付が入った費用行**(仮払消費税・未払金・預金以外)と1行ずつ対応させる。摘要(列O)が同じ行を優先する。
- Billの1行の金額は「GLの費用行の金額+その消費税(仮払消費税の行)」になっている。

## 金額が合わないときの、よくある理由(報告にそえる)
- **材料仕入などの行(列AHが空欄)が、もともとBillsの対象外**。送料だけがBillになっている取引に多い(野口れんこん、ニハゼ、Japan Sheep Trade、HIT MATE、えこりん村など)。これは毎月出る、想定内の差。
- **列AHが別の日付の行がBillにない**(例:アンドパッドの月額利用料、列AH=2027/5/10)。
- **インボイス調整金**で未払金が減っている(仮払消費税の貸方。例:EV紹介料の個人)。
- 理由ごとに分けて報告する。依頼者が直したら、該当の行だけをもう一度照合する。

## 手順
1. 依頼から、Billsブックと対象タブを確認する。タブの月に合うGLのブックとタブを決める。
2. データを読む。GLは約8万行あるので、列を分けて読む(結果はファイルに保存される)。
   - GL:`A1:J80000`、`O1:Q80000`、`AH1:AH80000` を `get_values` で1つずつ読む。
   - Bills:`get_spreadsheet`(`includeGridData: true`、`ranges: ["Bills_YYYY-MM!A1:J1000", …]`、`fields: ["sheets.properties.title", "sheets.data.startRow", "sheets.data.rowData.values.formattedValue"]`)で読む。複数タブを1つのファイルにまとめて読める。
   - Vendor Contact List:`Sheet1!A1:B5000` を `get_values` で読む。
   - 担当割り振り:`担当割り振り!A1:C998` を `get_spreadsheet`(`includeGridData: true`)で読む。
   - 結果が画面に直接返ってきた(ファイルに保存されなかった)ときは、自分で打ち直さない。`get_spreadsheet` の `includeGridData` で読み直すと、大きい結果になってファイルに保存される。
3. 照合する:
   ```
   python3 -I scripts/check_bills.py \
     --gl-aj <GL A:J のファイル> --gl-oq <GL O:Q のファイル> --gl-ah <GL AH のファイル> \
     --bills <Bills のファイル> --tabs Bills_2026-07,Bills_2026-08 \
     --vendors <Vendor のファイル> --accounts <担当割り振り のファイル> --text
   ```
   `--text` を外すとJSONで出る。項目ごとに不一致の行(タブ・行番号・Bill No・GLの行番号・値)が並ぶ。
4. 項目ごとに、表にして報告する。
   - **件数0の項目も「0件」と書く。**
   - `ExpenseDescription_空白のみ` は、GLの摘要の末尾のスペースや改行がBillsで消えているだけのもの。エラーとは**別枠**で件数と例を伝え、エラー扱いにするか依頼者に聞く。
   - `ExpenseLineAmount` は、`why`(差額の理由)で分けて報告する。
   - `ExpenseTaxCode` で「4パターンにない税区分」が出たら、依頼者に聞く。
5. 不明点は1つずつ質問する。

## 依頼があったときの作業
- **オレンジのハイライト**:Billsタブの該当行の列A〜Jに、`update_spreadsheet` の `repeatCell` で背景色 `{"red":1,"green":0.6,"blue":0}` を付ける。外すときは `cell: {"userEnteredFormat": {}}`、`fields: "userEnteredFormat.backgroundColorStyle"`。オレンジはイレギュラーな対応で、ふだんは付けない。依頼者が自分で外すこともある。
- **体裁の修正**(例:Expense Descriptionの `\n3229` を `\n 3229` にする):`update_values` で、そのセルだけを書き直す。
- 書いたあとは必ず読み直して、値・色が意図どおりか確かめてから報告する。行を追加・削除すると行番号がずれるので、書く前にA列を読んで行番号を確かめる。

## Bill No を GL の列AJに書き込む
「このデータの列A(Bill No)をGLのAJ列に書き込んで」という依頼のとき。Billsのデータは、SaasAntのテンプレート(例「SaasAnt_Excel_Transactions_Global_Template-Simple (5) Jul2026」、タブ「Bills_2026-07」)で届くことが多い。

### きまり(依頼者に確認済み。2026年5月分・7月分〜10月分で実施)
- GLの列AJ「FA QB ref#」に、Bill No を**そのままの形**(例 `26-5841`)で書く。列AJの既存の値(`26-310` など)と同じ形。
- 書く行:取引No(Bill No の `26-` の後ろ)が同じGLの行のうち
  - 費用の行(Billの各行に対応する行。列AHに日付がある)
  - 列Cが**未払金**の行
  - 列Cが**仮払消費税**の行
- **書かない行**:
  - 列Cが**材料仕入**の行と、**その消費税の行**(摘要=列Oが材料仕入の行と同じ仮払消費税の行)。
  - **預金払いの取引の、普通預金・現金の行**(2026年10月分で確認)。銀行手数料など、未払金を通さず預金から直接払った取引は未払金の行がなく、代わりに普通預金の行がある。そこには書かず、費用と仮払消費税の行だけに書く。同じ取引Noに関係のない入金の行(例:27-8879のソファ生駒の売上金入金)が入っていることもある。
  - **列AHが「対象外」の費用行**と、それと**摘要(列O)が同じ仮払消費税・未払金の行**(2026年5月分で確認)。例:26-49503 ㈱朝日ネットは、同じ取引Noに支払手数料(列AH=日付、Billあり)と工事原価(列AH=対象外、Billなし)があり、工事原価・その消費税・その未払金の3行には書かなかった。
- 列AJに「**Team Louisa☆**」「**other expenses**」が入っていても、**上書きしてよい**(other expensesは2026年5月分で確認)。それ以外の値(別のBill Noなど)が入っていたら、書く前に依頼者に聞く。
- **1つの取引Noを複数のBill Noに分けたとき**は、全部のBill Noを**改行でつないで**1つのセルに書く(「/」は付けない。2026年5月分で確認)。例:ナット㈱の年額プランを、9月までの分 `26-49570`(Bill Date 2026/9/30)と10月以降の分 `27-49570`(Bill Date 2027/4/30)に分けたとき、費用・仮払消費税・未払金の3行に `26-49570⏎27-49570` と書いた。このときBillsのチェックでは、Bill Date・Descriptionの末尾の期間・Bill Noごとの金額が「合わない」と出るが、意図どおりの分け方なら問題なし(合計がGLの未払金と一致するかを見る)。
- 書き込み前に、対象・件数・上書きする行を確認する。上のきまりで判断できない新しいケース(GLに取引Noがない、列AHが空欄の費用行がある、費用の行の数がBillの行数と合わない、など)が出たら、書く前に1つずつ聞く。きまりどおりなら、そのまま書いてよい。

### 手順
1. Billsのデータを読む:`get_spreadsheet`(`includeGridData: true`、`ranges: ["Bills_YYYY-MM!A1:J1000"]`、`fields: ["sheets.data.rowData.values.formattedValue"]`)。
2. GLを読む(GLのデータはおよそ4万行目まで。行数は `get_spreadsheet` の `gridProperties` ではなく、実際のデータで確かめる):
   - `★総勘定元帳_YYYYMMDD!A1:C40000`
   - `★総勘定元帳_YYYYMMDD!O1:O40000`
   - `★総勘定元帳_YYYYMMDD!AH1:AJ40000`
   - GLタブの sheetId を `get_spreadsheet`(`fields: ["sheets.properties.sheetId", "sheets.properties.title"]`)で取る(7〜9月のGLは `2131811920`)。
3. 対象を洗い出し、リクエストを作る:
   ```
   python3 -I scripts/write_bill_no.py --bills <Bills> --gl-ac <A:C> --gl-o <O> --gl-ahaj <AH:AJ> \
     --sheet-id <GLのsheetId> --plan plan.json --requests requests.json
   ```
   件数・書かない行・上書きする行・要確認の行が表示される。きまりから外れるものがあれば、ここで依頼者に聞く。
4. **`update_values` で書く**。スクリプトに `--values values.json` を付けると、書く範囲と値が出る(間が40行以上空くところで分けてある)。各要素の `range` の頭にGLのタブ名を付け(例 `総勘定元帳_20261211_1428!AJ5121:AJ5138`)、`values` をそのまま渡す。値のない行は `null` で、`update_values` は `null` のセルを飛ばすので既存の値は消えない(結果の `updatedCells` が、その範囲で書く行数と同じになる)。
   - `update_spreadsheet` の `repeatCell`(`--requests` で作るもの)は、7〜9月のGLでは効いたが、**10月のGLでは「success」と返るのに何も書き込まれなかった**。`repeatCell` を使うのは、少ない行で試して読み直し、書けたと確かめてからにする。
5. `AJ1:AJ40000` を読み直して照合する:
   ```
   python3 -I scripts/write_bill_no.py --plan plan.json --verify <読み直したAJ> --gl-ahaj <書く前のAH:AJ>
   ```
   「対象の全行が一致」「対象外で値が変わった行が0」を確かめてから報告する。
6. 報告:書いた行数(費用・未払金・仮払消費税の内訳)、上書きした「Team Louisa☆」「other expenses」の行数、書かなかった行(材料仕入とその消費税、預金・現金の行、列AHが「対象外」の行)の件数。
- Billsがスプレッドシートではなく **xlsxファイル** で届くこともある(例 `SaaSant_Bills_2026-05.xlsx`)。そのときは openpyxl で読み(`data_only=True`)、`{"values": [[...], ...]}` の形のJSONにしてから `--bills` に渡す。日付のセルは `YYYY/MM/DD` の文字にする。ファイルには「空欄_Memo」「確認_Bill Date離れている」など、作成者のメモのタブが付いていることがあるので、中身も見て報告にそえる。

## 源泉税つき仕訳(JE)・立替営業経費のBillなど、別形式の取込ファイル
通常のBillsタブとは別に、作成者が個別に作ったSaasAnt取込ファイル(xlsx)が届くことがある(2026年12月に確認)。
- 例1:`SaasAnt_JE_源泉所得税_給与以外_202606-09.xlsx`(Journal Entry。Journal No は `OS-YYMMDD-取引No`。費用・仮払消費税・未払金・預り金(源泉所得税)の行)
- 例2:`SaasAnt_Bill_立替営業経費_202605-09.xlsx`(Bill。Bill No は `BILL26`+取引No、Supplier「立替金・社員」。旅費交通費と仮払消費税を別の行に立て、どちらも Tax rate 0%、TaxExcluded。QBの4月分 `BILL2645545` に合わせた形)
- どちらも、最後の列に作成者の「確認メモ(取込対象外)」が付き、ほかに「ピックアップ」「QB照合」などのメモのタブが付いていることがある。中身を読んで報告にそえ、確認メモの列は取込前に削除するよう伝える。

### チェックするところ
1. **借方=貸方**:Journal No / Bill No ごとに合計が一致するか(JE)。Billなら、Bill Noごとの合計がGLの未払金と一致するか。
2. **GLとの照合**:取引No・日付・科目ごとの金額が、該当月のGLと一致するか。
3. **源泉税**:10.21%で合っているか。司法書士・土地家屋調査士は(支払額−1万円)×10.21%。預り金の科目は、GLの補助科目が「所得税(ﾌﾟﾛﾌﾟﾚｲﾔｰ他)」なら `2000-2000-1006 Sponsorship 所得税（プロプレイヤー）`、「所得税」なら `2000-2000-1003 Withholding tax 所得税`。
4. **科目**:担当割り振りの列B(GLの科目)→列C(QB科目)と合うか。2026年12月に見つかった例:
   - 支払手数料が「7000-1000-1900 Legal and professional fees」になっていた(担当割り振りでは「7000-1000-4000 Other charges」)→依頼者に確認。
   - 未成工事支出金コンテナが「1000-3000-4000 Uncompleted construction expenses - Container」になっていた(1000-3000-4000 は Digital Signage。Containerの科目は担当割り振りにない)→依頼者に確認。
   - 「Inventory:」「Other current assets:」などの親科目付きの名前。これまでのBillsでは付けていないので、QBの正式名と合っているか確認を促す。
5. **Name / Supplier**:最新のVendor listに完全一致であるか(作成者のメモに「QBにない」とあっても、最新リストにあれば問題なし)。
6. **Due Date**(Bill):Terms Net 30 なら Bill Date + 30日。
7. **二重計上**:メモに「Kento修正版Billファイルに同じ取引あり」などとあれば、どちらか一方だけを取り込むよう必ず伝える。
- 列AHに日付がない取引(「他対応分」「ウィリアム担当」「対象外」など)は、Bill Date をGLの取引日と照合する。

### 列AJへの書き込み(依頼者に確認済み。2026年12月に実施)
- 書く値は、そのファイルの **Journal No / Bill No をそのまま**(例 `OS-260731-2065`、`BILL2649476`)。
- 書く行は、**その取引Noの全行**:費用・仮払消費税・未払金・**預り金**・**未成工事支出金**など(通常のBillsのきまりと違い、預り金の行や在庫科目の行にも書く)。
- 列AJの「**other expenses**」「**要確認**」は上書きしてよい。
- **列AJの文字色だけ黒にする**。費用の行は列Cと列AJが赤文字になっていることが多いが、**列Cは赤のまま残す**(依頼者の指示。列Cまで黒にしてしまい、戻したことがある)。
- 書き方:`update_spreadsheet` の `updateCells` で、1セルずつ `userEnteredValue` と `userEnteredFormat.textFormat.foregroundColor` / `foregroundColorStyle`(黒 `{"red":0,"green":0,"blue":0}`)を同時に書く(`fields: "userEnteredValue,userEnteredFormat.textFormat.foregroundColor,userEnteredFormat.textFormat.foregroundColorStyle"`)。6月・7〜9月・5月のGLで効いた。
- 書く前に、対象の行の列A(取引No)・列C(科目)・列AJを読んで、行の位置がずれていないかを確かめる。書いた後は列AJを読み直し、対象の行が一致し、それ以外の行の列AJが変わっていないことを確かめる。文字色は `effectiveFormat.textFormat.foregroundColor` で確かめる(黒は `{}` と返る)。

## 「not needed」のBillsファイル(2026年10月分〜)
GL 10月の列AJに「not needed」と入っている費用の取引を、Billにしたファイル(例 `SaaSant_Bills_2026-10_not-needed.xlsx`)が届く。チェックは上の7項目と同じ(`check_bills.py --prefix 27-`)。2026年12月に確認したこと:

### ファイルの見かた
- **Billsタブの黄色の行**は、材料仕入ではない費用のBill(GLの列AJが「not needed」の取引)。**色のない行**は、材料仕入が入ったBill。色は取込に影響しない。
- 材料仕入のBillは、QBの過去の計上(Journal export「10 FIELDS FACTORY CO.,LTD._Journal_…」、https://docs.google.com/spreadsheets/d/1KvqMIi_mnPKcTjcDN0NcLftoUd-SEZn1Ni39Q5lCaCY/edit)と同じ形にする:材料仕入と送料を1つのBillに入れる。科目は `6000-1000-1200 Material purchase`(QB上は「Cost of sales:6000-1000-1200 Material purchase」)と `7000-1000-2800 Shipping and handling`。消費税は材料8%・送料10%。
- 「空欄_Memo」「黄色_Expense Account」などのタブは、作成者の確認メモ。中身が解決していれば取込には不要。修正後のファイルを渡すときは、**Billsタブだけにした版**も渡す。
- 列AHが空欄の費用行(例:健康診断)があると、`check_bills.py` の行の対応がずれて、科目や摘要が「合わない」と出ることがある。摘要(列O)で並べ直して、手で確かめる。

### 報告にそえること
- **相手勘定科目が普通預金の取引**があるか(GLの列I「相手勘定科目」)。あれば取引Noを伝える。未払金だけなら「なし」と伝える。

### 列AJへの書き込み
- **QBに取り込んでから書く**(依頼者の指示)。チェックが終わっても、取込前には書かない。書く前に「QBに取り込みましたか」と確かめる。間違えて先に書いたときは、書いた行を空欄に戻す(元が「not needed」だった行も空欄になるので、そのことを伝える)。
- 書く値は Bill No(例 `27-11383`)。書く行は、その取引Noの費用・仮払消費税・未払金の行。費用の行の「not needed」は上書きしてよい。普通預金・現金の行には書かない。
- このファイルに材料仕入が入っているときは、**材料仕入の行とその消費税の行にも書く**(通常のBillsの「材料仕入の行には書かない」とは違う。依頼者の指示)。
- 10月のGLなので `update_values` で書く(`null` は飛ばされる。空欄に戻すときは `""` を書く)。書いた後は列AJ全体を読み直し、対象の行が一致し、それ以外の行が変わっていないことを確かめる。作業中にほかの人が別の行を書き込むことがある(例:取引No 7288 の99行に「26-7288」)ので、変わった行があれば伝える。
