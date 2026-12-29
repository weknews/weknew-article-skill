"""근거 논문을 PubMed에서 직접 찾고 확인한다. 기억으로 논문을 적지 않기 위한 도구다(표준 라이브러리만 쓴다).
  python3 refs.py search "mindfulness wellbeing" [--any]   근거 수준 높은 순(메타분석·체계적 문헌고찰·무작위 대조시험)으로 찾는다. --any면 종류를 가리지 않는다
  python3 refs.py abstract 12345678 [...]                  초록을 읽는다. 원고의 숫자와 주장은 여기서 읽은 것만 쓴다
  python3 refs.py fulltext 12345678 [낱말]                 공개된 본문(PMC)이 있으면 가져온다. 낱말을 주면 그 낱말이 든 문단만 낸다. 초록에 숫자가 없을 때 쓴다
  python3 refs.py link <주소 또는 DOI> [...]                 기관 자료의 주소가 열리는지 보고 그 쪽의 제목, 쪽에 적힌 날짜, 출처에 쓸 연도를 낸다. DOI는 Crossref에서 서지 항목을 낸다. 못 연 것은 사람이 확인해야 한다
  python3 refs.py keep <작업 폴더> <번호> <주소 또는 PMID>     출처의 글을 작업 폴더의 sources/번호.txt에 저장한다. evidence.py가 이 글과 대조한다
                                                           막힌 쪽을 브라우저로 읽었으면 끝에 --browser <글 파일>을 붙인다(browser.md)
  python3 refs.py cite 12345678 [...]                      확인된 서지 항목(저자, 제목, 학술지, 연도, 권호, 쪽, DOI)을 낸다. 없는 번호면 멈춘다
cite와 link는 항목만 나열한다. 출처를 어떤 모양으로 적을지는 citation.md가 정한다.
검색어는 영어로 쓴다. 핵심 구절은 따옴표로 묶고, 제목에 있어야 하는 말은 [ti]를 붙이면 잡음이 크게 준다(예: '"resting heart rate"[ti] AND exercise').
사용자나 회사에 관한 정보는 넣지 않는다(논문 저자 이름은 괜찮다)."""
import hashlib, html, json, pathlib, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
E_ = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
HIGH = '(meta-analysis[pt] OR systematic review[pt] OR randomized controlled trial[pt] OR meta-analysis[ti] OR systematic review[ti])'


def get(path, **q):
    time.sleep(.4)      # 열쇠 없이 1초에 3번까지
    with urllib.request.urlopen(E_ + path + '?' + urllib.parse.urlencode({**q, 'tool': 'article-skill'}), timeout=30) as r: return r.read().decode()


def summary(ids):
    d = json.loads(get('esummary.fcgi', db='pubmed', id=','.join(ids), retmode='json'))['result']; out = []
    for i in ids:
        x = d.get(i)
        if not x or x.get('error'): sys.exit(f'PubMed에 없는 번호: {i}. 이 논문은 쓰지 않는다.')
        names = [n['name'] for n in x.get('authors') or [] if n.get('name')]; a = names or ['저자 미상']
        doi = next((d['value'] for d in x.get('articleids', []) if d.get('idtype') == 'doi'), '')
        out.append(dict(pmid=i, first=a[0] + (' et al.' if len(a) > 1 else ''), title=x['title'].rstrip('.'), journal=x.get('fulljournalname') or x.get('source'), year=x.get('pubdate', '')[:4], types=x.get('pubtype', []),
                        authors=names, abbr=x.get('source', ''), volume=x.get('volume', ''), issue=x.get('issue', ''), pages=x.get('pages', ''), doi=doi))
    return out


def plain(body):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b.*?</\1>', ' ', body, flags=re.S | re.I)))).strip()


def page(u):
    """주소를 열어 (글, 마지막 주소, 종류)를 낸다. 한글이 든 주소도 연다."""
    q = urllib.request.Request(urllib.parse.quote(u, safe="%/:=&?~#+!$,;'@()*[]"), headers=UA)
    with urllib.request.urlopen(q, timeout=20) as r: return r.read(2000000).decode('utf-8', 'ignore'), r.geturl(), r.headers.get_content_type()


UA = {'User-Agent': 'Mozilla/5.0 (article-skill reference check)'}
line = lambda x: f"{x['first']} {x['title']}. {x['journal']}. {x['year']}"
MON = r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?'; TH = r'(?:st|nd|rd|th)?'
DATE = rf'(\d{{4}}\s?[-./년]\s?\d{{1,2}}(?:\s?[-./월]\s?\d{{1,2}})?(?:\s?[월일])?|\d{{1,2}}{TH} {MON},? \d{{4}}|{MON}(?: \d{{1,2}}{TH},?)? \d{{4}}|\d{{1,2}}/\d{{1,2}}/\d{{4}})'
REVIEW = r'(?:last reviewed|medically reviewed|reviewed on|(?<!next )review date|(?:최종\s*)?검토\s*(?:일자?|(?=[:：]\s*\d)))'
EDITED = r'(?:last updated|last modified|updated on|최종\s*수정(?:일자?)?|수정\s*일자?|업데이트|갱신일)'
POSTED = r'(?:게시일|등록일)'
META = {'lastreviewed': '검토', 'cdc:last_reviewed': '검토', 'cdc:last_updated': '수정', 'datemodified': '수정', 'article:modified_time': '수정', 'og:updated_time': '수정', 'dcterms.modified': '수정', 'dc.date.modified': '수정', 'last-modified': '수정', 'datepublished': '게시', 'article:published_time': '게시'}


