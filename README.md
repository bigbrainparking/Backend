# BigBrain 주차 관리 백엔드

광주 축제의 장애인전용 주차구역 관리 서비스용 FastAPI REST API입니다. 현재 단계에서는 축제 목록과 DB 연결 확인을 제공하며, 시간대별 매트릭스는 기존 테스트용 더미 응답입니다.

## 로컬 실행 (Windows PowerShell)

1. DB 저장소에서 Docker Desktop의 `parking-db` 컨테이너를 실행합니다. DB 초기화는 이 백엔드 실행에 필요하지 않습니다.
2. 이 저장소에서 가상환경과 라이브러리를 준비합니다.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

3. `.env.example`을 `.env`로 복사하고 DB 저장소 `docker-compose.yml`의 로컬 접속 정보를 입력합니다. `.env`는 Git에서 제외됩니다. Docker Compose 통합 시에는 `DB_HOST`를 DB 서비스 이름으로 바꿉니다.
4. 로컬 전용 서버를 실행합니다.

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

브라우저에서 `http://127.0.0.1:8000/docs`를 열어 Swagger에서 API를 실행합니다. 

## API

| 주소 | 설명 |
|---|---|
| `GET /health/db` | PostgreSQL에서 `SELECT 1`을 실행합니다. 성공 시 `{"status":"ok"}`, 연결 실패 시 HTTP 503입니다. |
| `GET /api/festivals?today=2026-10-08` | 실제 DB의 `api_festival_list` 함수로 축제 목록을 조회합니다. `today`를 생략하면 DB의 서울 기준 오늘 날짜를 사용합니다. 날짜 형식 오류는 HTTP 422입니다. |
| `POST /api/auth/login` | ⑬ 로그인 (`api_login`). 성공하면 JWT `access_token` 발급. 틀리면 401, 잠기면 423, 비활성 계정 403. |
| `GET /api/auth/me` 🔒 | 토큰 확인, 로그인한 사용자 정보. |
| `POST /api/auth/password` 🔒 | ⑬-2 비밀번호 변경 (`api_user_change_password`). 새 비밀번호 8자 이상. |
| `GET /api/admin/festivals/{id}/kpi?at=&radius=` 🔒 | ② 상단 숫자 카드 (`api_festival_kpi`). 로그인 필요. 없는 축제는 404. |
| `GET /api/admin/violations?festivalId=&from=&to=&status=&radius=&limit=&offset=` 🔒 | ⑨ 위반 목록·실시간 피드 (`api_violation_list`). 최신순. |
| `GET /api/admin/violations/{id}` 🔒 | ⑪-2 위반 상세 (`api_violation_detail`). 없으면 404. |
| `PATCH /api/admin/violations/{id}` 🔒 | ⑪ 위반 처리 (`api_violation_set_status`). body `{"status": "확인중", "memo": "…"}`. 처리자는 토큰의 사용자. viewer는 403. |
| `GET /api/admin/violations/{id}/logs` 🔒 | ㉒ 처리 기록 (`api_violation_log`). |
| `POST /api/admin/violations/{id}/logs` 🔒 | ㉒ 메모 남기기 (`api_violation_add_memo`). body `{"memo": "…"}`. viewer는 403. |
| `GET /api/admin/festivals/{id}/zones?at=&radius=500` 🔒 | ⑳ 관리 구역 (`api_festival_zones`). 확인 우선순위 높은 순. |
| `GET /api/admin/festivals/{id}/detections?day=&at=&radius=500` 🔒 | ㉑ 위반 의심 목록 하루치 (`api_festival_detections`). `day` 생략 시 `at`의 날짜. |
| `GET /api/admin/festivals/{id}/shortage?radius=500` 🔒 | ⑦ 추가 필요 장애인면. `total_by_day`(`festival_shortage`) + `lots`(`api_festival_shortage_lots`). |
| `GET /api/admin/festivals/{id}/checklist` 🔒 | ㉖ 사전 준비 체크리스트 6줄 (`api_festival_checklist`). |
| `PUT /api/admin/festivals/{id}/checklist/{itemNo}` 🔒 | ㉖ 체크/해제 (`api_festival_checklist_set`). body `{"checked": true}`. viewer는 403. |
| `GET /api/admin/festivals/{id}/past-counts?radius=500` 🔒 | ㉗ 지난 회차 위반 수 (`api_festival_past_counts`, 더미). |
| `GET /api/admin/devices?festivalId=&at=&radius=500` 🔒 | ㉕ 장비 목록 (`api_device_list`, 더미). |
| `GET /api/admin/devices/{deviceId}?at=` 🔒 | ㉕ 장비 상세. 없으면 404. |
| `GET /api/admin/festivals/{id}/phases?radius=500` 🔒 | ④ 전·중·후 비교 (`api_festival_phase_compare`). |
| `GET /api/admin/festivals/{id}/hourly?radius=500` 🔒 | ⑤ 시간대별 72줄 (`api_festival_hourly`). |
| `GET /api/admin/festivals/{id}/daily?radius=500` 🔒 | ⑥ 날짜별 추이 (`api_festival_daily`). |
| `GET /api/admin/festivals/{id}/violations/top?phase=중&radius=500&limit=10` 🔒 | ⑧ 위반 TOP N (`api_festival_violation_top`). `phase=all`은 전체. |
| `GET /api/admin/festivals/{id}/daily-summary?from=&to=&radius=500` 🔒 | ㉓ 일별 요약 (`api_festival_daily_summary`). |
| `GET /api/admin/kpi/daily?festivalId=&from=&to=&radius=500` 🔒 | ⑯ 일별 KPI 표 (`api_kpi_daily`). 기간 생략 시 최근 7일. |
| `GET /api/admin/stats/districts?from=&to=` 🔒 | ㉔ 구별 합계 (`api_violation_by_district`). 기간 생략 시 최근 4주. |
| `GET/POST /api/admin/users`, `PATCH /api/admin/users/{id}` 🔒admin | ⑭ 계정 목록·만들기·수정 (`api_user_list`/`create`/`update`). 이미 있는 아이디 409. |
| `POST /api/admin/users/{id}/reset-password` 🔒admin | ⑭ 임시 비밀번호로 초기화 + 잠금 해제 (`api_user_reset_password`). |
| `GET/POST /api/admin/orgs`, `GET /api/admin/login-logs` 🔒admin | ⑭-2 기관 목록·만들기, 로그인 기록. |
| `GET /api/admin/activity-logs?userId=&from=&to=&limit=` 🔒admin | 활동 기록 (`api_activity_list`). 로그인·위반 처리·차량번호와 증거 파일 조회·계정 변경. DB `15_audit.sql` 필요. |
| `GET /api/admin/notifications/unread-count` 🔒 | ⑮ 종 배지 숫자. |
| `GET /api/admin/notifications?unreadOnly=&limit=&offset=` 🔒 | ⑮ 알림 목록 (`api_notification_list`). |
| `PATCH /api/admin/notifications/{id}/read`, `PATCH /api/admin/notifications/read-all` 🔒 | ⑮ 읽음 처리. viewer 403. |
| `GET /api/festivals/{id}/map?at=&radius=` | ③ 지도. `api_festival_map`의 GeoJSON을 그대로 반환합니다. 없는 축제는 404. |
| `GET /api/data-info` | ⑲ 점유 데이터 기간, 위반·축제·주차장 수 (`api_data_info`). 화면을 열 때 한 번만 호출합니다. |
| `GET /api/v1/stats/hourly-matrix` | 기존 테스트용 더미 데이터 3건을 반환합니다. 실제 DB 조회 결과가 아닙니다. |

