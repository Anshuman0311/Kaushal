import re,unicodedata,html
from .common import read
taxonomy=read('config/taxonomy.yaml')
aliases={}
for line in taxonomy['skills']:
    name,_,extra=line.partition(':')
    for alias in [name]+(extra.split(',') if extra else []):
        aliases[alias.lower()]=name
def pattern(words):
    return re.compile(r'(?<!\w)(?:'+'|'.join(map(re.escape,sorted(words,key=len,reverse=True)))+r')(?!\w)')
match_skill=pattern(aliases)
titles={a:k for k,v in taxonomy['roles'].items() for a in v.split('|')}
match_title=pattern(titles)
def normalize(s):
    s=html.unescape(unicodedata.normalize('NFKC',s)).lower()
    s=re.sub(r'<[^>]{1,120}>|https?://\S+|\S+@\S+',' ',s)
    return re.sub(r'[^\S\n]+',' ',s).strip()
def skills(s):
    s=normalize(s)
    result={aliases[m.group()] for m in match_skill.finditer(s)}
    for ch in ['c','r']:
        if re.search(r'(?:^|[,;]\s*)'+ch+r'(?=,|;|$)',s):
            result.add(ch.upper()+' programming')
    return sorted(result)
def role(title):
    m=match_title.search(normalize(title).replace('-',' '))
    return titles[m.group()] if m else None
def entry(title,level,body):
    if re.search(r'\b(senior|sr|manager|lead|director|principal|head|staff)\b',title.lower()): return False
    if re.search(r'\b(?:[2-9]|1\d)\+?\s*(?:years|yrs)\s+(?:of\s+)?(?:\w+ ){0,2}experience',body.lower()): return False
    return level in ('Entry level','Internship') or bool(re.match(r'^(0\s*-|fresher)',level.lower()))
def salary(low,high,unit,currency):
    if unit not in ('YEARLY','MONTHLY','LPA','HOURLY') or not currency: return None
    try: a,b=float(low),float(high)
    except ValueError: return None
    if not 0<a<=b<1e9: return None
    scale={'YEARLY':1,'MONTHLY':12,'LPA':100000,'HOURLY':1}[unit]
    return [currency,'hour' if unit=='HOURLY' else 'year',(a+b)*scale/2]
def naukri_salary(raw):
    m=re.fullmatch(r'(?:INR|₹)\s*([\d.]+)\s*-\s*([\d.]+)\s*LPA',raw,re.I)
    return salary(*m.groups(),'LPA','INR') if m else None