def dates(body):
    """쪽에 적힌 날짜를 (종류, 찾은 그대로)로 낸다. 검토, 수정, 게시 순서다."""
    out = [(META[k.lower()], v) for k, v in re.findall(r'"(dateModified|lastReviewed|datePublished)"\s*:\s*"([^"]+)"', body)]
    for tag in re.findall(r'<meta\b[^>]*>', body, re.I):
        k = re.search(r'(?:property|name)="([^"]+)"', tag, re.I); v = re.search(r'content="([^"]+)"', tag, re.I)
        if k and v and k[1].lower() in META: out.append((META[k[1].lower()], v[1]))
    text = plain(body)
    for kind, label in (('검토', REVIEW), ('수정', EDITED), ('게시', POSTED)):
        for m in re.finditer(label + r'(?:\s*on\b)?\s*[:：]?\s*(?:' + DATE + ')?', text, re.I):
            if m[1]: out.append((kind, m[1].strip()))
            elif kind == '검토': out.append((kind, '날짜를 읽지 못함'))      # 못 읽은 검토일을 건너뛰고 수정일을 쓰면 연도가 조용히 틀린다
    return sorted(dict.fromkeys(out), key=lambda x: '검토수정게시'.index(x[0]))


def cite_year(found):
    """출처에 쓸 연도. 검토일, 없으면 수정일(citation.md의 기준). 하나로 정해지지 않으면 고르지 않고 사람에게 넘긴다."""
    for kind in ('검토', '수정'):
        vals = [v for k, v in found if k == kind]
        if not vals: continue
        years = {m[0] if m else None for m in (re.search(r'(?:19|20)\d\d', v) for v in vals)}
        if len(years) == 1 and None not in years: return f'{years.pop()} ({kind}일)'
        return f'출처 확인 필요({kind}일의 연도가 여럿이거나 읽지 못했다. 사람이 쪽을 열어 본다)'
    return '없음(연도를 생략한다)'


