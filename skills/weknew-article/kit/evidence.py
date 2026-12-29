"""문장과 근거를 코드로 대조한다. 뜻이 맞는지는 보지 않는다(그것은 근거 확인 에이전트와 사람이 본다).
  python3 evidence.py                       evidence.json을 source.md, 저장한 출처(sources/)와 대조한다
  python3 evidence.py confirm [--except 3,7]  근거 확인을 마친 줄을 기록한다. 그 뒤에는 글이나 근거가 바뀐 줄만 다시 「확인할 줄」로 나온다
  python3 evidence.py page 5                  브라우저로 읽은 출처 5의 구절이 실제 쪽에 있는지 볼 코드를 낸다. 그 쪽에서 실행한다
evidence.json (줄 순서는 source.md와 같게):
  [{"line": "원고의 한 줄 그대로", "src": [1], "quote": ["저장한 출처에서 그대로 옮긴 구절"], "calc": "100 - 3.0 = 97"},
   {"line": "안내하는 말", "none": "주장 없음"}]
- 제목과 출처를 뺀 모든 줄이 있어야 한다. 근거가 필요 없는 줄은 none에 까닭을 적는다.
- quote는 sources/번호.txt에 글자 그대로 있어야 한다. 옮긴 말이 아니라 원문이다.
- 줄에 있는 숫자가 quote에 없으면(계산, 단위 바꿈, 영어로 쓴 숫자) calc에 어떻게 나왔는지 적는다.
- 자료를 못 열었으면 quote를 비우고 "human": "까닭"을 적는다. 사람이 확인할 목록으로 간다."""
import hashlib, json, pathlib, re, sys, unicodedata
H = pathlib.Path(__file__).resolve().parent
flat = lambda t: re.sub(r'\s+', '', unicodedata.normalize('NFKC', t)).lower().translate(str.maketrans('‘’“”–—−', '\'\'""---'))
nums = lambda t: {n.replace(',', '').rstrip('.') for n in re.findall(r'\d[\d,]*(?:\.\d+)?', re.sub(r'\d+형', '', unicodedata.normalize('NFKC', t)))}      # 「1형 당뇨병」의 1은 숫자가 아니다
same = lambda a: {re.sub(r'\.0+$', '', x) for x in a}


def lines(md):
    """대조할 줄. 제목(#)과 출처 아래는 뺀다."""
    out = []
    for l in md.split('\n'):
        l = l.strip()
        if l.startswith('※ 출처'): break
        if l and not l.startswith('#'): out.append(re.sub(r'^- ', '', l))
    return out


def check(md, rows, src):
    """(고칠 것, 사람이 볼 것)을 돌려준다. src는 {번호: (글, 직접 옮긴 것인가)}"""
    bad, human, want, got = [], [], lines(md), [r.get('line', '') for r in rows]
    bad += [f'근거표에 없는 줄: {l}' for l in want if l not in got] + [f'원고에 없는 줄: {l}' for l in got if l not in want]
    for n, r in enumerate(rows, 1):
        l, q = r.get('line', ''), r.get('quote') or []; q = [q] if isinstance(q, str) else q
        if r.get('none'):
            if nums(l): human.append(f'{n}. 숫자가 있는데 근거가 필요 없다고 했다: {l}')
            continue
        if r.get('human'): human.append(f"{n}. {r['human']}: {l}"); continue
        ids = [str(i) for i in r.get('src') or []]
        if not ids or not q: bad.append(f'{n}. 출처나 구절이 없다: {l}'); continue
        for i in ids:
            if i not in src: bad.append(f'{n}. 저장하지 않은 출처 {i}: {l}')
            elif src[i][1]: human.append(f'{n}. 도구가 아니라 손으로 옮긴 출처 {i}: {l}')
        for x in q:
            if not flat(x) or not any(flat(x) in flat(src[i][0]) for i in ids if i in src): bad.append(f'{n}. 출처에 없는 구절: {x[:80]}')
        lost = same(nums(l)) - same(nums(' '.join(q)))
        if lost and not r.get('calc'): bad.append(f"{n}. 구절에 없는 숫자 {', '.join(sorted(lost))} (calc에 까닭을 적는다): {l}")
    return bad, human


key = lambda r, src: hashlib.sha256(json.dumps([r, [src.get(str(i), ('',))[0] for i in r.get('src') or []]], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def page_js(quotes):
    """flat과 같은 기준으로 쪽의 글과 견주는 자바스크립트. 본문은 내보내지 않고 맞음, 틀림만 낸다."""
    return ("const f=t=>t.normalize('NFKC').replace(/\\s+/g,'').toLowerCase().replace(/[‘’]/g,\"'\").replace(/[“”]/g,'\"').replace(/[–—−]/g,'-');"
            f"const p=f(document.body.textContent);{json.dumps(quotes, ensure_ascii=False)}.map((q,i)=>(i+1)+(p.includes(f(q))?' 맞음':' 틀림: '+q.slice(0,60))).join('\\n')")


def main():
    S = H / 'sources'; idx = json.loads((S / 'index.json').read_text(encoding='utf-8')) if (S / 'index.json').exists() else {}
    src = {p.stem: (t := p.read_text(encoding='utf-8'), idx.get(p.stem, {}).get('sha') != hashlib.sha256(t.encode()).hexdigest()) for p in S.glob('*.txt')}
    md = (H / 'source.md').read_text(encoding='utf-8'); rows = json.loads((H / 'evidence.json').read_text(encoding='utf-8')); done = H / 'evidence_ok.json'
    if sys.argv[1:2] == ['page']:
        n = sys.argv[2]; print(page_js(list(dict.fromkeys(q for r in rows if n in map(str, r.get('src') or []) for q in ([r['quote']] if isinstance(r.get('quote'), str) else r.get('quote') or []) if flat(q) in flat(src[n][0]))))); return
    bad, human = check(md, rows, src); used = {str(i) for r in rows for i in r.get('src') or []}
    print(f'근거표: {len(rows)}줄, 쓴 출처 {len(used)}개' + ('' if 3 <= len(used) <= 7 else ' (3~7개가 알맞다)'))
    web = sorted(i for i in used if idx.get(i, {}).get('연 방법') == '브라우저')
    if web: print(f"브라우저로 읽은 출처: {', '.join(web)} (구절이 실제 쪽에 있는지 evidence.py page <번호>로 본다)")
    if human: print('사람이 볼 것:\n  ' + '\n  '.join(human))
    if bad: sys.exit('고칠 것:\n  ' + '\n  '.join(bad))
    ok = json.loads(done.read_text(encoding='utf-8')) if done.exists() else []
    if 'confirm' in sys.argv:
        skip = {int(x) for x in re.findall(r'\d+', sys.argv[sys.argv.index('--except') + 1])} if '--except' in sys.argv else set()
        ok = [key(r, src) for n, r in enumerate(rows, 1) if n not in skip]; done.write_text(json.dumps(ok), encoding='utf-8')
    todo = [n for n, r in enumerate(rows, 1) if not r.get('none') and key(r, src) not in ok]
    print('확인할 줄: ' + (', '.join(map(str, todo)) or '없음. 다시 확인하지 않는다'))


if __name__ == '__main__': main()
