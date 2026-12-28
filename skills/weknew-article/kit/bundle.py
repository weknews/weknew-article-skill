"""article.html을 파일 하나로 묶는다.  python3 bundle.py [--reviewed "이름, 날짜"]
1. 원문 대조: source.md의 줄이 순서대로 그대로 있어야 하고, 더한 줄은 extra.txt에 적힌 것뿐이어야 한다. 다르면 멈춘다.
   출처 확인: 화면의 출처 줄마다 <!-- 출처 N: 전체 출처 --> 주석이 있어야 한다. 모자라거나 「출처 확인 필요」가 남으면 띠에 건수를 보이고, --reviewed는 멈춘다.
2. 글꼴, 그림, 영상을 파일 안에 넣는다. 밖을 가리키는 주소가 남으면 멈춘다.
3. 검수 전이면 카드 위에 "의학 검수 전" 띠를 붙인다. --reviewed를 주면 띠를 떼고 파일 안에 기록만 남긴다.
4. 크롬이 있으면 폭 600으로 찍어(카드는 가운데 430) out/page-1.png … 를 남긴다. 직접 열어 본다."""
import base64, html, json, pathlib, re, shutil, subprocess, sys, tempfile
from PIL import Image
from paths import FONTS
H = pathlib.Path(__file__).resolve().parent; OUTD = H / 'out'; OUTD.mkdir(exist_ok=True)
MIME = {'.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp4': 'video/mp4', '.woff2': 'font/woff2'}
uri = lambda p: f'data:{MIME[p.suffix]};base64,' + base64.b64encode(p.read_bytes()).decode()
s = (H / 'article.html').read_text()
rv = sys.argv[sys.argv.index('--reviewed') + 1] if '--reviewed' in sys.argv else None

# 1. 원문 대조
body = re.sub(r'<(script|style|svg).*?</\1>', '', s[s.index('<article>'):s.index('</article>')], flags=re.S)
body = re.sub(r'<!--.*?-->', '', body, flags=re.S)      # 주석 안의 「>」(예: HbA1c >7%)가 글로 읽히지 않게
got = [html.unescape(re.sub('<[^>]+>', '', x)).strip() for x in re.sub(r'<br>|</(?:p|h1|h2|h3|li|output|span|div|button|figcaption|a|section|td|th)>', '\n', body).split('\n')]
got = [x for x in got if x]; src = lambda x: x.replace('※ 출처: ', '')
want = [src(re.sub(r'^(#+|-) ', '', l).strip()) for l in (H / 'source.md').read_text().split('\n') if l.strip()]
extra = [l.strip() for l in (H / 'extra.txt').read_text().split('\n') if l.strip()]
rest = [src(x) for x in got if x not in extra]
if rest != want:
    for a, b in zip(rest + [''] * len(want), want + [''] * len(rest)):
        if a != b: sys.exit(f'원문 대조 실패.\n  화면: {a!r}\n  원문: {b!r}\n원문을 바꾸지 않았는지, 더한 글을 extra.txt에 적었는지 본다.')
print('원문 대조: 같음', len(want), '줄, 더한 글', len([x for x in got if x in extra]), '줄')

# 1-1. 출처 확인: 건수를 세어 빠진 것과 확인하지 못한 것을 드러낸다
ref = re.search(r'^※ 출처:?[ \t]*(.*(?:\n.*\S.*)*)', (H / 'source.md').read_text(), re.M)
shown = [l for l in ref[1].split('\n') if l.strip()] if ref else []
notes = [' '.join(x.split()) for x in re.findall(r'<!--\s*출처\s*\d+\s*:(.*?)-->', s, re.S)]
todo = [x for x in notes if '확인 필요' in x or not x] + ['HTML 주석에 전체 출처가 없다'] * max(0, len(shown) - len(notes))
print(f'출처: 화면 {len(shown)}줄, 주석 {len(notes)}개, 확인 안 됨 {len(todo)}건' + ''.join('\n  - ' + x for x in todo))
if rv and todo: sys.exit('확인 안 된 출처가 있어 검수 표시를 떼지 않는다. 사람이 확인한 내용으로 주석을 채운 뒤 다시 돌린다.')