items = lambda rows: print('\n'.join(f'  {k}: {v or "없음"}' for k, v in rows))      # 형식 없이 항목만. 비면 「없음」
if __name__ == '__main__':
    c, a = (sys.argv + ['', ''])[1], [x for x in sys.argv[2:] if not x.startswith('--')]
    if c == 'search':
        term = a[0] if '--any' in sys.argv else f'({a[0]}) AND {HIGH}'
        ids = json.loads(get('esearch.fcgi', db='pubmed', term=term, retmax=20, sort='relevance', retmode='json'))['esearchresult']['idlist']
        if not ids: sys.exit('찾은 것이 없다. 검색어를 바꾸거나, 근거가 부족한 주제일 수 있다.')
        for x in summary(ids): print(f"{x['pmid']}  [{', '.join(t for t in x['types'] if t != 'Journal Article') or '일반 논문'}]\n    {line(x)}")
    elif c == 'abstract':
        for art in ET.fromstring(get('efetch.fcgi', db='pubmed', id=','.join(a), retmode='xml')).iter('PubmedArticle'):
            print('=' * 8, art.findtext('.//PMID'), art.findtext('.//ArticleTitle'))
            print('\n'.join((s.get('Label', '') + ': ' if s.get('Label') else '') + ''.join(s.itertext()) for s in art.iter('AbstractText')) or '(초록 없음)')
    elif c == 'fulltext':
        links = json.loads(get('elink.fcgi', dbfrom='pubmed', db='pmc', id=a[0], retmode='json'))['linksets'][0].get('linksetdbs') or []
        pmc = next((l['links'][0] for l in links if l['linkname'] == 'pubmed_pmc'), None)
        if not pmc: sys.exit('공개된 본문이 없다. 초록에 있는 것만 쓴다.')
        ps = [re.sub(r'\s+', ' ', ''.join(e.itertext())).strip() for e in ET.fromstring(get('efetch.fcgi', db='pmc', id=pmc, retmode='xml')).iter() if e.tag in ('p', 'title', 'td')]
        ps = [x for x in ps if x and (len(a) < 2 or a[1].lower() in x.lower())]
        print(f'PMC{pmc} |', len(ps), '문단' + (f" ('{a[1]}'이 든 것)" if len(a) > 1 else '')); print('\n\n'.join(ps) or '그 낱말이 든 문단이 없다.')
    elif c == 'link':
        bad = 0
        for u in a:
            doi = re.search(r'10\.\d{4,9}/\S+', u)
            try:
                if doi:
                    with urllib.request.urlopen(urllib.request.Request('https://api.crossref.org/works/' + urllib.parse.quote(doi[0]), headers=UA), timeout=20) as r: m = json.load(r)['message']
                    y = (m.get('issued', {}).get('date-parts') or [[None]])[0][0]; first = lambda k: re.sub(r'<[^>]+>', '', html.unescape((m.get(k) or [''])[0]))
                    names = [' '.join(filter(None, (n.get('family'), n.get('given')))) or n.get('name', '') for n in m.get('author') or []]
                    print(f"확인됨  {doi[0]}"); items([(f'저자({len(names)}명, 성 이름 순)', ', '.join(names)), ('제목', first('title')), ('학술지 약어', first('short-container-title')), ('학술지 전체 이름', first('container-title')),
                                                ('연도', y), ('권', m.get('volume')), ('호', m.get('issue')), ('쪽', m.get('page')), ('DOI', doi[0]), ('주소', f'https://doi.org/{doi[0]}')])
                else:
                    body, end, _ = page(u)
                    t = re.search(r'<title[^>]*>(.*?)</title>', body, re.S | re.I)
                    print(f"열림  {u}\n    쪽 제목: {re.sub(r'\s+', ' ', t[1]).strip() if t else '(제목 없음. PDF 같은 파일일 수 있다)'}" + (f'\n    옮겨 간 주소: {end}' if urllib.parse.unquote(end).rstrip('/') != urllib.parse.unquote(u).rstrip('/') else '') + f"\n    쪽에 적힌 날짜: {' | '.join(k + ' ' + v for k, v in dates(body)[:8]) or '없음'}\n    출처에 쓸 연도: {cite_year(dates(body))}")
            except Exception as e: bad += 1; print(f'못 열었다  {u}\n    {e}\n    주소가 틀렸거나 자동 접속을 막는 곳이다. browser.md대로 브라우저로 열거나 사람이 열어 확인하기 전에는 확인된 출처로 적지 않는다.')
        sys.exit(1 if bad else 0)
    elif c == 'keep':
        d, n, u = pathlib.Path(a[0]) / 'sources', a[1], a[2]; d.mkdir(parents=True, exist_ok=True); info = {'주소': u}
        if u.isdigit():
            x = summary([u])[0]; art = ET.fromstring(get('efetch.fcgi', db='pubmed', id=u, retmode='xml'))
            t = x['title'] + '\n' + '\n'.join(''.join(s.itertext()) for s in art.iter('AbstractText')); info = {'주소': f'https://pubmed.ncbi.nlm.nih.gov/{u}/', '제목': x['title'], '출처에 쓸 연도': x['year']}
            if '\n' not in t.strip(): sys.exit('초록이 없다. 이 논문으로는 확인할 수 없다.')
        elif '--browser' in sys.argv:
            body = pathlib.Path(a[3]).read_text(encoding='utf-8'); t = plain(body); info.update({'연 방법': '브라우저', '출처에 쓸 연도': cite_year(dates(body)) if dates(body) else '출처 확인 필요(날짜를 찾지 못했다. 쪽에서 직접 본다)'})
            if len(t) < 100: sys.exit(f'글이 너무 짧다({len(t)}자). 쓸 구절이 든 절을 통째로 옮긴다.')
        else:
            try: body, _, kind = page(u)
            except Exception as e: sys.exit(f'못 열었다  {u}\n    {e}\n    자동 접속을 막는 곳이면 browser.md대로 브라우저로 읽는다. 그것도 안 되면 다른 출처를 찾거나 evidence.json의 human에 적어 사람에게 넘긴다.')
            t = plain(body); info['출처에 쓸 연도'] = cite_year(dates(body))
            if 'html' not in kind or len(t) < 300: sys.exit(f'글을 읽지 못했다({kind}, {len(t)}자). PDF거나 화면에서 만들어지는 쪽이다. 다른 주소를 찾거나 사람에게 넘긴다.')
        (d / f'{n}.txt').write_text(t, encoding='utf-8'); f = d / 'index.json'; idx = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
        idx[n] = {**info, '읽은 날': time.strftime('%Y-%m-%d'), 'sha': hashlib.sha256(t.encode()).hexdigest()}; f.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding='utf-8')
        print(f"저장함  sources/{n}.txt ({len(t)}자)  " + ' | '.join(f'{k} {v}' for k, v in info.items()))
    elif c == 'cite':
        for x in summary(a):
            print(f"PMID {x['pmid']}"); items([(f"저자({len(x['authors'])}명)", ', '.join(x['authors'])), ('제목', x['title']), ('학술지 약어', x['abbr']), ('학술지 전체 이름', x['journal']), ('연도', x['year']),
                                              ('권', x['volume']), ('호', x['issue']), ('쪽', x['pages']), ('DOI', x['doi']), ('주소', f"https://pubmed.ncbi.nlm.nih.gov/{x['pmid']}/")])
    else: print(__doc__)
