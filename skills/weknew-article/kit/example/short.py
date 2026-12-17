"""숏폼(1080×1920, 소리 없음, 약 68초)을 장면마다 따로 그려 이어 붙인다.  python3 short.py [장면 번호…]  -> out/숏폼.mp4
장면 영상은 video/short_*.mp4로 남고, 번호를 주면 그 장면만 다시 그린 뒤 전부 다시 잇는다. 가운데 30초는 실제 시간으로 여섯 군데를 센다.
자막은 원문 문장 그대로다(engine.check_text로 대조). 모든 화면에 검수 표시와 로고가 있다."""
import pathlib, subprocess, sys
from functools import lru_cache, partial
import numpy as np
from PIL import Image
import draw as D
import engine as E
import scenes as S
from cards import CSS, LOGO, NOTE, AI, SOURCE, STEPS, WHENS
from draw import Book, canvas, finish, put, stamp

H = pathlib.Path(__file__).resolve().parent.parent
W, HT, FPS = 1080, 1920, 30
TMP = H / 'drafts' / 'short'
TEAL, CORAL, INK = (19, 143, 138), (226, 96, 61), (1, 1, 2)
PANEL = '#f1e6d8'

# ── 글자 판: 장면마다 투명 PNG로 찍어 둔다(이름 -> HTML) ──
T = lambda top, inner: f'<div class=a style="top:{top}px">{inner}</div>'
PLATES = {
    'chrome': f'<div class=badge style="top:150px;left:56px">{E.BADGE}</div><div class=logo style="top:156px">{LOGO}</div>',
    'title': T(1290, '<h1 style="font-size:92px">손 씻기,<br>30초면 달라집니다</h1>'),
    'daily': T(270, '<h2>물로만 헹구면 될까요?</h2>') + T(1330, '<p class=big>손은 하루 종일 문손잡이와 휴대폰,<br>그리고 얼굴 사이를 오갑니다.</p>'),
    'cmp1': '<div class=pill style="left:84px;top:342px;color:#7a6248">물로만 헹군 손</div>' + T(1500, '<p class=big>그런데 물로 잠깐 헹구는 것만으로는<br>손에 묻은 것이 다 씻기지 않습니다.</p>'),
    'cmp2': '<div class=pill style="left:84px;top:342px;color:#7a6248">물로만 헹군 손</div><div class=pill style="left:84px;top:912px;color:#138f8a">비누로 문지른 손</div>'
            + T(1500, '<p class=big>비누로 거품을 내고<br>구석구석 문질러야 씻겨 나가거든요.</p>'),
    'kdca': T(270, '<h2>30초, 여섯 군데</h2>') + T(360, '<p class=big>질병관리청은 흐르는 물에 비누로<br>30초 이상 씻으라고 안내합니다.<br>문지를 곳은 여섯 군데입니다.</p>'),
    'six': T(230, '<h2>30초, 여섯 군데</h2>'),
    'miss': T(1590, '<p class=big>엄지와 손톱 밑은 빠뜨리기 쉬우니<br>따로 챙겨 문질러 주세요.</p>'),
    'when': T(270, '<h2 style="font-size:64px">이럴 때는 꼭 씻어요</h2>'),
    'after': T(270, '<p class=big>씻은 뒤에는 물기를 잘 닦아 주세요.<br>물과 비누가 없을 때는<br>손 소독제를 대신 쓸 수 있습니다.</p>'),
    'end': T(1120, '<p class=big style="font-size:60px">30초는 생각보다 깁니다.<br>오늘 한 번, 끝까지 세어 보세요.</p>')
           + T(1440, f'<p class=fine style="font-size:24px">{SOURCE}<br>{NOTE}<br>{AI}</p>'),
}


def plates():
    """글자 판을 모두 찍고 글을 원문과 대조한다"""
    import re
    TMP.mkdir(parents=True, exist_ok=True)
    lines = [re.sub('<[^>]+>', '', x) for h in PLATES.values() for x in re.split(r'<br>|</div>|</p>|</h1>|</h2>', h)]
    E.check_text([l for l in lines if l != E.BADGE] + STEPS + WHENS + ['물기 닦기', '손 소독제', '빠뜨리기 쉬워요'])
    for k, h in PLATES.items(): E.shot(CSS + h, W, HT, str(TMP / f'{k}.png'), clear=True)


@lru_cache(maxsize=None)
def plate(k): return np.asarray(Image.open(TMP / f'{k}.png').convert('RGBA'), np.float32) / 255


@lru_cache(maxsize=None)
def word(t, size, colour=INK, weight='Bold'): return np.asarray(E.text(t, size, weight, colour), np.float32) / 255


