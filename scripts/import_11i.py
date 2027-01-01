"""Run from the repository root with the original Phase 11I ZIP."""
import csv,json,sys,zipfile
from pathlib import Path
root=Path('evaluation/phase11i')
gold={int(r['id']):r for r in map(json.loads,Path('evaluation/reference/claims_dev.jsonl').read_text().splitlines())}
z=zipfile.ZipFile(sys.argv[1])
def read(s):
    hits=[n for n in z.namelist() if n.endswith('/'+s) or n==s]
    assert len(hits)==1,hits
    return z.read(hits[0])
summary=json.loads(read('diagnostics/phase11i_summary.json'))
assert summary['fingerprint']==json.loads((root/'phase11i_summary_console.json').read_text())['fingerprint']
records=list(map(json.loads,read('predictions/live_records_'+summary['fingerprint'][:12]+'.jsonl').splitlines()))
assert len(records)==900 and all(r['fingerprint']==summary['fingerprint'] for r in records)
data={(r['method'],int(r['claim_id'])):r for r in records}
assert len(data)==900 and len(gold)==300
out=[]
for row in csv.DictReader((root/'official_ablation_console.csv').open()):
    m,p=row['method'],row['policy']
    filename=f'predictions/{m}_{p}.jsonl'
    preds=list(map(json.loads,read(filename).splitlines()))
    assert len(preds)==300 and {int(r['id']) for r in preds}==set(gold)
    assert all(data[m,int(r['id'])][p]==r for r in preds)
    metrics=json.loads(read(f'metrics/{m}_{p}_official.json'))
    for key in list(row)[2:]:
        assert abs(metrics[key.split('.')[0]]['f1']-float(row[key]))<0.000001
    tp=0
    for i,g in gold.items():
        ids=set(map(str,data[m,i]['retrieved_ids']))
        assert len(ids)==3
        tp+=len(ids & set(g['evidence']))
    row['retrieval_micro_f1']=2*tp/(900+sum(len(g['evidence']) for g in gold.values()))
    row['mean_seconds']=sum(data[m,i]['latency_ms'] for i in gold)/300000
    row['conflict_flags_locked']=sum(bool(data[m,i]['conflict_detected']) for i in gold)
    labels=['SUPPORT','CONTRADICT','NOINFO']
    def stance(s):return next(iter(s)) if len(s)==1 else 'NOINFO'
    pairs=[(stance({x['label'] for es in gold[int(r['id'])]['evidence'].values() for x in es}),stance({x['label'] for x in r['evidence'].values()})) for r in preds]
    row['claim_macro_f1']=sum(2*pairs.count((k,k))/max(1,sum((a==k)+(b==k) for a,b in pairs)) for k in labels)/3
    out.append(row)
for n in z.namelist():
    path=Path(n)
    if path.parent.name in ('predictions','metrics','diagnostics') and path.suffix in ('.jsonl','.json','.csv'):
        target=root/path.parent.name/path.name
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(z.read(n))
with (root/'final_ablation.csv').open('w') as f:
    writer=csv.DictWriter(f,fieldnames=list(out[0]))
    writer.writeheader()
    writer.writerows(out)
print('Validated 900 calls and six 300-claim files. See evaluation/phase11i/final_ablation.csv')
