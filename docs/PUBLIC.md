# 대민용(로그인 없음) 백엔드

대민 모바일 페이지(레포 `bigbrainparking/Mobile-Frontend`)가 쓰는 것만 모은 문서입니다.
코드는 `routers/public.py` 하나, `main.py` 에는 등록 몇 줄만 있습니다.

## 페이지가 부르는 API (모두 로그인 없음, 차량번호 없음)
| API | 상태 |
|---|---|
| ① `GET /api/festivals` | 기존 |
| ③ `GET /api/festivals/{id}/map?at=&radius=500` | 기존 |
| ⑫ `GET /api/parking/nearby?lat=&lon=&radius=500&at=&limit=30` | **이 PR에서 추가** (DB 함수 `api_parking_nearby`) |

## 페이지 띄우기: `http://서버:8000/public/`
페이지를 백엔드와 같은 주소에서 띄우면 브라우저 CORS 문제가 없고, 휴대폰에서도 주소 하나로 열립니다.
폴더는 환경변수 `PUBLIC_DIR` (기본 `/public`). 폴더가 없으면 그냥 건너뜁니다 (로컬 개발 때 에러 없음).

### 서버(가비아)에서 한 번만
```bash
# 1) 페이지 받기 (bash, ubuntu@ 서버)
sudo git clone https://github.com/bigbrainparking/Mobile-Frontend /opt/mobile-frontend
# 2) 백엔드 컨테이너를 다시 만들 때 docker run 에 이 옵션을 추가
#    -v /opt/mobile-frontend:/public:ro
```
페이지가 바뀌면 `cd /opt/mobile-frontend && sudo git pull` 만 하면 됩니다 (컨테이너 재시작 필요 없음).

- 로컬(uvicorn 직접 실행)에서는 `.env` 에 `PUBLIC_DIR=../Mobile-Frontend` 처럼 넣으면 됩니다.
- 8000번은 보안그룹에서 허용한 IP 에서만 열립니다. 발표장·휴대폰 IP 를 추가해야 합니다.
