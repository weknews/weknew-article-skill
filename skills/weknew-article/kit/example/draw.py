"""사람, 손, 소품 그리기와 레이어 합성. 장면(scenes.py), 카드(cards.py), 숏폼(short.py)이 가져다 쓴다.
혼자 돌리면 손 여섯 자세와 얼굴을 drafts/에 한 장씩 그려 본다:  python3 draw.py

좌표는 모두 두 배 크기 캔버스의 픽셀이다. 그린 뒤 반으로 줄인다(supersample).
그림 하나 = Book 하나. 부위를 그리고 b.done('이름', 가림마스크)로 떼어 내면 레이어가 된다.
레이어는 (x0, y0, 배열[h, w, 4]) 이고 배열은 (1-투과율 RGB, 가림)이다. put()이 종이 위에 쌓는다."""
import functools, os, sys
import numpy as np
from PIL import Image
from paths import DRAWLIB
sys.path.insert(0, DRAWLIB)
import sketchbook
from sketchbook import hexc

TAU = np.pi * 2
LW = 3.4                      # 기본 먹선 굵기(두 배 캔버스 기준)
SKIN, SKIN2 = '#f2c4a2', '#e8a988'      # 손과 얼굴 살색, 그늘


class Pen(sketchbook.Sketchbook):
    """선을 1.5배 굵게: 줄여서 볼 때 선이 살아 있게"""
    def _profile(self, path, width, *a):
        return super()._profile(path, width * 1.5, *a)


# ============================================================ 레이어
class Book:
    def __init__(self, w, h, seed=1):
        self.W, self.H = w, h
        self.p = Pen(w, h, seed=seed, keep_stages=False)
        self.p.paper(tooth=0, mottle=0, fibres=0)
        self.L = {}

    def group(self, name, parts):
        """b.done으로 떼어 둔 부위들을 차례로 겹쳐 레이어 하나로 묶는다(부위끼리 서로 가린다)"""
        self.L[name] = merge([self.L.pop(k) for k in parts])

    def done(self, name, mask=None, pad=10):
        """지금까지 그린 것을 레이어로 떼어 내고 종이를 비운다. mask는 뒤를 가리는 면(살, 옷)."""
        p = self.p
        a = np.clip(p.C / p.base, 0, 1)
        m = np.zeros((self.H, self.W), np.float32) if mask is None else np.clip(mask, 0, 1).astype(np.float32)
        bb = p._bbox(np.maximum(1 - a.min(2), m), pad=pad)
        if bb is None: self.L[name] = (0, 0, np.zeros((2, 2, 4), np.float32)); return
        x0, y0, x1, y1 = bb
        self.L[name] = (x0, y0, np.dstack([1 - a, m])[y0:y1, x0:x1].copy())
        p.C[:] = p.base


def put(C, lay, dx=0, dy=0, al=1.0):
    """레이어를 캔버스 C(투과율, 1=흰 종이)에 쌓는다: 가림만큼 뒤를 지우고 색과 선을 곱한다"""
    X0, Y0, A = lay; X0 += int(round(dx)); Y0 += int(round(dy))
    h, w = A.shape[:2]
    y0, x0, y1, x1 = max(0, Y0), max(0, X0), min(C.shape[0], Y0 + h), min(C.shape[1], X0 + w)
    if y1 <= y0 or x1 <= x0 or al <= 0: return
    A = A[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0]; R = C[y0:y1, x0:x1]
    R += A[..., 3:] * al * (1 - R)
    R *= 1 - A[..., :3] * al


def merge(lays):
    """레이어 여럿을 차례로 쌓은 것과 똑같은 레이어 하나로 합친다(앞의 것이 뒤에 깔린다)"""
    x0 = min(l[0] for l in lays); y0 = min(l[1] for l in lays)
    x1 = max(l[0] + l[2].shape[1] for l in lays); y1 = max(l[1] + l[2].shape[0] for l in lays)
    T = np.ones((y1 - y0, x1 - x0, 3), np.float32); Bv = np.zeros_like(T)     # 결과 = 바탕*T + Bv
    for X, Y, A in lays:
        sl = np.s_[Y - y0:Y - y0 + A.shape[0], X - x0:X - x0 + A.shape[1]]
        k = 1 - A[..., :3]; m = A[..., 3:]
        T[sl], Bv[sl] = T[sl] * (1 - m) * k, (Bv[sl] * (1 - m) + m) * k
    one_k = np.clip(T + Bv, 1e-6, 1)
    M = np.clip(Bv / one_k, 0, 1).mean(2, keepdims=True)
    return (x0, y0, np.dstack([1 - one_k, M]))


def cubic(A, X, Y):
    """Catmull-Rom 표본(밖은 0)"""
    h, w = A.shape[:2]
    A = np.pad(A, ((2, 2), (2, 2), (0, 0)))
    X = np.clip(X + 2, 1, w + 1.999); Y = np.clip(Y + 2, 1, h + 1.999)
    i, j = X.astype(np.int32), Y.astype(np.int32)
    def wt(f): return (((-.5 * f + 1) * f - .5) * f, (1.5 * f - 2.5) * f * f + 1, ((-1.5 * f + 2) * f + .5) * f, (.5 * f - .5) * f * f)
    wx, wy = wt((X - i).astype(np.float32)), wt((Y - j).astype(np.float32))
    out = 0
    for b in range(4):
        out = out + wy[b][..., None] * sum(wx[a][..., None] * A[j + b - 1, i + a - 1] for a in range(4))
    return np.clip(out, 0, 1)


def moved(lay, deg=0., piv=(0, 0), dx=0., dy=0., sc=1., m=None):
    """레이어를 피벗 piv 둘레로 deg도 돌리고 sc배 하고 (dx, dy) 옮긴 새 레이어"""
    x0, y0, A = lay
    if not deg and sc == 1 and float(dx).is_integer() and float(dy).is_integer(): return (x0 + int(dx), y0 + int(dy), A)
    h, w = A.shape[:2]
    if m is None: m = int(max(h, w) * (abs(np.sin(np.deg2rad(deg))) * .5 + abs(sc - 1))) + 8
    Y, X = np.mgrid[y0 - m:y0 + h + m, x0 - m:x0 + w + m].astype(np.float32)
    X, Y = X - dx - piv[0], Y - dy - piv[1]
    a = np.deg2rad(-deg); c, s = np.cos(a), np.sin(a)
    X, Y = (X * c - Y * s) / sc + piv[0], (X * s + Y * c) / sc + piv[1]
    return (x0 - m, y0 - m, cubic(A, X - x0, Y - y0))


def canvas(w, h): return np.ones((h, w, 3), np.float32)


def stamp(C, S, x, y, r=0, tint=None, fade=(0, 0), al=1.0):
    """미리 쌓은 캔버스 S를 큰 캔버스 C의 (x, y)에 곱해 얹는다(다른 판형에 그림을 다시 앉힐 때).
    r: 둥근 모서리 반지름(0이면 네모 그대로), tint: 바탕 색, fade: (위, 아래) 몇 픽셀에 걸쳐 종이로 흐릴지, al: 바탕까지 함께 나타나는 정도"""
    if al <= 0: return
    h, w = S.shape[:2]; S = S.copy()
    if tint: S *= hexc(tint) / hexc('white')
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    m = np.ones((h, w), np.float32)
    if r:
        dx = np.maximum(np.maximum(r - xx, xx - (w - 1 - r)), 0); dy = np.maximum(np.maximum(r - yy, yy - (h - 1 - r)), 0)
        m = np.clip(r - np.hypot(dx, dy) + .5, 0, 1)
    if fade[0]: m = m * np.clip(yy / fade[0], 0, 1)
    if fade[1]: m = m * np.clip((h - 1 - yy) / fade[1], 0, 1)
    S = 1 - (1 - S) * (m[..., None] * al)
    y0, x0, y1, x1 = max(0, y), max(0, x), min(C.shape[0], y + h), min(C.shape[1], x + w)
    C[y0:y1, x0:x1] *= S[y0 - y:y1 - y, x0 - x:x1 - x]


@functools.lru_cache(maxsize=4)
def paper(w, h, seed=7, tone='#f4ece3'):
    """색연필 종이결(곱하기용, 다 그린 크기). 프로세스마다 한 번 만든다."""
    p = Pen(w, h, seed=seed, keep_stages=False); p.paper(tone, tooth=.6, mottle=.5, fibres=.4)
    return (p.C / hexc('white')).astype(np.float32)


def finish(C, grain=True):
    """두 배 캔버스를 반으로 줄이고 종이결을 입혀 uint8로"""
    h, w = C.shape[:2]
    C = C[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3))
    if grain: C = C * paper(C.shape[1], C.shape[0])
    return (np.clip(C, 0, 1) * 255 + .5).astype(np.uint8)


# ============================================================ 기하
def rot(P, deg, c=(0, 0)):
    a = np.deg2rad(deg); P = np.asarray(P, np.float32) - c
    return np.stack([P[:, 0] * np.cos(a) - P[:, 1] * np.sin(a), P[:, 0] * np.sin(a) + P[:, 1] * np.cos(a)], 1) + c