🔒 표시 API는 `Authorization: Bearer <access_token>` 헤더가 필요합니다. 없거나 틀리거나 만료되면 401, 역할이 부족하면 403입니다. Swagger에서는 로그인 응답의 `access_token`을 오른쪽 위 **Authorize** 버튼에 붙여 넣으면 됩니다. 토큰 서명 키는 `.env`의 `JWT_SECRET`(32자 이상)이며 내 PC와 서버에 각각 따로 만들고 커밋하지 않습니다.

위반 상태값: `미처리` → `확인중` → `정상이용` / `계도` / `과태료부과` / `오탐` (되돌리기는 `미처리`). DB가 거절하면 42501→403, 22023·23514·23503→400, 23505→409로 돌려줍니다.

`at`은 기준 시각(ISO 8601, 예: `2026-12-24T18:00:00+09:00`)이며 생략하면 현재 시각입니다. 더미 데이터는 2026-09-01 ~ 2027-01-31만 있으므로 개발·시연 때는 이 기간의 시각을 넣습니다. `radius`는 축제장 반경(m)으로 기본 1000, 최대 2000입니다.

축제 응답은 JSON 배열입니다. 각 항목에는 `festival_id`, `name`, `short_name`(약칭), `venue`, `district`, `start_date`, `end_date`, `status`, `d_day`, `lat`, `lon`, `lots_1km`, `disabled_spaces_1km`, `has_data`가 들어 있습니다. 날짜는 `YYYY-MM-DD`, 좌표가 없으면 `null`입니다. `has_data`는 해당 축제 기간에 분석용 더미 점유 기록이 있는지 나타냅니다. DB 오류에는 접속 정보와 내부 SQL 오류를 응답에 포함하지 않습니다.

## 테스트

DB 컨테이너가 실행 중일 때 다음 명령으로 기존 API, DB 연결, 축제 조회 및 오류 처리를 확인합니다.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

코드는 `main.py`에서 라우터를 등록하고, `config.py`에서 환경변수를 읽으며, `database.py`에서 연결과 조회를 처리합니다. `routers/`는 API 주소, `schemas/`는 응답 형식, `services/`는 DB 함수 호출을 담습니다.
