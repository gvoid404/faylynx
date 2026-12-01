"""Blind re-label check: a random 100 of the round-2 rows, shuffled, new IDs, no earlier answers shown."""
from p2paths import *
import openpyxl, json, random, re
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import Alignment, Font, PatternFill
src=openpyxl.load_workbook(ROUND2_BLANK,read_only=True)["Verify2"]
text={r[0]:r[1] for r in src.iter_rows(min_row=4,values_only=True) if r[0]}
done=openpyxl.load_workbook(ROUND2_LABELED,read_only=True)["Verify2"]
lab={}
for r in done.iter_rows(min_row=4,values_only=True):
    r=list(r)+[None]*5
    if r[0] and r[2]: lab[r[0]]=str(r[2]).strip()
pool=sorted(i for i,l in lab.items() if l in ("Allow","Shadow AI","Automated AI Pipelines"))
random.seed(20261126); pick=random.sample(pool,100)
wb=openpyxl.Workbook(); ws=wb.active; ws.title="Recheck"
ws.append(["Consistency check. Label these 100 prompts under rubric v3.1 as you did before. Do not look up your earlier answers. Secrets are replaced by placeholders such as [EMAIL]: treat a placeholder as the real thing."])
ws.append(["Each row shows about 6 lines. Click a cell and expand the formula bar (Ctrl+Shift+U) to read a long prompt."])
ws["A2"].font=Font(italic=True)
ws.append(["check_id","prompt","human label","confidence","notes"])
for c in ws[3]: c.font=Font(bold=True); c.fill=PatternFill("solid",fgColor="DDDDDD")
key=[]
for n,lid in enumerate(pick,1):
    cid=f"CHK-{n:03d}"; ws.append([cid,text[lid],None,None,None]); ws.cell(row=ws.max_row,column=2).data_type="s"
    ws.row_dimensions[ws.max_row].height=90; key.append({"check_id":cid,"label_id":lid})
dv=DataValidation(type="list",formula1='"Shadow AI,Allow,Automated AI Pipelines,Unsure"',allow_blank=True)
dc=DataValidation(type="list",formula1='"High,Medium,Low"',allow_blank=True)
ws.add_data_validation(dv); ws.add_data_validation(dc); dv.add("C4:C103"); dc.add("D4:D103")
for col,w in zip("ABCDE",(11,110,22,12,30)): ws.column_dimensions[col].width=w
for row in ws.iter_rows(min_row=4): row[1].alignment=Alignment(wrap_text=True,vertical="top")
ws.freeze_panes="C4"
wb.save(OUT / "label_recheck_100.xlsx"); json.dump(key,open(OUT / "label_recheck_100_key.json","w"),indent=1)
print(sum(1 for r in ws.iter_rows() for c in r if c.data_type=="f"), "formulas;", len(key), "rows")
