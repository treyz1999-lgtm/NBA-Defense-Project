"""Offline source/CSV reconciliation and synthetic parser fixtures; no scraping."""
import ast
import contextlib
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import platform
import re
import subprocess
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd
from bs4 import BeautifulSoup,Comment
from pandas.testing import assert_frame_equal

ROOT=Path(__file__).resolve().parents[1];checks=[]
def check(name,passed,**details):checks.append(dict(name=name,passed=bool(passed),**details))
tree=ast.parse((ROOT/'webscraper.py').read_text(encoding='utf-8-sig'))
scope={'pd':pd,'re':re,'StringIO':io.StringIO,'BeautifulSoup':BeautifulSoup,'Comment':Comment}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),'extracted original scraper functions','exec'),scope)
advanced=pd.read_csv(ROOT/'nba_advanced_stats_2006_2025.csv');playoffs=pd.read_csv(ROOT/'nba_playoff_results_2006_2025.csv');final=pd.read_csv(ROOT/'nba_final_dataset_2006_2025.csv')
keys=['Season','Franchise'];data={}
for name,df in [('regularSeason',advanced),('playoffTeamSeason',playoffs),('mergedTeamSeason',final)]:
    data[name]={'rows':len(df),'columns':list(df.columns),'seasonEndingYears':sorted(int(x)for x in df.Season.unique()),'minYear':int(df.Season.min()),'maxYear':int(df.Season.max()),'distinctSeasonFranchise':len(df[keys].drop_duplicates()),'duplicateKeyRows':int(df.duplicated(keys).sum()),'nullCounts':{k:int(v)for k,v in df.isna().sum().items()},'rowsBySeason':{str(k):int(v)for k,v in df.groupby('Season').size().items()}}
    check(name+' key uniqueness',not df.duplicated(keys).any())
check('merged keeps regular season row count',len(final)==len(advanced))
right_only=playoffs[keys].merge(advanced[keys],on=keys,how='left',indicator=True).query('_merge=="left_only"')[keys]
left=advanced.merge(playoffs.drop(columns=['Team']),on=keys,how='left',validate='one_to_one',indicator=True)
playcols=['Playoff_Wins','Playoff_Losses','Round_Reached','Finals_Appearance','Championship']
left[playcols]=left[playcols].fillna(0)
try:assert_frame_equal(left.drop(columns=['_merge']).sort_values(keys).reset_index(drop=True),final.sort_values(keys).reset_index(drop=True),check_dtype=False);matches=True
except AssertionError:matches=False
check('reconstructed normalized left join matches saved final',matches)
check('all playoff keys match regular season',len(right_only)==0,unmatched=right_only.to_dict('records'))
season_validation=[]
for season,df in final.groupby('Season'):
    row={'season':int(season),'teams':len(df),'champions':int(df.Championship.sum()),'finalists':int(df.Finals_Appearance.sum())};season_validation.append(row)
