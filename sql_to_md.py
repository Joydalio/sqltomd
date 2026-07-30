from pathlib import Path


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
