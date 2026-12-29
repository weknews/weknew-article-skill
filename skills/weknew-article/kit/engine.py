"""그린 것을 파일로 내보내는 일만 한다. 무엇을 어떻게 그릴지는 네가 쓰는 그림 코드(draw.py 같은 이름으로 이 폴더에 둔다)가 정한다.

  drafts(이름, 프레임함수, [프레임 번호…], 준비함수)   -> drafts/이름_번호.png   (직접 열어 본다)
  render(이름, 프레임함수, 프레임 수, 준비함수, still=번호) -> video/이름.mp4, img/이름.webp(첫 장), img/이름_still.webp. still=None이면 img에는 아무것도 남기지 않는다(숏폼 장면처럼 영상만 필요할 때)
  save(이름, 그림)                                      -> img/이름.webp        (멈춘 그림, 소품)
  shot(html, 너비, 높이, 파일)                          -> HTML 조각을 찍은 PNG  (카드뉴스, 자막 판)
  text(글, 크기)                                        -> 글자 그림(RGBA)
  check_text([쓴 글…], approved=[확인받은 줄인 문구…])   -> 원문 대조. 다르면 멈춘다

프레임함수(i, data)는 높이×너비×3의 uint8 배열을 돌려준다. 준비함수()는 한 번만 그려 둘 것(부위 레이어 따위)을 돌려주고 그것이 data로 온다.
둘 다 draw.py의 맨 바깥에 def로 쓴다(여러 프로세스가 나눠 그린다). ffmpeg가 없으면 render는 멈춘 그림만 만든다."""
import contextlib, multiprocessing as mp, os, shutil, socket, subprocess, time
import numpy as np
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
_D = {}


def _init(setup): _D['d'] = setup() if setup else None
def _job(a): return a[0](a[1], _D['d'])
def _frames(fn, idx, setup):
    with mp.Pool(min(8, os.cpu_count() or 2, len(idx)), initializer=_init, initargs=(setup,)) as po: return po.map(_job, [(fn, i) for i in idx], chunksize=2)
def _dir(n): d = os.path.join(H, n); os.makedirs(d, exist_ok=True); return d


@contextlib.contextmanager
def _turn():
    """영상은 이 컴퓨터에서 한 번에 하나씩 뽑는다. 여러 편을 같이 만들 때 서로 느려지지 않게 한다. 포트를 잡아 두는 방식이라 중간에 죽어도 저절로 풀린다(밖으로 접속하지 않는다)."""
    s = socket.socket(); told = False
    while True:
        try: s.bind(('127.0.0.1', 47653)); break
        except OSError:
            if not told: print('다른 영상을 뽑는 중이라 차례를 기다린다', flush=True); told = True
            time.sleep(1)
    try: yield
    finally: s.close()


def drafts(name, fn, idx, setup=None):
    for i, x in zip(idx, _frames(fn, list(idx), setup)): Image.fromarray(x).save(f"{_dir('drafts')}/{name}_{i}.png")
    print('drafts/', name, list(idx))


def save(name, im, quality=88):
    (im if isinstance(im, Image.Image) else Image.fromarray(im)).save(f"{_dir('img')}/{name}.webp", quality=quality, method=6)


def render(name, fn, n, setup=None, fps=30, crf=17, still=0):
    if not shutil.which('ffmpeg'):
        save(name + '_still', _frames(fn, [still or 0], setup)[0]); print(name, 'ffmpeg 없음: 멈춘 그림만'); return
    e = first = prev = None; step = 0.0; g = lambda x: x.astype(np.float32).mean(2)
    with _turn(), mp.Pool(min(8, os.cpu_count() or 2, n), initializer=_init, initargs=(setup,)) as po:
        for i, x in enumerate(po.imap(_job, [(fn, i) for i in range(n)], chunksize=2)):      # 한 장씩 ffmpeg로 흘려보낸다(긴 영상도 메모리에 쌓지 않는다)
            if e is None:
                h, w = x.shape[:2]; assert h % 2 == 0 and w % 2 == 0, '가로세로는 짝수'; first = x; still is None or save(name, x, 86)
                e = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf),
                                      '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', f"{_dir('video')}/{name}.mp4"], stdin=subprocess.PIPE)
            else: step = max(step, float(np.abs(g(x) - g(prev)).mean()))
            if i == still: save(name + '_still', x, 86)
            e.stdin.write(x.tobytes()); prev = x
    e.stdin.close(); assert e.wait() == 0; seam = float(np.abs(g(first) - g(prev)).mean())
    print(f"{name}: {n}장, {os.path.getsize(f'{H}/video/{name}.mp4') // 1000}KB | 끝과 처음의 차이 {seam:.2f} (프레임 사이 최대 {step:.2f}; 훨씬 크면 이음매가 튄다. 되풀이되는 움직임은 모두 영상 길이로 나누어떨어지게 짠다)")


