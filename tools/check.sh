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
for page, want in ((M + '<p>Last Reviewed April 2023</p>', '2023'), (M + '<p>Last Reviewed: Sept. 5, 2024</p>', '2024'), (M + '<p>최종 검토일 2024.05.03</p>', '2024'), (M + '<p>Review Date 1/10/2025</p>', '2025'), (M + '<p>전체 검토: 2025년 12월 1일 마지막 업데이트: 2026년 3월 26일</p>', '2025'),
                   (M + '<p>Page last reviewed: 3 May 2024 Next review date: 3 May 2027</p>', '2024'), ('<p>수정일자 2024-05-03</p>', '2024'), ('<p>최종수정일 2024년 5월 3일</p>', '2024'), (M, '2026'),
                   (M + '<p>Medically reviewed by Doe</p>', '출처 확인 필요'), (M + '"dateModified":"2021-01-01"', '출처 확인 필요'), ('"datePublished":"2020-01-01"', '없음')):
    got = cite_year(dates(page)); assert got.startswith(want), (page, got)
print('refs.py: 출처 연도 고르기 됨')
E
PYTHONPATH="$S/kit" python3 - <<'E'
from evidence import check
SRC = {'1': ('Sibling prevalence rates were 3.0% (23/779).', False), '2': ('손으로 옮긴 글 5%', True)}
MD = '# 제목\n\n1형 환자의 형제자매 779명 가운데 3%였어요.\n- 100명 중 97명은 아니었어요.\n함께 읽어요.\n\n※ 출처\n논문. 2026'
R = [{'line': '1형 환자의 형제자매 779명 가운데 3%였어요.', 'src': [1], 'quote': ['3.0%  (23/779)']}, {'line': '100명 중 97명은 아니었어요.', 'src': [1], 'quote': ['3.0%'], 'calc': '100-3'}, {'line': '함께 읽어요.', 'none': '주장 없음'}]
assert check(MD, R, SRC) == ([], [])
swap = lambda i, **k: check(MD, [{**r, **k} if n == i else r for n, r in enumerate(R)], SRC)
for i, k in ((0, {'quote': ['3.0% (23/780)']}), (0, {'quote': ['3.0%']}), (0, {'src': [9]}), (0, {'line': '형제자매 879명 가운데 3%였어요.'}), (1, {'calc': ''}), (1, {'quote': []})): assert swap(i, **k)[0], (i, k)
assert check(MD, R[:2], SRC)[0] and swap(1, none='x')[1] and swap(0, src=[1, 2])[1] and swap(0, human='못 열었다')[1]
print('evidence.py: 근거 대조 됨')
E
K=$(mktemp -d); { echo '<meta property="cdc:last_updated" content="May 2, 2025"><meta property="cdc:last_reviewed" content="April 17, 2026">'; printf 'A long enough paragraph copied from the page. %.0s' 1 2 3 4; } > "$K/a.txt"
printf 'A long enough paragraph copied from the page. %.0s' 1 2 3 4 > "$K/b.txt"
python3 "$S/refs.py" keep "$K" 1 https://example.org --browser "$K/a.txt" | grep -q '2026 (검토일)' && python3 "$S/refs.py" keep "$K" 2 https://example.org --browser "$K/b.txt" | grep -q '출처 확인 필요' && echo 'refs.py: 브라우저로 읽은 글 저장 됨'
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
