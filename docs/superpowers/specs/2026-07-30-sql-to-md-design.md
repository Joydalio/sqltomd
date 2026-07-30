# SQL to Markdown 변환기 설계

## 개요

현재 폴더(및 하위 폴더)의 모든 `.sql` 파일을 찾아, AI가 읽기 쉬운 하나의 Markdown 문서로 합쳐주는 더블클릭 실행형 Python 앱.

## 목적 / 성공 기준

- 더블클릭 한 번으로 실행 (Python이 `.py`에 연결되어 있으면 됨, 별도 설치/설정 불필요)
- 실행 위치 기준 하위 폴더 포함 모든 `.sql` 파일을 자동 탐색
- 파일별로 "사용 테이블 목록 + 원본 SQL"을 정리한 Markdown 1개 파일 생성
- 결과 파일명에 오늘 날짜 포함, 스크립트와 같은 폴더에 저장
- 인터넷 연결이나 `pip install` 없이 오프라인에서 동작

## 파일 구성

- `sql_to_md.py` — 메인 스크립트 (더블클릭 실행 대상)
- `sqlparse/` — vendoring된 [sqlparse](https://github.com/andialbrecht/sqlparse) 라이브러리 소스. 스크립트와 같은 폴더에 두어 `import sqlparse`가 pip 설치 없이 로컬 파일을 찾게 함
- `test_sql_to_md.py` — assert 기반 자체 테스트 스크립트

## 동작 흐름

1. `BASE_DIR = Path(__file__).resolve().parent` 를 기준 폴더로 설정
2. `BASE_DIR.rglob("*.sql")` 로 하위 폴더 포함 모든 `.sql` 파일 탐색, 상대경로 기준 정렬
3. 파일이 하나도 없으면 "SQL 파일을 찾지 못했습니다"라고 적은 md만 생성하고 종료
4. 각 파일에 대해:
   a. 바이트로 읽어서 UTF-8로 디코드 시도, 실패 시 CP949(한글 Windows 기본 인코딩)로 재시도, 둘 다 실패하면 해당 파일은 스킵하고 경고 기록
   b. `sqlparse.parse()`로 파싱
   c. 토큰을 순회하며 `FROM` / `JOIN`(`INNER JOIN`, `LEFT JOIN` 등 포함) 키워드 뒤에 오는 식별자(Identifier/IdentifierList)에서 테이블명을 수집, 별칭(alias) 제외한 실제 이름만 추출, 중복 제거 후 정렬
   d. 아래 형식으로 섹션 생성:
      ```markdown
      ## relative/path/file.sql

      **사용 테이블:** table_a, table_b

      ```sql
      (원본 SQL 원문 그대로)
      ```
      ```
5. 문서 최상단에 제목, 생성 일시, 전체 파일 개수, 파일 목차(목차 항목 클릭 시 해당 섹션으로 이동하는 앵커 링크)를 작성
6. 목차 다음에 각 파일 섹션을 순서대로 이어붙임
7. `sql_summary_YYYY-MM-DD.md` 파일명으로 `BASE_DIR`에 UTF-8로 저장 (같은 날 재실행 시 덮어씀)
8. 콘솔에 처리된 파일 수, 출력 파일 경로, 경고(읽기 실패 파일 등)를 출력
9. `input("완료. 아무 키나 눌러 종료...")` 로 대기하여, 더블클릭 실행 시 콘솔 창이 결과를 보기도 전에 닫히지 않게 함

## 에러 처리

- 개별 파일의 읽기 실패(인코딩 문제 등) 또는 파싱 실패는 전체 실행을 중단시키지 않음 — 해당 파일 섹션에 `⚠️ 읽기 실패: <사유>` 로 기록하고 계속 진행
- 스크립트 최상위에서 예상 못한 예외를 잡아 오류 메시지를 출력하고 대기 후 종료 (창이 바로 사라지지 않게)

## 출력 예시

```markdown
# SQL 요약

생성일시: 2026-07-30 14:32
총 3개 파일

## 목차
- [queries/get_users.sql](#queries-get-users-sql)
- [reports/monthly_sales.sql](#reports-monthly-sales-sql)
- [proc/update_status.sql](#proc-update-status-sql)

## queries/get_users.sql

**사용 테이블:** users, user_roles

​```sql
SELECT u.id, u.name, r.role_name
FROM users u
JOIN user_roles r ON u.role_id = r.id
​```

...
```

## 테스트

`test_sql_to_md.py`에서 임시 디렉터리에 샘플 `.sql` 파일 몇 개(단순 SELECT, JOIN 여러 개, 파싱 실패 케이스 등)를 만들어:
- 테이블 추출 함수가 기대한 테이블명 집합을 반환하는지
- md 생성 함수가 각 파일 섹션과 목차를 올바르게 포함하는지
- 읽기 실패 파일이 전체를 중단시키지 않고 경고로 기록되는지

를 `assert`로 검증. 별도 테스트 프레임워크(pytest 등) 없이 plain Python으로 작성.

## 범위 밖 (Out of scope)

- CREATE TABLE 등 DDL의 컬럼/제약조건 파싱 (이번 요청은 쿼리/프로시저 중심)
- 서브쿼리/CTE 내부까지 완벽하게 추적하는 정밀 SQL AST 분석
- GUI, 설정 파일, CLI 옵션 (스코프 지정 등)