class Frame:
    """손 하나의 국소 좌표(손목 가운데 0,0 / 손가락은 -y 쪽, 엄지는 +x 쪽) -> 캔버스"""
    def __init__(self, x, y, s=1., deg=0., flip=False, sy=1.):
        self.o, self.s, self.deg, self.fx, self.sy = np.array([x, y], np.float32), s, deg, -1 if flip else 1, sy

    def __call__(self, P):
        P = np.asarray(P, np.float32).reshape(-1, 2) * (self.fx * self.s, self.sy * self.s)
        return rot(P, self.deg) + self.o

    def w(self, v): return v * self.s

    def inv(self, P):
        """캔버스 -> 국소 좌표"""
        P = rot(np.asarray(P, np.float32).reshape(-1, 2) - self.o, -self.deg)
        return P / (self.fx * self.s, self.sy * self.s)


def unit(a):
    """세로 위(-y)에서 엄지 쪽(+x)으로 a도 기운 방향"""
    r = np.deg2rad(a); return np.array([np.sin(r), -np.cos(r)], np.float32)


# ============================================================ 손
# 손가락: 이름, 뿌리(손가락 사이 물갈퀴 높이), 기울기(도), 길이, 굵기
FINGERS = [('pinky', (-30, -86), -10, 56, 15.5), ('ring', (-11, -94), -3.5, 72, 17),
           ('middle', (8.5, -96), 2, 78, 17.5), ('index', (27, -91), 8, 70, 17)]


def finger_pts(B, d, L, w, curl=0.):
    """곧은 손가락의 윤곽(바깥쪽 뿌리 -> 끝 둥글게 -> 안쪽 뿌리). curl은 끝을 손바닥 쪽으로 살짝 줄인 정도(0..1)."""
    B = np.asarray(B, np.float32); n = np.array([d[1], -d[0]], np.float32)   # n: 손가락의 새끼 쪽(-x 쪽)
    L = L * (1 - .45 * curl)
    wt = w * .86; T = B + d * (L - wt / 2)
    left = [B + n * (w / 2 - (w - wt) / 2 * t) + d * t * (L - wt / 2) for t in (0, .35, .7, 1)]
    arc = [T + (n * np.cos(a) + d * np.sin(a)) * wt / 2 for a in np.linspace(.35, np.pi - .35, 5)]
    right = [B - n * (w / 2 - (w - wt) / 2 * t) + d * t * (L - wt / 2) for t in (1, .7, .35, 0)]
    return np.array(left + arc + right, np.float32), T


def hand_shape(spread=1., thumb=35., fingers=None, curl=None):
    """펼친 손의 윤곽점(국소 좌표)과 손가락별 축(뿌리, 방향, 길이, 굵기, 끝)"""
    fingers = fingers or FINGERS; curl = curl or {}
    out = [(-24, 6), (-33, -20), (-39, -52), (-38.5, -76)]
    axes = {}
    for k, (nm, B, a, L, w) in enumerate(fingers):
        d = unit(a * spread); c = curl.get(nm, 0.)
        pts, T = finger_pts(B, d, L, w, c)
        if k: out += [(np.array(prev) + pts[0]) / 2 + d * -4.5]          # 손가락 사이 물갈퀴
        out += list(pts); prev = pts[-1]
        axes[nm] = (np.array(B, np.float32), d, L * (1 - .45 * c), w, T)
    # 엄지: 검지 아래 물갈퀴에서 나가 손목 쪽 볼록한 살(엄지두덩)로 돌아온다
    d = unit(thumb); n = np.array([d[1], -d[0]], np.float32)               # n: 검지 쪽
    A = np.array([34, -24], np.float32); T = A + d * 66
    web = np.array([31, -57], np.float32)
    inner = [web, A + d * 30 + n * 9.8, A + d * 48 + n * 9.2, T + n * 8.5]
    tip = [T + (n * np.cos(a) + d * np.sin(a)) * 8.8 for a in np.linspace(.3, np.pi - .3, 5)]
    outer = [T - n * 9.2, A + d * 44 - n * 10, A + d * 26 - n * 11.5, A + d * 10 - n * 13, (42, -6), (34, 3), (26, 6)]
    out += [np.array(prev) * .55 + web * .45 + (1.5, 2)] + inner + tip + outer
    axes['thumb'] = (A, d, 74.5, 18.5, T)
    return np.array(out, np.float32), axes


def outline(p, Q, lw, seed, closed=False):
    """윤곽을 두 획으로: 손목(첫 점과 끝 점 사이)은 열어 두어 팔과 이어진다"""
    from core import spline
    P = spline(np.vstack([Q[-1:], Q, Q[:1]]) if closed else np.asarray(Q, np.float32), 8)
    h = len(P) // 2
    p.inks([P[:h + 6], P[h - 2:]], lw, taper=(4, 10), seed=seed, smooth=False)


def nail(p, F, B, d, L, w, colour='#f6d9c6', lw=1.8, seed=0, side=0.):
    """손등 쪽에서 본 손톱. side는 옆으로 돌아간 정도(-1..1)"""
    n = np.array([d[1], -d[0]], np.float32)
    c = B + d * (L - w * .62) + n * side * w * .18
    nw, nl = w * .3 * (1 - .35 * abs(side)), w * .52
    P = [c + n * nw * np.cos(a) + d * nl * np.sin(a) * (1 if np.sin(a) > 0 else .9) for a in np.linspace(0, TAU, 24, endpoint=False)]
    Q = F(np.array(P))
    p.tint(p.poly(Q, smooth=True), colour, 10, .7, .2, .3, .9, overrun=.5, seed=seed)
    p.ink(np.vstack([Q[13:], Q[:12]]), lw * .55, 'sepia', alpha=.8, taper=(3, 3), wobble=.2, seed=seed + 1)


def hand(b, F, view='back', spread=1., thumb=35., curl=None, skin=SKIN, seed=10, foam=0, name=None, details=True, lw=LW):
    """펼친 손 하나. F: Frame. view='back'(손톱과 마디) 또는 'palm'(손금). 엄지는 Frame의 +x 쪽.
    name을 주면 레이어로 떼어 내고 가림 마스크를 돌려준다."""
    p = b.p
    out, ax = hand_shape(spread, thumb, curl=curl)
    Q = F(out)
    M = p.poly(Q, smooth=True)
    p.tint(M, skin, F.deg + 70, .78, .45, .5, .88, overrun=1.2, seed=seed)
    edge = p.tube(F([(-40, -10), (-41, -50), (-38, -80)]), F.w(9))
    p.tint(M * p.soften(edge, F.w(5)), SKIN2, F.deg + 20, .4, .5, .5, .8, seed=seed + 1)
    outline(p, Q, lw, seed + 2)
    if details:
        if view == 'back':
            for i, nm in enumerate(('pinky', 'ring', 'middle', 'index')):
                B, d, L, w, T = ax[nm]; n = np.array([d[1], -d[0]], np.float32)
                nail(p, F, B, d, L, w, seed=seed + 10 + i)
                k = B + d * L * .45                                         # 가운데 마디 주름
                p.inks([F([k + n * w * .18, k + d * 1.8, k - n * w * .18]), F([k + d * 4.5 + n * w * .12, k + d * 5.5, k + d * 4.5 - n * w * .12])],
                       lw * .4, 'sepia', alpha=.55, taper=(2, 2), wobble=.15, seed=seed + 20 + i)
                k = B - d * 10                                              # 손등 뼈마디
                p.ink(F([k + n * w * .25, k - d * 1.5, k - n * w * .25]), lw * .35, 'sepia', alpha=.4, taper=(2, 2), seed=seed + 30 + i)
            B, d, L, w, T = ax['thumb']
            nail(p, F, B, d, L, w * .95, side=-.5, seed=seed + 40)
            k = B + d * 46; n = np.array([d[1], -d[0]], np.float32)
            p.ink(F([k + n * 4, k + d * 1.5, k - n * 4]), lw * .4, 'sepia', alpha=.5, taper=(2, 2), seed=seed + 41)
        else:
            for i, nm in enumerate(('pinky', 'ring', 'middle', 'index')):
                B, d, L, w, T = ax[nm]; n = np.array([d[1], -d[0]], np.float32)
                for t in (.36, .66):
                    k = B + d * L * t
                    p.ink(F([k + n * w * .3, k + d * 1.2, k - n * w * .3]), lw * .4, 'sepia', alpha=.5, taper=(2, 2), wobble=.1, seed=seed + 20 + i * 2 + (t > .5))
            p.inks([F([(-38, -70), (-14, -66), (8, -70), (24, -78)]),          # 손금 둘과 엄지두덩
                    F([(-36, -56), (-12, -52), (10, -58)]),
                    F([(30, -66), (18, -46), (16, -22), (22, -4)])], lw * .45, 'sepia', alpha=[.45, .4, .5], taper=(4, 6), seed=seed + 50)
            B, d, L, w, T = ax['thumb']; n = np.array([d[1], -d[0]], np.float32); k = B + d * 46
            p.ink(F([k + n * 6, k + d * 1.5, k - n * 6]), lw * .4, 'sepia', alpha=.5, taper=(2, 2), seed=seed + 51)
    if name: b.done(name, M)
    return M, ax


