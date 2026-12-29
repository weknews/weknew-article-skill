<div align="center">

# 위뉴 그림 글

**건강 글 원고를 그림이 있는 아티클, 카드뉴스, 숏폼으로 만들어 주는 Claude 스킬**

그림은 생성 이미지가 아니라 코드로 그립니다 · Claude Code 플러그인

</div>

---

<table><tr>
<td width="46%"><img src="docs/sample-pencil.jpg" alt="세면대 앞에서 손을 씻는 사람과 여섯 단계 손 그림이 들어간 아티클 화면" /></td>
<td valign="top">

### 무엇을 만드나요

원고를 읽고 그 글에 맞는 인물과 장면을 새로 그립니다. 그림과 애니메이션은 전부 코드로 그리고, 이미지 생성 모델은 쓰지 않습니다.

- **아티클**: 휴대폰에서 읽는 HTML 파일 하나. 움직이는 그림과 손으로 조작하는 그림이 들어갑니다
- **카드뉴스**: 1080×1350 이미지 여러 장
- **숏폼**: 1080×1920 세로 영상
- 원고의 문장은 한 글자도 바꾸지 않습니다
- 검수를 마치기 전까지 결과물에 「의학 검수 전」 표시가 붙습니다

</td>
</tr></table>

<img src="docs/sample-cards.jpg" alt="같은 원고와 같은 그림으로 만든 카드뉴스 네 장" />

> **콘텐츠 제작 도구이며 의학적 조언을 하지 않습니다.** 결과물은 공개하기 전에 반드시 의료 전문가의 검수를 받으세요. 이 저장소의 예시도 검수를 받지 않은 시안입니다.

## 어디서 쓰나요

개발자가 아니어도 쓸 수 있습니다. **Claude 데스크톱 앱의 Code 탭**이 가장 쉽고, 터미널의 Claude Code에서도 똑같이 동작합니다.

