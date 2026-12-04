from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from errors import ApiError

# 僅供教學：正式環境的 token 要隨機產生、會過期、可撤銷，而且不能寫在原始碼裡
TOKENS = {"alice-token": "alice", "bob-token": "bob"}

# auto_error=False：缺 token 時由我們回應，錯誤格式才會一致
bearer = HTTPBearer(auto_error=False)


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    user = TOKENS.get(credentials.credentials) if credentials else None
    if user is None:
        raise ApiError(401, "unauthorized", "缺少或無效的 token", {"WWW-Authenticate": "Bearer"})
    return user
