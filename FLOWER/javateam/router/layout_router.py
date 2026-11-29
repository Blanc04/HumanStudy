from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from route_log import route_enter

router = APIRouter()

@router.get('/auth/logout')
def logout(request:Request):

    route_enter('인증 | 로그아웃')

    remember_username = request.session.get('username')

    request.session.clear()

    if remember_username:
        request.session['username'] = remember_username
        
    return RedirectResponse(url='/auth/login',status_code=303)