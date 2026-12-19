# 가비아 서버 배포 (증거 사진·영상 + 대민 페이지 폴더 포함)

서버 폴더
- `/opt/parking-backend` : 이 레포
- `/opt/parking-media` : AI 증거 파일(jpg·mp4) → 컨테이너 `/media`
- `/opt/mobile-frontend` : 대민 모바일 페이지 (docs/PUBLIC.md) → 컨테이너 `/public`

명령은 **한 줄씩** 붙여 넣으세요.

## 1. 서버 접속 (내 PC PowerShell)

```powershell
ssh -i "$HOME\.ssh\SSH_KeyPair-261130232012.pem" ubuntu@1.201.107.224
```

## 2. 코드 받기 (여기부터 서버 bash)

```bash
sudo -i
```
```bash
cd /opt/parking-backend
```
```bash
git pull
```

## 3. 컨테이너 다시 만들기

두 폴더 모두 **읽기 전용**(`:ro`)으로 붙입니다. 아래 세 가지는 기존 그대로 꼭 유지합니다.
- `--env-file .env` (DB 비밀번호·JWT_SECRET)
- `--network host`
- `--restart unless-stopped`

대민 페이지 폴더가 아직 없으면 먼저 (docs/PUBLIC.md):

```bash
git clone https://github.com/bigbrainparking/Mobile-Frontend /opt/mobile-frontend
```
떠 있는 컨테이너에는 폴더를 나중에 붙일 수 없어서 지우고 다시 만듭니다.

```bash
docker rm -f parking-backend
```
```bash
docker run -d --name parking-backend --restart unless-stopped --network host --env-file .env -v /opt/parking-backend:/app -v /opt/parking-media:/media:ro -v /opt/mobile-frontend:/public:ro -w /app python:3.12-slim sh -c "pip install -q -r requirements.txt && uvicorn main:app --host 0.0.0.0 --port 8000"
```

## 4. 확인

```bash
docker exec parking-backend ls /media/ai/20261224
```
```bash
docker logs --tail 20 parking-backend
```

- Swagger `http://1.201.107.224:8000/docs` → 로그인 → 🔒 Authorize 에 토큰 →
  `GET /api/admin/media/{path}` 에 `ai/20261224/20250817_182931_s1_t003_00003.jpg` → 사진이 보이면 성공
- `http://1.201.107.224:8000/public/` 에 대민 페이지가 뜨면 성공
- 대민 페이지를 다른 주소에서 열 때는 F12 콘솔에 `CORS` 오류가 없으면 성공

## 환경변수 (선택, `.env`)

| 이름 | 기본값 | 설명 |
|---|---|---|
| `MEDIA_ROOT` | `/media` | 컨테이너 안 증거 폴더. 로컬 PC 에서 시험할 땐 사진 폴더 경로로 |
| `CORS_ORIGINS` | `*` | 대민 페이지 주소. 쉼표로 여러 개. 시연 뒤 실제 주소만 적기 |

## API 사용법

- `GET /api/admin/media/{path}` 🔒 — `path` 는 위반 상세(⑪-2)·위반 의심 목록(㉑)의 `image_path` / `video_path` 값 그대로.
  jpg → `image/jpeg`, mp4 → `video/mp4`. `/media` 밖 경로(`../`)나 jpg·png·mp4 가 아닌 파일은 404.
- 브라우저 `<img src>` 는 토큰을 못 붙이므로 Streamlit 은 서버에서 받아서 보여 줍니다.

```python
r = requests.get(f"{API}/api/admin/media/{v['image_path']}", headers={"Authorization": f"Bearer {token}"})
st.image(r.content)   # 영상: st.video(r.content)
```