1. [Claude 데스크톱 앱](https://claude.ai/download)을 설치하고 로그인합니다.
2. 왼쪽 위에서 **Code** 탭을 고릅니다. 작업 폴더를 물으면 문서 폴더처럼 편한 곳을 고르세요.
3. 아래 「빠른 설치」의 프롬프트를 그대로 붙여 넣습니다.

## 빠른 설치

```text
weknews/weknew-article-skill 스킬을 설치해 줘. 명령을 실행하기 전에는 무엇을 왜 하는지 나에게 짧게 말해 줘.
1. `claude plugin marketplace add weknews/weknew-article-skill` 와 `claude plugin install weknew-article@weknew-article-skill` 를 실행해 줘.
2. 설치된 스킬 폴더의 setup.py 를 `check` 로 돌려 준비 상태를 보여 줘(Windows는 python3 대신 py). 없는 것이 있으면 무엇을 설치하는지 말하고 허락받은 뒤 `install` 을 돌려 줘. 파이썬이나 ffmpeg가 없으면 내 OS에 맞는 설치 방법을 알려 줘.
3. 다 되면 세션을 다시 열어야 스킬이 보인다고 알려 주고, 사용법을 세 줄로 알려 줘.
```

명령어로 직접 설치하려면 Claude Code에 아래 두 줄을 입력합니다.

```
/plugin marketplace add weknews/weknew-article-skill
/plugin install weknew-article@weknew-article-skill
```

설치한 뒤 세션을 새로 열어야 스킬이 나타납니다.

**요구 사항**: Python 3.10 이상, ffmpeg(애니메이션과 숏폼), Google Chrome(카드뉴스와 화면 캡처). 그림 도구 [Claude Drawing](https://github.com/cloveric/claude-drawing-skill)(MIT, 약 7MB)과 Python 패키지 네 개는 처음 실행할 때 동의를 받고 설치합니다.

## 업데이트

0.7.0부터는 스킬을 실행할 때마다 새 버전이 있는지 확인하고, 있으면 업데이트할지 묻습니다. 확인할 때는 이 저장소의 버전 파일을 읽기만 하며 아무것도 전송하지 않습니다.

**0.7.0보다 먼저 설치했다면 한 번은 직접 업데이트해야 합니다.** Claude에게 이렇게 요청하세요.

```text
weknew-article 스킬을 최신 버전으로 업데이트해 줘.
`claude plugin marketplace update weknew-article-skill` 다음에 `claude plugin update weknew-article@weknew-article-skill` 을 실행하면 돼.
```

명령어로 직접 하려면 터미널에서 아래 두 줄을 실행합니다.

```
claude plugin marketplace update weknew-article-skill
claude plugin update weknew-article@weknew-article-skill
```

업데이트한 뒤 세션을 새로 열어야 적용됩니다. 지금 버전은 Claude에게 「weknew-article 스킬 버전 알려 줘」라고 물으면 확인할 수 있습니다.


## 사용법

원고 파일을 첨부하고 이렇게 요청합니다.

```text
/weknew-article 이 원고로 만들어 줘
```

시작할 때 세 가지를 묻습니다.

| 질문 | 선택지 |
|---|---|
| 형태 | 아티클, 카드뉴스, 숏폼 (여럿 가능) |
| 화풍 | 색연필 스케치(기본), 글에 어울리는 다른 화풍 두 가지, 맡기기 |
| 방식 | 완성본(20분~1시간), 프로토타입(약 10분, 방향만 확인) |

원고 없이 주제만 줘도 됩니다. 이때는 PubMed에서 근거 논문을 직접 찾아 읽고, 글로 쓸 만한 주제인지 먼저 판단합니다. 쓸 만하면 원고 초안을 보여 주고 확인을 받은 뒤 그림을 그립니다. 근거가 부족하면 쓰지 않고 이유를 알려 줍니다. 참고 자료의 논문 번호, DOI, 웹 주소는 실제로 조회해서 확인한 것만 싣습니다.

```text
/weknew-article 「술을 마신 날 밤에는 심박수가 얼마나 달라질까」 주제로 만들어 줘
```

### 여러 편 한꺼번에 만들기

원고를 여러 편 주면 편마다 담당 에이전트가 하나씩 맡아 동시에 만듭니다. 물어볼 것은 모아서 한 번에 묻습니다.

```text
/weknew-article 이 원고 네 편을 아티클로 만들어 줘
```

사용량은 만드는 편수만큼 듭니다. 한 묶음이 끝나면 다음 묶음은 새 대화에서 시작하는 것이 좋습니다.

### 근거 확인

완성본은 그림을 그리기 전에 원고의 문장을 출처 원문과 한 번 대조합니다. 근거와 다른 문장이 있으면 고칠 문구를 보여 주고, 확인받은 것만 바꿉니다. 자동 접속을 막는 출처(예: 미국 CDC)는 데스크톱 앱에 들어 있는 브라우저나 크롬 확장 프로그램 Claude in Chrome으로 읽습니다. 설정이 필요하면 Claude가 안내합니다. 그래도 열지 못한 출처는 사람이 확인할 목록으로 알려 줍니다. 이 확인은 의학 검수를 대신하지 않습니다.

### 수정하기

결과를 보고 고칠 곳을 말하면 그 부분만 다시 만듭니다.

```text
두 번째 그림의 사람을 더 크게, 얼굴이 잘 보이게 해 줘
```

**문구는 브라우저에서 직접 고칠 수 있습니다.** 아티클을 브라우저로 열고 맨 위의 「문구 고치기」를 누른 다음 글을 고칩니다. 「바뀐 곳 복사」를 눌러 Claude에 붙여 넣으면 카드뉴스와 숏폼에도 함께 반영됩니다.

### 검수를 마쳤다면

검수자와 검수 날짜를 알려 주면 「의학 검수 전」 표시를 뺀 최종본을 만듭니다.

## 사람이 해야 하는 일

- **의학 검수.** 스킬은 근거와 다르거나 주의가 필요한 문장을 짚어 줍니다. 받은 원고를 마음대로 고치지는 않습니다.
- **그림 확인.** 원고에 없는 내용을 그림이 말하고 있지 않은지 확인하세요.
- **원고.** 결과물은 원고보다 좋아질 수 없습니다. 원고에 문제가 있으면 그리기 전에 먼저 알려 줍니다.

## 기여하기

쓰다가 불편한 점이 있으면 직접 고쳐서 보내 주세요. 스킬은 설명서 한 개(`skills/weknew-article/SKILL.md`)와 작은 스크립트 몇 개가 전부라서, Claude에게 이렇게 요청하면 됩니다.

```text
방금 그 문제가 다시 생기지 않게 weknew-article 스킬을 고치고, 저장소에 PR을 올려 줘.
```

저장소를 내려받아 직접 작업한다면 [`CLAUDE.md`](CLAUDE.md)에 지금 상태와 작업 순서, 올리기 전 확인 방법이 있습니다.

직접 고치기 어렵다면 [Issues](https://github.com/weknews/weknew-article-skill/issues)에 남겨 주세요. 결과물 캡처를 함께 올려 주시면 큰 도움이 됩니다.

## 감사의 말

이 스킬은 아래 오픈소스 프로젝트 덕분에 만들 수 있었습니다. 만들고 관리해 주시는 분들께 감사드립니다.

| 프로젝트 | 저작권자 | 라이선스 | 용도 |
|---|---|---|---|
| [Claude Drawing](https://github.com/cloveric/claude-drawing-skill) | cloveric (저장소 표기: Made by Claude with @cloveric) | MIT | **그림 엔진.** 이 스킬의 모든 그림은 Claude Drawing으로 그립니다 |
| [Pretendard](https://github.com/orioncactus/pretendard) | Kil Hyung-jin (길형진) | SIL Open Font License 1.1 | 결과물의 글꼴 |
| [NumPy](https://numpy.org) | NumPy Developers | BSD-3-Clause (번들된 일부 코드는 0BSD, MIT, Zlib, CC0-1.0) | 이미지 연산 |
| [Pillow](https://python-pillow.org) | Jeffrey 'Alex' Clark and contributors. 원작 PIL은 Secret Labs AB, Fredrik Lundh and contributors | MIT-CMU | 이미지 입출력 |
| [fontTools](https://github.com/fonttools/fonttools) | Just van Rossum | MIT | 글꼴 서브셋 |
| [Brotli](https://github.com/google/brotli) | the Brotli Authors | MIT | 서브셋 글꼴 압축(WOFF2) |
| [FFmpeg](https://ffmpeg.org) | the FFmpeg developers | 기본은 LGPL 2.1 이상. 이 스킬에 필요한 x264 포함 빌드는 GPL | 영상 인코딩 |
| [x264](https://www.videolan.org/developers/x264.html) | x264 project | GPL 2.0 이상 | H.264 인코더 (FFmpeg가 호출) |
| [PubMed E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25501/) | 미국 국립의학도서관(NLM) NCBI | 오픈소스가 아닌 공개 API. [NCBI 정책](https://www.ncbi.nlm.nih.gov/home/about/policies/)을 따릅니다 | 논문 검색과 서지 확인 |
| [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) | Crossref | 오픈소스가 아닌 공개 API | DOI의 서지 확인 |

- Claude Drawing은 저장소에 포함하지 않습니다. 설치할 때 원본 저장소에서 고정된 커밋을 내려받습니다.
- Pretendard는 원본 파일 그대로 세 가지 굵기를 포함하며, 라이선스 전문을 함께 둡니다.
- 나머지는 사용자 컴퓨터에 설치된 것을 호출해서 쓰고, 이 저장소에 포함하거나 재배포하지 않습니다.
- 화면 캡처에는 Google Chrome을 씁니다. Chrome은 오픈소스가 아닙니다.

저작권자와 라이선스는 2026년 12월에 각 프로젝트의 라이선스 파일과 패키지 메타데이터에서 확인했습니다. 버전에 따라 달라질 수 있으며, 틀린 곳을 발견하면 알려 주세요. 자세한 내용은 [`NOTICE.md`](NOTICE.md)에 있습니다.

위 프로젝트에는 각자의 라이선스가 적용됩니다. 아래의 비상업 조건은 위뉴가 작성한 부분에만 해당합니다.

## 라이선스

**누구나 내려받아 쓰고 고칠 수 있지만, 상업적 이용은 허용하지 않습니다.**

- **허용:** 개인 학습, 연구, 교육, 비영리 단체와 공공기관의 사용. 수정본 재배포(같은 라이선스와 저작권 고지를 유지하는 조건).
- **금지:** 이 스킬이나 수정본으로 유료 납품물, 광고·마케팅 콘텐츠, 유료 서비스나 제품을 만드는 일. 스킬 자체를 판매하거나 유료 서비스에 포함하는 일.

| 대상 | 라이선스 |
|---|---|
| 코드와 스킬 문서 | PolyForm Noncommercial 1.0.0 ([`LICENSE`](LICENSE)) |
| 위뉴 로고, 예시 글과 그림 | CC BY-NC-ND 4.0 ([`LICENSE-ASSETS.md`](LICENSE-ASSETS.md)) |
| 글꼴과 그림 엔진 등 서드파티 | 각자의 라이선스 ([`NOTICE.md`](NOTICE.md)) |

위뉴 로고는 위뉴의 상표입니다. 위뉴 구성원이 아니라면 로고를 본인 것으로 바꾸거나 빼고 사용하세요.
