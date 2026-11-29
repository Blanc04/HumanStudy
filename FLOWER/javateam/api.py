from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

from router.admin_router import router as admin_router
from router.auth_router import router as auth_router
from router.board_router import router as board_router
from router.dashboard_router import router as dashboard_router
from router.health_router import router as health_router
from router.mypage_router import router as mypage_router
from router.support_router import router as support_router
from router.layout_router import router as layout_router

from starlette.middleware.sessions import SessionMiddleware

from config import TEAM_SECRET_KEY

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI()

templates = Jinja2Templates(directory=BASE_DIR)

app.mount("/css", StaticFiles(directory=BASE_DIR / "css"), name="css")
app.mount("/assets", StaticFiles(directory=BASE_DIR / "assets"), name="assets")

@app.middleware('http')
async def login_check(request: Request, call_next):
    path = request.url.path

    public_path = (
        path == '/'
        or path == '/auth'
        or path.startswith('/auth/')
        or path == '/css'
        or path.startswith('/css/')
        or path == '/assets'
        or path.startswith('/assets/')
        or path == '/favicon.ico'
    )

    if public_path:
        return await call_next(request)

    if request.session.get('isLogin') is not True:
        return RedirectResponse(url='/auth/login', status_code=303)

    if path == '/admin' or path.startswith('/admin/'):
        if request.session.get('user_role') != '관리자':
            return RedirectResponse('/dashboard/index', status_code=303)

    return await call_next(request)

app.add_middleware(
    SessionMiddleware,
    secret_key=TEAM_SECRET_KEY
)

app.include_router(layout_router)
app.include_router(admin_router)
app.include_router(auth_router)
app.include_router(board_router)
app.include_router(dashboard_router)
app.include_router(health_router)
app.include_router(mypage_router)
app.include_router(support_router)

@app.get("/")
def home():
    return RedirectResponse(url="/auth/login")

if __name__ == '__main__' :
    import uvicorn
    uvicorn.run('api:app', port=8000, reload=True, host="0.0.0.0")