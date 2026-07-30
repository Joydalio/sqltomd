import tempfile
from pathlib import Path

from sql_to_md import extract_tables, find_sql_files, read_sql_text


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


def test_read_sql_text_utf8():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "utf8.sql"
        path.write_text("SELECT '한글' FROM t", encoding="utf-8")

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


def run_all():
    test_find_sql_files_recursive_and_sorted()
    test_read_sql_text_utf8()
    test_read_sql_text_cp949_fallback()
    test_read_sql_text_raises_when_undecodable()
    test_extract_tables_simple_select()
    test_extract_tables_joins_and_aliases()
    test_extract_tables_schema_qualified_and_dedup()
    print("Task 2-3 tests: OK")


if __name__ == "__main__":
    run_all()
