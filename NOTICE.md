# NOTICE: 이 스킬이 쓰는 남의 것

이 레포에서 위뉴가 만든 코드와 스킬 문서는 PolyForm Noncommercial 1.0.0([`LICENSE`](LICENSE)), 위뉴 자산은 CC BY-NC-ND 4.0([`LICENSE-ASSETS.md`](LICENSE-ASSETS.md))이다. 아래는 위뉴가 만든 것이 아니며 각자의 라이선스를 따른다. 위뉴의 비상업 조건은 이것들에 적용되지 않는다.

## 레포에 들어 있는 것

- **Pretendard** Regular, SemiBold, Bold (`skills/weknew-article/fonts/`). Copyright (c) 2021, Kil Hyung-jin (길형진, https://github.com/orioncactus/pretendard), with Reserved Font Name Pretendard. SIL Open Font License 1.1, 전문은 `skills/weknew-article/fonts/OFL.txt`. 레포의 파일은 원본 그대로다. 결과물에는 쓰인 글자만 추린 글꼴이 들어가는데, 추린 글꼴은 고친 판이므로 글꼴 안의 이름을 예약된 이름 Pretendard 대신 `WNSubset`으로 바꿔 넣는다(저작권 표시는 그대로 둔다).
- **PolyForm Noncommercial License 1.0.0**의 본문 (`LICENSE`). https://polyformproject.org

## 설치할 때 받는 것 (레포에 넣지 않는다)

- **Claude Drawing**, 저작권 cloveric (저장소 표기: "Made by Claude (Opus 5.5) with @cloveric"), https://github.com/cloveric/claude-drawing-skill, MIT. 그림을 그리는 도구이고 이 스킬의 바탕이다. `setup.py install`이 정해 둔 판(`6af36dc717b63d6ddafb54d2eaa120cacd99ab4d`)을 사용자 홈 폴더의 `.weknew-article`에 받는다. 받는 파일 목록은 `skills/weknew-article/drawing-files.txt`. 고치지 않고 쓴다.
- **NumPy**, 저작권 NumPy Developers. BSD-3-Clause. 꾸러미에 함께 묶인 부분은 0BSD, MIT, Zlib, CC0-1.0 (꾸러미 정보의 표기: `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0`).
- **Pillow**, 저작권 Jeffrey 'Alex' Clark and contributors. 원작 Python Imaging Library는 Secret Labs AB, Fredrik Lundh and contributors. MIT-CMU.
- **fontTools**, 저작권 Just van Rossum. MIT.
- **Brotli**, 저작권 the Brotli Authors. MIT.

위 넷은 `setup.py install`이 pip로 설치한다. 확인한 판: numpy 2.5.3, pillow 12.2.0, fonttools 4.69.1, brotli 1.2.1.

## 사용자 컴퓨터에 있는 것을 쓰는 것

- **FFmpeg**, 저작권 the FFmpeg developers, https://ffmpeg.org. LGPL 2.1 이상이 기본이고 GPL 부품을 넣은 빌드는 GPL이다. 이 스킬은 영상 압축에 **x264**(x264 project, GPL 2.0 이상)를 쓰므로 x264가 들어간 GPL 빌드가 필요하다(확인한 빌드: Homebrew ffmpeg 8.1.1, GPL 3.0 이상). 따로 실행되는 프로그램으로 불러 쓰며, 이 레포에 넣거나 다시 나누지 않는다.
- **Google Chrome**. 화면을 찍는 데 쓴다. 오픈소스가 아니다.
- **PubMed E-utilities** (미국 국립의학도서관 NCBI). 오픈소스가 아니라 공개 서비스이고 NCBI의 정책과 면책 고지(https://www.ncbi.nlm.nih.gov/home/about/policies/)를 따른다. 논문 정보는 미국 국립의학도서관(NLM)이 제공한 것이다. NLM은 PubMed 초록의 저작권을 주장하지 않지만 학술지나 저자에게 저작권이 있을 수 있으므로, 이 스킬은 초록을 확인용으로 짧게만 인용하고 결과물에 초록 문장을 싣지 않는다. `refs.py`가 논문 검색과 확인에 쓴다. 검색어와 도구 이름(`article-skill`)만 보내고 사용자의 전자우편은 보내지 않는다. 1초에 3번 이하로 부른다(NCBI 지침). 한 번에 100번 넘게 부르는 일에는 쓰지 않는다.

## 그림에 관하여

그림과 영상은 생성 이미지가 아니라 코드로 그린 것이다. 결과물에는 AI 활용 안내 문구가 들어간다.

빠진 것이나 틀린 것이 있으면 Issues로 알려 주면 바로 고친다.
