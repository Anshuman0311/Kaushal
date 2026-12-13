from src.common import *
report=Path('reports/semantic_report.md').read_text(encoding='utf8')
out=Path('data/processed/v3')
for k,v in read(out/'metrics.json')['splits']['test'].items():
    values=[format(v['precision5'],'.4f')]+[format(v[x],'.3f') for x in ('recall5','mrr','ndcg5','top1')]
    require('|'.join(x[1:] for x in values) in report,k)
for name,checksum in read(meta/'manifest.json')['artifacts'].items():
    require(digest(out/name)==checksum,'Manifest mismatch')
print('Test table and artifact checksums passed')

