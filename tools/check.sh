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
if grep -rIlE '/Users/|/private/tmp|[A-Za-z0-9._-]+@[a-z0-9-]+\.(com|io|kr)' "$R" --exclude-dir=.git --exclude=OFL.txt --exclude=check.sh | grep -v 'noreply'; then echo '개인 경로나 전자우편이 들어 있다'; exit 1; fi
[ "$1" = quick ] && { echo 'quick 확인 끝'; exit 0; }
T=$(mktemp -d)/work; python3 "$S/setup.py" init "$T" >/dev/null; cd "$T"; export PYTHONPATH=.
python3 engine.py | tail -1
python3 example/scenes.py hero steps daily compare when after > scenes.log 2>&1 || { tail -5 scenes.log; exit 1; }
grep -c '비율\|팔' scenes.log | sed 's/^/몸 검사 줄 수: /'
python3 bundle.py | head -1
python3 example/cards.py | tail -1
python3 example/short.py | tail -1
echo "확인 끝. 결과물: $T/out (그림은 직접 열어 본다)"
