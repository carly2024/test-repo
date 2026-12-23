import sys, importlib.util, openpyxl
from openpyxl.utils import get_column_letter
spec = importlib.util.spec_from_file_location("bw", "/home/user/test-repo/.claude/skills/baito-furikomi-monthly-sheet/scripts/build_workbook.py")
bw = importlib.util.module_from_spec(spec); spec.loader.exec_module(bw)
D="/tmp/claude-0/-home-user-test-repo/fe120515-4792-5112-86f6-d84ee933bfb8/scratchpad/oct/"
# (file, site tab, account tab, [source columns pasted to H..K], is_sun)
jobs=[
 ("s1002.xlsx","太陽光9月25日現場別振込","太陽光9月25日振込",[1,2,3,4],True),
 ("m1002.xlsx","メンテナンスアルバイト給与9月25日振込（現場別）","メンテナンスアルバイト給与10月2日振込（経理提出）",[1,2,3,5],False),
 ("s1002.xlsx","太陽光10月2日現場別振込","太陽光10月2日振込",[1,2,3,4],True),
 ("m1002.xlsx","メンテナンスアルバイト給与10月2日振込（現場別）","メンテナンスアルバイト給与10月2日振込（経理提出）",[1,2,3,4],False),
]
for d in ["1009","1016","1023","1030"]:
    for pre,sun in (("s",True),("m",False)):
        jobs.append((f"{pre}{d}.xlsx",None,None,[1,2,3,4],sun))
out=openpyxl.Workbook(); out.remove(out.active)
cache={}
for f,st,at,cols,sun in jobs:
    wb=cache.setdefault(f,openpyxl.load_workbook(D+f))
    if st is None:
        site=[n for n in wb.sheetnames if "現場別" in n]; acct=[n for n in wb.sheetnames if "現場別" not in n]
        assert len(site)==1 and len(acct)==1,(f,wb.sheetnames)
        st,at=site[0],acct[0]
    s,a=wb[st],wb[at]
    ws=out.create_sheet(s.title[:31])
    sr,sc=bw.last(s,lambda c:c.row),bw.last(s,lambda c:c.column)
    # account table rows: up to the 総計 row
    ar=0
    for r in range(1,a.max_row+1):
        if a.cell(r,1).value is not None: ar=r
        if a.cell(r,1).value=="総計": break
    for r in range(1,sr+1):
        for c in range(1,sc+1): bw.copy_cell(s.cell(r,c),ws.cell(r,c))
    for r in range(1,ar+1):
        for j,c in enumerate(cols):
            bw.copy_cell(a.cell(r,c),ws.cell(r,bw.PASTE_COL+j))
    for r in range(2,ar+1):
        v=ws.cell(r,11).value
        if isinstance(v,str) and v.startswith("="):
            ws.cell(r,11).value=sum(ws.cell(q,11).value for q in range(2,r) if isinstance(ws.cell(q,11).value,(int,float)))
    widths=bw.WIDTHS_SUN if sun else bw.WIDTHS_MNT
    for j,w in enumerate(widths,1): ws.column_dimensions[get_column_letter(j)].width=w/7
    for col,w in bw.WIDTHS_PASTE.items(): ws.column_dimensions[col].width=w/7
    for r in range(1,max(sr,ar)+1): ws.row_dimensions[r].height=bw.ROW_HEIGHT_PT
    for r in range(2,sr+1): ws.cell(r,4).number_format=bw.COMMA
    for r in range(2,ar+1): ws.cell(r,11).number_format=bw.COMMA
    tot=[ws.cell(r,11).value for r in range(1,ar+1) if ws.cell(r,8).value=="総計"]
    stot=[s.cell(r,4).value for r in range(1,sr+1) if any(str(s.cell(r,c).value or "")=="総計" for c in (1,2,3))]
    print(ws.title,"| 貼付",ar,"行 総計K=",tot,"| 現場別総計D=",stot[-1:] )
out.save(D+"2026年10月.xlsx")
