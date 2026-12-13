"""Refresh public aggregates only, without sending profile data."""
import csv
import json
from pathlib import Path
import requests

mirror = 'https://raw.githubusercontent.com/brianravelo28/occupation-employment-wage-explorer/bd19f57a6e13bf2a54ed27ac7481e3f5a39c2dbf/data/processed/oews_occupation_panel.csv'
codes = '132011 436014 131111 413091 172051 273043 434051 152031 151243 439021 152051 131161 172071 132051 271024 131071 151232 131081 172141 151244 292052 131082 151253 172112 291141 194061 151212 151252 252021 151254'.split()


def fetch(url):
    r = requests.get(url, timeout=45)
    r.raise_for_status()
    return r


def build():
    wages = {}
    for row in csv.DictReader(fetch(mirror).content.decode('utf8').splitlines()):
        code = row['occ_code'].replace('-', '')
        year = int(row['year'])
        if code in codes and 2021 <= year <= 2025:
            record = wages.setdefault(code, dict(name=row['occ_title'], pay={}, jobs={}))
            record['pay'][year] = int(float(row['wage_annual_median']))
            record['jobs'][year] = int(float(row['employment_level']))
    for code in codes:
        assert len(wages[code]['pay']) == 5, code
    world = {}
    for indicator in ['SL.EMP.TOTL.SP.ZS', 'SL.UEM.TOTL.ZS']:
        rows = fetch(f'https://api.worldbank.org/v2/country/WLD/indicator/{indicator}?format=json&date=2019:2025').json()[1]
        world[indicator] = {r['date']:round(r['value'], 2) for r in rows if r['value'] is not None}
        assert len(world[indicator]) >= 5
    target = Path(__file__).resolve().parents[1] / 'application/frontend/market.ts'
    target.write_text('export const market = ' + json.dumps(dict(mirror=mirror, wages=wages, world=world), indent=2, sort_keys=True)+'\n', encoding='utf8')


if __name__ == '__main__':
    build()