# 2. 한 파일로
chars = ''.join(sorted(set(''.join(got) + '오전낮후시분0123456789 :%의학검수내부확인용안된출처건·'))); css = ''; tmp = pathlib.Path(tempfile.mkdtemp())
for w, n in ((400, 'Regular'), (600, 'SemiBold'), (700, 'Bold')):
    f = pathlib.Path(FONTS) / f'Pretendard-{n}.woff2'
    try:
        from fontTools import subset; import brotli  # noqa
        o = tmp / f'{n}.woff2'; subset.main([str(f), f'--text={chars}', '--flavor=woff2', '--layout-features=*', f'--output-file={o}'])
        from fontTools.ttLib import TTFont; t = TTFont(o)      # 추린 글꼴은 고친 판이라 예약된 이름 Pretendard를 쓰지 않는다(OFL). 저작권 표시는 그대로 둔다
        for r in t['name'].names:
            if r.nameID in (1, 3, 4, 6, 16, 17): t['name'].setName(str(r).replace('Pretendard', 'WNSubset'), r.nameID, r.platformID, r.platEncID, r.langID)
        t.save(o); f = o
    except ImportError: pass      # 꾸러미가 없으면 글꼴을 통째로 넣는다(파일이 2MB쯤 커진다)
    css += f"@font-face{{font-family:'Pretendard';font-weight:{w};src:url({uri(f)}) format('woff2')}}\n"
s = s.replace('<link rel="stylesheet" href="../fonts/fonts.css">', '')
s = s.replace('</head>', f'<style>{css}</style></head>', 1) if '</head>' in s else f'<style>{css}</style>' + s
if (H / 'img/sun').is_dir() and 'SUNPACK' in s:      # 끌어서 넘겨 보는 그림 묶음
    s = s.replace('<script>\n', '<script>window.SUNPACK=' + json.dumps({p.stem: uri(p) for p in sorted((H / 'img/sun').glob('*.webp'))}) + '</script>\n<script>\n', 1)
s = re.sub(r'(src|poster)="((?:img|video)/[^"]+)"', lambda m: f'{m[1]}="{uri(H / m[2])}"', s)
bad = re.search(r'<[^>]+(?:src|href|poster)="(?!data:|#)[^"]*"', s); assert not bad, '파일 밖을 가리키는 주소가 남았다: ' + bad[0][:120]

