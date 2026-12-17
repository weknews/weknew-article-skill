"""위뉴 그림 글: 준비.
  python3 setup.py check          무엇이 있고 없는지 본다
  python3 setup.py install        없는 것을 설치한다(파이썬 꾸러미 넷, Claude Drawing 그림 도구)
  python3 setup.py init <폴더>    작업 폴더를 만든다(kit 복사 + paths.py)
그림 도구는 github.com/cloveric/claude-drawing-skill (MIT)의 정해 둔 판을 ~/.weknew-article 에 받는다. 다른 곳은 건드리지 않는다."""
import importlib.util, json, os, pathlib, shutil, subprocess, sys, urllib.parse, urllib.request
HERE = pathlib.Path(__file__).resolve().parent
COMMIT = '6af36dc717b63d6ddafb54d2eaa120cacd99ab4d'          # 예시를 만들 때 쓴 판
RAW = f'https://raw.githubusercontent.com/cloveric/claude-drawing-skill/{COMMIT}/'
HOME = pathlib.Path(os.environ.get('WEKNEW_ARTICLE_HOME') or pathlib.Path.home() / '.weknew-article')
DRAW = HOME / f'claude-drawing-{COMMIT[:7]}'
PKG = {'numpy': 'numpy', 'PIL': 'Pillow', 'fontTools': 'fonttools', 'brotli': 'brotli'}
FILES = (HERE / 'drawing-files.txt').read_text().split('\n')
FILES = [f for f in FILES if f]
has = lambda m: importlib.util.find_spec(m) is not None


def state():
    return {'파이썬': sys.version.split()[0], **{p: has(m) for m, p in PKG.items()},
            'Claude Drawing': all((DRAW / f).exists() for f in FILES), 'ffmpeg(움직이는 그림에 필요)': bool(shutil.which('ffmpeg'))}


def install():
    need = [p for m, p in PKG.items() if not has(m)]
    if need:
        pip = [sys.executable, '-m', 'pip', 'install', '-q']
        if subprocess.run(pip + need).returncode and subprocess.run(pip + ['--user'] + need).returncode: sys.exit('파이썬 꾸러미 설치 실패: ' + ' '.join(need))
    todo = [f for f in FILES if not (DRAW / f).exists()]
    for i, f in enumerate(todo):
        d = DRAW / f; d.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(RAW + urllib.parse.quote(f), timeout=60) as r: data = r.read()
        tmp = d.with_suffix(d.suffix + '.part'); tmp.write_bytes(data); tmp.replace(d)
        if i % 30 == 0: print(f'그림 도구 받는 중 {i + 1}/{len(todo)}', flush=True)
    if not shutil.which('ffmpeg'): print('ffmpeg가 없다. 움직이는 그림을 만들려면 사용자에게 묻고 설치한다(맥: brew install ffmpeg, 윈도우: winget install ffmpeg). 없으면 멈춘 그림으로 만든다.')


def init(dst):
    dst = pathlib.Path(dst).resolve()
    if dst.exists() and any(dst.iterdir()): sys.exit(f'{dst} 폴더가 비어 있지 않다')
    shutil.copytree(HERE / 'kit', dst, dirs_exist_ok=True)
    (dst / 'paths.py').write_text(f'DRAWLIB = {str(DRAW / "lib")!r}\nFONTS = {str(HERE / "fonts")!r}\nDRAWING_SKILL = {str(DRAW / "SKILL.md")!r}\n')
    print('작업 폴더:', dst); print('그림 도구 설명서:', DRAW / 'SKILL.md')

def update():
    """새 버전이 나왔는지 공개 저장소의 plugin.json과 견준다. 아무것도 보내지 않고 읽기만 한다. 안 되면 조용히 넘어간다."""
    try:
        mine = json.loads((HERE.parents[1] / '.claude-plugin' / 'plugin.json').read_text())['version']
        with urllib.request.urlopen('https://raw.githubusercontent.com/weknews/weknew-article-skill/main/.claude-plugin/plugin.json', timeout=4) as r: new = json.load(r)['version']
        v = lambda x: [int(n) for n in x.split('.')]
        return {'버전': mine, **({'새 버전': new} if v(new) > v(mine) else {})}
    except Exception: return {}


if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if c == 'install': install()
    if c == 'init':
        if not state()['Claude Drawing']: sys.exit('먼저 python3 setup.py install')
        init(sys.argv[2]); sys.exit()
    print(json.dumps({**state(), **update()}, ensure_ascii=False, indent=1))
