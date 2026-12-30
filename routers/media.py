"""AI 증거 사진·영상 (로그인 필요).

DB violation.image_path / video_path 에는 서버 /opt/parking-media 아래 상대경로가 들어 있다.
예: ai/20261224/20250817_182931_s1_t003_00003.jpg
컨테이너에는 -v /opt/parking-media:/media:ro 로 붙인다 (docs/DEPLOY.md).
사진에 차량번호가 찍혀 있어서 StaticFiles 로 공개하지 않고, 로그인 확인 뒤에만 돌려준다.
"""

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from security import ClientIp, LoginRequired
from services import audit

router = APIRouter(tags=["증거 파일"])

ALLOWED_SUFFIXES = {".jpg", ".jpeg", ".png", ".mp4"}
NOT_FOUND = "증거 파일이 없습니다."


def media_root() -> Path:
    """MEDIA_ROOT 환경변수(기본 /media). 요청 때마다 읽어서 테스트·로컬에서 바꾸기 쉽게."""
    return Path(os.getenv("MEDIA_ROOT", "/media")).resolve()


@router.get(
    "/api/admin/media/{path:path}",
    summary="증거 사진·영상 🔒",
    description=(
        "위반 상세(⑪-2)·위반 의심 목록(㉑)의 image_path / video_path 값을 그대로 뒤에 붙여 부릅니다. "
        "예: /api/admin/media/ai/20261224/20250817_182931_s1_t003_00003.jpg . "
        "jpg·png 는 image/*, mp4 는 video/mp4 로 돌려줍니다. 경로가 null 인 위반은 파일이 없습니다."
    ),
    response_class=FileResponse,
    responses={401: {"description": "로그인 필요"}, 404: {"description": "없는 파일"}},
)
def get_media(path: str, user: LoginRequired, ip: ClientIp) -> FileResponse:
    root = media_root()
    target = (root / path).resolve()
    # ../ 나 절대경로로 /media 밖을 못 열게 막는다
    if root not in target.parents or target.suffix.lower() not in ALLOWED_SUFFIXES or not target.is_file():
        raise HTTPException(404, NOT_FOUND)
    # 주소에 ./ 등을 섞어 불러도 같은 파일은 같은 이름으로 남긴다
    audit.record_view(user.user_id, "증거 파일 열람", ip, "media", target.relative_to(root).as_posix())
    return FileResponse(target)