def sleeve(b, F, length=120, colour='mustard', cuff=True, seed=60, name=None, lw=LW, roll=True):
    """손목에서 팔꿈치 쪽으로 이어지는 팔과 걷어 올린 소매(Frame 국소 좌표로 +y 쪽)"""
    p = b.p
    arm = F([(-27, -2), (-31, 40), (-35, length), (33, length), (31, 40), (28, -2)])
    Ma = p.poly(arm, smooth=False)
    p.tint(Ma, SKIN, F.deg + 70, .78, .45, .5, .88, overrun=1.2, seed=seed)
    p.inks([F([(-27, 0), (-31, 40), (-35, length)]), F([(28, 0), (31, 40), (34, length)])], lw, seed=seed + 1)
    M = Ma
    if roll:
        y0 = length * .72
        cf = F([(-44, y0), (44, y0 - 6), (48, y0 + 30), (-46, y0 + 36)])
        Mc = p.poly(cf, smooth=True)
        p.tint(Mc, colour, F.deg + 80, .9, .55, .55, .92, hatch=.25, spacing=F.w(5), overrun=1.5, seed=seed + 2)
        p.contour(cf, pieces=2, width=lw, seed=seed + 3)
        p.ink(F([(-40, y0 + 17), (0, y0 + 13), (42, y0 + 11)]), lw * .6, alpha=.7, seed=seed + 4)
        bd = F([(-46, y0 + 30), (48, y0 + 24), (52, length + 200), (-52, length + 200)])
        Mb = p.poly(bd)
        p.tint(Mb, colour, F.deg + 80, .9, .55, .55, .92, hatch=.25, spacing=F.w(5), overrun=1.5, seed=seed + 5)
        p.inks([F([(-46, y0 + 34), (-52, length + 200)]), F([(48, y0 + 28), (52, length + 200)])], lw, seed=seed + 6)
        M = np.maximum.reduce([Ma, Mc, Mb])
    if name: b.done(name, M)
    return M


# ============================================================ 거품과 물
def bubble(p, x, y, r, seed=0, lw=2.4):
    """비누 거품 한 알: 하얗게 비운 원, 옅은 하늘색 테두리, 반짝임 한 점"""
    p.tint(p.ellipse(x, y, r, r), 'white', 0, 1, 0, 0, 1, overrun=.3, edge=.05, seed=seed)
    p.tint(np.clip(p.ellipse(x, y, r, r) - p.ellipse(x - r * .12, y - r * .12, r * .86, r * .86), 0, 1), 'aqua', 30, .5, .4, .4, .7, seed=seed + 1)
    p.ink(p.ellipse_pts(x, y, r, r, n=40)[2:-4], lw * min(1, .4 + r / 30), 'turquoise', alpha=.85, taper=(2, 4), wobble=.3, seed=seed + 2)
    p.ink([(x - r * .55, y - r * .1), (x - r * .45, y - r * .42), (x - r * .15, y - r * .58)], lw * .7, 'white', taper=(1, 2), wobble=0, seed=seed + 3)
    return p.ellipse(x, y, r, r)


def foam(p, P, r=(8, 20), n=18, seed=0, spread=1.):
    """점들 P 둘레에 거품을 모은다. 큰 알부터 그려 작은 알이 위에 얹힌다."""
    rg = np.random.default_rng(seed); P = np.asarray(P, np.float32).reshape(-1, 2)
    items = []
    for i in range(n):
        c = P[i % len(P)] + rg.normal(0, r[1] * .7 * spread, 2); items.append((rg.uniform(*r), c))
    M = 0
    for k, (rr, c) in enumerate(sorted(items, key=lambda t: -t[0])): M = np.maximum(M, bubble(p, c[0], c[1], rr, seed + 7 * k))
    return M


def arrow(p, P, colour='coral', lw=4.5, both=False, seed=0, head=16):
    """움직임을 알려 주는 색연필 화살표(곡선 P를 따라)"""
    P = np.asarray(P, np.float32)
    p.ink(P, lw, colour, taper=(4, 4), wobble=.5, seed=seed)
    ends = [(P[-1], P[-1] - P[-3])] + ([(P[0], P[0] - P[2])] if both else [])
    for k, (e, d) in enumerate(ends):
        d = d / (np.linalg.norm(d) + 1e-6)
        for s in (1, -1):
            p.ink([e - rot([d * head], 32 * s)[0], e], lw, colour, taper=(4, 2), wobble=.2, seed=seed + 3 + k * 2 + (s > 0))


