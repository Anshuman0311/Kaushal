"""Build Indian occupational estimates and national indicators. Requires duckdb and requests."""
import json
import re
from pathlib import Path
import tempfile
import duckdb
import requests

BASE = 'https://raw.githubusercontent.com/melvin-kunjumon/plfs_india/52a8e608d6626d613700ed33faf10bf3778e5cf4/01_data/01_data_input/02_clean_data/agricultural_year/'
ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    214:'Engineering professionals excluding electrotechnology',
    215:'Electrotechnology engineers', 216:'Architects, planners, surveyors and designers',
    222:'Nursing and midwifery professionals', 234:'Primary and early childhood teachers',
    241:'Finance professionals', 242:'Administration professionals',
    243:'Sales, marketing and public relations professionals',
    251:'Software and applications developers and analysts',
    252:'Database and network professionals', 263:'Social and religious professionals',
    264:'Authors, journalists and linguists', 321:'Medical and pharmaceutical technicians',
    332:'Sales and purchasing agents and brokers', 334:'Administrative and specialized secretaries',
    351:'ICT operations and user support technicians', 413:'Keyboard operators',
    422:'Client information workers', 432:'Material recording and transport clerks',
}


def fetch(url):
    response = requests.get(url, timeout=90)
    response.raise_for_status()
    return response


def build():
    result = {code:dict(name=name, pay={}, jobs={}, samples={}) for code,name in GROUPS.items()}
    # Approximate predecessor groups. Never treat a code change as pay growth.
    old = {214:214,215:214,216:347,222:223,234:331,241:241,242:241,243:341,
           251:213,252:213,263:244,264:245,321:322,332:341,334:343,351:312,
           413:411,422:422,432:413}
    frontend = ROOT / 'application/frontend'
    titles = json.loads((frontend/'indiaTitles.ts').read_text(encoding='utf-8-sig').split(' = ',1)[1])
    groups = dict(re.findall(r"^'([^']+)':.*,'([0-9]{3})'\]", (frontend/'guides.ts').read_text(encoding='utf8'), re.M))
    assert set(groups) == set(titles) and len(groups) == 34
    estimates = {title:dict(pay={}) for title in titles}
    for y in reversed(range(17,26)):
        calendar = y >= 24
        suffix = str(y) if calendar else f'{y}_{y+1}'
        name = f'plfs20{suffix}.parquet'
        year = '20' + suffix.replace('_','–')
        base = BASE.replace('agricultural_year','calendar_year') if calendar else BASE
        path = ROOT / 'data/interim' / name
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            if not path.exists():
                path = Path(tmp) / name
                path.write_bytes(fetch(base + name).content)
            rows = duckdb.execute("""
                WITH earnings AS (
                    SELECT ocu_cws AS code, ern_reg AS pay, sum(mult_final) AS w, count(*) AS n
                    FROM read_parquet(?)
                    WHERE visit='V1' AND cws IN (31,71,72) AND ern_reg>0 AND mult_final>0
                    GROUP BY 1,2
                ), ranked AS (
                    SELECT *, sum(w) OVER (PARTITION BY code ORDER BY pay) AS cumulative,
                           sum(w) OVER (PARTITION BY code) AS total FROM earnings
                )
                SELECT code, list(pay ORDER BY pay), list(cumulative/total ORDER BY pay),
                       sum(w), sum(n) FROM ranked GROUP BY code
            """, [str(path)]).fetchall()
        stats = {code:(values,cdf,jobs,n) for code,values,cdf,jobs,n in rows}
        for title, group in groups.items():
            code = int(group)
            values,cdf,_,_ = stats[old[code] if y < 21 else code]
            reference = titles[title]['pay']
            entry = estimates[title]
            if y == 25:
                # Midrank of the annualized role reference in the latest distribution.
                below = max((p for v,p in zip(values,cdf) if v*12 < reference),default=0)
                through = max((p for v,p in zip(values,cdf) if v*12 <= reference),default=0)
                entry['rank'] = round(max(.10,min(.90,(below+through)/2)),4)
            q = next(v for v,p in zip(values,cdf) if p >= entry['rank'])
            if y == 25:
                entry['base'] = q
            entry['pay'][year] = round(reference*q/entry['base']/1000)*1000
        for code, record in result.items():
            source = old[code] if y < 21 else code
            values,cdf,jobs,n = stats[source]
            pay = next(v for v,p in zip(values,cdf) if p >= .5)
            assert n >= 30 and jobs > 0 and pay > 0, (year,code,n)
            record['oldCode'] = old[code]
            record['pay'][year] = round(pay * 12)
            record['jobs'][year] = round(jobs)
            record['samples'][year] = n
    assert all(len(r['pay']) == 9 for r in result.values())
    national = {'IND':{}, 'USA':{}}
    for indicator in ('SL.EMP.TOTL.SP.ZS','SL.UEM.TOTL.ZS'):
        url = f'https://api.worldbank.org/v2/country/IND;USA/indicator/{indicator}?format=json&date=2019:2025'
        rows = fetch(url).json()[1]
        for country in national:
            series = {r['date']:round(r['value'],2) for r in rows if r['countryiso3code']==country and r['value'] is not None}
            assert len(series) >= 5
            national[country][indicator] = series
    target = ROOT / 'application/frontend/national.ts'
    target.write_text('export const national = ' + json.dumps(dict(india=result, indicators=national, estimates=estimates), indent=2, sort_keys=True)+'\n', encoding='utf8')


if __name__ == '__main__':
    build()
