<div align="center">

# 위뉴 그림 글

**건강 글 원고를 주면, 그림을 코드로 직접 그려 아티클, 카드뉴스, 숏폼으로 만들어 주는 스킬**

Claude Code 플러그인

</div>

---

<table><tr>
<td width="46%"><img src="docs/sample-pencil.jpg" alt="세면대 앞에서 손을 씻는 사람과 여섯 단계 손 그림이 들어간 아티클 화면" /></td>
<td valign="top">

### 이런 것을 만듭니다

원고 한 편을 읽고, 그 글을 위한 사람과 장면을 처음부터 그립니다. 생성 이미지를 쓰지 않고 그림과 움직임을 모두 코드로 그립니다.

- **아티클**: 휴대폰으로 읽는 HTML 한 파일. 움직이는 그림, 직접 끌어 보는 그림
- **카드뉴스**: 1080×1350 이미지 여러 장
- **숏폼**: 1080×1920 세로 영상
- 원문은 한 글자도 바꾸지 않습니다
- 결과물에는 「의학 검수 전」 표시가 붙습니다

</td>
</tr></table>

<img src="docs/sample-cards.jpg" alt="같은 원고와 같은 그림으로 만든 카드뉴스 네 장" />

> **콘텐츠 제작 도구입니다. 진료를 대신하지 않습니다.** 만든 결과물은 내보내기 전에 반드시 의료진 검수를 받아야 합니다. 이 레포의 예시도 검수 전 시안입니다.

## 어디서 쓰나요

개발자가 아니어도 됩니다. **Claude 데스크톱 앱의 Code 탭**에서 쓰는 것이 가장 쉽습니다. 터미널에서 Claude Code를 쓰셔도 됩니다.

