"""Read existing packaged extracts, using temporary copies; never edit workbook."""
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile
from tableauhyperapi import HyperProcess,Telemetry,Connection,CreateMode
ROOT=Path(__file__).resolve().parents[1];rows=[]
with tempfile.TemporaryDirectory()as temp,HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU)as hyper:
    for workbook in ROOT.glob('*.twbx'):
        with zipfile.ZipFile(workbook)as archive:
            for member in archive.namelist():
                if not member.endswith('.hyper'):continue
                path=Path(temp)/Path(member).name;path.write_bytes(archive.read(member))
                with Connection(endpoint=hyper.endpoint,database=str(path),create_mode=CreateMode.NONE)as connection:
                    for schema in connection.catalog.get_schema_names():
                        for table in connection.catalog.get_table_names(schema):
                            definition=connection.catalog.get_table_definition(table)
                            columns=[str(c.name).strip('"')for c in definition.columns]
                            count=connection.execute_scalar_query(f'SELECT COUNT(*) FROM {table}')
                            values=connection.execute_list_query(f'SELECT * FROM {table}')
                            output=ROOT/'docs/evidence/tableau-extracts'/(path.stem+'.csv');output.parent.mkdir(parents=True,exist_ok=True)
                            with output.open('w',newline='',encoding='utf-8')as stream:
                                writer=csv.writer(stream);writer.writerow(columns);writer.writerows(values)
                            rows.append({'workbook':workbook.name,'member':member,'table':str(table),'rows':count,'columns':columns,'export':str(output.relative_to(ROOT)),'csvSha256':hashlib.sha256(output.read_bytes()).hexdigest()})
out=ROOT/'docs/evidence/tableau-extract-inventory.json';out.write_text(json.dumps({'layer':'read-only existing packaged Hyper extracts; not Tableau UI or MySQL execution','tables':rows,'limitations':['CSV exports are audit snapshots of packaged extracts, not repaired original query exports.','Workbook may contain historical snapshots distinct from current repo CSVs.','Semantic reconciliation requires matching each datasource/worksheet and intended query.']},indent=2),encoding='utf-8');print(json.dumps(rows,indent=2))
