# sqltomd

폴더 안의 모든 `.sql` 파일(하위 폴더 포함)을 찾아서, 각 파일이 사용하는 테이블 목록과 원본 SQL을 정리한 md 문서 1개로 합쳐주는 도구입니다.

## 사용법

1. `sql_to_md.py` 파일 하나만 정리하고 싶은 SQL 폴더에 복사합니다.
2. 그 파일을 더블클릭해서 실행합니다.
3. 같은 폴더에 `sql_summary_YYYY-MM-DD.md` 파일이 생성됩니다.

Python만 설치되어 있으면 됩니다 (`pip install` 불필요 — SQL 파싱에 쓰는 [sqlparse](https://github.com/andialbrecht/sqlparse)가 스크립트 안에 통째로 들어있습니다).

## 출력 예시

```markdown
# SQL 요약

생성일시: 2026-07-30 15:56
총 1개 파일

## 목차
- [sub/query.sql](#sub-query-sql)

## sub/query.sql

**사용 테이블:** orders, users

​```sql
SELECT u.id FROM users u JOIN orders o ON u.id = o.user_id
​```
```

## 참고

- 파일 인코딩은 UTF-8(BOM 포함/미포함) → CP949 순으로 자동 감지합니다.
- 읽기에 실패한 파일이 있어도 나머지 파일 처리는 계속되며, 해당 파일 섹션에 경고로 표시됩니다.
- 테스트: `python test_sql_to_md.py` (별도 설치 없이 바로 실행 가능한 assert 기반 테스트)
- 설계 배경과 구현 계획은 [docs/superpowers](docs/superpowers)에 있습니다.
