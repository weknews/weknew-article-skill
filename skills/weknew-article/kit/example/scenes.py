"""아티클 그림과 움직이는 그림을 그린다. 카드뉴스(cards.py)와 숏폼(short.py)도 여기 그림 함수를 다른 판형에 다시 앉혀 쓴다.
python3 scenes.py [이름…]   (이름 없이 돌리면 hero, steps. --draft를 붙이면 영상 대신 drafts/에 몇 장만)
  hero     세면대 앞에서 거품을 내는 사람(움직임)        -> video/hero.mp4, img/hero*.webp
  steps    여섯 군데를 문지르는 손(자세마다 움직임)      -> video/step1.mp4 … step6.mp4, img/step*.webp
  daily    문손잡이, 휴대폰, 얼굴을 잇는 세 동그라미     -> img/daily.webp
  compare  물로만 헹군 손 / 비누로 문지른 손             -> img/water.webp, img/soap.webp
  when     꼭 씻어야 할 네 때                            -> img/when1.webp … when4.webp
  after    물기 닦기, 손 소독제, 다 씻은 손              -> img/dry.webp, img/sanitizer.webp, img/done.webp
"""
import sys
from functools import partial
import numpy as np
import draw as D
import engine as E
from draw import Book, Frame, put, moved, canvas, finish, merge

# ============================================================ 1. 맨 위: 세면대 앞에서 거품 내기
HW, HH, HN = 1920, 1600, 120                 # 두 배 캔버스, 4초 되풀이
HAND_S, CX, CY = D.HAND_K * 3.7, 960, 800
NECK = (CX, 690)


def hero_setup():
    b = Book(HW, HH, seed=3)
    D.tiles(b, -40, -40, HW + 40, 1300, 150, 960, 420, 1050)
    D.towel(b, 1660, 430, 1.2)
    Ft = Frame(CX, NECK[1], 3.05); D.torso(b, Ft)
    D.head(b, Frame(CX, 422, 3.7))
    D.proportions('hero', 3.7, HAND_S, 3.05)
    # 손: 손바닥을 맞대고 비빈다(자세 1과 같은 손). 팔은 어깨 -> 팔꿈치(옆으로 벌어져 조금 아래) -> 손목 사슬
    s = HAND_S
    Fu = Frame(CX + 27 * s, CY + 80 * s, s, -7); Fo = Frame(CX - 27 * s, CY + 86 * s, s, 7, flip=True)
    joints = {}
    for k, F, side, seed in (('u', Fu, 1, 100), ('o', Fo, -1, 150)):
        _, S_, E_, W_ = D.arm(b, Ft, side, F([(0, 4)])[0], (side, .4), seed=seed, name='arm_' + k)
        joints[k] = (side, S_, E_, W_)
    D.hand(b, Fu, 'palm', spread=.4, thumb=26, seed=105, name='hand_u')
    D.hand(b, Fo, 'back', spread=.4, thumb=26, seed=155, name='hand_o')
    for k in 'uo':                                                           # 비비는 동안(손목만 움직인다) 팔이 이어지고 길이가 그대로인지
        side, S_, E_, W_ = joints[k]
        D.connected('hero ' + k, Ft, [(side, S_, D.elbow_for(S_, W_ + (0, rub(i / HN, k)), D.ARM_L * Ft.s, (side, .4)), W_ + (0, rub(i / HN, k))) for i in range(0, HN, 5)])
    b.done('foam', D.foam(b.p, Fo([(-34, -40), (36, -30), (-40, -86), (40, -70), (0, -20), (-20, 10), (30, 10)]), (15, 32), 18, 190))
    D.basin(b, 330, 1590, 1290, 1470, (960, 1385, 400, 62))
    spout = D.faucet(b, 470, 1330, 1.3)
    D.pump(b, 1420, 1335, 1.15)
    D.plant(b, 1700, 1340, .9)
    for ph in range(3): D.water(b, spout, 1392, ph, 1.1, name=f'water{ph}')
    for k, r in enumerate([16, 24, 12, 28, 18, 22]):                 # 떠오르는 거품 알
        D.bubble(b.p, 200, 200, r * 1.3, seed=300 + k); b.done(f'fly{k}', b.p.ellipse(200, 200, r * 1.3, r * 1.3))
    return b.L, joints, Ft.s


def rub(t, k):
    """비비는 손의 세로 움직임(px): 4초에 두 번, 위 손(o)이 크게, 아래 손(u)은 반대로 작게"""
    return 9 * HAND_S * np.sin(D.TAU * t * 2) * {'u': -.45, 'o': 1.}[k]


