"""2000 extension (owner chose 'Parse SEC filings'): share counts 1999-2010 from the COVER PAGE of each 10-K / 10-Q of the 70 candidates (data/cand2000.json).
EDGAR submissions JSON -> filing list; first 150 KB of each full-text submission; HTML stripped; number >= 1,000,000 within 250 chars of 'outstanding' and 'share'.
Saves data/raw/sec_cover/<t>.json = [{filed, form, acc, val, all_numbers, snippet}]. Generic User-Agent (no personal contact)."""
import html, json, re, sys, time
from pathlib import Path
import requests
H = Path(__file__).resolve().parent; RAW = H / 'data' / 'raw'; OUT = RAW / 'sec_cover'; OUT.mkdir(exist_ok=True)
UA = {'User-Agent': 'CalyxResearch/1.0 research-script'}; FORMS = {'10-K', '10-K405', '10-Q', '10-KT', '10-K/A'}
MILL = re.compile(r'(?<![\d,.])(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(million|billion)\b', re.I)   # 2026-12-30: Intel writes '3,308 million'
OLD = {'XOM': 34088, 'DIS': 1001039, 'DD': 30554, 'APA': 6769, 'MDT': 64670, 'BLK': 1364742, 'AVGO': 1441634, 'CI': 701221}   # 2026-12-30: predecessor CIKs (new holding companies carry no history)
CIKS = {'GOOGL': [1288776, 1652044], **{k: [v] for k, v in OLD.items()}}   # Google Inc. (2004-2015) then Alphabet
MULTI = {'GOOGL'}   # Class A + B (+ C) counts summed
NUM = re.compile(r'(?<![\d,.])(\d{1,3}(?:,\d{3}){2,}|\d{7,})(?![\d,])')


def get(url, stream=False):
    for k in range(5):
        try:
            r = requests.get(url, headers=UA, timeout=60, stream=stream)
            if r.status_code == 200: return r
            if r.status_code in (403, 429): time.sleep(5 * (k + 1)); continue
            return None
        except requests.RequestException: time.sleep(3)
    return None


def filings(cik):
    r = get(f'https://data.sec.gov/submissions/CIK{cik:010d}.json'); time.sleep(0.12)
    if r is None: return []
    j = r.json(); pages = [j['filings']['recent']] + [get(f"https://data.sec.gov/submissions/{f['name']}").json() for f in j['filings'].get('files', []) if f.get('filingTo', '9999') >= '1999-06-01']
    out = []
    for p in pages:
        for f, d, a in zip(p['form'], p['filingDate'], p['accessionNumber']):
            if f in FORMS and '1999-06-01' <= d <= '2010-12-31': out.append((d, f, a))
    return sorted(out)


def parse(txt, multi=False):
    t = re.sub(r'<[^>]+>', ' ', txt); t = html.unescape(t); t = re.sub(r'\s+', ' ', t)
    best = []
    for m in MILL.finditer(t):
        v = float(m.group(1).replace(',', '')) * (1e6 if m.group(2).lower() == 'million' else 1e9)
        w = t[max(0, m.start() - 250): m.end() + 120].lower()
        if v >= 1e7 and 'outstanding' in w and 'share' in w and '$' not in t[max(0, m.start() - 3): m.start()] and 'authorized' not in t[max(0, m.start() - 60): m.end() + 60].lower():
            best.append((m.start(), v, t[max(0, m.start() - 160): m.end() + 80]))
    for m in NUM.finditer(t):
        v = float(m.group(1).replace(',', ''))
        if v < 1e6 or 1900 <= v <= 2100: continue
        w = t[max(0, m.start() - 250): m.end() + 250].lower()
        if 'outstanding' in w and 'share' in w and 'authorized' not in t[max(0, m.start() - 60): m.end() + 60].lower() and '$' not in t[max(0, m.start() - 3): m.start()]:
            best.append((m.start(), v, t[max(0, m.start() - 160): m.end() + 80]))
    best.sort(key=lambda x: x[0])
    if multi and best:   # sum the class counts listed together on the cover (within 600 characters of the first one)
        p0 = best[0][0]; vals = list(dict.fromkeys(v for p, v, _ in best if p - p0 <= 600)); best = [(p0, sum(vals), best[0][2])] + best
    return best


def main():
    cand = json.loads((H / 'data' / 'cand2000.json').read_text())['cand']; only = sys.argv[1:] or cand
    for i, t in enumerate(only):
        f = OUT / f'{t}.json'
        if f.exists(): continue
        sf = RAW / 'sec_facts' / f'{t}.json'
        if not sf.exists(): print(t, 'no cik'); continue
        ciks = CIKS.get(t) or [int(json.loads(sf.read_text())['cik'])]; rows = []
        for d, form, acc, cik in [x + (c,) for c in ciks for x in filings(c)]:
            url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{acc}.txt"; r = get(url, stream=True); time.sleep(0.12)
            if r is None: continue
            buf = b''
            for ch in r.iter_content(32768):
                buf += ch
                if len(buf) > 150_000: break
            r.close(); hits = parse(buf.decode('latin-1'), t in MULTI)
            rows.append(dict(filed=d, form=form, acc=acc, val=hits[0][1] if hits else None, all_numbers=[h[1] for h in hits[:6]], snippet=hits[0][2] if hits else None))
        f.write_text(json.dumps(rows, indent=0)); print(i + 1, '/', len(only), t, 'filings', len(rows), 'parsed', sum(r['val'] is not None for r in rows), flush=True)


def old_facts():   # predecessor companyfacts -> sec_facts/<t>__old.json (merged by raw.shares_series)
    for t, c in OLD.items():
        f = RAW / 'sec_facts' / f'{t}__old.json'
        if f.exists(): continue
        r = get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json'); time.sleep(0.12)
        if r is None: print(t, 'old facts missing'); continue
        j = r.json(); f.write_text(json.dumps(dict(cik=c, entityName=j.get('entityName'), facts={k: j['facts'].get(k.split(':')[0], {}).get(k.split(':')[1], {}).get('units', {}) for k in ('dei:EntityCommonStockSharesOutstanding', 'us-gaap:CommonStockSharesOutstanding', 'us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding')})))
        print(t, c, j.get('entityName'), flush=True)


if __name__ == '__main__': old_facts() if sys.argv[1:] == ['old'] else main()