check('30 teams 1 champion 2 finalists each observed season',all(r['teams']==30 and r['champions']==1 and r['finalists']==2 for r in season_validation),actual=season_validation)
check('valid round range',final.Round_Reached.isin([0,1,2,3,4]).all())
fixtures=pd.DataFrame({'text':['Eastern Conference First Round Alpha over Beta (4-1)','Eastern Conference Conference Finals Alpha over Gamma (4-2)','Finals Alpha over Delta (4-3)','Malformed unsupported row']})
parsed=scope['parse_playoff_series'](fixtures,2025)
alpha=parsed.loc[parsed.Team=='Alpha'].iloc[0]
check('series aggregation synthetic known answer',int(alpha.Playoff_Wins)==12 and int(alpha.Playoff_Losses)==6 and int(alpha.Round_Reached)==4 and int(alpha.Championship)==1,actual=parsed.to_dict('records'))
check('malformed series silently skipped',len(parsed)==4)
html='<html><table><tr><th>Visible</th></tr><tr><td>1</td></tr></table><!-- <table><tr><th>Hidden</th></tr><tr><td>2</td></tr></table> --></html>'
with contextlib.redirect_stdout(io.StringIO()):tables=scope['get_all_tables_from_page'](html)
check('visible and comment-hidden table extraction',len(tables)==2 and tables[0].iloc[0,0]==1 and tables[1].iloc[0,0]==2)
check('multi-header flattening',scope['clean_columns']([('Unnamed: 0_level_0','Team'),('Defense Four Factors','DRB%')])==['Team','Defense Four Factors_DRB%'])
try:scope['find_advanced_table']([pd.DataFrame({'Wrong':[1]})]);missing=False
except ValueError:missing=True
check('missing required table rejected',missing)
exports=['average_metric_rankings.csv','champion_top3_top5_frequency.csv','finals_metric_advantage_summary.csv','ranked_team.csv','round_reached_analysis.csv']
hashes={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()for name in exports}
workbook={}
for path in ROOT.glob('*.twbx'):
    with zipfile.ZipFile(path)as archive:
        workbook['archiveMembers']=archive.namelist();workbook['connections']=[]
        for name in archive.namelist():
            if name.endswith('.twb'):
                root=ET.fromstring(archive.read(name))
                workbook['connections'] += [dict(e.attrib)for e in root.iter('connection')]
        workbook['embeddedCsvHashes']={name:hashlib.sha256(archive.read(name)).hexdigest()for name in archive.namelist()if name.endswith('.csv')}
rank=final.copy()
for metric,ascending in [('DRtg',True),('NRtg',False),('W',False)]:rank[metric+'_rank']=rank.groupby('Season')[metric].rank(method='min',ascending=ascending)
champions=rank[rank.Championship==1]
description={metric:{'champions':len(champions),'championsTop5':int((champions[metric+'_rank']<=5).sum()),'averageChampionRank':float(champions[metric+'_rank'].mean())}for metric in ('DRtg','NRtg','W')}
report={'schemaVersion':1,'utc':pd.Timestamp.now(tz='UTC').isoformat(),'baseRevision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'dirty':bool(subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip()),'python':platform.python_version(),'dependencies':{p:importlib.metadata.version(p)for p in ('pandas','beautifulsoup4','lxml')},'layer':'offline committed CSV reconciliation plus original AST-extracted parser functions; synthetic HTML/text; no HTTP/MySQL/Tableau UI execution','checks':checks,'summary':{'checks':len(checks),'passed':sum(c['passed']for c in checks),'failed':sum(not c['passed']for c in checks)},'datasets':data,'join':{'regularRows':len(advanced),'playoffRows':len(playoffs),'matchedRegularKeys':int((left['_merge']=='both').sum()),'unmatchedRegularKeys':int((left['_merge']=='left_only').sum()),'unmatchedPlayoffKeys':right_only.to_dict('records'),'savedFinalReproduced':matches},'analysisExportSha256':hashes,'identicalNamedExports':len(set(hashes.values()))==1,'tableauArchive':workbook,'pandasDescriptiveRecomputation':description,'inputSha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in ROOT.glob('*.csv')},'limitations':['Observed season-ending years are 2006-2025; 2000-2005 are absent from these files.','Playoff file grain is team-season, not series. Unmatched regular teams are not automatically evidence of parser failure.','Five named analysis exports are identical; workbook connections/extract contents need reconciliation before adopting their conclusions.','Ranks recomputed in Pandas on saved final CSV, not execution of original MySQL SQL. Associations are not prediction or causation.','Synthetic parser samples do not prove completeness across all original web pages. No fresh scraping performed.']}
target=ROOT/'docs/evidence/baseline-01.json';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(report,indent=2,default=str),encoding='utf-8');print(report['summary']);print(json.dumps({'datasets':{k:{x:v[x]for x in ['rows','minYear','maxYear','duplicateKeyRows']}for k,v in data.items()},'join':report['join'],'description':description},indent=2))
raise SystemExit(int(any(not c['passed']for c in checks)))