def hero_canvas(i, d):
    """맨 위 그림 i번째 장을 종이결 입히기 전 캔버스로(카드와 숏폼이 다른 판형에 얹어 쓴다)"""
    L, joints, fs = d; t = i / HN
    C = canvas(HW, HH)
    for k in ('tiles', 'towel', 'body'): put(C, L[k])
    hd = 1.6 * np.sin(D.TAU * t + .6)
    blink = i % HN in (40, 41, 42, 43, 96, 97, 98)
    for k in ('face', 'blush', 'shut' if blink else 'eyes', 'mouth', 'hair'): put(C, moved(L[k], hd, NECK))
    ang = lambda v: np.degrees(np.arctan2(v[1], v[0]))
    for k in 'uo':                                                        # 손목을 옮기면 팔꿈치가 따라오고 마디는 그대로 돈다
        side, S_, E0, W0 = joints[k]; W = W0 + (0, rub(t, k)); E = D.elbow_for(S_, W, D.ARM_L * fs, (side, .4))
        put(C, moved(L[f'arm_{k}_fore'], ang(W - E) - ang(W0 - E0), E0, *(E - E0)))
        put(C, moved(L[f'arm_{k}_up'], ang(E - S_) - ang(E0 - S_), S_))
    for k in 'uo': put(C, moved(L['hand_' + k], 0, (0, 0), 0, rub(t, k)))
    put(C, moved(L['foam'], 0, (0, 0), 0, rub(t, 'o') * .3))
    for k in ('basin', f'water{(i // 3) % 3}', 'faucet', 'pump', 'plant'): put(C, L[k])
    for k in range(6):                                                    # 손에서 거품 알이 옆으로 떠올랐다 사라진다
        ph = (t + k / 6) % 1; side = -1 if k % 2 else 1
        x = CX + side * (170 + ph * 260 + 30 * np.sin(D.TAU * (ph + k * .3))); y = CY + 40 - ph * 300
        al = np.sin(np.pi * ph) ** .8
        put(C, L[f'fly{k}'], x - 200, y - 200, al)
    return C


def hero_frame(i, d): return finish(hero_canvas(i, d))


# ============================================================ 2. 여섯 군데: 자세마다 2초 되풀이
SW = 800; SN = 60
STEP_ZOOM = [1.2, 1.1, 1.2, 1.35, 1.12, 1.22]       # 자세마다 화면을 채우는 정도


