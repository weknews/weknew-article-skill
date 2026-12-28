#!/bin/sh
# 올리기 전 확인. 새 작업 폴더에서 예시를 처음부터 다시 만들고, 흔적을 검색한다. 7분쯤 걸린다.
#   sh tools/check.sh          전부
#   sh tools/check.sh quick    그림을 다시 만들지 않고 도구와 흔적만(10초)
set -e
R=$(cd "$(dirname "$0")/.." && pwd); S=$R/skills/weknew-article
python3 "$S/setup.py" check
python3 -c "import json;a=json.load(open('$R/.claude-plugin/plugin.json'))['version'];b=json.load(open('$R/.claude-plugin/marketplace.json'))['plugins'][0]['version'];assert a==b,(a,b);print('버전',a)"
python3 "$S/refs.py" cite 30513777 >/dev/null && echo 'refs.py: PubMed 조회 됨'
if python3 "$S/refs.py" cite 99999999999 >/dev/null 2>&1; then echo '없는 논문 번호가 통과했다'; exit 1; fi
PYTHONPATH="$S" python3 - <<'E'
from refs import cite_year, dates
M = '"dateModified":"2026-04-08"'
for page, want in ((M + '<p>Last Reviewed April 2023</p>', '2023'), (M + '<p>Last Reviewed: Sept. 5, 2024</p>', '2024'), (M + '<p>최종 검토일 2024.05.03</p>', '2024'), (M + '<p>Review Date 1/10/2025</p>', '2025'),
                   (M + '<p>Page last reviewed: 3 May 2024 Next review date: 3 May 2027</p>', '2024'), ('<p>수정일자 2024-05-03</p>', '2024'), ('<p>최종수정일 2024년 5월 3일</p>', '2024'), (M, '2026'),
                   (M + '<p>Medically reviewed by Doe</p>', '출처 확인 필요'), (M + '"dateModified":"2021-01-01"', '출처 확인 필요'), ('"datePublished":"2020-01-01"', '없음')):
    got = cite_year(dates(page)); assert got.startswith(want), (page, got)
print('refs.py: 출처 연도 고르기 됨')
E
if grep -rIlE '/Users/|/private/tmp|[A-Za-z0-9._-]+@[a-z0-9-]+\.(com|io|kr)' "$R" --exclude-dir=.git --exclude=OFL.txt --exclude=check.sh | grep -v 'noreply'; then echo '개인 경로나 전자우편이 들어 있다'; exit 1; fi
[ "$1" = quick ] && { echo 'quick 확인 끝'; exit 0; }
T=$(mktemp -d)/work; python3 "$S/setup.py" init "$T" >/dev/null; cd "$T"; export PYTHONPATH=.
python3 engine.py | tail -1
python3 example/scenes.py hero steps daily compare when after > scenes.log 2>&1 || { tail -5 scenes.log; exit 1; }
grep -c '비율\|팔' scenes.log | sed 's/^/몸 검사 줄 수: /'
python3 bundle.py | head -1
if python3 bundle.py --reviewed '확인' >/dev/null 2>&1; then echo '확인 안 된 출처가 있는데 검수 표시가 떨어졌다'; exit 1; fi
python3 example/cards.py | tail -1
python3 example/short.py | tail -1
echo "확인 끝. 결과물: $T/out (그림은 직접 열어 본다)"
