from dataclasses import dataclass
from pathlib import Path

import sqlparse
from sqlparse.sql import Identifier, IdentifierList
from sqlparse.tokens import Keyword


def find_sql_files(base_dir: Path) -> list[Path]:
    files = list(base_dir.rglob("*.sql"))
    files.sort(key=lambda p: p.relative_to(base_dir).as_posix())
    return files


def read_sql_text(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8", "cp949"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError(
        "utf-8/cp949", raw, 0, len(raw), f"could not decode {path}"
    )


def _identifier_table_name(identifier: Identifier) -> str:
    parent = identifier.get_parent_name()
    real = identifier.get_real_name()
    return f"{parent}.{real}" if parent else real


def _table_names_from_token(token) -> list[str]:
    if isinstance(token, IdentifierList):
        names = []
        for identifier in token.get_identifiers():
            if isinstance(identifier, Identifier):
                names.append(_identifier_table_name(identifier))
        return names
    if isinstance(token, Identifier):
        return [_identifier_table_name(token)]
    # Bare table name with no alias, e.g. "FROM users"
    return [token.value.strip()]


def extract_tables(sql_text: str) -> list[str]:
    tables: set[str] = set()
    for statement in sqlparse.parse(sql_text):
        tokens = [t for t in statement.tokens if not t.is_whitespace]
        for i, token in enumerate(tokens):
            is_from_or_join = token.ttype is Keyword and token.value.upper() in (
                "FROM",
                "JOIN",
                "INNER JOIN",
                "LEFT JOIN",
                "RIGHT JOIN",
                "OUTER JOIN",
                "LEFT OUTER JOIN",
                "RIGHT OUTER JOIN",
                "FULL JOIN",
                "FULL OUTER JOIN",
            )
            if is_from_or_join and i + 1 < len(tokens):
                tables.update(_table_names_from_token(tokens[i + 1]))
    return sorted(tables)


@dataclass
class FileResult:
    relpath: str
    tables: list[str]
    sql_text: str | None
    error: str | None


def _anchor(relpath: str) -> str:
    return (
        relpath.lower()
        .replace("/", "-")
        .replace(".", "-")
        .replace(" ", "-")
        .replace("_", "-")
    )


def build_markdown(generated_at: str, results: list[FileResult]) -> str:
    lines = ["# SQL 요약", "", f"생성일시: {generated_at}", f"총 {len(results)}개 파일", ""]

    if not results:
        lines.append("SQL 파일을 찾지 못했습니다.")
        return "\n".join(lines)

    lines.append("## 목차")
    for r in results:
        lines.append(f"- [{r.relpath}](#{_anchor(r.relpath)})")
    lines.append("")

    for r in results:
        lines.append(f'<a id="{_anchor(r.relpath)}"></a>')
        lines.append("")
        lines.append(f"## {r.relpath}")
        lines.append("")
        if r.error:
            lines.append(f"⚠️ 읽기 실패: {r.error}")
        else:
            lines.append(f"**사용 테이블:** {', '.join(r.tables) if r.tables else '(없음)'}")
            lines.append("")
            lines.append("```sql")
            lines.append(r.sql_text)
            lines.append("```")
        lines.append("")

    return "\n".join(lines)
