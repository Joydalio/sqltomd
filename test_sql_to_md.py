import datetime
import tempfile
from pathlib import Path

from sql_to_md import (
    FileResult,
    build_markdown,
    extract_tables,
    find_sql_files,
    read_sql_text,
    run,
)


def test_find_sql_files_recursive_and_sorted():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "sub").mkdir()
        (base / "b.sql").write_text("SELECT 1", encoding="utf-8")
        (base / "sub" / "a.sql").write_text("SELECT 2", encoding="utf-8")
        (base / "not_sql.txt").write_text("ignore me", encoding="utf-8")

        result = find_sql_files(base)

        assert [p.relative_to(base).as_posix() for p in result] == [
            "b.sql",
            "sub/a.sql",
        ]


def test_find_sql_files_ignores_directories_named_like_sql_files():
    # Reproduces a real case: DBeaver's workspace metadata contains a
    # directory literally named "org.jkiss.dbeaver.model.sql".
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "org.jkiss.dbeaver.model.sql").mkdir()
        (base / "real.sql").write_text("SELECT 1", encoding="utf-8")

        result = find_sql_files(base)

        assert [p.relative_to(base).as_posix() for p in result] == ["real.sql"]


def test_find_sql_files_is_case_insensitive():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "UPPER.SQL").write_text("SELECT 1", encoding="utf-8")
        (base / "mixed.Sql").write_text("SELECT 2", encoding="utf-8")

        result = find_sql_files(base)

        assert sorted(p.name for p in result) == ["UPPER.SQL", "mixed.Sql"]


def test_find_sql_files_reports_walk_errors_instead_of_raising():
    problems = []
    missing = Path(tempfile.gettempdir()) / "sql_to_md_definitely_not_here"

    result = find_sql_files(missing, on_error=problems.append)

    assert result == []
    assert len(problems) == 1


def test_read_sql_text_utf8():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "utf8.sql"
        path.write_text("SELECT '한글' FROM t", encoding="utf-8")

        assert read_sql_text(path) == "SELECT '한글' FROM t"


def test_read_sql_text_strips_utf8_bom():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "bom.sql"
        path.write_bytes(b"\xef\xbb\xbf" + "SELECT '한글' FROM t".encode("utf-8"))

        assert read_sql_text(path) == "SELECT '한글' FROM t"


def test_read_sql_text_cp949_fallback():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "cp949.sql"
        path.write_bytes("SELECT '한글' FROM t".encode("cp949"))

        assert read_sql_text(path) == "SELECT '한글' FROM t"


def test_read_sql_text_raises_when_undecodable():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "bad.sql"
        path.write_bytes(b"\xff\xfe\x00\xff\x81\x00binary garbage\xfe")

        try:
            read_sql_text(path)
        except UnicodeDecodeError:
            pass
        else:
            raise AssertionError("expected UnicodeDecodeError")


def test_extract_tables_simple_select():
    sql = "SELECT id, name FROM users"
    assert extract_tables(sql) == ["users"]


def test_extract_tables_joins_and_aliases():
    sql = """
        SELECT u.id, r.role_name
        FROM users u
        INNER JOIN user_roles r ON u.role_id = r.id
        LEFT JOIN audit_log a ON a.user_id = u.id
    """
    assert extract_tables(sql) == ["audit_log", "user_roles", "users"]


def test_extract_tables_schema_qualified_and_dedup():
    sql = """
        SELECT * FROM dbo.orders o
        JOIN dbo.orders_backup ob ON o.id = ob.id
        JOIN dbo.orders o2 ON o.parent_id = o2.id
    """
    assert extract_tables(sql) == ["dbo.orders", "dbo.orders_backup"]