1. [Claude 데스크톱 앱](https://claude.ai/download)을 설치하고 로그인합니다.
2. 왼쪽 위에서 **Code** 탭을 고릅니다. 작업할 폴더를 고르라고 하면 문서 폴더처럼 아무 폴더나 고르면 됩니다.
3. 아래 「빠른 설치」의 글을 그대로 붙여 넣습니다.

## 빠른 설치

```text
weknews/weknew-article-skill 스킬을 설치해 줘. 명령을 실행하기 전에는 무엇을 왜 하는지 나에게 짧게 말해 줘.
1. `claude plugin marketplace add weknews/weknew-article-skill` 와 `claude plugin install weknew-article@weknew-article-skill` 를 실행해 줘.
2. 설치된 스킬 폴더의 setup.py 를 `check` 로 돌려 준비 상태를 보여 줘(Windows는 python3 대신 py). 없는 것이 있으면 무엇을 설치하는지 말하고 허락받은 뒤 `install` 을 돌려 줘. 파이썬이나 ffmpeg가 없으면 내 OS에 맞는 설치 방법을 알려 줘.
3. 다 되면 세션을 다시 열어야 스킬이 보인다고 알려 주고, 사용법을 세 줄로 알려 줘.
```

직접 설치하려면 Claude Code 대화 창에 이렇게 입력합니다.

```
/plugin marketplace add weknews/weknew-article-skill
/plugin install weknew-article@weknew-article-skill
```

설치한 뒤에는 세션을 한 번 다시 열어야 스킬이 보입니다.

**필요한 것**: Python 3.10 이상, ffmpeg(움직이는 그림과 숏폼), Google Chrome(카드뉴스와 화면 확인). 그림 도구 [Claude Drawing](https://github.com/cloveric/claude-drawing-skill)(MIT, 7MB쯤)과 파이썬 꾸러미 넷은 준비 단계에서 허락을 받고 설치합니다.

## 쓰는 법

원고 파일을 주고 이렇게 말하면 됩니다.

```text
/weknew-article 이 원고로 만들어 줘
```

시작할 때 한 번 묻습니다.

| 물음 | 고를 수 있는 것 |
|---|---|
| 형태 | 아티클, 카드뉴스, 숏폼 (여럿 가능) |
| 화풍 | 색연필 수첩 그림(기본), 글에 어울리는 다른 화풍 둘, 알아서 |
| 방식 | 완성본(20분에서 한 시간), 프로토타입(10분쯤, 방향만) |

원고가 없으면 주제만 줘도 됩니다. 그때는 근거 논문을 PubMed에서 직접 찾아 읽고, 이 주제로 써도 되는지 판정한 뒤 원고를 써서 먼저 확인받습니다. 근거가 부족하면 쓰지 않고 그렇다고 알립니다.

```text
/weknew-article 「술을 마신 날 밤에는 심박수가 얼마나 달라질까」 주제로 만들어 줘
```

### 고치기

한 번에 끝나는 일은 드뭅니다. 결과를 보고 말로 고쳐 달라고 하면 그 부분만 다시 그립니다.

```text
두 번째 그림의 사람을 더 크게, 얼굴이 잘 보이게 해 줘
```

**문구는 화면에서 직접 고칠 수 있습니다.** 결과 아티클을 브라우저로 열어 맨 위 「문구 고치기」를 누르고, 글을 고친 뒤 「바뀐 곳 복사」를 눌러 대화에 붙여 넣으면 됩니다. 같은 글이 들어간 카드뉴스와 숏폼도 함께 다시 만들어집니다.

### 검수가 끝나면

누가 언제 검수했는지 알려 주면 「의학 검수 전」 표시를 뗀 최종본을 만듭니다.

## 사람이 꼭 할 일

- **의료진 검수.** 스킬은 조심할 문장을 찾아 알려 주기만 하고 고치지 않습니다.
- **그림 확인.** 글에 없는 주장을 그림이 하고 있지 않은지 봅니다.
- **원고.** 결과물의 품질은 원고를 넘지 못합니다. 원고가 약하면 스킬이 그리기 전에 먼저 말합니다.

## 쓰다가 마음에 안 드는 곳이 있으면

스킬은 글 몇 개(`skills/weknew-article/SKILL.md`와 도구 파일)라서 쓰는 사람이 직접 고칠 수 있습니다. Claude에게 이렇게 말하면 됩니다.

```text
방금 그 문제가 다음에도 안 생기게 weknew-article 스킬을 고쳐 줘. 고친 내용은 레포에 PR로 올려 줘.
```

직접 고치기 어려우면 이 레포의 Issues에 무엇이 어땠는지 적어 주세요. 그림이나 화면을 붙이면 더 좋습니다.

## 이 스킬이 기대고 있는 오픈소스

이 스킬은 아래 프로젝트들이 있어서 만들 수 있었습니다. 만든 분들께 고맙습니다.

| 프로젝트 | 저작권 표시 | 라이선스 | 여기서 하는 일 |
|---|---|---|---|
| [Claude Drawing](https://github.com/cloveric/claude-drawing-skill) | cloveric (저장소 표기: Made by Claude with @cloveric) | MIT | **그림을 그리는 도구.** 색연필 화풍을 비롯한 모든 그림이 이 도구의 붓과 종이로 그려집니다. 이 스킬의 바탕입니다 |
| [Pretendard](https://github.com/orioncactus/pretendard) | Kil Hyung-jin (길형진) | SIL Open Font License 1.1 | 아티클, 카드뉴스, 숏폼의 글꼴 |
| [NumPy](https://numpy.org) | NumPy Developers | BSD-3-Clause (함께 묶인 부분은 0BSD, MIT, Zlib, CC0-1.0) | 그림 계산 |
| [Pillow](https://python-pillow.org) | Jeffrey 'Alex' Clark and contributors. 원작 PIL은 Secret Labs AB, Fredrik Lundh and contributors | MIT-CMU | 그림 파일 읽고 쓰기 |
| [fontTools](https://github.com/fonttools/fonttools) | Just van Rossum | MIT | 쓰는 글자만 남겨 글꼴을 작게 만들기 |
| [Brotli](https://github.com/google/brotli) | the Brotli Authors | MIT | 줄인 글꼴 압축 |
| [FFmpeg](https://ffmpeg.org) | the FFmpeg developers | LGPL 2.1 이상이 기본이고, 이 스킬이 쓰는 x264를 넣은 빌드는 GPL | 움직이는 그림과 숏폼 영상 만들기 |
| [x264](https://www.videolan.org/developers/x264.html) | x264 project | GPL 2.0 이상 | 영상 압축 (FFmpeg 안에서) |
| [PubMed E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25501/) | 미국 국립의학도서관(NLM) NCBI | 오픈소스가 아니라 공개 서비스. [NCBI 정책과 면책 고지](https://www.ncbi.nlm.nih.gov/home/about/policies/)를 따릅니다 | 논문 검색과 확인 |

Claude Drawing은 레포에 넣지 않고 설치할 때 원래 저장소에서 정해 둔 판을 받습니다. Pretendard는 원본 그대로 세 굵기를 넣었고 라이선스 전문을 함께 둡니다. 나머지는 사용자 컴퓨터에 설치된 것을 불러 쓰며 이 레포에 넣거나 다시 나누지 않습니다. 저작권 표시와 라이선스 이름은 2026년 12월에 각 프로젝트의 라이선스 파일과 꾸러미 정보에서 확인한 것이고, 판이 바뀌면 달라질 수 있습니다. 화면을 찍을 때는 Google Chrome을 씁니다(오픈소스가 아닙니다). 자세한 내용은 [`NOTICE.md`](NOTICE.md)에 있습니다.

이 프로젝트들은 각자의 라이선스를 따르며, 아래 비상업 조건은 위뉴가 만든 부분에만 적용됩니다.

## 라이선스

**누구나 내려받아 쓰고 고칠 수 있습니다. 상업적으로는 쓸 수 없습니다.**

- **해도 되는 것:** 개인 공부, 연구, 교육, 비영리 단체와 공공기관의 이용. 고쳐서 다시 나누는 것(같은 조건으로, 이 라이선스와 저작권 표시를 함께).
- **안 되는 것:** 이 스킬이나 고친 판으로 돈을 받고 납품하는 콘텐츠, 광고와 마케팅 콘텐츠, 유료 서비스나 제품을 만드는 것. 이 스킬 자체를 팔거나 유료 서비스에 넣는 것.
- **상업적으로 쓰고 싶다면:** 이 레포의 Issues에 남겨 주세요. 위뉴가 따로 허락할 수 있습니다.

적용되는 라이선스는 이렇습니다.

- 코드와 스킬 문서: PolyForm Noncommercial 1.0.0 ([`LICENSE`](LICENSE))
- 위뉴 로고, 예시 글과 그림: CC BY-NC-ND 4.0 ([`LICENSE-ASSETS.md`](LICENSE-ASSETS.md)). 위뉴 구성원이 아니라면 로고를 바꾸거나 지우고 쓰세요.
- 글꼴과 그림 도구 같은 남의 것은 각자의 라이선스를 따릅니다 ([`NOTICE.md`](NOTICE.md)).
