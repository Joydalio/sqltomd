import tempfile
from pathlib import Path

from sql_to_md import find_sql_files, read_sql_text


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


def run_all():
    test_find_sql_files_recursive_and_sorted()
    test_read_sql_text_utf8()
    test_read_sql_text_cp949_fallback()
    test_read_sql_text_raises_when_undecodable()
    print("Task 2 tests: OK")


if __name__ == "__main__":
    run_all()
