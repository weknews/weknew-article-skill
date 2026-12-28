"""카드뉴스 8장(1080×1350 PNG)을 만든다.  python3 cards.py  -> out/카드뉴스/01.png … 08.png
그림은 아티클 그림을 줄여 붙이지 않고 카드 판형에 맞춰 새로 앉힌다. 글은 원문 문장을 그대로, 원문 순서대로 쓴다(아니면 멈춘다).
숏폼(short.py)도 여기의 글자 판 함수(overlay, html_page)를 같이 쓴다."""
import pathlib, re, tempfile
from PIL import Image
import draw as D
import engine as E
import scenes as S
from draw import finish, stamp
from paths import FONTS

H = pathlib.Path(__file__).resolve().parent.parent; OUT = H / 'out' / '카드뉴스'; TMP = pathlib.Path(tempfile.mkdtemp())
W, HT = 1080, 1350                                    # 다 그린 크기. 그림 캔버스는 두 배
NOTE, AI = [l for l in (H / 'extra.txt').read_text().split('\n') if l.startswith('* ')]
SOURCE = '※ 출처<br>질병관리청. 올바른 손씻기 6단계.'
LOGO = (pathlib.Path(FONTS).parent / 'logo.svg').read_text()
CSS = '''<style>
body{color:#010102;position:relative}
.badge{position:absolute;left:40px;top:36px;padding:8px 18px;border-radius:99px;background:#fff4e5;color:#a8480a;font:600 24px P}
.logo{position:absolute;left:470px;top:42px;width:140px} .logo svg{width:140px;height:auto;display:block}
.no{position:absolute;right:44px;top:44px;font:400 24px P;color:#848487}
.a{position:absolute;left:60px;right:60px}
h1{font:700 80px/1.28 P;letter-spacing:-.025em} h2{font:700 54px/1.3 P;letter-spacing:-.02em;color:#138f8a}
p{font:400 40px/1.5 P;letter-spacing:-.01em} p.big{font:700 52px/1.4 P;letter-spacing:-.02em}
.lab{font:600 38px/1.3 P} .lab i{display:inline-block;width:50px;height:50px;margin-right:14px;border-radius:50%;background:#138f8a;color:#fff;font:700 30px/50px P;font-style:normal;text-align:center;vertical-align:4px}
.miss i{background:#e2603d} .tag{display:inline-block;margin-top:14px;padding:6px 16px;border-radius:99px;background:#e2603d;color:#fff;font:600 28px P}
.pill{position:absolute;padding:8px 20px;border-radius:99px;background:rgba(255,255,255,.9);font:600 30px P}
.fine{font:400 21px/1.6 P;color:#6d6d70}
</style>'''


def html_page(body, w, h):
    """검수 표시와 로고를 얹은 투명 글자 판 HTML"""
    return f'{CSS}<div class=badge>{E.BADGE}</div><div class=logo>{LOGO}</div>{body}'


def overlay(im, body, w, h, name):
    """다 그린 그림(uint8) 위에 글자 판을 찍어 얹는다"""
    png = E.shot(html_page(body, w, h), w, h, str(TMP / f'{name}.png'), clear=True)
    out = Image.fromarray(im).convert('RGBA'); out.alpha_composite(Image.open(png).convert('RGBA'))
    return out.convert('RGB')


def pose(k, w, arrows=True, t=0.0):
    """자세 k를 w×w(두 배 크기) 캔버스로"""
    return S.step_canvas(S.step_setup(k, w), t, arrows)


def card_canvas(): return D.canvas(2 * W, 2 * HT)