BADGE = '의학 검수 전 · 내부 확인용'      # 검수 전 결과물의 모든 카드와 영상 화면에 보이게 넣는다


def shot(html, w, h, out, clear=False):
    """HTML 조각을 크롬으로 찍어 w×h PNG로 낸다(카드뉴스 한 장, 영상에 얹을 자막 판). clear=True면 바탕이 투명하다. 글꼴 이름은 P."""
    import pathlib, tempfile
    from paths import FONTS
    C = [shutil.which(n) for n in ('google-chrome', 'chromium', 'chrome')] + ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe']
    ch = next((c for c in C if c and os.path.exists(c)), None); assert ch, '크롬이 없다. 글자는 text()로 그려 넣는다'
    css = ''.join(f"@font-face{{font-family:P;font-weight:{n};src:url('{pathlib.Path(FONTS, f'Pretendard-{f}.woff2').as_uri()}')}}" for n, f in ((400, 'Regular'), (600, 'SemiBold'), (700, 'Bold')))
    f = pathlib.Path(tempfile.mkdtemp()) / 'p.html'
    f.write_text(f'<!doctype html><meta charset=utf-8><style>{css}*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:{w}px;height:{h}px;overflow:hidden;font-family:P;word-break:keep-all;background:{"transparent" if clear else "#fff"}}}</style><body>{html}')
    subprocess.run([ch, '--headless=new', '--hide-scrollbars', '--force-device-scale-factor=1', f'--window-size={w},{h}', '--virtual-time-budget=3000', '--allow-file-access-from-files',
                    *(['--default-background-color=00000000'] if clear else []), f'--screenshot={out}', f.as_uri()], capture_output=True, timeout=120)
    assert Image.open(out).size == (w, h); return out


def text(txt, size, weight='Bold', fill=(1, 1, 2)):
    """글자 한 줄을 투명 바탕 RGBA 그림으로. 그림 안의 짧은 글자나 자막에 쓴다."""
    import io
    from PIL import ImageDraw, ImageFont
    from paths import FONTS
    f = ImageFont.truetype(io.BytesIO(open(f'{FONTS}/Pretendard-{weight}.woff2', 'rb').read()), size); x0, y0, x1, y1 = f.getbbox(txt)
    im = Image.new('RGBA', (x1 - x0 + 8, y1 - y0 + 8), (0, 0, 0, 0)); ImageDraw.Draw(im).text((4 - x0, 4 - y0), txt, font=f, fill=fill); return im


def check_text(lines, approved=()):
    """카드뉴스와 숏폼에 쓴 글을 대조한다. 한 줄 한 줄이 source.md에 그대로 있거나, extra.txt에 있거나, 사용자가 확인한 줄인 문구(approved)여야 한다."""
    import re
    flat = lambda t: re.sub(r'\s', '', t); src = flat(re.sub(r'(?m)^(#+|-) ', '', open(f'{H}/source.md').read()))
    ok = [flat(x) for x in list(approved) + open(f'{H}/extra.txt').read().split('\n')]
    bad = [l for l in lines if flat(l) and flat(l) not in src and flat(l) not in ok]
    assert not bad, '원문에 없는 글: ' + ' / '.join(bad); print('글 대조: 같음', len(lines), '줄')


def _demo_frame(i, d): a = np.full((90, 160, 3), 240, np.uint8); a[20:70, 10 + i * 4:40 + i * 4] = (230, 90, 60); return a
if __name__ == '__main__':      # 스스로 점검: 작은 영상과 밑그림이 만들어지는지
    drafts('demo', _demo_frame, [0, 10]); render('demo', _demo_frame, 20, still=10)
    assert text('가나다', 40).size[0] > 60; shot('<h1 style="font:700 60px P">가나다</h1>', 600, 200, f'{H}/drafts/demo_shot.png')
    assert os.path.exists(f'{H}/drafts/demo_10.png') and os.path.exists(f'{H}/img/demo_still.webp'); print('engine ok')
