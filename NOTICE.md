# NOTICE: 서드파티 고지

이 저장소에서 위뉴가 작성한 코드와 스킬 문서에는 PolyForm Noncommercial 1.0.0([`LICENSE`](LICENSE))이, 위뉴 자산에는 CC BY-NC-ND 4.0([`LICENSE-ASSETS.md`](LICENSE-ASSETS.md))이 적용됩니다.

아래 항목은 위뉴가 만든 것이 아니며 각자의 라이선스가 적용됩니다. 위뉴의 비상업 조건은 이 항목들에 적용되지 않습니다.

## 저장소에 포함된 것

### Pretendard

- 위치: `skills/weknew-article/fonts/` (Regular, SemiBold, Bold)
- 저작권: Copyright (c) 2021, Kil Hyung-jin (https://github.com/orioncactus/pretendard), with Reserved Font Name Pretendard.
- 라이선스: SIL Open Font License 1.1. 전문은 `skills/weknew-article/fonts/OFL.txt`에 있습니다.
- 저장소의 글꼴 파일은 원본 그대로입니다.
- 결과물에는 사용한 글자만 남긴 서브셋 글꼴이 들어갑니다. 서브셋은 수정본이므로 글꼴 내부 이름을 예약된 이름 Pretendard 대신 `WNSubset`으로 바꾸며, 저작권 표시는 그대로 유지합니다.

### PolyForm Noncommercial License 1.0.0

- 위치: `LICENSE` (라이선스 본문)
- 출처: https://polyformproject.org

## 설치할 때 내려받는 것

저장소에는 포함하지 않습니다.

### Claude Drawing

- 저장소: https://github.com/cloveric/claude-drawing-skill
- 저작권: Copyright (c) 2026 cloveric. 저장소에는 "Made by Claude (Opus 5.5) with @cloveric"라고 적혀 있습니다.
- 라이선스: MIT
- 이 스킬의 그림 엔진입니다. 모든 그림을 Claude Drawing으로 그립니다.
- `setup.py install`이 고정된 커밋(`6af36dc717b63d6ddafb54d2eaa120cacd99ab4d`)을 사용자 홈 폴더의 `.weknew-article`에 내려받습니다. 내려받는 파일 목록은 `skills/weknew-article/drawing-files.txt`에 있습니다. 수정하지 않고 사용합니다.

### Python 패키지

`setup.py install`이 pip로 설치합니다.

| 패키지 | 저작권 | 라이선스 | 확인한 버전 |
|---|---|---|---|
| NumPy | NumPy Developers | BSD-3-Clause. 번들된 일부 코드는 0BSD, MIT, Zlib, CC0-1.0 (패키지 메타데이터 표기: `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0`) | 2.5.3 |
| Pillow | Jeffrey 'Alex' Clark and contributors. 원작 Python Imaging Library는 Secret Labs AB, Fredrik Lundh and contributors | MIT-CMU | 12.2.0 |
| fontTools | Just van Rossum | MIT | 4.69.1 |
| Brotli | the Brotli Authors | MIT | 1.2.1 |

## 사용자 컴퓨터에 설치된 것을 호출하는 것

저장소에 포함하거나 재배포하지 않습니다.

### FFmpeg, x264

- FFmpeg: the FFmpeg developers, https://ffmpeg.org. 기본 라이선스는 LGPL 2.1 이상이며, GPL 구성 요소를 포함해 빌드하면 GPL이 적용됩니다.
- x264: x264 project, GPL 2.0 이상.
- 이 스킬은 영상 인코딩에 x264를 쓰므로 x264가 포함된 GPL 빌드의 FFmpeg가 필요합니다. 확인한 빌드는 Homebrew ffmpeg 8.1.1(GPL 3.0 이상)입니다.
- 별도 프로세스로 실행합니다.

### Google Chrome

- 화면 캡처에 사용합니다. 오픈소스가 아닙니다.

### PubMed E-utilities

- 미국 국립의학도서관(NLM) NCBI가 제공하는 공개 API입니다. 오픈소스 소프트웨어가 아니며 [NCBI 정책과 면책 고지](https://www.ncbi.nlm.nih.gov/home/about/policies/)를 따릅니다.
- `refs.py`가 논문 검색과 서지 확인에 사용합니다. 논문 정보의 출처는 NLM입니다.
- 검색어와 도구 이름(`article-skill`)만 전송합니다. 사용자의 이메일 주소는 전송하지 않습니다.
- NCBI 지침에 따라 초당 3회 이하로 요청합니다. 한 번에 100회가 넘는 대량 요청에는 사용하지 마세요.
- NLM은 PubMed 초록의 저작권을 주장하지 않지만, 학술지나 저자가 저작권을 가질 수 있습니다. 그래서 이 스킬은 초록을 확인 목적으로만 짧게 인용하고, 결과물에는 초록 문장을 그대로 싣지 않습니다.

### Crossref REST API

- Crossref가 제공하는 공개 API입니다. `refs.py link`가 DOI의 서지 확인에 사용합니다.
- DOI만 전송합니다. 기관 자료의 웹 주소는 그 사이트에 직접 접속해 열리는지 확인합니다.

## 결과물의 그림

그림과 영상은 이미지 생성 모델이 아니라 코드로 그립니다. 결과물에는 AI 활용 안내 문구가 들어갑니다.

누락되었거나 잘못된 내용이 있으면 [Issues](https://github.com/weknews/weknew-article-skill/issues)에 알려 주세요. 바로 고치겠습니다.
