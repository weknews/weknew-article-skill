"""근거 논문을 PubMed에서 직접 찾고 확인한다. 기억으로 논문을 적지 않기 위한 도구다(표준 라이브러리만 쓴다).
  python3 refs.py search "mindfulness wellbeing" [--any]   근거 수준 높은 순(메타분석·체계적 문헌고찰·무작위 대조시험)으로 찾는다. --any면 종류를 가리지 않는다
  python3 refs.py abstract 12345678 [...]                  초록을 읽는다. 원고의 숫자와 주장은 여기서 읽은 것만 쓴다
  python3 refs.py fulltext 12345678 [낱말]                 공개된 본문(PMC)이 있으면 가져온다. 낱말을 주면 그 낱말이 든 문단만 낸다. 초록에 숫자가 없을 때 쓴다
  python3 refs.py link <주소 또는 DOI> [...]                 기관 자료의 주소가 열리는지 보고 그 쪽의 제목을 낸다. DOI는 Crossref에서 서지를 확인한다. 못 연 것은 사람이 확인해야 한다
  python3 refs.py cite 12345678 [...]                      확인된 서지 한 줄과 주소를 낸다. 없는 번호면 멈춘다
검색어는 영어로 쓴다. 핵심 구절은 따옴표로 묶고, 제목에 있어야 하는 말은 [ti]를 붙이면 잡음이 크게 준다(예: '"resting heart rate"[ti] AND exercise').
사용자나 회사에 관한 정보는 넣지 않는다(논문 저자 이름은 괜찮다)."""
import json, re, sys, time, urllib.parse, urllib.request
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
        a = x.get('authors') or [{'name': '저자 미상'}]
        out.append(dict(pmid=i, first=a[0]['name'] + (' et al.' if len(a) > 1 else ''), title=x['title'].rstrip('.'), journal=x.get('fulljournalname') or x.get('source'), year=x.get('pubdate', '')[:4], types=x.get('pubtype', [])))
    return out


line = lambda x: f"{x['first']} {x['title']}. {x['journal']}. {x['year']}"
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
        UA = {'User-Agent': 'Mozilla/5.0 (article-skill reference check)'}; bad = 0
        for u in a:
            doi = re.search(r'10\.\d{4,9}/\S+', u)
            try:
                if doi:
                    with urllib.request.urlopen(urllib.request.Request('https://api.crossref.org/works/' + urllib.parse.quote(doi[0]), headers=UA), timeout=20) as r: m = json.load(r)['message']
                    y = (m.get('issued', {}).get('date-parts') or [[None]])[0][0]
                    print(f"확인됨  {doi[0]}\n    {(m.get('author') or [{}])[0].get('family', '저자 미상')} et al. {(m.get('title') or [''])[0]}. {(m.get('container-title') or [''])[0]}. {y}\n    https://doi.org/{doi[0]}")
                else:
                    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20) as r: body = r.read(200000).decode('utf-8', 'ignore'); end = r.geturl()
                    t = re.search(r'<title[^>]*>(.*?)</title>', body, re.S | re.I)
                    print(f"열림  {u}\n    쪽 제목: {re.sub(r'\s+', ' ', t[1]).strip() if t else '(제목 없음. PDF 같은 파일일 수 있다)'}" + (f'\n    옮겨 간 주소: {end}' if end.rstrip('/') != u.rstrip('/') else ''))
            except Exception as e: bad += 1; print(f'못 열었다  {u}\n    {e}\n    주소가 틀렸거나 자동 접속을 막는 곳이다. 사람이 브라우저로 열어 확인하기 전에는 확인된 출처로 적지 않는다.')
        sys.exit(1 if bad else 0)
    elif c == 'cite':
        for x in summary(a): print(f"{line(x)}\n    https://pubmed.ncbi.nlm.nih.gov/{x['pmid']}/")
    else: print(__doc__)
