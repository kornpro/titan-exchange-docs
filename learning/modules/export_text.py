"""모듈 안내를 순서대로 한 파일로 모읍니다. --check는 쓰지 않고 일치만 검사합니다."""
from pathlib import Path
import json
import re
import sys

folder = Path(__file__).resolve().parent
modules = json.loads((folder / 'coverage.json').read_text(encoding='utf-8'))
files = [folder / 'README.md'] + [folder / (item['module'] + '.md') for item in modules]
parts = ['Titan Exchange — 업무 흐름으로 읽는 전체 모듈 설명\n']
for path in files:
    body = path.read_text(encoding='utf-8')
    body = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1 (\2)', body)
    body = re.sub(r'^#{1,6} ', '', body, flags=re.MULTILINE)
    body = re.sub(r'^```[^\n]*$', '', body, flags=re.MULTILINE)
    parts.append('\n' + '=' * 72 + '\n' + path.name + '\n\n' + body.replace('**', ''))
expected = '\n'.join(parts)
target = folder.parent / 'module-guide.txt'
if '--check' in sys.argv:
    if not target.exists() or target.read_text(encoding='utf-8') != expected:
        raise SystemExit('모듈 본문과 텍스트가 다릅니다. export_text.py를 실행하세요.')
    print('모듈 설명 본문과 교육 텍스트가 일치합니다.')
else:
    target.write_text(expected, encoding='utf-8')
    print('module-guide.txt를 갱신했습니다.')