# ============================================================ 굽은 손가락
def digit(p, F, base, ang, segs, bends, w, back=1, seed=0, lw=LW, nail_=True, skin=SKIN):
    """마디마다 굽은 손가락 하나(옆에서 본 모양). ang: 첫 마디 방향(도, unit 기준), bends: 마디마다 더 굽는 각.
    back=+1이면 손등(손톱)이 진행 방향의 왼쪽(n 쪽). 윤곽과 손톱을 그리고 가림 마스크를 돌려준다."""
    from core import spline
    J = [np.asarray(base, np.float32)]; a = ang
    for l, bd in zip(segs, bends):
        a += bd; J.append(J[-1] + unit(a) * l)
    C = spline(np.array(J), 12)
    d = np.gradient(C, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
    n = np.stack([d[:, 1], -d[:, 0]], 1)
    t = np.linspace(0, 1, len(C))[:, None]; hw = w / 2 * (1 - .14 * t)
    T = C[-1]; dt = d[-1]; nt = n[-1]; r = hw[-1, 0]
    tip = [T + (nt * np.cos(q) + dt * np.sin(q)) * r for q in np.linspace(0, np.pi, 9)]
    L = C + n * hw; R = C - n * hw
    pts = np.vstack([L, tip, R[::-1]])
    Q = F(pts); M = p.poly(Q, smooth=False)
    p.tint(M, skin, F.deg + 60, .78, .45, .5, .88, overrun=1.0, seed=seed)
    p.inks([F(np.vstack([L, tip])), F(R[::-1][:-2]) if False else F(np.vstack([tip[-3:], R[::-1]]))], lw, taper=(3, 6), smooth=False, seed=seed + 1)
    for j in J[1:-1]:                                                       # 마디 주름(안쪽)
        k = np.argmin(np.linalg.norm(C - j, axis=1))
        o = -back * n[k] * hw[k, 0]
        p.ink(F([C[k] + o * .95, C[k] + o * .45 + d[k] * 1.5]), lw * .45, 'sepia', alpha=.55, taper=(2, 2), seed=seed + 2 + k)
    if nail_:
        k0 = int(len(C) * .8); o = back * n[k0:] * hw[k0:] * .95
        sl = np.vstack([C[k0:] + o, (T + back * nt * r * .5 + dt * r * .5)[None], C[k0:][::-1] + o[::-1] * .45])
        Qn = F(sl); p.tint(p.poly(Qn, smooth=True), '#f6d9c6', 0, .8, .2, .3, .9, overrun=.4, seed=seed + 9)
        p.ink(F(C[k0:][::-1] + o[::-1] * .45), lw * .5, 'sepia', alpha=.8, taper=(2, 3), seed=seed + 8)
    return M


def blob_shape(p, F, pts, seed, lw=LW, skin=SKIN, closed=True):
    """살색 면 하나(손등, 주먹 덩어리)를 칠하고 윤곽을 긋는다"""
    Q = F(pts); M = p.poly(Q, smooth=True)
    p.tint(M, skin, F.deg + 60, .78, .45, .5, .88, overrun=1.0, seed=seed)
    outline(p, Q, lw, seed + 1, closed=closed)
    return M


def dashed(p, P, colour='coral', lw=4.0, dash=26, gap=18, seed=0, head=18):
    """색연필 점선 화살표(끝에 화살촉)"""
    from core import spline
    P = spline(np.asarray(P, np.float32), 12); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    segs = [P[(d >= a) & (d <= a + dash)] for a in np.arange(0, d[-1] - dash * .6, dash + gap)]
    p.inks([q for q in segs if len(q) > 1], lw, colour, taper=(3, 3), wobble=.3, seed=seed)
    e, v = P[-1], P[-1] - P[-6]; v = v / (np.linalg.norm(v) + 1e-6)
    p.inks([[e - rot([v * head], 32 * k)[0], e] for k in (1, -1)], lw, colour, taper=(3, 2), seed=seed + 1)


# ============================================================ 사람: 주인공(갈색 곱슬머리, 겨자색 스웨터)
HAIR, HAIR_INK = '#6b4a35', '#3a2a20'


def head(b, F, seed=900, pre='', look=(0, 0), mouth='smile', hair=True, eyes='open'):
    """정면 얼굴. F 국소 단위로 얼굴 높이 약 100(턱 +48, 정수리 -66). look: 눈동자를 옮길 방향(단위).
    레이어: face, eyes(뜬 눈), shut(감은 눈, 웃는 눈매), mouth, blush, hair. pre를 붙여 여럿을 그린다."""
    p = b.p
    face = [(0, 49), (-20, 44), (-34, 30), (-40, 10), (-41, -12), (-38, -34), (-26, -50), (0, -56), (26, -50), (38, -34), (41, -12), (40, 10), (34, 30), (20, 44)]
    ears = [F(p.ellipse_pts(sx * 43, 2, 7.5, 11.5, n=30)) for sx in (-1, 1)]
    neck = [(-14, 38), (-15, 76), (15, 76), (14, 38)]
    Mf = p.poly(F(face), smooth=True)
    Mn = p.poly(F(neck)); p.tint(Mn * (1 - Mf), SKIN, 70, .8, .45, .5, .9, seed=seed)
    p.inks([F([(-14, 42), (-15, 76)]), F([(14, 42), (15, 76)])], LW, seed=seed + 2)
    Me = np.maximum(p.poly(ears[0]), p.poly(ears[1]))
    p.tint(Me * (1 - Mf), SKIN, 70, .85, .45, .5, .9, seed=seed + 3)
    for k, e in enumerate(ears):
        p.ink(e[4:28] if k else e[-4:5:-1], LW, seed=seed + 4 + k)
        sx = 1 if k else -1; p.ink(F([(sx * 42, -4), (sx * 45, 2), (sx * 42, 8)]), LW * .5, 'sepia', alpha=.6, seed=seed + 6 + k)
    p.tint(Mf, SKIN, 70, .8, .45, .5, .9, overrun=1, seed=seed + 8)
    p.contour(F(face), pieces=2, width=LW, seed=seed + 9)
    p.ink(F([(1, 9), (-2, 19), (2, 21.5)]), LW * .7, 'sepia', alpha=.85, seed=seed + 10)        # 코
    for sx in (-1, 1):                                                                         # 눈썹
        p.ink(F([(sx * 8, -13), (sx * 15, -16), (sx * 23, -13.5)]), LW * .9, HAIR_INK, taper=(3, 5), seed=seed + 12 + sx)
    b.done(pre + 'face', np.maximum.reduce([Mf, Me, Mn]))
    for sx in (-1, 1):
        x, y = sx * 15.5 + look[0], 2 + look[1]
        if eyes == 'squeeze':                                                              # 질끈 감은 눈 > <
            p.ink(F([(sx * 9, -2), (sx * 18, 2.5), (sx * 9, 6)]), LW * .95, taper=(2, 3), seed=seed + 20 + sx); continue
        p.blush(*F([(x, y)])[0], F.w(3.7), 'ink', 1.0, grain=.05, rim=0, rough=.02, seed=seed + 20 + sx)
        p.blush(*F([(x - 1.1, y - 1.3)])[0], F.w(1.0), 'white', 1.0, grain=0, rim=0, rough=.02, seed=seed + 22 + sx)
    b.done(pre + 'eyes')
    for sx in (-1, 1):
        p.ink(F([(sx * 10, 3), (sx * 15.5, -1), (sx * 21, 3)]), LW * .95, taper=(3, 4), seed=seed + 24 + sx)
    b.done(pre + 'shut')
    for sx in (-1, 1): p.blush(*F([(sx * 25, 18)])[0], F.w(7.5), 'cheek', .8, seed=seed + 26 + sx)
    b.done(pre + 'blush')
    if mouth == 'smile':
        m = F([(-10, 27), (-5, 28.5), (0, 29), (5, 28.5), (10, 27), (6, 33.5), (0, 35.5), (-6, 33.5)])
        p.tint(p.poly(m, smooth=True), 'rose', 0, .9, .2, .3, .95, overrun=.5, seed=seed + 30)
        p.tint(p.poly(F([(-6, 31.5), (0, 30.5), (6, 31.5), (0, 35)]), smooth=True), 'lip', 0, .7, .2, .3, .9, overrun=.4, seed=seed + 31)
        p.ink(F([(-11, 26.5), (0, 29), (11, 26.5)]), LW * .8, 'ink', taper=(3, 3), seed=seed + 32)
        p.ink(F([(-9, 28), (-5, 33), (0, 35.5), (5, 33), (9, 28)]), LW * .6, 'sepia', alpha=.8, taper=(3, 3), seed=seed + 33)
    elif mouth == 'small':
        p.mouth(*F([(0, 30)])[0], F.w(11), F.w(4.5), smile=1.2, seed=seed + 30)
    b.done(pre + 'mouth')
    if hair:
        mass = [(-45, 4), (-49, -24), (-44, -52), (-28, -72), (-2, -79), (24, -76), (43, -62), (51, -36), (47, -6), (42, 2), (39, -18), (32, -30), (20, -26), (8, -34), (-6, -27), (-20, -32), (-36, -22), (-40, -4)]
        Mh = p.poly(F(mass), smooth=True)
        p.tint(Mh, HAIR, 60, .85, .55, .55, .9, hatch=.35, spacing=F.w(2.2), overrun=1.2, seed=seed + 40)
        g = [F(q) for q in ([(-6, -77), (-32, -64), (-46, -40), (-45, -8)], [(-4, -77), (-24, -58), (-32, -40), (-38, -22)],
                            [(-2, -77), (-8, -54), (-12, -38), (-20, -31)], [(0, -77), (6, -56), (8, -42), (6, -33)])]
        p.hair(g, n=34, width=LW * .55, colour=HAIR_INK, wave=(F.w(1.6), F.w(22)), wave_root=.2, length=(.85, 1), taper=(3, 14), stray=.04, seed=seed + 41)
        g = [F(q) for q in ([(2, -77), (16, -62), (24, -42), (20, -28)], [(4, -77), (30, -68), (42, -48), (38, -20)],
                            [(6, -77), (40, -66), (50, -38), (45, -4)])]
        p.hair(g, n=28, width=LW * .55, colour=HAIR_INK, wave=(F.w(1.6), F.w(22)), wave_root=.2, length=(.85, 1), taper=(3, 14), stray=.04, seed=seed + 42)
        p.contour(F(mass), pieces=2, width=LW * .8, colour=HAIR_INK, seed=seed + 43)
        for k, (x, y) in enumerate([(-14, -30), (14, -27), (2, -33)]):                       # 이마에 내려온 곱슬 몇 가닥
            t = np.linspace(0, 1, 14); r = 4.5 * (1 - .5 * t)
            p.ink(F(np.stack([x + r * np.sin(t * 5.5 + k), y - 6 + t * 12 - r * np.cos(t * 5.5 + k)], 1)), LW * .6, HAIR_INK, taper=(2, 6), seed=seed + 44 + k)
        b.done(pre + 'hair', Mh)


# ── 팔: 관절 사슬 어깨 -> 팔꿈치 -> 손목. 자세는 손목(과 팔꿈치가 나갈 쪽)만 정하고 마디는 따라온다 ──
TORSO = [(-22, -4), (-58, 4), (-76, 18), (-78, 70), (-74, 150), (-70, 230), (70, 230), (74, 150), (78, 70), (76, 18), (58, 4), (22, -4)]   # 몸통 윤곽(torso 단위, 팔 없음)
ARM_L = 110                   # 위팔과 아래팔 길이(torso 단위). 같은 사람은 어디서나 이 길이
SHOULDER = (64, 24)           # 어깨 관절(torso 단위, side=±1로 좌우). 소매가 여기서 나온다


def shoulder(Ft, side): return Ft([(side * SHOULDER[0], SHOULDER[1])])[0]


def elbow_for(S, W, L, out):
    """어깨 S와 손목 W를 길이 L인 두 마디로 잇는 팔꿈치. out: 팔꿈치가 굽어 나갈 쪽(대략의 방향)"""
    S, W = np.asarray(S, np.float32), np.asarray(W, np.float32)
    d = W - S; D = float(np.linalg.norm(d)); assert D < 2 * L, '손목이 어깨에서 팔 길이보다 멀다'
    n = np.array([-d[1], d[0]], np.float32) / D
    if n @ np.asarray(out, np.float32) < 0: n = -n
    return S + d / 2 + n * np.sqrt(L * L - D * D / 4)


def arm(b, Ft, side, W, out, seed=0, name='arm', fore_front=False):
    """어깨(소매가 나오는 곳) -> 팔꿈치 -> 손목. 위팔은 겨자색 소매와 팔꿈치에 걷어 올린 단, 아래팔은 맨살(손목 쪽은 손이 덮는다).
    레이어 name_up, name_fore를 남기고 (쌓을 순서, 어깨, 팔꿈치, 손목)을 돌려준다. fore_front: 접은 팔처럼 아래팔이 위팔 앞에 올 때"""
    from core import spline
    p = b.p; L = ARM_L * Ft.s; S = shoulder(Ft, side); W = np.asarray(W, np.float32); E = elbow_for(S, W, L, out)
    def seg(A, B, wa, wb, back=0.):
        u = (B - A) / np.linalg.norm(B - A); n = np.array([-u[1], u[0]], np.float32); A = A - u * back
        return u, n, [A + n * wa / 2, B + n * wb / 2], [A - n * wa / 2, B - n * wb / 2]
    uf, nf, l1, l2 = seg(E, W, 34 * Ft.s, 29 * Ft.s, back=10 * Ft.s)                   # 아래팔
    Mf = p.poly(np.array(l1 + l2[::-1]), smooth=False)
    p.tint(Mf, SKIN, 60, .78, .45, .5, .88, overrun=1.0, seed=seed)
    p.inks([np.array(l1), np.array(l2)], LW, seed=seed + 1)
    b.done(name + '_fore', Mf)
    wu = 38 * Ft.s; uu, nu, r1, r2 = seg(S, E, wu, wu * .82)                            # 위팔 소매: 어깨에서 팔꿈치 쪽으로 조금 좁아진다
    cap = [S + (nu * np.cos(a) - uu * np.sin(a)) * wu / 2 for a in np.linspace(0, np.pi, 14)]
    Mu = p.poly(np.array(r1[::-1] + cap + r2), smooth=True)
    cw = wu * 1.05; roll = [E + nu * cw / 2 - uu * 4 * Ft.s, E + nu * cw / 2 + uu * 14 * Ft.s, E - nu * cw / 2 + uu * 14 * Ft.s, E - nu * cw / 2 - uu * 4 * Ft.s]
    Mr = p.poly(np.array(roll), smooth=True)
    p.tint(np.maximum(Mu, Mr), 'mustard', 80, .88, .6, .55, .92, hatch=.3, spacing=Ft.w(2.4), overrun=1.5, seed=seed + 2)
    rim = spline(np.array([r1[1], r1[0]] + cap + [r2[0], r2[1]]), 10)                  # 소매 윤곽. 어깨 근처 몸통 안쪽은 지워 몸통과 한 옷으로 잇는다(솔기 없음)
    Mt = p.poly(Ft(TORSO)); h_, w_ = Mt.shape
    xi, yi = np.clip(rim[:, 0].astype(int), 0, w_ - 1), np.clip(rim[:, 1].astype(int), 0, h_ - 1)
    keep = ~((Mt[yi, xi] > .5) & (np.linalg.norm(rim - S, axis=1) < wu * 1.3))
    runs = np.split(rim, np.flatnonzero(np.diff(keep.astype(int))) + 1); flags = np.split(keep, np.flatnonzero(np.diff(keep.astype(int))) + 1)
    p.inks([r for r, f in zip(runs, flags) if f[0] and len(r) > 2], LW, seed=seed + 3, smooth=False)
    p.contour(np.array(roll), pieces=1, width=LW, seed=seed + 4)
    b.done(name + '_up', np.maximum(Mu, Mr))
    order = [name + '_up', name + '_fore'] if fore_front else [name + '_fore', name + '_up']
    return order, S, E, W


def connected(name, Ft, joints, hand_F=None):
    """팔이 몸에 이어졌는지 잰다: 위팔이 소매(어깨 관절)에서 나오고, 마디가 관절을 함께 쓰고,
    위팔과 아래팔 길이가 0.8~1.25배 안이고, 움직이는 동안 길이가 그대로인지. joints: [(side, S, E, W), …] (여러 장이면 장마다)"""
    lu0 = lf0 = None
    for side, S, E, W in joints:
        assert np.allclose(S, shoulder(Ft, side), atol=1), f'{name}: 위팔이 소매 끝에서 나오지 않는다'
        lu, lf = float(np.linalg.norm(E - S)), float(np.linalg.norm(W - E))
        assert .8 <= lu / lf <= 1.25, f'{name}: 위팔/아래팔 {lu / lf:.2f}'
        if lu0 is not None: assert abs(lu - lu0) < 1 and abs(lf - lf0) < 1, f'{name}: 움직이는 동안 팔 길이가 바뀐다'
        lu0, lf0 = lu, lf
        if hand_F is not None: assert np.linalg.norm(hand_F([(0, 4)])[0] - W) < 2, f'{name}: 손목이 손과 떨어졌다'
    print(f'팔 {name}: 어깨-팔꿈치-손목 이어짐, 위팔/아래팔 {lu0 / lf0:.2f}, 길이 {lu0:.0f}px 고정 ({len(joints)}번 잼)')


def hand_on_arm(b, Ft, side, F, out, view, seed, name, fore_front=False, **k):
    """손 Frame F의 손목에 팔 사슬을 붙여 함께 그린다. (쌓을 순서, 관절)을 돌려준다"""
    W = F([(0, 4)])[0]
    order, S, E, W = arm(b, Ft, side, W, out, seed=seed, name=name + '_arm', fore_front=fore_front)
    hand(b, F, view, seed=seed + 5, name=name + '_hand', **k)
    connected(name, Ft, [(side, S, E, W)], F)
    return order + [name + '_hand'], (side, S, E, W)


def hang(b, Ft, side, seed=0, name='arm'):
    """내린 팔(손목은 화면 아래로 나간다)"""
    S = shoulder(Ft, side); W = S + np.array([side * 18, 2 * ARM_L * .97], np.float32) * Ft.s
    order, S, E, W = arm(b, Ft, side, W, (side, 0), seed=seed, name=name)
    connected(name, Ft, [(side, S, E, W)])
    return order


HAND_K = .45          # 손 크기 = 머리 크기 × HAND_K. 같은 사람은 모든 그림, 모든 형태에서 이 비율을 쓴다.


def proportions(name, head_s, hand_s, torso_s, toward=False):
    """그린 크기로 몸 비율을 재어 한 줄로 알리고, 범위를 벗어나면 멈춘다.
    손 길이(손목~가운뎃손가락 끝) 0.7~1.0 × 얼굴 길이(턱~머리선, 보는 쪽으로 내민 손은 1.2까지),
    편 손 폭 0.5~0.7 × 얼굴 폭, 어깨 폭 1.5~2.5 × 머리 폭"""
    o, ax = hand_shape(1., 35.)
    face_len, face_w = 49 + 42, 82                                # head 단위: 턱 +49, 머리선 -42, 얼굴 폭 ±41
    hl = -ax['middle'][4][1] * hand_s / (face_len * head_s); hw = np.ptp(o[:, 0]) * hand_s / (face_w * head_s)
    sh = 160 * torso_s / (face_w * head_s)                        # torso 단위 어깨 폭 ±80
    print(f'비율 {name}: 손 길이/얼굴 길이 {hl:.2f}, 손 폭/얼굴 폭 {hw:.2f}, 어깨/머리 폭 {sh:.2f}')
    assert .7 <= hl <= (1.2 if toward else 1.0) and .5 <= hw <= .7 and 1.5 <= sh <= 2.5, f'{name}: 몸 비율이 범위 밖'


def man(b, cx, cy, s, pre='', **face):
    """주인공 상반신: 머리 가운데 (cx, cy), 머리 크기 s. 목 밑이 (cx, cy + 72*s). 레이어 이름 목록을 돌려준다(뒤에서 앞으로)."""
    Ft = Frame(cx, cy + 72 * s, s * .82); torso(b, Ft, pre=pre)
    head(b, Frame(cx, cy, s), pre=pre, **face)
    return [pre + k for k in ('body', 'face', 'blush', 'eyes', 'mouth', 'hair')], Ft


def torso(b, F, seed=950, pre=''):
    """겨자색 스웨터 몸통(정면, 팔 없음). F 국소: 목 밑 가운데가 (0,0), 어깨 너비 ±78, 허리 +230.
    팔은 arm()으로 어깨 관절 SHOULDER에서 붙인다. 레이어: body"""
    p = b.p
    body = TORSO
    M = p.poly(F(body), smooth=True)
    p.tint(M, 'mustard', F.deg + 80, .88, .6, .55, .92, hatch=.3, spacing=F.w(2.4), overrun=1.5, seed=seed)
    p.tint(M * p.soften(p.poly(F([(-62, 40), (-56, 230), (-74, 230), (-80, 40)])), F.w(5)), 'ochre', 80, .5, .6, .5, .8, seed=seed + 1)
    p.tint(M * p.soften(p.poly(F([(62, 40), (56, 230), (74, 230), (80, 40)])), F.w(5)), 'ochre', 80, .5, .6, .5, .8, seed=seed + 2)
    p.contour(F(body), pieces=3, width=LW, seed=seed + 3)
    neck = [(-22, -4), (-12, 10), (0, 14), (12, 10), (22, -4), (16, -6), (0, 4), (-16, -6)]           # 흰 티셔츠 목둘레
    Mt = p.poly(F(neck), smooth=True); p.tint(Mt, 'white', 0, 1, 0, 0, 1, seed=seed + 5)
    p.contour(F([(-24, -4), (-12, 12), (0, 16), (12, 12), (24, -4)]), pieces=1, closed=False, width=LW * .8, seed=seed + 6)
    rib = [F([(-24 + 2 * k, -4 + 3 * k), (-14 + k, 13), (0, 17 + k), (14 - k, 13), (24 - 2 * k, -4 + 3 * k)]) for k in (2, 3)]
    p.inks(rib, LW * .5, 'ochre', alpha=.7, seed=seed + 7)
    b.done(pre + 'body', np.maximum(M, Mt))


# ============================================================ 소품: 세면대, 수도꼭지, 물, 비누, 수건, 타일
def tiles(b, x0, y0, x1, y1, size, cx, cy, r, seed=1000, name='tiles'):
    """벽 타일: (cx, cy)에서 멀어질수록 흐려져 종이로 녹아든다"""
    p = b.p; paths, al = [], []
    for x in np.arange(x0, x1 + 1, size):
        for y in np.arange(y0, y1, size / 4):
            d = np.hypot(x - cx, y + size / 8 - cy) / r
            if d < 1: paths.append([(x, y + 4), (x, y + size / 4 - 4)]); al.append(.4 * (1 - d) ** 1.2)
    for y in np.arange(y0, y1 + 1, size):
        for x in np.arange(x0, x1, size / 4):
            d = np.hypot(x + size / 8 - cx, y - cy) / r
            if d < 1: paths.append([(x + 4, y), (x + size / 4 - 4, y)]); al.append(.4 * (1 - d) ** 1.2)
    p.inks(paths, 2.2, 'turquoise', al, wobble=.4, taper=(3, 3), seed=seed)
    b.done(name)


def basin(b, x0, x1, y, y1, bowl, seed=1010, name='basin'):
    """세면대 상판(조금 위에서 내려다본 모습)과 둥근 그릇. y: 상판 뒷선, y1: 앞 모서리, bowl: (cx, cy, rx, ry)"""
    p = b.p
    top = [(x0, y), (x1, y), (x1 + 30, y1), (x0 - 30, y1)]
    front = [(x0 - 30, y1), (x1 + 30, y1), (x1 + 30, y1 + 60), (x0 - 30, y1 + 60)]
    cab = [(x0 + 10, y1 + 60), (x1 - 10, y1 + 60), (x1 - 10, b.H + 10), (x0 + 10, b.H + 10)]      # 아래 수납장
    M = np.maximum.reduce([p.poly(top), p.poly(front), p.poly(cab)])
    p.tint(M, 'white', 0, 1, 0, 0, 1, seed=seed)
    p.tint(p.poly(front), 'sky', 0, .5, .5, .5, .8, seed=seed + 1)
    p.tint(p.poly(cab), 'cream', 90, .8, .5, .5, .85, hatch=.2, seed=seed + 7)
    p.inks([[cab[0], cab[3]], [cab[1], cab[2]]], LW, seed=seed + 8)
    cx, cy, rx, ry = bowl
    p.tint(p.ellipse(cx, cy, rx, ry) * p.soften(p.ellipse(cx, cy - ry * .5, rx * .9, ry * .8), 20), 'sky', 10, .55, .5, .5, .8, seed=seed + 2)
    p.ink(p.ellipse_pts(cx, cy, rx, ry, n=90), LW, closed=True, seed=seed + 3)
    p.ink(p.ellipse_pts(cx, cy + ry * .5, 14, 6, n=30), LW * .7, 'stone', closed=True, seed=seed + 4)
    p.contour(top + [(x0 - 30, y1)], pieces=2, width=LW, smooth=False, seed=seed + 5)
    p.inks([[(x0 - 30, y1 + 60), (x1 + 30, y1 + 60)], [(x0 - 30, y1), (x0 - 30, y1 + 60)], [(x1 + 30, y1), (x1 + 30, y1 + 60)]], LW, seed=seed + 6)
    b.done(name, M)


def faucet(b, x, y, s=1., seed=1020, name='faucet', facing=1):
    """수도꼭지(옆모습): (x, y)가 받침 바닥, facing=1이면 꼭지가 오른쪽. 물이 떨어지는 곳을 돌려준다."""
    p = b.p; f = lambda P: np.array(P, np.float32) * (facing * s, s) + (x, y)
    base = f([(-34, 0), (34, 0), (26, -22), (-26, -22)])
    neck = f([(-14, -22), (14, -22), (14, -120), (-14, -120)])
    spout = f([(-14, -120), (-6, -150), (20, -162), (70, -160), (96, -150), (100, -124), (78, -122), (74, -138), (20, -138), (12, -128)])
    knob = f([(-30, -168), (30, -168), (26, -180), (-26, -180)]); stem = f([(-5, -150), (5, -150), (5, -168), (-5, -168)])
    M = np.maximum.reduce([p.poly(base), p.poly(neck), p.poly(spout, smooth=True), p.poly(knob), p.poly(stem)])
    p.tint(M, '#cfd6da', 80, .85, .4, .5, .9, seed=seed)
    p.tint(M * p.poly(f([(4, 0), (14, 0), (14, -120), (6, -128), (4, -120)])), 'white', 90, .9, .2, .3, .9, seed=seed + 1)
    for k, q in enumerate((base, neck, knob, stem)): p.contour(q, pieces=1, width=LW, smooth=False, seed=seed + 2 + k)
    p.contour(spout, pieces=2, width=LW, seed=seed + 8)
    b.done(name, M)
    return f([(88, -122)])[0]


def water(b, top, bottom, phase, s=1., seed=1030, name='water'):
    """수도꼭지에서 떨어지는 물줄기: 하늘색 띠와 흰 결 몇 가닥(phase마다 결이 조금씩 다르다)"""
    p = b.p; x, y0 = top; y1 = bottom; rg = np.random.default_rng(seed + phase)
    t = np.linspace(0, 1, 30); w = 13 * s * (1 + .25 * t)
    L = np.stack([x - w + 1.5 * np.sin(t * 9 + phase), y0 + (y1 - y0) * t], 1); R = np.stack([x + w + 1.5 * np.sin(t * 8 + phase + 1), y0 + (y1 - y0) * t], 1)
    M = p.poly(np.vstack([L, R[::-1]]))
    p.tint(M, 'aqua', 90, .8, .4, .6, .9, seed=seed + phase)
    p.inks([L, R], 2.2, 'turquoise', .9, seed=seed + 10 + phase)
    p.inks([np.stack([x + rg.uniform(-.6, .6) * w[0] + 2 * np.sin(t * 7 + k + phase), y0 + (y1 - y0) * (rg.uniform(0, .3) + .6 * t)], 1) for k in range(3)], 2.0, 'white', .95, taper=(6, 10), seed=seed + 20 + phase)
    for k in range(5):                                                       # 튀는 물방울
        a = rg.uniform(-2.6, -.5); r = rg.uniform(20, 60) * s
        q = (x + np.cos(a) * r * 1.6, y1 + np.sin(a) * r * .6)
        p.blush(q[0], q[1], rg.uniform(3, 6) * s, 'aqua', .9, seed=seed + 30 + k + phase)
    b.done(name, M)


def pump(b, x, y, s=1., seed=1040, name='pump', colour='coral'):
    """물비누 통: (x, y)가 바닥 가운데"""
    p = b.p; f = lambda P: np.array(P, np.float32) * s + (x, y)
    bottle = f([(-40, 0), (40, 0), (44, -60), (38, -120), (18, -136), (-18, -136), (-38, -120), (-44, -60)])
    neck = f([(-12, -136), (12, -136), (12, -160), (-12, -160)])
    head_ = f([(-16, -160), (16, -160), (16, -176), (60, -176), (60, -190), (-16, -190)])
    Mb = p.poly(bottle, smooth=True)
    p.tint(Mb, colour, 75, .85, .5, .55, .92, seed=seed)
    p.tint(Mb * p.poly(f([(-26, -20), (-14, -20), (-14, -110), (-26, -110)]), smooth=True), 'white', 90, .9, .2, .3, .9, seed=seed + 1)
    lab = f([(-26, -48), (26, -48), (26, -92), (-26, -92)])
    p.tint(p.poly(lab, smooth=True), 'cream', 0, .9, .3, .4, .9, seed=seed + 2)
    p.contour(lab, pieces=1, width=LW * .6, seed=seed + 3)
    for k in range(3): bubble(p, *f([(-8 + 12 * k, -70 - 6 * (k % 2))])[0], 6 * s + 2 * k, seed=seed + 4 + k, lw=1.6)
    Mn = np.maximum(p.poly(neck), p.poly(head_))
    p.tint(Mn, '#f4f1ec', 0, .9, .3, .4, .9, seed=seed + 8)
    p.contour(bottle, pieces=2, width=LW, seed=seed + 9); p.contour(neck, pieces=1, width=LW, smooth=False, seed=seed + 10)
    p.contour(head_, pieces=1, width=LW, smooth=False, seed=seed + 11)
    b.done(name, np.maximum(Mb, Mn))


def towel(b, x, y, s=1., seed=1050, name='towel'):
    """벽에 건 줄무늬 수건과 고리: (x, y)가 고리 가운데"""
    p = b.p; f = lambda P: np.array(P, np.float32) * s + (x, y)
    ring = p.ellipse_pts(x, y, 46 * s, 46 * s, n=60); ring = ring[ring[:, 1] < y - 26 * s]
    p.ink(ring[np.argsort(np.arctan2(ring[:, 1] - y, ring[:, 0] - x))], LW * 1.1, 'stone', seed=seed)
    tw = f([(-60, -30), (60, -30), (70, 60), (62, 230), (-62, 230), (-70, 60)])
    M = p.poly(tw, smooth=True)
    p.stripes(M * p.poly(f([(-90, 150), (90, 150), (90, 250), (-90, 250)])), ['teal', 'coral', 'teal'], across=90, band=(12 * s, 18 * s), gap=(7 * s, 10 * s), start=4 * s, seed=seed + 1)
    p.tint(M, 'aqua', 80, .45, .5, .5, .8, seed=seed + 2)
    p.contour(tw, pieces=2, width=LW, seed=seed + 3)
    p.ink(f([(-58, -24), (0, 10), (58, -24)]), LW * .8, seed=seed + 4)
    b.done(name, M)


def plant(b, x, y, s=1., seed=1060, name='plant'):
    """작은 화분: (x, y)가 바닥 가운데"""
    p = b.p; f = lambda P: np.array(P, np.float32) * s + (x, y)
    for k, (a, l) in enumerate([(-60, 90), (-25, 120), (5, 130), (35, 110), (70, 85), (-80, 60), (90, 60)]):
        u = np.array([np.sin(np.deg2rad(a)), -np.cos(np.deg2rad(a))])
        p.leaf(f([(0, -70)])[0], f([(0, -70)])[0] + u * l * s, 34 * s, fill=['leaf', 'sage', 'olive'][k % 3], line='forest', veins=3, lw=2.0, seed=seed + k)
    pot = f([(-44, -74), (44, -74), (34, 0), (-34, 0)])
    Mp = p.poly(pot); p.tint(Mp, 'terracotta', 80, .85, .5, .55, .9, seed=seed + 10)
    p.contour(pot, pieces=2, width=LW, smooth=False, seed=seed + 11)
    p.ink(f([(-44, -60), (44, -60)]), LW * .7, alpha=.7, seed=seed + 12)
    b.done(name, Mp)


# ============================================================ 손 씻는 여섯 자세
# 모두 가운데 (cx, cy), 크기 s를 받아 레이어를 남긴다:
#   arm_u, hand_u (아래 손과 팔) / arm_o, hand_o (위 손, 비비는 쪽) / foam (거품)
# MOTION[i](t)는 한 바퀴(t 0..1) 동안 위 손을 옮길 (각도, 피벗, dx, dy)를 돌려준다.
FOAM_R = (22, 50)


def _foam(b, P, s, n=14, seed=0, sc=1.):
    b.done('foam', foam(b.p, P, (FOAM_R[0] * s / 4 * sc, FOAM_R[1] * s / 4 * sc), n, seed))


def _arrow(b, P, s, both=False):
    arrow(b.p, P, lw=2.1 * s, both=both, head=7 * s, seed=len(b.L)); b.done('arrow')


def pose_palm(b, cx, cy, s, seed=100):
    """1 손바닥: 손바닥끼리 맞대고 비빈다. 위 손의 손등이 보이고 아래 손의 엄지와 손끝이 비어져 나온다."""
    cy += 26 * s
    Fu = Frame(cx + 6 * s, cy + 52 * s, s, 4)
    Fo = Frame(cx - 6 * s, cy + 60 * s, s, -3, flip=True)
    sleeve(b, Fu, 160, seed=seed, name='arm_u'); hand(b, Fu, 'palm', spread=.4, thumb=26, seed=seed + 5, name='hand_u')
    sleeve(b, Fo, 160, seed=seed + 50, name='arm_o'); hand(b, Fo, 'back', spread=.4, thumb=26, seed=seed + 55, name='hand_o')
    _foam(b, Fo([(-34, -40), (36, -30), (-40, -86), (40, -70), (0, -20)]), s, 16, seed + 90)
    G = Frame(cx, cy - 26 * s, s); _arrow(b, G([(104, -56), (108, -16), (104, 24)]), s, True)
    b.motion = lambda t: (0, (0, 0), 0, 9 * s * np.sin(TAU * t))


def pose_back(b, cx, cy, s, seed=200):
    """2 손등: 한 손바닥으로 다른 손의 손등을 덮고 문지른다."""
    cx -= 10 * s
    Fu = Frame(cx - 40 * s, cy + 70 * s, s, 32, flip=True)
    Fo = Frame(cx + 78 * s, cy + 10 * s, s, -64)
    sleeve(b, Fu, 160, seed=seed, name='arm_u'); hand(b, Fu, 'back', spread=.6, thumb=30, seed=seed + 5, name='hand_u')
    sleeve(b, Fo, 160, seed=seed + 50, name='arm_o'); hand(b, Fo, 'back', spread=.25, thumb=20, seed=seed + 55, name='hand_o')
    _foam(b, Fu([(-14, -40), (16, -64), (-30, -70), (10, -20), (30, -40)]), s, 14, seed + 90)
    G = Frame(cx, cy, s); u = unit(-64); _arrow(b, G([(14, -108), (52, -92), (90, -72)]), s, True)
    b.motion = lambda t: (0, (0, 0), *(-u * 12 * s * np.sin(TAU * t)))


def pose_between(b, cx, cy, s, seed=300):
    """3 손가락 사이: 위 손의 손가락이 아래 손의 손가락 사이로 깍지 끼듯 들어간다."""
    cx -= 10 * s; cy += 6 * s
    Fu = Frame(cx - 14 * s, cy + 70 * s, s, 2)
    Fo = Frame(cx + 2 * s, cy + 86 * s, s, -2)
    sleeve(b, Fu, 160, seed=seed, name='arm_u'); hand(b, Fu, 'back', spread=2.7, thumb=44, seed=seed + 5, name='hand_u')
    sleeve(b, Fo, 160, seed=seed + 50, name='arm_o'); hand(b, Fo, 'back', spread=2.7, thumb=44, seed=seed + 55, name='hand_o')
    _foam(b, Fu([(-30, -96), (-6, -104), (16, -102), (36, -94)]), s, 12, seed + 90, .8)
    G = Frame(cx, cy, s); _arrow(b, G([(96, -98), (100, -64), (96, -30)]), s, True)
    b.motion = lambda t: (0, (0, 0), 0, 7 * s * np.sin(TAU * t))


def forearm(b, F, wrist, d, w0=40, w1=50, length=230, cuff_at=90, seed=0, name='arm', upper=True):
    """손목(국소 좌표)에서 방향 d로 뻗는 팔과 걷어 올린 소매. 손 쪽 끝은 열어 둔다."""
    p = b.p; d = np.asarray(d, np.float32); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
    W = np.asarray(wrist, np.float32)
    side = lambda t, s_: W + d * t + n * s_ * (w0 + (w1 - w0) * t / length) / 2
    A = [side(t, 1) for t in (0, length * .5, length)]; B = [side(t, -1) for t in (0, length * .5, length)]
    Ma = p.poly(F(np.array(A + B[::-1])), smooth=False)
    p.tint(Ma, SKIN, F.deg + 60, .78, .45, .5, .88, overrun=1.0, seed=seed)
    p.inks([F(np.array(A)), F(np.array(B))], LW, seed=seed + 1)
    c = cuff_at; cw = 1.22
    roll = [W + d * c + n * w1 * cw / 2, W + d * (c - 6) + n * 0, W + d * c - n * w1 * cw / 2, W + d * (c + 34) - n * w1 * cw / 2, W + d * (c + 30) + n * w1 * cw / 2]
    Mr = p.poly(F(np.array(roll)), smooth=True)
    body = [W + d * (c + 28) + n * w1 * cw / 2, W + d * (c + 28) - n * w1 * cw / 2, W + d * (length + 200) - n * w1 * 1.3 / 2, W + d * (length + 200) + n * w1 * 1.3 / 2]
    Mb = p.poly(F(np.array(body))) if upper else 0 * Mr
    p.tint(np.maximum(Mr, Mb), 'mustard', F.deg + 80, .9, .55, .55, .92, hatch=.25, spacing=5, overrun=1.5, seed=seed + 2)
    p.contour(F(np.array(roll)), pieces=2, width=LW, seed=seed + 3)
    if upper: p.inks([F(np.array([body[0], body[3]])), F(np.array([body[1], body[2]]))], LW, seed=seed + 4)
    b.done(name, np.maximum.reduce([Ma, Mr, Mb]))


def hook_hand(b, F, seed, name, arm_dir=(-1, .5)):
    """갈고리처럼 굽힌 손 하나(옆에서 본 모습). 국소 좌표에서 왼쪽에서 들어와 손바닥이 위, 손가락이 위로 굽는다."""
    p = b.p
    forearm(b, F, (-122, 30), arm_dir, 42, 52, seed=seed, name=name.replace('hand', 'arm'))
    parts = []
    for k in (3, 2, 1):                                                    # 뒤쪽 손가락 셋: 조금씩 비켜 보인다
        o = np.array([5, -6.5]) * k
        b.done(f'_f{k}', digit(p, F, (-26 + o[0], 26 + o[1]), 90, [40 - 2 * k, 25, 19 - k], [0, -90, -72], 16, back=-1, seed=seed + 10 * k)); parts.append(f'_f{k}')
    b.done('_palm', blob_shape(p, F, [(-132, 10), (-100, 4), (-60, 6), (-30, 14), (-22, 34), (-44, 48), (-86, 52), (-118, 52), (-134, 50)], seed + 40, closed=False))
    b.done('_f0', digit(p, F, (-28, 26), 90, [42, 26, 20], [0, -90, -72], 17, back=-1, seed=seed + 50))
    b.done('_th', digit(p, F, (-104, 18), 76, [32, 26], [0, 14], 18, back=1, seed=seed + 60))   # 엄지: 손바닥 위로 눕는다
    b.group(name, parts + ['_palm', '_f0', '_th'])


def pose_tips(b, cx, cy, s, seed=400):
    """4 두 손 모아 손가락 끝: 두 손을 갈고리처럼 마주 걸고 손끝을 상대 손에 비빈다(옆에서 본 모습)."""
    hook_hand(b, Frame(cx, cy, s * 1.2), seed, 'hand_u', (-1, .55))
    hook_hand(b, Frame(cx, cy, s * 1.2, 180), seed + 100, 'hand_o', (-1, -.55))
    _foam(b, Frame(cx, cy, s * 1.2)([(-10, -40), (16, 40), (40, -30), (-40, 30), (0, 0)]), s, 12, seed + 90, .9)
    G = Frame(cx, cy, s); _arrow(b, G([(-46, 84), (0, 90), (46, 84)]), s, True)
    b.motion = lambda t: (2 * np.sin(TAU * t), (cx, cy), 6 * s * np.sin(TAU * t), 0)


def capsule(p, F, x0, x1, y, h, seed, crease=None):
    """주먹 앞에서 본 손가락 마디 하나: 둥근 왼쪽 끝을 가진 가로 막대"""
    r = h / 2
    pts = [(x1, y - r)] + [(x0 + r - r * np.sin(q), y - r * np.cos(q)) for q in np.linspace(0, np.pi, 9)] + [(x1, y + r)]
    Q = F(np.array(pts, np.float32)); M = p.poly(Q, smooth=True)
    p.tint(M, SKIN, F.deg + 60, .78, .45, .5, .88, overrun=1.0, seed=seed)
    p.ink(Q[:-1], LW, taper=(4, 6), seed=seed + 1)
    if crease is not None: p.ink(F([(crease, y - r * .55), (crease - 2, y), (crease, y + r * .5)]), LW * .45, 'sepia', alpha=.6, seed=seed + 2)
    return M


def pose_thumb(b, cx, cy, s, seed=500):
    """5 엄지손가락: 한 손으로 다른 손의 엄지를 감싸 쥐고 돌리며 문지른다."""
    p = b.p; cx += 45 * s; cy -= 20 * s
    Fu = Frame(cx - 70 * s, cy + 105 * s, s, -18)
    sleeve(b, Fu, 160, seed=seed, name='arm_u'); hand(b, Fu, 'back', spread=.5, thumb=30, seed=seed + 5, name='hand_u')
    A, d = np.array([34, -24], np.float32), unit(30)
    c = Fu(A + d * 14)[0]; ang = -18 + 30                                     # 엄지 축의 방향(도)
    Ff = Frame(c[0], c[1], s, ang)                                            # 주먹 국소 좌표: -y가 엄지 끝 쪽
    forearm(b, Ff, (40, 0), (1, .25), 52, 60, length=240, cuff_at=105, seed=seed + 50, name='arm_o')
    b.done('_back', blob_shape(p, Ff, [(30, -38), (56, -40), (70, -24), (72, 20), (58, 36), (30, 36)], seed + 60, closed=True))
    names = ['_back']
    for k, (y, h, x0) in enumerate([(25, 15, -20), (9, 17, -26), (-8, 17.5, -28), (-26, 17, -25)]):   # 새끼 -> 검지
        b.done(f'_b{k}', capsule(p, Ff, x0, 44, y, h, seed + 70 + 5 * k, crease=x0 + 16)); names.append(f'_b{k}')
    b.done('_th', digit(p, Ff, (52, -36), -96, [34, 26], [0, -8], 19, back=-1, seed=seed + 95)); names.append('_th')
    b.group('hand_o', names)
    _foam(b, Ff([(-36, -20), (-34, 30), (-44, 6), (30, 46)]), s, 11, seed + 90, .85)
    _arrow(b, Ff([(64 * np.cos(a), 64 * np.sin(a) - 4) for a in np.linspace(3.5, 5.9, 9)]), s)
    b.motion = lambda t: (9 * np.sin(TAU * t), tuple(c), 0, 0)


def pose_nails(b, cx, cy, s, seed=600):
    """6 손톱 밑: 손가락을 굽혀 손끝을 다른 손바닥에 대고 돌리며 문지른다(옆에서 본 모습)."""
    p = b.p; cx += 34 * s; cy += 8 * s; F = Frame(cx, cy, s * 1.2)
    # 아래 손: 왼쪽에서 들어와 손바닥이 위, 손가락은 펴서 살짝 오므린다
    forearm(b, F, (-128, 44), (-1, .5), 42, 52, seed=seed, name='arm_u')
    parts = []
    for k in (3, 2, 1):
        o = np.array([5, -6]) * k
        b.done(f'_u{k}', digit(p, F, (-24 + o[0], 40 + o[1]), 92, [40 - 2 * k, 25, 19 - k], [0, -10, -10], 16, back=-1, seed=seed + 10 * k)); parts.append(f'_u{k}')
    b.done('_upalm', blob_shape(p, F, [(-138, 24), (-100, 20), (-60, 22), (-26, 30), (-22, 48), (-44, 60), (-90, 64), (-122, 64), (-140, 62)], seed + 40, closed=False))
    b.done('_u0', digit(p, F, (-26, 40), 92, [42, 26, 20], [0, -10, -10], 17, back=-1, seed=seed + 50))
    b.done('_uth', digit(p, F, (-112, 32), 70, [32, 26], [0, 18], 18, back=1, seed=seed + 60))
    b.group('hand_u', parts + ['_upalm', '_u0', '_uth'])
    # 위 손: 오른쪽 위에서 내려와 손가락을 굽혀 손끝으로 아래 손바닥을 누른다
    F = Frame(cx - 34 * s * 1.2, cy + 15 * s * 1.2, s * 1.2)
    forearm(b, F, (118, -104), (1, -.55), 44, 54, seed=seed + 100, name='arm_o')
    parts = []
    for k in (3, 2, 1):
        o = np.array([7, -5]) * k
        b.done(f'_o{k}', digit(p, F, (26 + o[0], -66 + o[1]), -128, [38 - 2 * k, 24, 18], [0, -34, -22], 16, back=-1, seed=seed + 110 + 10 * k)); parts.append(f'_o{k}')
    b.done('_opalm', blob_shape(p, F, [(128, -86), (96, -66), (54, -48), (22, -50), (14, -72), (34, -96), (80, -116), (122, -126)], seed + 140, closed=False))
    b.done('_o0', digit(p, F, (22, -62), -128, [40, 25, 19], [0, -34, -22], 17, back=-1, seed=seed + 150))
    b.done('_oth', digit(p, F, (52, -62), -142, [28, 22], [0, -16], 18, back=1, seed=seed + 160))
    b.group('hand_o', parts + ['_opalm', '_o0', '_oth'])
    _foam(b, Frame(cx, cy, s * 1.2)([(-60, 14), (-30, 18), (-80, 10), (-44, -4)]), s, 10, seed + 90, .85)
    G = Frame(cx, cy, s * 1.2); _arrow(b, G([(-52 + 46 * np.cos(a), 10 + 16 * np.sin(a)) for a in np.linspace(.2, 5.4, 14)]), s)
    b.motion = lambda t: (0, (0, 0), 5 * s * np.cos(TAU * t), 2 * s * np.sin(TAU * t))


POSES = [pose_palm, pose_back, pose_between, pose_tips, pose_thumb, pose_nails]
ORDER = ['arm_u', 'arm_o', 'hand_u', 'hand_o', 'foam']


def compose(L, C=None, size=(1400, 1400), mo=(0, (0, 0), 0, 0), arrows=True):
    """한 자세의 레이어를 쌓는다. mo: 위 손을 옮길 (각도, 피벗, dx, dy). 거품은 그 절반만 따라간다."""
    C = canvas(*size) if C is None else C
    for k in ORDER + (['arrow'] if arrows else []):
        if k not in L: continue
        lay = L[k]
        if k.endswith('_o'): lay = moved(lay, mo[0], mo[1], mo[2], mo[3])
        if k == 'foam': lay = moved(lay, mo[0] * .4, mo[1], mo[2] * .5, mo[3] * .5)
        put(C, lay)
    return C


# ============================================================ 혼자 돌리면: 시험 그림
if __name__ == '__main__' and 'face' in sys.argv:
    b = Book(800, 800); head(b, Frame(400, 380, 4.2))
    C = canvas(800, 800)
    for k in ('face', 'eyes', 'blush', 'mouth', 'hair'): put(C, b.L[k])
    Image.fromarray(finish(C)).save('drafts/face.png'); print('drafts/face.png'); sys.exit()
if __name__ == '__main__':
    os.makedirs('drafts', exist_ok=True)
    tiles = []
    for k, f in enumerate(POSES):
        if f is None: continue
        b = Book(1400, 1400, seed=k); f(b, 700, 640, 4.0)
        tiles.append(finish(compose(b.L)))
    while len(tiles) % 2: tiles.append(tiles[-1] * 0 + 255)
    Image.fromarray(np.concatenate([np.concatenate(tiles[i:i + 2], 1) for i in range(0, len(tiles), 2)], 0)).save('drafts/poses.png'); print('drafts/poses.png')
