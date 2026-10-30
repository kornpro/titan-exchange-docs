"""개발 환경 설명을 하나의 읽기용 텍스트로 합친다."""
from pathlib import Path
import re
import sys

folder = Path(__file__).resolve().parent
files = [folder / "README.md", *sorted(folder.glob("[0-9][0-9]-*.md")),
         folder.parent / "logstash-guide.md"]
sections = ["Titan 개발 환경 — 설치부터 IntelliJ 실행까지\n"]
for path in files:
    body = path.read_text(encoding="utf-8")
    body = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", body)
    body = re.sub(r"^#{1,6} ", "", body, flags=re.MULTILINE)
    body = body.replace("**", "")
    body = re.sub(r"^```[^\n]*$", "", body, flags=re.MULTILINE)
    sections.append("\n" + "=" * 72 + "\n" + path.name + "\n\n" + body)
expected = "\n".join(sections)
target = folder.parents[1] / "learning/local-development-environment.txt"
if "--check" in sys.argv:
    if not target.exists() or target.read_text(encoding="utf-8") != expected:
        raise SystemExit("본문과 텍스트가 다릅니다. export_text.py를 실행하세요.")
    print("개발 환경 본문과 텍스트가 일치합니다.")
else:
    target.write_text(expected, encoding="utf-8")
    print("개발 환경 교육 텍스트를 갱신했습니다.")
