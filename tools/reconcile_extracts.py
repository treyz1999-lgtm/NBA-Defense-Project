"""Compare packaged extract values with independent Pandas rank calculations."""
import json
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];root=ROOT/'docs/evidence';inventory=json.loads((root/'tableau-extract-inventory.json').read_text());tables={}
for item in inventory['tables']:tables[Path(item['export']).name]=pd.read_csv(ROOT/item['export'])
data=pd.read_csv(ROOT/'nba_final_dataset_2006_2025.csv');checks=[]
def check(name,passed,**details):checks.append(dict(name=name,passed=bool(passed),**details))
metrics=[('W','W_rank',False),('ORtg','ORtg_rank',False),('DRtg','DRtg_rank',True),('NRtg','NRtg_rank',False),('SRS','SRS_rank',False),('Pace','Pace_rank',False),('Offense Four Factors_eFG%','Offense_Four_Factors_eFG_rank',False),('Offense Four Factors_ORB%','Offense_Four_Factors_ORB_rank',False),('Offense Four Factors_TOV%','Offense_Four_Factors_TOV_rank',True),('Defense Four Factors_DRB%','Defense_Four_Factors_DRB_rank',False),('Defense Four Factors_TOV%','Defense_Four_Factors_TOV_rank',False)]
ranked=next(df for df in tables.values()if 'W_rank'in df.columns)
keys=['Season','Franchise'];merged=data.merge(ranked,on=keys,suffixes=('_source','_extract'),validate='one_to_one')
for metric,column,asc in metrics:
    expected=data.groupby('Season')[metric].rank(method='min',ascending=asc)
    lookup=data[keys].copy();lookup['expected']=expected
    got=lookup.merge(ranked[keys+[column]],on=keys,validate='one_to_one')
    check('600 seasonal ranks: '+metric,(got.expected==got[column]).all(),rows=len(got))
champ=ranked[ranked.Championship==1];averages=next(df for df in tables.values()if 'Average_Rank'in df.columns)
top=next(df for df in tables.values()if 'Top_5_Count'in df.columns)
def label(m):return m.replace('_',' ')
for metric,column,_ in metrics:
    name=label(metric);avg=averages.loc[averages.Metric==name,'Average_Rank'];freq=top.loc[top.Metric==name]
    check('champion mean rank '+metric,len(avg)==1 and abs(float(avg.iloc[0])-float(champ[column].mean()))<1e-8)
    check('champion top3/top5 '+metric,len(freq)==1 and int(freq.Top_3_Count.iloc[0])==int((champ[column]<=3).sum()) and int(freq.Top_5_Count.iloc[0])==int((champ[column]<=5).sum()))
numeric_deltas={c:float((merged[c+'_source']-merged[c+'_extract']).abs().max())for c in data.columns if c not in keys and c+'_extract'in merged.columns}
check('ranked extract shared values match with numeric tolerance',len(merged)==600 and all(v<1e-9 for v in numeric_deltas.values()),absoluteTolerance=1e-9,maxAbsoluteDifferences=numeric_deltas)
embedded=next(df for df in tables.values()if 'Team'in df.columns and 'Finals_Appearance'in df.columns)
try:
    pd.testing.assert_frame_equal(data.sort_values(keys).reset_index(drop=True),embedded[data.columns].sort_values(keys).reset_index(drop=True),check_dtype=False,check_exact=False,rtol=1e-9,atol=1e-9)
    same=True
except AssertionError:same=False
check('packaged raw 600-row snapshot reconciles final CSV',same,relativeTolerance=1e-9,absoluteTolerance=1e-9)
out={'layer':'read-only packaged Hyper snapshots vs independent Pandas RANK semantics; not MySQL or Tableau UI execution','checks':checks,'summary':{'checks':len(checks),'passed':sum(c['passed']for c in checks),'failed':sum(not c['passed']for c in checks)},'limitations':['Original five named CSV exports remain identical and were not overwritten.','This verifies ranked-team and champion mean/top3/top5 snapshots; finals-advantage/round-mean extracts not fully independently reconciled.','No causal/predictive or dashboard-interaction claim.']}
(root/'extract-reconciliation.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print(out['summary'])
raise SystemExit(int(any(not c['passed']for c in checks)))