def step_setup(k, w=SW):
    """자세 k를 w×w 캔버스 가운데에 그려 둔다"""
    b = Book(w, w, seed=k); D.POSES[k](b, w // 2, w // 2, 1.95 * STEP_ZOOM[k] * w / SW)
    return b.L, b.motion, w


def step_canvas(d, t, arrows=False):
    """자세 한 장(t = 0…1, 2초 되풀이의 어느 순간)을 종이결 입히기 전 캔버스로"""
    L, motion, w = d
    return D.compose(L, size=(w, w), mo=motion(t % 1), arrows=arrows)


def step_frame(i, d): return finish(step_canvas(d, i / 30))



# ============================================================ 3. 손이 오가는 곳: 문손잡이, 휴대폰, 얼굴
def pic_door(b, cx, cy, s, seed=2000, pre=''):
    """문손잡이를 잡은 손: 문 가장자리와 가로 손잡이를 위에서 감싸 쥔다(팔은 위에서 내려온다)"""
    p = b.p; f = lambda P: np.array(P, np.float32) * s + (cx, cy)
    door = f([(-210, -230), (40, -230), (40, 230), (-210, 230)])
    Md = p.poly(door); p.tint(Md, 'aqua', 90, .5, .6, .5, .85, hatch=.2, spacing=6, seed=seed)
    p.ink(f([(40, -230), (40, 230)]), D.LW, 'teal', seed=seed + 1)
    p.ink(f([(-150, -170), (-150, 170)]), D.LW * .7, 'teal', alpha=.6, seed=seed + 2)
    b.done(pre + 'door_bg', Md * 0)
    rc = f([(-12, 30)])[0]
    bar = f([(-12, 18), (-150, 17), (-164, 22), (-168, 30), (-164, 38), (-150, 42), (-12, 42)])
    Mb = p.poly(bar, smooth=True); p.tint(Mb, '#cfd6da', 0, .9, .4, .5, .9, seed=seed + 5)
    p.tint(Mb * p.poly(f([(-12, 21), (-158, 21), (-158, 27), (-12, 27)])), 'white', 0, .9, .2, .3, .9, seed=seed + 6)
    p.ink(bar, D.LW, seed=seed + 7)
    Mr = p.ellipse(*rc, 30 * s, 30 * s)
    p.tint(Mr, '#dfe4e6', 0, 1, .4, .5, .9, seed=seed + 3)
    p.ink(p.ellipse_pts(*rc, 30 * s, 30 * s, n=40), D.LW, closed=True, seed=seed + 4)
    b.done(pre + 'door_bar', np.maximum(Mr, Mb))
    F = Frame(cx - 70 * s, cy - 104 * s, s * .9, 178)
    D.sleeve(b, F, 170, seed=seed + 10, name=pre + 'door_arm')
    D.hand(b, F, 'back', spread=.25, thumb=6, curl=dict(pinky=.16, ring=.12, middle=.1, index=.14), seed=seed + 20, name=pre + 'door_hand')
    return [pre + k for k in ('door_bg', 'door_bar', 'door_arm', 'door_hand')]


def pic_phone(b, cx, cy, s, seed=2100, pre=''):
    """휴대폰을 쥔 손(쥔 사람 눈으로 본 모습): 손바닥이 폰 뒤를 받치고 엄지는 화면 위, 손끝이 왼쪽 모서리에 걸친다"""
    p = b.p; G = Frame(cx, cy, s)
    F = Frame(cx + 6 * s, cy + 150 * s, s, -4)
    D.sleeve(b, F, 170, seed=seed, name=pre + 'ph_arm')
    D.hand(b, F, 'palm', spread=.3, thumb=34, seed=seed + 5, name=pre + 'ph_hand')
    ph = p.closed_pts(G([(-50, -128), (50, -128), (60, -118), (60, 90), (50, 100), (-50, 100), (-60, 90), (-60, -118)]), 4)
    scr = G([(-46, -110), (46, -110), (46, 82), (-46, 82)]); Ms = p.poly(scr, smooth=True)
    Mp = p.poly(ph, smooth=True); p.tint(Mp * (1 - Ms), 'coral', 80, .9, .4, .5, .95, seed=seed + 10)
    p.tint(Ms, '#e6eef0', 70, .9, .2, .3, .95, seed=seed + 11)
    for k in range(6):                                                                       # 화면 속 아이콘 칸(글자는 쓰지 않는다)
        x, y = -30 + 30 * (k % 3), -90 + 34 * (k // 3)
        p.tint(p.poly(G([(x - 10, y - 10), (x + 10, y - 10), (x + 10, y + 10), (x - 10, y + 10)]), smooth=True), ['teal', 'gold', 'rose', 'sky', 'leaf', 'violet'][k], 30, .8, .4, .5, .9, seed=seed + 13 + k)
    p.contour(ph, pieces=2, width=D.LW, seed=seed + 20, smooth=False)
    b.done(pre + 'ph_body', Mp)
    names = [pre + k for k in ('ph_arm', 'ph_hand', 'ph_body')]
    for k, y in enumerate((-46, -14, 18, 48)):                                              # 왼쪽 모서리에 걸친 손끝
        b.done(f'{pre}ph_t{k}', D.digit(p, G, (-72, y), 90, [18 - 2 * (k == 3)], [0], 16 - k, back=-1, seed=seed + 30 + 3 * k, nail_=False)); names.append(f'{pre}ph_t{k}')
    b.done(pre + 'ph_th', D.digit(p, G, (66, 78), -28, [40, 34], [0, -10], 20, back=1, seed=seed + 40)); names.append(pre + 'ph_th')
    return names


def pic_face(b, cx, cy, s, seed=2200, pre=''):
    """손으로 볼을 괸 얼굴: 손등이 보이고 손가락이 볼을 따라 올라간다"""
    Ft = Frame(cx, cy + 72 * s, s * .82); D.torso(b, Ft, pre=pre + 'fc_')
    D.head(b, Frame(cx, cy, s), look=(-3.5, -2.5), pre=pre + 'fc_', mouth='small')
    F = Frame(cx + 40 * s, cy + 98 * s, s * D.HAND_K, -9, flip=True); D.proportions('daily 얼굴', s, s * D.HAND_K, .82 * s)
    rest = D.hang(b, Ft, -1, seed=seed + 30, name=pre + 'fc_arm0')
    lift, _ = D.hand_on_arm(b, Ft, 1, F, (1, 1), 'back', seed, pre + 'fc', fore_front=True, spread=.25, thumb=62)
    return [pre + 'fc_body'] + rest + [pre + 'fc_' + k for k in ('face', 'blush', 'eyes', 'mouth', 'hair')] + lift


# ============================================================ 4. 물로만 헹군 손과 비누로 문지른 손
def pic_hands(b, cx, cy, s, soap=False, seed=2300, pre=''):
    """두 손바닥. soap=False면 손끝, 손가락 사이, 엄지, 손금에 묻은 것이 남고 물방울이 맺혀 있다.
    soap=True면 깨끗하고 반짝인다. 두 그림은 손의 자리가 같아 겹쳐 비교할 수 있다."""
    p = b.p; rg = np.random.default_rng(seed); names = []
    for k, (dx, fl) in enumerate(((-82, False), (82, True))):
        F = Frame(cx + dx * s, cy + 96 * s, s, 9 if fl else -9, flip=fl)
        D.sleeve(b, F, 150, seed=seed + 10 * k, name=f'{pre}cmp_arm{k}')
        M, ax = D.hand(b, F, 'palm', spread=1.15, thumb=40, seed=seed + 5 + 10 * k)
        b.done(f'{pre}cmp_hand{k}', M); names += [f'{pre}cmp_arm{k}', f'{pre}cmp_hand{k}']
        if not soap:
            spots = []
            for nm in ('pinky', 'ring', 'middle', 'index', 'thumb'):
                B, d, L, w, T = ax[nm]; n = np.array([d[1], -d[0]])
                spots += [T + d * rg.uniform(-4, 3) + n * rg.uniform(-.3, .3) * w for _ in range(3)]       # 손끝
                if nm == 'thumb': spots += [B + d * rg.uniform(20, 55) + n * rg.uniform(-.35, .35) * w for _ in range(4)]
            for (_, B1, *_r), (_, B2, *_q) in zip(D.FINGERS[:-1], D.FINGERS[1:]):                    # 손가락 사이
                m = (np.array(B1) + np.array(B2)) / 2; spots += [m + rg.normal(0, 2.5, 2) + (0, -3) for _ in range(3)]
            spots += [np.array([31, -57]) + rg.normal(0, 3, 2) for _ in range(3)]                       # 엄지와 검지 사이
            spots += [np.array(q) + rg.normal(0, 3, 2) for q in [(-10, -66), (14, -70), (-20, -52), (12, -30)]]   # 손금
            for j, q in enumerate(F(np.array(spots))):
                p.blush(q[0], q[1], rg.uniform(1.4, 2.8) * s, ['#8a7560', '#9a8a5a', '#7d7670'][j % 3], rg.uniform(.5, .75), rough=.3, seed=seed + 100 + 13 * k + j)
            for j, q in enumerate(F(np.array([(-24, -40), (6, -18), (20, -60), (-30, -120), (0, -150), (40, -80)]))):     # 물방울
                r = rg.uniform(3, 5) * s
                p.tint(p.blob(q[0], q[1], r * .8, r, .1, seed=seed + 200 + j), 'aqua', 80, .8, .3, .5, .9, seed=seed + 210 + j)
                p.ink(p.ellipse_pts(q[0], q[1], r * .8, r, n=24)[3:-3], 1.8, 'turquoise', alpha=.8, seed=seed + 220 + j)
                p.ink([(q[0] - r * .3, q[1] - r * .1), (q[0] - r * .2, q[1] - r * .5)], 1.6, 'white', seed=seed + 230 + j)
        else:
            for j, q in enumerate(F(np.array([(-46, -150), (60, -100), (-60, -60), (20, -190)]))):
                p.squiggle(q[0], q[1], rg.uniform(9, 13) * s, 'gold', 'sparkle', width=2.2 * s / 2, alpha=.95, seed=seed + 300 + 7 * k + j)
        b.done(f'{pre}cmp_mark{k}'); names.append(f'{pre}cmp_mark{k}')
    return names


# ============================================================ 5. 이럴 때는 꼭 씻어요
def pic_home(b, cx, cy, s, seed=2400, pre=''):
    """밖에서 돌아왔을 때: 현관문을 열고 들어오며 손을 흔든다. 어깨에 장바구니."""
    p = b.p; f = lambda P: np.array(P, np.float32) * s + (cx, cy)
    fr = f([(-150, -210), (150, -210), (150, 260), (-150, 260)])
    p.tint(p.poly(fr), 'cream', 90, .7, .5, .5, .85, seed=seed)
    leaf = f([(150, -210), (230, -240), (230, 290), (150, 260)])
    p.tint(p.poly(leaf), 'teal', 90, .75, .5, .5, .9, hatch=.2, spacing=6, seed=seed + 1)
    p.contour(leaf, pieces=1, width=D.LW, smooth=False, seed=seed + 2)
    p.blush(*f([(212, 30)])[0], 6 * s, 'gold', .9, seed=seed + 3)
    p.inks([f([(-150, 260), (-150, -210), (150, -210), (150, 260)])], D.LW * 1.2, 'wood', seed=seed + 4)
    b.done(pre + 'home_bg', p.poly(leaf))
    mn, Ft = D.man(b, cx, cy - 30 * s, s * .95, pre=pre + 'home_', mouth='smile')
    names = [pre + 'home_bg'] + mn[:1] + D.hang(b, Ft, -1, seed=seed + 40, name=pre + 'home_arm0') + mn[1:]
    st = f([(-58, 34), (-34, 120), (-44, 200)]); p.ink(st, 9 * s / 2, 'wood', taper=(2, 2), seed=seed + 5)     # 장바구니 끈과 가방
    bag = f([(-96, 160), (-10, 160), (0, 260), (-106, 260)])
    p.tint(p.poly(bag), 'cream', 80, .9, .5, .5, .9, seed=seed + 6)
    p.stripes(p.poly(bag), ['coral'], across=90, band=(10 * s, 10 * s), gap=(30 * s, 30 * s), start=30 * s, seed=seed + 7)
    p.contour(bag, pieces=2, width=D.LW, smooth=False, seed=seed + 8)
    p.blush(*f([(-30, 150)])[0], 5 * s, 'leaf', .9, seed=seed + 9); p.leaf(f([(-40, 160)])[0], f([(-20, 120)])[0], 18 * s, fill='leaf', line='forest', veins=2, lw=2, seed=seed + 10)
    b.done(pre + 'home_bag', p.poly(bag)); names.append(pre + 'home_bag')
    F = Frame(cx + 104 * s, cy + 22 * s, s * .95 * D.HAND_K, 12, flip=True); D.proportions('when1 돌아옴', .95 * s, .95 * s * D.HAND_K, .95 * .82 * s, toward=True)
    wave, _ = D.hand_on_arm(b, Ft, 1, F, (1, 1), 'palm', seed + 20, pre + 'home', spread=1.0, thumb=40)
    return names + wave


def pic_toilet(b, cx, cy, s, seed=2500, pre=''):
    """화장실을 다녀온 뒤: 벽 걸이에 걸린 두루마리 휴지(옆에서 비스듬히)"""
    p = b.p; f = lambda P: np.array(P, np.float32) * s + (cx, cy)
    D.tiles(b, cx - 230 * s, cy - 230 * s, cx + 230 * s, cy + 230 * s, 76 * s, cx, cy, 250 * s, seed=seed, name=pre + 'wc_tiles')
    plate = f([(96, -110), (130, -110), (130, -10), (96, -10)])
    p.tint(p.poly(plate, smooth=True), '#cfd6da', 0, .9, .4, .5, .9, seed=seed + 1); p.contour(plate, pieces=1, width=D.LW, seed=seed + 2)
    body = f([(-80, -120), (90, -120), (90, 0), (-80, 0)])
    sheet = f([(-80, -10), (40, -10), (40, 150), (24, 160), (8, 150), (-8, 160), (-24, 150), (-40, 160), (-56, 150), (-72, 160), (-80, 152)])
    Mb = p.poly(body); Ms = p.poly(sheet); end = p.ellipse(*f([(-80, -60)])[0], 26 * s, 60 * s)
    M = np.maximum.reduce([Mb, Ms, end])
    p.tint(M, '#f3f0ea', 90, .9, .4, .5, .9, seed=seed + 3)
    p.tint(np.maximum(Mb, Ms) * p.soften(p.poly(f([(-80, -30), (90, -30), (90, 160), (-80, 160)])), 12), 'sky', 90, .35, .5, .5, .8, seed=seed + 4)
    p.inks([f([(-80, -120), (90, -120)]), f([(-80, 0), (-80, 0)])], D.LW, seed=seed + 5)
    p.ink(f([(40, 0), (90, 0)]), D.LW, seed=seed + 6)
    p.ink(sheet[1:], D.LW, seed=seed + 7)
    p.ink(p.ellipse_pts(*f([(-80, -60)])[0], 26 * s, 60 * s, n=60), D.LW, closed=True, seed=seed + 8)       # 휴지 끝면과 심
    p.tint(p.ellipse(*f([(-80, -60)])[0], 9 * s, 20 * s), 'tan', 0, .9, .4, .5, .9, seed=seed + 9)
    p.ink(p.ellipse_pts(*f([(-80, -60)])[0], 9 * s, 20 * s, n=30), D.LW * .8, 'sepia', closed=True, seed=seed + 10)
    for r in (16, 21): p.ink(p.ellipse_pts(*f([(-80, -60)])[0], r * s * .43, r * s, n=40)[5:30], 1.4, 'stone', alpha=.5, seed=seed + 11 + r)
    p.inks([f([(-74, 50 + 50 * k), (36, 50 + 50 * k)]) for k in range(2)], D.LW * .5, 'stone', alpha=.6, gaps=3, seed=seed + 14)
    p.ink(f([(90, -120), (114, -100), (114, -60)]), D.LW * 1.2, 'stone', seed=seed + 15)
    b.done(pre + 'wc_roll', M)
    return [pre + 'wc_tiles', pre + 'wc_roll']


def pic_meal(b, cx, cy, s, seed=2600, pre=''):
    """음식을 먹거나 만들기 전: 밥 한 공기와 수저, 반찬 한 접시"""
    p = b.p; f = lambda P: np.array(P, np.float32) * s + (cx, cy)
    mat = f([(-220, -40), (220, -40), (240, 200), (-240, 200)])
    p.tint(p.poly(mat), 'tan', 0, .6, .6, .5, .85, hatch=.3, spacing=7, seed=seed); p.contour(mat, pieces=2, width=D.LW * .8, smooth=False, colour='wood', seed=seed + 1)
    b.done(pre + 'meal_mat', p.poly(mat) * 0)
    rice = f([(-90, 0), (-70, -46), (-30, -70), (20, -72), (64, -50), (90, 0)])
    bowl = f([(-100, 0), (100, 0), (84, 70), (40, 100), (-40, 100), (-84, 70)])
    Mb = p.poly(bowl, smooth=True); Mr = p.poly(rice, smooth=True)
    p.tint(Mr, '#f6f2ea', 0, .9, .3, .3, .9, seed=seed + 2)
    p.inks([f([(x, y), (x + 6, y - 3)]) for x, y in [(-50, -30), (-10, -50), (30, -40), (50, -16), (-30, -10), (10, -20), (-60, -8)]], 2, 'stone', .6, seed=seed + 3)
    p.tint(Mb, 'white', 0, 1, 0, 0, 1, seed=seed + 4)
    p.stripes(Mb * p.poly(f([(-120, 30), (120, 30), (120, 44), (-120, 44)])), ['cobalt'], across=90, band=(9 * s, 9 * s), gap=(40, 40), seed=seed + 5)
    p.contour(rice, pieces=1, width=D.LW, seed=seed + 6, closed=False)
    p.contour(bowl, pieces=2, width=D.LW, seed=seed + 7)
    for k in range(3):                                                                     # 김
        y = np.linspace(-90, -160, 20); p.ink(f(np.stack([-34 + 34 * k + 6 * np.sin((y + 20 * k) / 11), y], 1)), 2.4, 'graphite', alpha=.55, taper=(6, 8), seed=seed + 8 + k)
    b.done(pre + 'meal_bowl', np.maximum(Mb, Mr))
    sp = f([(150, -30), (160, 170)]); p.ink(sp, 7 * s / 2, '#b7bec2', taper=(2, 2), seed=seed + 12)
    p.tint(p.ellipse(*f([(150, -44)])[0], 16 * s, 24 * s), '#cfd6da', 0, .9, .4, .5, .9, seed=seed + 13)
    p.ink(p.ellipse_pts(*f([(150, -44)])[0], 16 * s, 24 * s, n=30), D.LW, closed=True, seed=seed + 14)
    p.inks([f([(186, -60), (196, 170)]), f([(200, -60), (212, 170)])], D.LW * 1.1, 'wood', taper=(2, 2), seed=seed + 15)
    b.done(pre + 'meal_spoon')
    dish = f([(-210, 120), (-110, 120), (-100, 160), (-220, 160)])
    p.tint(p.poly(dish, smooth=True), 'white', 0, 1, 0, 0, 1, seed=seed + 16); p.contour(dish, pieces=1, width=D.LW, seed=seed + 17)
    p.tint(p.blob(*f([(-160, 128)])[0], 34 * s, 14 * s, .2, seed=seed + 18), 'vermilion', 20, .85, .5, .5, .9, seed=seed + 19)
    b.done(pre + 'meal_dish', p.poly(dish, smooth=True))
    return [pre + k for k in ('meal_mat', 'meal_bowl', 'meal_spoon', 'meal_dish')]


def pic_sneeze(b, cx, cy, s, seed=2700, pre=''):
    """기침이나 재채기를 한 뒤: 눈을 질끈 감고 손에 쥔 휴지에 재채기한다. 옆에는 휴지 상자."""
    p = b.p; f = lambda P: np.array(P, np.float32) * s + (cx, cy)
    mn, Ft = D.man(b, cx, cy, s, pre=pre + 'sn_', eyes='squeeze', mouth='none')
    names = mn[:1] + D.hang(b, Ft, -1, seed=seed + 50, name=pre + 'sn_arm0') + mn[1:]
    F = Frame(cx + 30 * s, cy + 98 * s, s * D.HAND_K, -28, flip=True); D.proportions('when4 재채기', s, s * D.HAND_K, .82 * s)
    tis = f([(-22, 18), (-12, 10), (-2, 14), (8, 6), (20, 12), (34, 10), (44, 26), (38, 40), (46, 54), (28, 62), (14, 56), (0, 64), (-14, 56), (-24, 40)])
    Mt = p.poly(tis); p.tint(Mt, 'white', 0, 1, 0, 0, 1, seed=seed + 10)
    p.contour(tis, pieces=2, width=D.LW * .9, smooth=False, seed=seed + 12)
    p.inks([f([(-10, 24), (-4, 44)]), f([(12, 20), (18, 40)]), f([(26, 30), (30, 44)])], D.LW * .5, 'stone', alpha=.6, seed=seed + 13)
    b.done(pre + 'sn_tissue', Mt)
    lift, _ = D.hand_on_arm(b, Ft, 1, F, (1, 1), 'back', seed, pre + 'sn', fore_front=True, spread=.15, thumb=14, curl=dict(pinky=.55, ring=.5, middle=.45, index=.4))
    for k, a in enumerate((-.7, -.25, .2)):                                                # 재채기 기운: 짧은 선 셋
        u = np.array([np.cos(a), np.sin(a)]); c = f([(46, 34)])[0]
        p.ink([c + u * 10 * s, c + u * 26 * s], D.LW, 'coral', taper=(3, 3), seed=seed + 20 + k)
    b.done(pre + 'sn_puff')
    box = f([(-150, 150), (-60, 150), (-60, 210), (-150, 210)])
    p.tint(p.poly(box), 'sky', 80, .85, .5, .5, .9, seed=seed + 30); p.stripes(p.poly(box), ['white'], across=90, band=(5 * s, 5 * s), gap=(14 * s, 14 * s), seed=seed + 31)
    pop = f([(-122, 150), (-112, 118), (-100, 132), (-90, 112), (-84, 150)])
    p.tint(p.poly(pop, smooth=True), 'white', 0, 1, 0, 0, 1, seed=seed + 32)
    p.contour(box, pieces=2, width=D.LW, smooth=False, seed=seed + 33); p.ink(pop, D.LW * .9, seed=seed + 34)
    b.done(pre + 'sn_box', np.maximum(p.poly(box), p.poly(pop, smooth=True)))
    return names + lift[:-1] + [pre + 'sn_tissue', lift[-1], pre + 'sn_puff', pre + 'sn_box']


# ============================================================ 6. 물기 닦기, 손 소독제, 다 씻은 손
def pic_dry(b, cx, cy, s, seed=2800, pre=''):
    """씻은 뒤 물기를 닦는다: 두 손을 줄무늬 수건으로 감싸 비빈다. 세로 그림(가운데 (cx, cy), 폭 400s × 높이 700s)"""
    p = b.p; f = lambda P: np.array(P, np.float32) * s + (cx, cy)
    names = []
    for k, (dx, dg, fl) in enumerate(((-70, 22, True), (70, -22, False))):          # 손등이 보이는 두 손이 아래에서 모인다
        F = Frame(cx + dx * s, cy + 150 * s, s * 2.0, dg, flip=fl)
        D.sleeve(b, F, 230, seed=seed + 10 * k, name=f'{pre}dr_arm{k}')
        D.hand(b, F, 'back', spread=.15, thumb=22, seed=seed + 5 + 10 * k, name=f'{pre}dr_hand{k}')
        names += [f'{pre}dr_arm{k}', f'{pre}dr_hand{k}']
    tw = f([(-150, -170), (-60, -205), (40, -200), (150, -165), (175, -60), (160, 40), (110, 95), (40, 70), (-30, 100), (-110, 85), (-165, 30), (-180, -70)])
    M = p.poly(tw, smooth=True)
    p.tint(M, 'aqua', 80, .5, .5, .5, .8, seed=seed + 20)
    p.stripes(M * p.poly(f([(-200, 10), (200, -30), (200, 120), (-200, 120)])), ['teal', 'coral', 'teal'], across=80, band=(10 * s, 14 * s), gap=(6 * s, 8 * s), start=4 * s, seed=seed + 21)
    p.contour(tw, pieces=2, width=D.LW, seed=seed + 22)
    p.inks([f([(-120, -120), (-60, -60), (-70, 20)]), f([(20, -170), (40, -90), (10, -10)]), f([(120, -110), (100, -30)])], D.LW * .6, 'teal', alpha=.7, seed=seed + 23)   # 수건 주름
    b.done(pre + 'dr_towel', M); names.append(pre + 'dr_towel')
    for k, sx in enumerate((-1, 1)):                                                   # 수건 위로 감아쥔 엄지
        b.done(f'{pre}dr_th{k}', D.digit(p, Frame(cx + sx * 118 * s, cy + 60 * s, s * 2.0, 0, flip=sx > 0), (0, 0), -35, [20, 17], [0, -28], 16, back=-1, seed=seed + 30 + k))
        names.append(f'{pre}dr_th{k}')
    D.arrow(p, f([(-100, -250), (0, -268), (100, -250)]), both=True, lw=4.5 * s, head=16 * s, seed=seed + 40)       # 비비는 방향
    rg = np.random.default_rng(seed)
    for j, (x, y) in enumerate([(-170, -230), (-150, -300), (165, -225), (140, -300), (185, 160), (-185, 175)]):   # 튀는 물방울
        q = (cx + x * s, cy + y * s); r = rg.uniform(7, 10) * s
        p.tint(p.blob(q[0], q[1], r * .8, r, .1, seed=seed + 50 + j), 'aqua', 80, .85, .3, .5, .9, seed=seed + 60 + j)
        p.ink(p.ellipse_pts(q[0], q[1], r * .8, r, n=24)[3:-3], 2, 'turquoise', seed=seed + 70 + j)
    b.done(pre + 'dr_drops'); names.append(pre + 'dr_drops')
    return names


def pic_sanitizer(b, cx, cy, s, seed=2900, pre='', drop=None):
    """물과 비누가 없을 때: 손바닥 한가운데로 손 소독제 한 방울이 떨어진다. 세로 그림(가운데 (cx, cy), 폭 400s × 높이 700s).
    b.drop에 방울이 나오는 곳과 닿는 곳을 남긴다(숏폼이 방울을 움직인다)."""
    p = b.p; f = lambda P: np.array(P, np.float32) * s + (cx, cy)
    F = Frame(cx + 110 * s, cy + 220 * s, s * 2.05, -72)                             # 손바닥이 위를 보고 손가락은 왼쪽으로: 방울이 손가락에 걸리지 않는다
    D.sleeve(b, F, 160, seed=seed, name=pre + 'sa_arm')
    D.hand(b, F, 'palm', spread=.7, thumb=8, seed=seed + 5, name=pre + 'sa_hand')
    land = F([(4, -50)])[0] + np.array([45 * s, -8 * s], np.float32)                 # 검지 끝을 비켜 손바닥 위쪽 가운데
    ps = 1.45 * s; px = land[0] - 54 * ps
    D.pump(b, px, cy - 10 * s, ps, seed=seed + 10, name=pre + 'sa_pump', colour='sky')
    top = np.array([px + 54 * ps, cy - 10 * s - 170 * ps], np.float32)
    b.drop = (top, land)
    p.tint(p.ellipse(land[0], land[1] + 6 * s, 30 * s, 12 * s), 'aqua', 0, .6, .3, .5, .85, seed=seed + 15)     # 손바닥에 고인 소독제
    p.ink(p.ellipse_pts(land[0], land[1] + 6 * s, 30 * s, 12 * s, n=40)[4:26], 1.8, 'turquoise', alpha=.8, seed=seed + 16)
    b.done(pre + 'sa_pool')
    q = top + (land - top) * (.9 if drop is None else drop) - (0, 14 * s)
    p.tint(p.blob(q[0], q[1], 9 * s, 13 * s, .05, seed=seed + 20), 'aqua', 80, .9, .3, .5, .9, seed=seed + 21)
    p.ink(p.ellipse_pts(q[0], q[1], 9 * s, 13 * s, n=24)[2:-2], 2, 'turquoise', seed=seed + 22)
    p.ink([(q[0] - 3 * s, q[1] - 2 * s), (q[0] - 2 * s, q[1] - 7 * s)], 1.8, 'white', seed=seed + 23)
    b.done(pre + 'sa_drop')
    return [pre + k for k in ('sa_arm', 'sa_hand', 'sa_pool', 'sa_pump', 'sa_drop')]


def pic_done(b, cx, cy, s, seed=3000, pre=''):
    """다 씻었다: 깨끗한 두 손바닥을 얼굴 옆으로 들어 보이며 웃는다"""
    p = b.p
    names, Ft = D.man(b, cx, cy, s, pre=pre + 'dn_', eyes='open', mouth='smile'); D.proportions('done 다 씻은 손', s, s * D.HAND_K, .82 * s, toward=True)
    for k, sx in enumerate((-1, 1)):
        F = Frame(cx + sx * 98 * s, cy + 78 * s, s * D.HAND_K, sx * 8, flip=sx > 0)
        names += D.hand_on_arm(b, Ft, sx, F, (sx, 1), 'palm', seed + 10 * k, f'{pre}dn{k}', spread=1.1, thumb=42)[0]
    rg = np.random.default_rng(seed)
    for j, (x, y) in enumerate([(-150, -40), (-120, -120), (150, -60), (126, -130), (-60, -110), (70, -112)]):
        p.squiggle(cx + x * s, cy + y * s, rg.uniform(11, 15) * s, 'gold', 'sparkle', width=2.4, alpha=.95, seed=seed + 40 + j)
    b.done(pre + 'dn_spark')
    return names + [pre + 'dn_spark']


def disc(fn, r, s, ox=0, oy=0, bg='#f6ead8', seed=0):
    """그림 함수를 지름 2r 동그라미 안에 그려 레이어로 돌려준다(엷은 바탕, 먹선 테두리). put(C, lay, x - r, y - r)로 얹는다."""
    b = Book(2 * r, 2 * r, seed=seed); p = b.p
    M = p.ellipse(r, r, r - 2, r - 2)
    p.tint(M, bg, 30, .85, .4, .5, .9, overrun=0, seed=seed + 1); b.done('_bg')
    names = fn(b, r + ox, r + oy, s)
    C = canvas(2 * r, 2 * r); put(C, b.L['_bg'])
    for n in names: put(C, b.L[n])
    p.ink(p.ellipse_pts(r, r, r - 5, r - 5, n=120), D.LW * 1.1, closed=True, seed=seed + 2); b.done('_ring')
    return merge([(0, 0, np.dstack([(1 - C) * M[..., None], M])), b.L['_ring']])


def pic_daily(b, centers, r, seed=3100):
    """문손잡이, 휴대폰, 얼굴 세 동그라미를 점선 고리로 잇는다. centers: 세 동그라미 가운데. 레이어 daily_*"""
    k = r / 300
    lays = [disc(pic_door, r, 1.25 * k, 40 * k, -10 * k, bg='#e4f1ef', seed=seed), disc(pic_phone, r, 1.35 * k, 0, -30 * k, bg='#fbe7dc', seed=seed + 10),
            disc(pic_face, r, 2.6 * k, 0, -40 * k, bg='#f6ead8', seed=seed + 20)]
    for i, ((x, y), L) in enumerate(zip(centers, lays)):
        b.L[f'daily_{i}'] = (int(x - r) + L[0], int(y - r) + L[1], L[2])
    p = b.p; c = np.array(centers, np.float32)
    for i in range(3):                                                                    # 동그라미 사이를 도는 점선 화살표
        a, z = c[i], c[(i + 1) % 3]; m = (a + z) / 2; o = m - c.mean(0); o = o / (np.linalg.norm(o) + 1e-6)
        u = (z - a) / np.linalg.norm(z - a)
        P = [a + u * r * .9 + o * r * .5, m + o * r * .75, z - u * r * 1.05 + o * r * .55]
        D.dashed(p, P, lw=7 * k + 2, dash=34 * k, gap=22 * k, head=52 * k, seed=seed + 40 + i)
    b.done('daily_loop')
    return ['daily_0', 'daily_1', 'daily_2', 'daily_loop']


def art(W, H, fn, *a, seed=1, **k):
    """그림 함수 하나를 W×H(두 배 캔버스)에 그려 종이결 입히기 전 캔버스로"""
    b = Book(W, H, seed=seed); order = fn(b, *a, **k)
    C = canvas(W, H)
    for n in order: put(C, b.L[n])
    return C


def still(name, W, H, fn, *a, show=True, **k):
    """그림 함수 하나를 W×H(두 배 캔버스)에 그려 img/name.webp로"""
    im = finish(art(W, H, fn, *a, seed=len(name), **k)); E.save(name, im)
    if show: __import__('os').makedirs('drafts', exist_ok=True); __import__('PIL.Image').Image.fromarray(im).save(f'drafts/{name}.png')
    return im


if __name__ == '__main__':
    todo = [a for a in sys.argv[1:] if not a.startswith('-')] or ['hero', 'steps']
    if 'hero' in todo:
        if '--draft' in sys.argv: E.drafts('hero', hero_frame, [0, 30, 41], hero_setup)
        else: E.render('hero', hero_frame, HN, hero_setup, still=20)
    if 'daily' in todo:
        still('daily', 1920, 1500, pic_daily, [(420, 470), (1500, 470), (960, 1090)], 330)
    if 'when' in todo:
        for k, fn in enumerate((pic_home, pic_toilet, pic_meal, pic_sneeze)): still(f'when{k + 1}', 800, 800, fn, 400, 400, 1.5)
    if 'after' in todo:
        still('dry', 800, 1400, pic_dry, 400, 700, 2.0); still('sanitizer', 800, 1400, pic_sanitizer, 400, 700, 2.0); still('done', 1200, 900, pic_done, 600, 380, 2.2)
    if 'compare' in todo:
        for k in (0, 1): still(('water', 'soap')[k], 1600, 1200, pic_hands, 800, 560, 3.7, soap=bool(k))
    if 'steps' in todo:
        for k in range(6):
            if '--draft' in sys.argv: E.drafts(f'step{k + 1}', step_frame, [0, 8], partial(step_setup, k))
            else: E.render(f'step{k + 1}', step_frame, SN, partial(step_setup, k), crf=22, still=8)