# ── 카드마다 그림(두 배 좌표) ──
def art_cover():
    C = card_canvas(); hd = S.hero_setup()
    stamp(C, S.hero_canvas(20, hd), (2 * W - S.HW) // 2, 2 * HT - S.HH, fade=(260, 0))
    return C


def art_daily():
    return S.art(2 * W, 2 * HT, S.pic_daily, [(560, 1210), (1600, 1210), (1080, 2160)], 400)


def art_compare():
    C = card_canvas()
    for k, y in enumerate((580, 1440)):
        stamp(C, S.art(1920, 800, S.pic_hands, 960, 470, 3.0, soap=bool(k)), 120, y, r=48, tint='#f1e6d8')
    return C


GRID = [(120 + 660 * (k % 3), 860 + 800 * (k // 3)) for k in range(6)]        # 여섯 자세 칸(두 배 좌표, 칸 600)


def art_six():
    C = card_canvas()
    for k, (x, y) in enumerate(GRID): stamp(C, pose(k, 600), x, y, r=36, tint='#f1e6d8')
    return C


ROWS = [(120, 700), (120, 1690)]                     # 왼쪽 그림 칸 + 오른쪽 글(두 배 좌표, 칸 940)


def art_rows(pics):
    C = card_canvas()
    for (x, y), P in zip(ROWS, pics): stamp(C, P, x, y, r=44, tint='#f1e6d8')
    return C


AFTER, AFTER_X, AFTER_Y = (930, 1720), (120, 1110), 700       # 물기 닦기, 손 소독제: 나란한 세로 칸(두 배 좌표)


def art_after():
    C = card_canvas(); w, h = AFTER
    for x, fn in zip(AFTER_X, (S.pic_dry, S.pic_sanitizer)): stamp(C, S.art(w, h, fn, w // 2, h // 2, w / 400), x, AFTER_Y, r=44, tint='#f1e6d8')
    return C


WHEN = [(180 + 940 * (k % 2), 480 + 1020 * (k // 2)) for k in range(4)]       # 네 칸(두 배 좌표, 칸 860)


def art_when():
    C = card_canvas()
    for (x, y), fn in zip(WHEN, (S.pic_home, S.pic_toilet, S.pic_meal, S.pic_sneeze)):
        stamp(C, S.art(860, 860, fn, 430, 430, 1.61), x, y, r=40, tint='#f1e6d8')
    return C


def art_done():
    C = card_canvas()
    stamp(C, S.art(2160, 1400, S.pic_done, 1080, 600, 3.0), 0, 220, fade=(0, 160))
    return C


# ── 카드 글(class=s 인 글만 원문 대조에 쓴다. 나머지 글은 원문이나 extra.txt에 있는 낱말) ──
s = lambda t, tag='p', cls='': f'<{tag} class="s {cls}">{t}</{tag}>'
lab = lambda n, t, miss=False: f'<div class="lab{" miss" if miss else ""}"><i>{n}</i>{t}</div>'
STEPS = ['손바닥', '손등', '손가락 사이', '두 손 모아 손가락 끝', '엄지손가락', '손톱 밑']
WHENS = ['밖에서 돌아왔을 때', '화장실을 다녀온 뒤', '음식을 먹거나 만들기 전', '기침이나 재채기를 한 뒤']

CARDS = [
    (art_cover, f'<div class=a style="top:190px">{s("손 씻기,<br>30초면 달라집니다", "h1")}</div>'),
    (art_daily, f'<div class=a style="top:150px">{s("물로만 헹구면 될까요?", "h2")}<div style="height:22px"></div>{s("손은 하루 종일 문손잡이와 휴대폰,<br>그리고 얼굴 사이를 오갑니다.")}</div>'),
    (art_compare, f'<div class=a style="top:140px">{s("그런데 물로 잠깐 헹구는 것만으로는<br>손에 묻은 것이 다 씻기지 않습니다.")}</div>'
                  f'<div class=pill style="left:84px;top:314px;color:#7a6248">물로만 헹군 손</div><div class=pill style="left:84px;top:744px;color:#138f8a">비누로 문지른 손</div>'
                  f'<div class=a style="top:1180px">{s("비누로 거품을 내고<br>구석구석 문질러야 씻겨 나가거든요.")}</div>'),
    (art_six, f'<div class=a style="top:140px">{s("30초, 여섯 군데", "h2")}<div style="height:18px"></div>{s("질병관리청은 흐르는 물에 비누로<br>30초 이상 씻으라고 안내합니다.<br>문지를 곳은 여섯 군데입니다.")}</div>'
              + ''.join(f'<div class="s lab{" miss" if k > 3 else ""}" style="position:absolute;left:{x // 2}px;top:{y // 2 + 312}px;width:330px;font-size:{30 if k == 3 else 34}px"><i>{k + 1}</i>{t}</div>' for k, ((x, y), t) in enumerate(zip(GRID, STEPS)))
              + ''.join(f'<div style="position:absolute;left:{x // 2 - 3}px;top:{y // 2 - 3}px;width:306px;height:306px;border:6px solid #e2603d;border-radius:20px"></div>' for x, y in GRID[4:])),
    (lambda: art_rows([pose(4, 940), pose(5, 940)]), f'<div class=a style="top:150px">{s("엄지와 손톱 밑은 빠뜨리기 쉬우니<br>따로 챙겨 문질러 주세요.", cls="big")}</div>'
                  + ''.join(f'<div style="position:absolute;left:600px;top:{y // 2 + 170}px">{lab(n, t, True)}<div class=tag>빠뜨리기 쉬워요</div></div>' for (x, y), n, t in zip(ROWS, (5, 6), STEPS[4:]))),
    (art_when, f'<div class=a style="top:140px">{s("이럴 때는 꼭 씻어요", "h2")}</div>'
               + ''.join(f'<div class="s lab" style="position:absolute;left:{x // 2}px;top:{y // 2 + 445}px;width:440px;font-size:32px">{t}</div>' for (x, y), t in zip(WHEN, WHENS))),
    (art_after, f'<div class=a style="top:130px">{s("씻은 뒤에는 물기를 잘 닦아 주세요.<br>물과 비누가 없을 때는<br>손 소독제를 대신 쓸 수 있습니다.")}</div>'
     + ''.join(f'<div class=lab style="position:absolute;left:{x // 2}px;top:{AFTER_Y // 2 + AFTER[1] // 2 + 14}px;width:{AFTER[0] // 2}px;text-align:center">{t}</div>' for x, t in zip(AFTER_X, ('물기 닦기', '손 소독제')))),
    (art_done, f'<div class=a style="top:850px">{s("30초는 생각보다 깁니다.<br>오늘 한 번, 끝까지 세어 보세요.", cls="big")}</div>'
               f'<div class=a style="top:1135px">{s(SOURCE, cls="fine")}<p class=fine style="margin-top:6px">{NOTE}<br>{AI}</p></div>'),
]


def plain(h): return [re.sub('<[^>]+>', '', x) for x in re.split(r'<br>|</div>|</p>|</h1>|</h2>', re.sub(r'<i>.*?</i>', '', h))]


def check():
    """원문이 처음부터 끝까지 순서대로 다 들어갔는지, 그 밖의 글이 모두 원문이나 extra.txt에 있는지"""
    flat = lambda t: re.sub(r'\s', '', t)
    want = flat(re.sub(r'(?m)^(#+|-) ', '', (H / 'source.md').read_text()))
    got = flat(''.join(re.sub('<[^>]+>', '', m) for _, b in CARDS for m in re.findall(r'class="s[^"]*"[^>]*>(.*?)</(?:p|h1|h2|div)>', re.sub(r'<i>.*?</i>', '', b))))
    assert got == want, '카드 원문 대조 실패: ' + next(f'{got[i:i + 30]!r} / {want[i:i + 30]!r}' for i in range(len(want) + 1) if got[i:i + 1] != want[i:i + 1])
    E.check_text([l for _, b in CARDS for l in plain(b)])


def card(i):
    fn, body = CARDS[i]
    im = overlay(finish(fn()), f'<div class=no>{i + 1} / {len(CARDS)}</div>{body}', W, HT, f'c{i}')
    im.save(OUT / f'{i + 1:02d}.png'); print(OUT / f'{i + 1:02d}.png')


if __name__ == '__main__':
    import sys
    OUT.mkdir(parents=True, exist_ok=True); check()
    for i in ([int(a) - 1 for a in sys.argv[1:]] or range(len(CARDS))): card(i)
