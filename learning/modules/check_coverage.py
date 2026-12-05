"""실제 소스와 안내서의 패키지/파일 범위를 비교합니다. 설명의 품질을 자동 보증하지 않습니다."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--source', required=True, type=Path, help='titan-exchange 소스 저장소 경로')
args = parser.parse_args()
source = args.source.resolve()
folder = Path(__file__).resolve().parent
items = json.loads((folder / 'coverage.json').read_text(encoding='utf-8'))
java = source / 'src/main/java/com/titanexchange'
if not java.is_dir():
    raise SystemExit('소스 저장소의 Java 경로를 찾지 못했습니다.')
java_roots = [java] + sorted((source / 'modules').glob('foundation-*/src/main/java/com/titanexchange'))
packages = {path.name for root in java_roots for path in root.iterdir()
            if path.is_dir() and any(path.rglob('*.java'))}
covered = {item['package'] for item in items if item['package']}
errors = []
if packages != covered:
    errors.append(f'패키지 범위 불일치: 소스만={sorted(packages-covered)}, 문서만={sorted(covered-packages)}')
required = ['어떤 일을 하나요?', '용어를 쉽게 풀면', '실제 처리 순서', '주요 클래스는',
            '공통 처리와 업무별 처리', '고장 나거나 중복 요청', '어디를 고치고', '검증 범위']
for item in items:
    document = folder / (item['module'] + '.md')
    body = document.read_text(encoding='utf-8')
    for heading in required:
        if heading not in body:
            errors.append(f'{document.name}: 필수 설명 누락: {heading}')
    for name in set(item['sources'] + item['roles']):
        if not (source / name).is_file():
            errors.append(f'{document.name}: 소스 없음: {name}')
        if name not in body:
            errors.append(f'{document.name}: 소스 링크 누락: {name}')
    package = item['package']
    if package:
        actual = {p.relative_to(source).as_posix() for root in java_roots
                  for p in (root / package).rglob('*.java')
                  if p.name != 'package-info.java'}
        listed = set(item['sources'])
        if actual != listed:
            errors.append(f'{package}: 파일 목록 불일치: 추가={sorted(actual-listed)}, 삭제={sorted(listed-actual)}')
        infos = [root / package / 'package-info.java' for root in java_roots]
        if not any(info.exists() and ('learning/modules/' + package + '.md') in info.read_text(encoding='utf-8') for info in infos):
            errors.append(f'{package}: 코드 패키지 설명/문서 링크 없음')
# 독립 Gradle 라이브러리도 새 클래스가 설명 목록에서 빠지지 않게 확인합니다.
library_item = next((item for item in items if item['module'] == 'analytics-libraries'), None)
if library_item:
    actual = {p.relative_to(source).as_posix() for p in (source / 'modules').rglob('*.java')
              if '/src/main/java/' in p.as_posix() and p.name != 'package-info.java'}
    listed = {name for item in items for name in item['sources'] if name.startswith('modules/')}
    if actual != listed:
        errors.append(f'독립 라이브러리 범위 불일치: 추가={sorted(actual-listed)}, 삭제={sorted(listed-actual)}')
# Rust crate도 새 소스가 교육자료에서 빠지지 않게 확인합니다.
rust_item = next((item for item in items if item['module'] == 'rust-analytics'), None)
if rust_item:
    actual = {p.relative_to(source).as_posix()
              for p in (source / 'applications/rust-analytics/crates').rglob('*.rs')}
    listed = set(rust_item['sources'])
    if actual != listed:
        errors.append(f'Rust 소스 범위 불일치: 추가={sorted(actual-listed)}, 삭제={sorted(listed-actual)}')
# Starter Kit은 Titan 제품과 별도로 복사할 수 있는 Gradle 프로젝트입니다.
starter_item = next((item for item in items if item['module'] == 'starter-kit'), None)
if starter_item:
    java_roots = sorted((source / 'starter-kit/backend-spring').glob('*/src/main/java'))
    actual = {p.relative_to(source).as_posix() for root in java_roots for p in root.rglob('*.java')
              if p.name != 'package-info.java'}
    listed = set(starter_item['sources'])
    if actual != listed:
        errors.append(f'Starter Kit 범위 불일치: 추가={sorted(actual-listed)}, 삭제={sorted(listed-actual)}')
    for directory in {p.parent for root in java_roots for p in root.rglob('*.java')}:
        info = directory / 'package-info.java'
        if not info.exists() or 'learning/modules/starter-kit.md' not in info.read_text(encoding='utf-8'):
            errors.append(f'{directory}: Starter Kit 패키지 설명/문서 링크 없음')
root_files = {p.name for p in java.glob('*.java')}
if root_files != {'TitanExchangeApplication.java'}:
    errors.append(f'루트 진입점 설명 확인 필요: {sorted(root_files)}')
if errors:
    raise SystemExit('\n'.join(errors))
print(f'{len(items)}개 모듈 안내, {len(covered)}개 제품 패키지와 소스 파일 목록/링크 확인 완료.')