def over(im, A, x=0, y=0, al=1.0, centre=False):
    """RGBA 그림 A를 im(0…1 실수)에 얹는다. centre=True면 x가 가운데"""
    if al <= 0: return
    h, w = A.shape[:2]; x = int(x - w / 2) if centre else int(x)
    a = A[..., 3:] * al; R = im[y:y + h, x:x + w]; R *= 1 - a; R += A[..., :3] * a


ramp = lambda i, a, n=12: float(np.clip((i - a) / n, 0, 1))         # i번째 장에서 a부터 n장에 걸쳐 0→1


def frame(i, d):
    """모든 장면이 거치는 마무리: 그림을 줄이고, 글자 판을 얹고, 장면 처음과 끝을 종이색으로 부드럽게 잇는다"""
    C, items = d['fn'](i, d)
    n, fin = d['n'], d.get('fade', (8, 8))
    a = min(1.0, (i + 1) / fin[0] if fin[0] else 1, (n - i) / fin[1] if fin[1] else 1)
    C = 1 - (1 - C) * a
    im = finish(C).astype(np.float32) / 255
    for it in items: over(im, *it[:3], al=(it[3] if len(it) > 3 else 1) * a, centre=len(it) > 4)
    over(im, plate('chrome'))
    return (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)


# ── 장면 ──  준비 함수(이름)가 data를 돌려주고, data['fn'](i, data)이 (두 배 캔버스, 얹을 글자들)을 돌려준다
def f_hero(i, d):
    C = canvas(2 * W, 2 * HT); stamp(C, S.hero_canvas(i, d['hero']), (2 * W - S.HW) // 2, 820, fade=(260, 220))
    return C, [(plate('title'), 0, 0)]


def f_daily(i, d):
    C = canvas(2 * W, 2 * HT); L = d['L']
    for k in range(3): put(C, L[f'daily_{k}'], al=ramp(i, 6 + 16 * k))
    put(C, L['daily_loop'], al=ramp(i, 54, 16))
    return C, [(plate('daily'), 0, 0)]


def f_cmp(i, d):
    C = canvas(2 * W, 2 * HT); stamp(C, d['water'], 120, 640, r=48, tint=PANEL)
    a = ramp(i, 84, 14); stamp(C, d['soap'], 120, 1780, r=48, tint=PANEL, al=a)      # 3초 뒤 비누로 문지른 손이 나온다
    return C, [(plate('cmp1'), 0, 0, 1 - ramp(i, 78, 10)), (plate('cmp2'), 0, 0, ramp(i, 90, 10))]       # 자막은 겹치지 않게 차례로


def f_kdca(i, d):
    C = canvas(2 * W, 2 * HT)
    for k, P in enumerate(d['poses']): stamp(C, P, 330 + 760 * (k % 2), 1200 + 760 * (k // 2), r=36, tint=PANEL, al=ramp(i, 16 + 8 * k, 10))
    return C, [(plate('kdca'), 0, 0)]


def f_step(i, d):
    k = d['k']; g = 150 * k + i                                        # 30초 안에서 지금이 몇 번째 장인지
    P = S.step_canvas(d['pose'], i / 60, arrows=True)
    w = (i - d['n'] + 7) / 12 if 'next' in d and i >= d['n'] - 6 else (.5 - (i + 1) / 12 if 'prev' in d and i < 6 else 0)   # 자세 사이 12장 겹쳐 바꾸기
    if w > 0: P = P * (1 - w) + S.step_canvas(d['next' if i >= 6 else 'prev'], i / 60, arrows=True) * w
    C = canvas(2 * W, 2 * HT); stamp(C, P, 200, 640, r=60, tint=PANEL)
    col = CORAL if k > 3 else TEAL
    bar = np.zeros((26, 840, 4), np.float32); bar[..., :3] = np.array((226, 216, 204)) / 255; bar[..., 3] = 1
    bar[:, :int(840 * (g + 1) / 900), :3] = np.array(TEAL) / 255
    items = [(plate('six'), 0, 0, 1.0), (bar, 120, 1240, 1.0), (word(f'{g // 30 + 1}초', 120), W // 2, 1290, 1.0, True),
             (word(f'{k + 1}  {STEPS[k]}', 66, col), W // 2, 1450, 1.0 - 2 * w, True)]       # 이름은 겹치지 않게: 사라졌다가 다음 이름이 나온다
    if k > 3: items.append((plate('miss'), 0, 0, 1.0 if k == 5 else ramp(i, 0, 10)))
    return C, items


def f_when(i, d):
    C = canvas(2 * W, 2 * HT); items = [(plate('when'), 0, 0)]
    for k, P in enumerate(d['pics']):
        x, y = 60 + 1040 * (k % 2), 760 + 1260 * (k // 2); a = ramp(i, 6 + 14 * k)     # 넷 다 2.5초 안에 나온다
        stamp(C, P, x, y, r=44, tint=PANEL, al=a)
        items.append((word(WHENS[k], 44), x // 2 + 250, y // 2 + 586, a, True))
    return C, items


def f_after(i, d):
    C = canvas(2 * W, 2 * HT); items = [(plate('after'), 0, 0)]
    L = d['san']; top, land = d['drop']; u = min(1.0, (i % 60) / 26) ** 2                        # 2초마다 방울 하나가 손바닥에 떨어진다
    P = canvas(*AFTER)
    for n in ('sa_arm', 'sa_hand'): put(P, L[n])
    put(P, L['sa_pool'], al=ramp(i, 26, 6))
    put(P, L['sa_pump'])
    if u < 1: put(P, L['sa_drop'], *((land - top) * u))
    for k, (P, t) in enumerate(zip((d['dry'], P), ('물기 닦기', '손 소독제'))):
        x, y = 80 + 1040 * k, 1040; a = ramp(i, 10 + 24 * k)
        stamp(C, P, x, y, r=44, tint=PANEL, al=a)
        items.append((word(t, 48), x // 2 + AFTER[0] // 4, y // 2 + AFTER[1] // 2 + 22, a, True))
    return C, items


def f_end(i, d):
    C = canvas(2 * W, 2 * HT); L = d['L']
    for n in d['order']: put(C, L[n], al=.55 + .45 * np.cos(D.TAU * i / 45) ** 2 if n.endswith('spark') else 1.0)   # 반짝임만 숨 쉬듯
    C[1900:] = 1 - (1 - C[1900:]) * np.clip((2160 - np.arange(1900, 2 * HT)) / 260, 0, 1)[:, None, None]        # 몸 아래쪽은 글 앞에서 흐린다
    return C, [(plate('end'), 0, 0)]


SCENES = ['hero', 'daily', 'cmp', 'kdca'] + [f'step{k}' for k in range(6)] + ['when', 'after', 'end']
AFTER = (960, 2200)                                   # 물기 닦기와 손 소독제 세로 칸(두 배 크기)
N = dict(hero=S.HN, daily=150, cmp=210, kdca=120, when=180, after=180, end=180, **{f'step{k}': 150 for k in range(6)})     # 장면마다 장 수(30장 = 1초)


def setup(name):
    d = {'fn': globals()['f_' + name.rstrip('0123456789')], 'n': N[name]}
    if name == 'hero': d['hero'] = S.hero_setup()
    if name == 'daily':
        b = Book(2 * W, 2 * HT, seed=5); S.pic_daily(b, [(560, 1150), (1600, 1150), (1080, 2100)], 400); d['L'] = b.L
    if name == 'cmp':
        d['water'], d['soap'] = (S.art(1920, 1080, S.pic_hands, 960, 620, 3.9, soap=k) for k in (False, True))
    if name == 'kdca': d['poses'] = [S.step_canvas(S.step_setup(k, 740), 0, True) for k in range(6)]
    if name.startswith('step'):
        k = d['k'] = int(name[4:]); d['pose'] = S.step_setup(k, 1760)
        if k < 5: d['next'] = S.step_setup(k + 1, 1760)
        if k > 0: d['prev'] = S.step_setup(k - 1, 1760)
        d['fade'] = (8 if d['k'] == 0 else 0, 8 if d['k'] == 5 else 0)       # 30초 동안은 끊지 않는다
    if name == 'when': d['pics'] = [S.art(1000, 1140, fn, 500, 570, 2.0) for fn in (S.pic_home, S.pic_toilet, S.pic_meal, S.pic_sneeze)]
    if name == 'after':
        w, h = AFTER; d['dry'] = S.art(w, h, S.pic_dry, w // 2, h // 2, w / 400)
        b = Book(w, h, seed=29); S.pic_sanitizer(b, w // 2, h // 2, w / 400, drop=0); d['san'] = b.L; d['drop'] = b.drop
    if name == 'end':
        b = Book(2 * W, 2 * HT, seed=9); d['order'] = S.pic_done(b, 1080, 1000, 3.4); d['L'] = b.L
    return d


if __name__ == '__main__':
    plates()
    pick = [SCENES[int(a)] for a in sys.argv[1:] if a.isdigit()] or SCENES
    for name in pick:
        E.render(f'short_{name}', frame, N[name], partial(setup, name), crf=20)
    (TMP / 'list.txt').write_text(''.join(f"file '{H / 'video' / f'short_{n}.mp4'}'\n" for n in SCENES))
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(TMP / 'list.txt'), '-c', 'copy', '-movflags', '+faststart', str(H / 'out' / '숏폼.mp4')], check=True)
    print('out/숏폼.mp4')