def test_build_markdown_success_and_error_files():
    results = [
        FileResult(
            relpath="queries/get_users.sql",
            tables=["user_roles", "users"],
            sql_text="SELECT * FROM users JOIN user_roles",
            error=None,
        ),
        FileResult(
            relpath="broken/bad.sql",
            tables=[],
            sql_text=None,
            error="could not decode file",
        ),
    ]

    md = build_markdown("2026-07-30 14:32", results)

    assert "# SQL 요약" in md
    assert "2026-07-30 14:32" in md
    assert "총 2개 파일" in md
    assert "[queries/get_users.sql](#queries-get-users-sql)" in md
    assert '<a id="queries-get-users-sql"></a>' in md
    assert "## queries/get_users.sql" in md
    assert "**사용 테이블:** user_roles, users" in md
    assert "```sql\nSELECT * FROM users JOIN user_roles\n```" in md
    assert '<a id="broken-bad-sql"></a>' in md
    assert "## broken/bad.sql" in md
    assert "⚠️ 읽기 실패: could not decode file" in md


def test_build_markdown_no_files():
    md = build_markdown("2026-07-30 14:32", [])
    assert "SQL 파일을 찾지 못했습니다" in md


def test_run_creates_output_with_good_and_bad_files():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "good.sql").write_text("SELECT * FROM users", encoding="utf-8")
        (base / "bad.sql").write_bytes(b"\xff\xfe\x00\xff\x81\x00garbage\xfe")

        output_path, warnings = run(base)

        today = datetime.date.today().isoformat()
        assert output_path.name == f"sql_summary_{today}.md"
        assert output_path.parent == base
        content = output_path.read_text(encoding="utf-8")
        assert "## good.sql" in content
        assert "**사용 테이블:** users" in content
        assert "## bad.sql" in content
        assert "⚠️ 읽기 실패" in content
        assert len(warnings) == 1
        assert "bad.sql" in warnings[0]


def test_run_survives_directory_matching_sql_glob():
    # Reproduces a real user report: DBeaver's workspace has a *directory*
    # named "org.jkiss.dbeaver.model.sql", which used to match the *.sql
    # glob and then blow up with PermissionError when opened as a file.
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "org.jkiss.dbeaver.model.sql").mkdir()
        (base / "real.sql").write_text("SELECT * FROM users", encoding="utf-8")

        output_path, warnings = run(base)

        content = output_path.read_text(encoding="utf-8")
        assert "## real.sql" in content
        assert "**사용 테이블:** users" in content
        assert "dbeaver" not in content
        assert warnings == []


def test_run_skips_file_whose_parsing_explodes():
    import sql_to_md

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "boom.sql").write_text("SELECT 1", encoding="utf-8")
        (base / "fine.sql").write_text("SELECT * FROM users", encoding="utf-8")

        original = sql_to_md.extract_tables

        def exploding(sql_text):
            if "SELECT 1" in sql_text:
                raise RuntimeError("parser blew up")
            return original(sql_text)

        sql_to_md.extract_tables = exploding
        try:
            output_path, warnings = run(base)
        finally:
            sql_to_md.extract_tables = original

        content = output_path.read_text(encoding="utf-8")
        assert "## fine.sql" in content
        assert "**사용 테이블:** users" in content
        assert "## boom.sql" in content
        assert "parser blew up" in content
        assert len(warnings) == 1
        assert "boom.sql" in warnings[0]


def test_run_no_sql_files():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        output_path, warnings = run(base)

        content = output_path.read_text(encoding="utf-8")
        assert "SQL 파일을 찾지 못했습니다" in content
        assert warnings == []


def run_all():
    test_find_sql_files_recursive_and_sorted()
    test_find_sql_files_ignores_directories_named_like_sql_files()
    test_find_sql_files_is_case_insensitive()
    test_find_sql_files_reports_walk_errors_instead_of_raising()
    test_read_sql_text_utf8()
    test_read_sql_text_strips_utf8_bom()
    test_read_sql_text_cp949_fallback()
    test_read_sql_text_raises_when_undecodable()
    test_extract_tables_simple_select()
    test_extract_tables_joins_and_aliases()
    test_extract_tables_schema_qualified_and_dedup()
    test_build_markdown_success_and_error_files()
    test_build_markdown_no_files()
    test_run_creates_output_with_good_and_bad_files()
    test_run_survives_directory_matching_sql_glob()
    test_run_skips_file_whose_parsing_explodes()
    test_run_no_sql_files()
    print("All tests: OK")


if __name__ == "__main__":
    run_all()
