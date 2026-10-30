"""교육 본문을 순서대로 합쳐 별도 텍스트본을 만든다."""
from pathlib import Path
import re
import sys

folder = Path(__file__).resolve().parent
files = [folder / "README.md", *sorted(folder.glob("[0-9][0-9]-*.md"))]
sections = ["Titan Exchange 교육자료\n"]

for path in files:
    body = path.read_text(encoding="utf-8")
    # 텍스트 독자에게는 Mermaid 문법 대신 같은 관계를 문장으로 보여 준다.
    diagram = (
        "고객 주문 → 인증·정책 → 순번·예약 → 매칭 → 확정 기록\n"
        "확정 기록 → 조회·알림 / 복구 / 외부 체인 출금\n"
        "GC·동시성·Rust는 측정된 처리 비용을 개선하는 도구입니다."
    )
    body = re.sub(r"```mermaid\n.*?```", diagram, body, flags=re.DOTALL)
    # 링크 주소는 보존하고 Markdown 강조·제목 표시만 줄인다.
    body = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", body)
    body = re.sub(r"^#{1,6} ", "", body, flags=re.MULTILINE)
    body = body.replace("**", "")
    body = re.sub(r"^```[^\n]*$", "", body, flags=re.MULTILINE)
    sections.append("\n" + "=" * 72 + "\n" + path.name + "\n\n" + body)

expected = "\n".join(sections)
target = folder / "handbook.txt"
if "--check" in sys.argv:
    if not target.exists() or target.read_text(encoding="utf-8") != expected:
        raise SystemExit("텍스트본이 본문과 다릅니다. export_text.py를 실행하세요.")
    print("본문과 텍스트본이 일치합니다.")
else:
    target.write_text(expected, encoding="utf-8")
    print("handbook.txt를 갱신했습니다.")