# 3. 검수 표시
bar = f'<!-- 의학 검수: {html.escape(rv)} -->' if rv else '<div style="max-width:430px;margin:0 auto;padding:8px 14px;background:#fff4e5;color:#a8480a;font:600 13px/1.4 Pretendard,sans-serif;text-align:center">의학 검수 전 · 내부 확인용' + (f' · 확인 안 된 출처 {len(todo)}건' if todo else '') + '</div>'
s = s.replace('<article>', bar + '\n<article>', 1)
logo = (pathlib.Path(FONTS).parent / 'logo.svg').read_text().replace('<svg ', '<svg style="display:block;width:84px;margin:34px 0 6px auto" ', 1)      # 위뉴 로고: 글 맨 끝, 오른쪽 정렬
s = s.replace('</article>', logo + '</article>', 1)
# 3-1. 문구 고치기: 검수 전 화면에서만. 글을 눌러 고치고 「바뀐 곳 복사」를 눌러 Claude에게 붙여 넣는다. 파일 자체는 바뀌지 않는다(원문은 source.md 하나).
EDIT = r"""<div id="wn-edit" style="max-width:430px;margin:0 auto;padding:6px 14px 10px;background:#fff4e5;text-align:center;font:600 13px/1.4 Pretendard,sans-serif">
<button id="wn-on" style="font:inherit;padding:6px 14px;border-radius:99px;border:1px solid #a8480a;background:#fff;color:#a8480a;cursor:pointer">문구 고치기</button>
<button id="wn-copy" hidden style="font:inherit;padding:6px 14px;border-radius:99px;border:0;background:#a8480a;color:#fff;cursor:pointer">바뀐 곳 복사</button>
<p id="wn-msg" style="margin-top:6px;font-weight:400;color:#a8480a" hidden></p><textarea id="wn-out" hidden readonly style="width:100%;height:120px;margin-top:6px;font:13px/1.4 monospace"></textarea></div>
<script>(function(){var Q='h1,h2,h3,p,li,figcaption,output,button,a,span,div',A,E=[],$=function(i){return document.getElementById(i)},msg=function(t){$('wn-msg').hidden=false;$('wn-msg').textContent=t};
$('wn-on').onclick=function(){A=document.querySelector('article');[].forEach.call(A.querySelectorAll(Q),function(e){if(e.innerText.trim()&&!e.querySelector(Q)&&!e.closest('svg')){e.contentEditable='plaintext-only';if(e.contentEditable!=='plaintext-only')e.contentEditable='true';e.style.outline='1px dashed #e0a060';e.style.outlineOffset='3px';E.push([e,e.innerText.trim()])}});
A.addEventListener('click',function(v){v.preventDefault();v.stopPropagation()},true);this.hidden=true;$('wn-copy').hidden=false;msg('점선 안의 글을 눌러 고친 뒤 「바뀐 곳 복사」를 누르고, Claude 대화에 붙여 넣으세요.')};
$('wn-copy').onclick=function(){var c=E.filter(function(x){return x[0].innerText.trim()!==x[1]});if(!c.length)return msg('바뀐 곳이 없습니다.');
var t='문구를 이렇게 고쳐 줘.\n'+c.map(function(x,i){return (i+1)+'. 원래: '+x[1].replace(/\n/g,' / ')+'\n   바꿈: '+x[0].innerText.trim().replace(/\n/g,' / ')}).join('\n'),o=$('wn-out');
o.hidden=false;o.value=t;o.select();var ok=false;try{ok=document.execCommand('copy')}catch(e){}if(navigator.clipboard)navigator.clipboard.writeText(t).catch(function(){});
msg(c.length+'곳이 바뀌었습니다. '+(ok?'복사했습니다. Claude 대화에 붙여 넣으세요.':'아래 글을 복사해 Claude 대화에 붙여 넣으세요.'))}})()</script>"""
if not rv: s = s.replace('<article>', EDIT + '\n<article>', 1)
title = re.sub(r'[\\/:*?"<>|]', '', html.unescape(re.sub('<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)[1])).strip())
out = OUTD / f'{title}.html'; out.write_text(s); print(out, round(out.stat().st_size / 1e6, 2), 'MB', '| 검수:', rv or '전')

# 4. 찍어 보기
CH = [shutil.which(n) for n in ('google-chrome', 'chromium', 'chrome')] + ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe']
ch = next((c for c in CH if c and pathlib.Path(c).exists()), None)
if not ch: print('크롬을 찾지 못해 찍지 않았다. 사용자에게 파일을 열어 보게 한다.')
else:
    shot = tmp / 'p.png'
    subprocess.run([ch, '--headless=new', '--hide-scrollbars', '--force-device-scale-factor=1', '--force-prefers-reduced-motion', '--window-size=600,9000', '--virtual-time-budget=4000', f'--screenshot={shot}', out.as_uri()], capture_output=True, timeout=120)
    im = Image.open(shot).convert('RGB'); bg = im.getpixel((2, im.height - 2)); y = im.height
    while y > 200 and all(im.getpixel((x, y - 1)) == bg for x in range(0, im.width, 43)): y -= 1
    for p in OUTD.glob('page-*.png'): p.unlink()
    n = 0
    for n, top in enumerate(range(0, y, 1400), 1): im.crop((0, top, im.width, min(y, top + 1400))).save(OUTD / f'page-{n}.png')
    print(f'찍은 화면: out/page-1.png … page-{n}.png (움직임을 끈 상태라 영상 자리는 멈춘 그림, 길이 {y}px). 열어서 확인한다.')
