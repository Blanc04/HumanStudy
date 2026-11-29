from pathlib import Path
from fastapi import APIRouter, Request, Depends, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse

from password_utils import crypt, verify_password

from sqlmodel import create_engine, Session
from sqlalchemy import URL, text
# 추가 신규 가입 중복 처리
from sqlalchemy.exc import IntegrityError
from config import OCTOMO_API_KEY
from config import MARIADB_HOST, MARIADB_PORT, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE, GMAIL_ID, GMAIL_PW

from email.message import EmailMessage
from datetime import datetime

import smtplib
import random
import requests

from route_log import route_enter

BASE_DIR = Path(__file__).resolve().parent.parent

router = APIRouter(prefix="/auth")
templates = Jinja2Templates(directory=BASE_DIR)

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=MARIADB_USER,
    password=MARIADB_PASSWORD,
    host=MARIADB_HOST,
    port=MARIADB_PORT,
    database=MARIADB_DATABASE,
)
# 기존 코드: engine = create_engine(DATABASE_URL, echo=True)
# 추가 회원정보·비밀번호 해시의 SQL 바인딩 로그 방지
engine = create_engine(DATABASE_URL, echo=False)

def get_session():
    with Session(engine) as session :
        yield session

@router.get('/login')
def login(request:Request):

    route_enter('인증 | 로그인 화면')

    login_status = request.session.pop('login_status', None)
    suspended_until = request.session.pop('suspended_until', None)
    suspension_reason = request.session.pop('suspension_reason', None)
    login_error = request.session.pop('login_error', None)
    username = request.session.get('username', None)

    request.session.pop('name', None)
    request.session.pop('email', None)

    return templates.TemplateResponse(
        request,
        'pages/auth/login.html',
        {
            'login_status' : login_status,
            'suspended_until' : suspended_until,
            'suspension_reason' : suspension_reason,
            'login_error' : login_error,
            'username' : username
        }
    )

@router.post('/login/check')
def login_check(
    request:Request,
    username:str = Form(),
    password:str = Form(),
    remember:str | None = Form(default=None),
    session:Session = Depends(get_session)
):
    route_enter('인증 | 로그인 검증')

    request.session.pop('login_error', None)
    request.session.pop('login_status', None)
    request.session.pop('suspended_until', None)
    request.session.pop('suspension_reason', None)

    try:
        sql_user = text('''
            select u.*, ms.status_code, ms.status_suspended_until
            from users u
            join member_status ms on u.user_code = ms.user_code
            where u.user_id = :username
            for update
        ''')

        user = session.execute(sql_user, {
            'username' : username
        }).mappings().fetchone()

        if user == None:
            session.rollback()

            request.session['login_error'] = '아이디 또는 비밀번호가 올바르지 않습니다.'

            return RedirectResponse('/auth/login', status_code=303)

        if verify_password(password, user['user_pw_hash']) == False:
            session.rollback()

            request.session['login_error'] = '아이디 또는 비밀번호가 올바르지 않습니다.'

            return RedirectResponse('/auth/login', status_code=303)

        status_code = user['status_code']
        suspended_until = user['status_suspended_until']
        now = datetime.now()

        # 일시정지이고 종료일이 지났으면 자동 해제
        if status_code == 902 and suspended_until != None:

            if suspended_until <= now:

                sql_release = text('''
                    update member_status
                    set status_code = 901,
                        status_changed_at = :now,
                        status_suspended_until = null
                    where user_code = :user_code
                ''')

                session.execute(sql_release, {
                    'now' : now,
                    'user_code' : user['user_code']
                })

                sql_history = text('''
                    insert into member_status_history (
                        user_code,
                        history_admin_code,
                        history_reason,
                        history_before_status_code,
                        history_after_status_code,
                        history_acted_at
                    ) values (
                        :user_code,
                        null,
                        '일시정지 기간 만료로 자동 해제',
                        902,
                        901,
                        :now
                    )
                ''')

                session.execute(sql_history, {
                    'user_code' : user['user_code'],
                    'now' : now
                })

                status_code = 901

        if status_code != 901:

            sql_reason = text('''
                select history_reason
                from member_status_history
                where user_code = :user_code
                and history_after_status_code = :status_code
                order by history_acted_at desc, history_code desc
                limit 1
            ''')

            reason = session.execute(sql_reason, {
                'user_code' : user['user_code'],
                'status_code' : status_code
            }).mappings().fetchone()

            session.rollback()

            request.session.pop('isLogin', None)
            request.session.pop('user_code', None)
            request.session.pop('user_id', None)
            request.session.pop('user_role', None)

            request.session['suspension_reason'] = '등록된 정지 사유가 없습니다.'

            if reason != None and reason['history_reason']:
                request.session['suspension_reason'] = reason['history_reason']

            if status_code == 902:

                request.session['login_status'] = '일시정지'

                if suspended_until != None:
                    request.session['suspended_until'] = suspended_until.strftime(
                        '%Y-%m-%d %H:%M'
                    )

            elif status_code == 903:

                request.session['login_status'] = '영구정지'

            else:

                request.session['login_error'] = '현재 계정 상태로 로그인할 수 없습니다.'

            return RedirectResponse('/auth/login', status_code=303)

        session.commit()

    except Exception:
        session.rollback()

        print('로그인 처리 중 오류가 발생했습니다.')

        request.session['login_error'] = '로그인 처리 중 오류가 발생했습니다. 다시 시도해주세요.'

        return RedirectResponse('/auth/login', status_code=303)

    if remember != None:
        request.session['username'] = username
    else:
        request.session.pop('username', None)

    request.session['isLogin'] = True
    request.session['user_code'] = user['user_code']
    request.session['user_id'] = user['user_id']
    request.session['user_role'] = user['user_role']

    return RedirectResponse('/dashboard/index', status_code=303)

@router.get('/find/id')
def find_id(
    request: Request,
    session: Session = Depends(get_session)
    ):
    route_enter('인증 | 아이디 찾기 화면')

    name = request.session.get('name', None)
    email = request.session.get('email', None)
    showCodeModal = request.session.pop('showCodeModal', False)
    id_isCheck = request.session.pop('id_isCheck', None)

    verify_error = request.session.pop('verify_error', None)

    # print(name)
    # print(email)

    findID = ''

    if id_isCheck == True:
        sql = text('''
            select user_id
            from users
            where user_name = :name
            and user_email = :email
        ''')

        result = session.execute(sql, {
            'name' : name,
            'email' : email
        })
        id_check = result.mappings().fetchone()

        if id_check != None:
            findID = id_check['user_id']

            request.session['find_user_id'] = findID

            request.session.pop('name', None)
            request.session.pop('email', None)

    return templates.TemplateResponse(request, 'pages/auth/find-id.html',{
        'showCodeModal' : showCodeModal,
        'name' : name,
        'email' : email,
        'id_isCheck' : id_isCheck,
        'findID' : findID,
        'verify_error' : verify_error
    })

@router.post('/find/id/verify')
async def find_id_verify(
    request: Request,
):
    route_enter('인증 | 아이디 찾기 인증번호 확인')
    
    form = await request.form()
    enteredCode = ''.join(str(form[f'id-code-{i}']) for i in range(1, 7))

    # print(enteredCode)

    id_checkCode = request.session.get('id_checkCode', None) 

    # checkCodeResult = int(id_checkCode)
    # enteredCodeResult = int(enteredCode)

    # print(checkCodeResult)
    # print(enteredCodeResult)

    if id_checkCode == enteredCode:
        request.session['id_isCheck'] = True
        request.session.pop('id_checkCode', None)

        return RedirectResponse(
            url='/auth/find/id',
            status_code=303
        )
    else :
        request.session['id_isCheck'] = False
        request.session['showCodeModal'] = True

        return RedirectResponse(
            url='/auth/find/id',
            status_code=303
        )

@router.post('/find/id/check')
def find_id_check(
    request: Request,
    name:str | None = Form(default=None),
    email:str | None = Form(default=None),
    session: Session = Depends(get_session)
    ):
    route_enter('인증 | 아이디 찾기 정보 확인')

    # print(name)
    # print(email)

    sql = text('''
        select * 
        from users
        where user_name = :name
        and user_email = :email
    ''')

    result = session.execute(sql, {
        'name' : name,
        'email' : email
    })
    id_check = result.mappings().fetchone()

    # print(id_check)

    if id_check == None:
        request.session['verify_error'] = '이름 또는 이메일이 올바르지 않습니다.'

        return RedirectResponse(
            url='/auth/find/id',
            status_code=303
        )
    else :
        temp = []
        # print(random.randint(0,9))

        while len(temp) < 6 :
            temp.append(str(random.randint(0,9)))

        id_checkCode = ''.join(temp)
        # print(id_checkCode)

        msg = EmailMessage()

        msg['Subject'] = '[JAVA | 나에게 맞는 건강한 하루] 인증번호입니다.'
        msg['From'] = GMAIL_ID
        msg['To'] = email

        msg.set_content(f'''
        JAVA 아이디 찾기 인증번호입니다.

        인증번호 : {id_checkCode}
        ''')

        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as connection:
            connection.starttls()
            connection.login(
                user=GMAIL_ID,
                password=GMAIL_PW
            )
            connection.send_message(msg)

        request.session.pop('id_isCheck', None)

        request.session['name'] = name
        request.session['email'] = email
        request.session['id_checkCode'] = id_checkCode
        request.session['showCodeModal'] = True

        return RedirectResponse(
            url='/auth/find/id',
            status_code=303
        )

@router.get('/find/password')
def find_password(request: Request):

    # print('/find/password 진입')
    route_enter('인증 | 비밀번호 찾기 화면')

    find_user_id = request.session.pop('find_user_id', None)
    pw_user_id = request.session.get('pw_user_id', None)
    pw_stage = request.session.pop('pw_stage', 'username')
    pw_error = request.session.pop('pw_error', None)

    if pw_stage == 'username':
        request.session.pop('pw_user_id', None)
        request.session.pop('pw_user_name', None)
        request.session.pop('pw_user_email', None)
        pw_user_id = None

    pw_user_name = request.session.get('pw_user_name', None)
    pw_user_email = request.session.get('pw_user_email', None)

    pw_isCheck = request.session.pop('pw_isCheck', None)

    # print('find_user_id : ', find_user_id)
    # print('pw_user_id : ', pw_user_id)
    # print('pw_stage : ', pw_stage)
    # print('pw_error : ', pw_error)
    # print('pw_isCheck : ', pw_isCheck)
    # print('pw_user_name : ', pw_user_name)
    # print('pw_user_email : ', pw_user_email)

    request.session['pw_identity_username'] = pw_user_id

    return templates.TemplateResponse(request,'pages/auth/find-password.html',{
        'find_user_id': find_user_id,
        'pw_stage': pw_stage,
        'pw_error': pw_error,
        'pw_user_name' : pw_user_name,
        'pw_user_email' : pw_user_email,
        'pw_isCheck' : pw_isCheck
    })

@router.post('/find/password/check')
def find_password_check(
    request:Request,
    username: str = Form(),
    session: Session = Depends(get_session)
):
    # print('/find/password/check 진입')
    route_enter('인증 | 비밀번호 찾기 정보 확인')
    
    sql = text('''
        select user_id
        from users
        where user_id = :username
    ''')

    result = session.execute(sql, {
        'username': username
    })

    user = result.mappings().fetchone()

    if user == None:
        request.session['pw_error'] = '존재하지 않는 아이디입니다.'
        request.session['pw_stage'] = 'username'
    else:
        request.session.pop('pw_user_name', None)
        request.session.pop('pw_user_email', None)
        request.session['pw_user_id'] = username
        request.session['pw_stage'] = 'identity'


    return RedirectResponse(
        url='/auth/find/password',
        status_code=303
    )

@router.post('/find/password/identity')
def find_password_identity(
    request:Request,
    name: str | None = Form(default=None),
    email: str | None = Form(default=None),
    session: Session = Depends(get_session)):

    route_enter('인증 | 비밀번호 재설정 본인 확인')

    # print('/find/password/identity 진입')

    pw_identity_username = request.session.pop('pw_identity_username', None)

    sql = text('''
        select * from users
        where user_id = :pw_identity_username
        and user_name = :name
        and user_email = :email
    ''')

    result = session.execute(sql, {
        'pw_identity_username': pw_identity_username,
        'name' : name,
        'email' : email
    })

    identity = result.mappings().fetchone()

    if identity == None:
        request.session['pw_error'] = '올바르지 않은 정보입니다.'
        request.session['pw_stage'] = 'identity'
    else :
        temp = []

        while len(temp) < 6 :
            temp.append(str(random.randint(0,9)))

        pw_checkCode = ''.join(temp)
        # print(pw_checkCode)

        msg = EmailMessage()

        msg['Subject'] = '[JAVA | 나에게 맞는 건강한 하루] 인증번호입니다.'
        msg['From'] = GMAIL_ID
        msg['To'] = email

        msg.set_content(f'''
        JAVA 비밀번호 찾기 인증번호입니다.

        인증번호 : {pw_checkCode}
        ''')

        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as connection:
            connection.starttls()
            connection.login(
                user=GMAIL_ID,
                password=GMAIL_PW
            )
            connection.send_message(msg)

        request.session['pw_user_name'] = name
        request.session['pw_user_email'] = email
        request.session['pw_stage'] = 'identity'
        request.session['pw_isCheck'] = True

        request.session['pw_checkCode'] = pw_checkCode

        return RedirectResponse(
            url='/auth/find/password',
            status_code=303
        )

    return RedirectResponse(
        url='/auth/find/password',
        status_code=303
    )

@router.post('/find/password/verify')
async def find_password_verify(
    request: Request,
):
    route_enter('인증 | 비밀번호 찾기 인증번호 확인')

    form = await request.form()
    enteredCode = ''.join(str(form[f'password-code-{i}']) for i in range(1, 7))

    # print(enteredCode)

    pw_checkCode = request.session.get('pw_checkCode', None) 

    if pw_checkCode == enteredCode:
        request.session['pw_verified'] = True
        request.session.pop('pw_checkCode', None)

        request.session['pw_stage'] = 'change'

        return RedirectResponse(
            url='/auth/find/password',
            status_code=303
        )
    else :
        request.session['pw_isCheck'] = True
        request.session['pw_stage'] = 'identity'
        request.session['pw_error'] = '인증번호가 틀렸습니다. 다시 입력해 주세요.'
        return RedirectResponse('/auth/find/password', status_code=303)

@router.post('/find/password/reset')
async def find_password_reset(
    request:Request,
    session: Session = Depends(get_session)):

    route_enter('인증 | 비밀번호 재설정 저장')

    form = await request.form()
    pw_reset = form['new-password']

    pw_new = form['new-password']
    pw_new_confirm = form['new-password-confirm']

    if pw_new != pw_new_confirm :
        request.session['pw_stage'] = 'change'
        request.session['pw_error'] = '새 비밀번호가 일치하는지 확인해주세요.'
        return RedirectResponse('/auth/find/password', status_code=303)

    pw_user_id = request.session.get('pw_user_id', None)
    pw_user_name = request.session.get('pw_user_name', None)
    pw_user_email = request.session.get('pw_user_email', None)

    # print('form : ', form)
    # print('form : ', form['new-password'])
    # print('pw_user_id : ', pw_user_id)
    # print('pw_user_name : ', pw_user_name)
    # print('pw_user_email : ', pw_user_email)

    pw_verified = request.session.get('pw_verified', None)

    if pw_verified == True:
        sql = text('''
            update users
            set user_pw_hash = :pw_reset
            where user_id = :pw_user_id
            and user_name = :pw_user_name
            and user_email = :pw_user_email
        ''')

        result = session.execute(sql, {
            'pw_reset' : crypt(pw_reset),
            'pw_user_id': pw_user_id,
            'pw_user_name' : pw_user_name,
            'pw_user_email' : pw_user_email
        })

        if result.rowcount == 1:
            session.commit()
            request.session.pop('pw_verified', None)

            request.session.pop('pw_user_id', None)
            request.session.pop('pw_user_name', None)
            request.session.pop('pw_user_email', None)
            request.session['pw_stage'] = 'complete'

            return RedirectResponse('/auth/find/password', status_code=303)
        else:
            session.rollback()
            request.session['pw_stage'] = 'change'
            request.session['pw_error'] = '비밀번호를 변경하지 못했습니다. 다시 시도해 주세요.'

            return RedirectResponse('/auth/find/password', status_code=303)
    else:
        request.session['pw_error'] = '잘못된 접근입니다.'

        return RedirectResponse('/auth/find/password', status_code=303)

@router.get('/signup/complete')
def signup_complete(request: Request):
    route_enter('회원가입 | 완료 화면')
    return templates.TemplateResponse(request, 'pages/auth/signup-complete.html')


# 추가 통합 오류 수정
@router.get('/signup/profile')
# 기존
# def signup_profile(request: Request):
#     route_enter('회원가입 | 회원정보 입력 화면')
#     return templates.TemplateResponse(request, 'pages/auth/signup-profile.html')
# 추가
def signup_profile(request: Request, session: Session = Depends(get_session)):
    route_enter('인증 | 회원가입 정보 입력')
    places = session.exec(text('select * from exercise_places order by exercise_place_code')).mappings().fetchall()
    equipment = session.exec(text('select * from exercise_equipment order by exercise_equip_code')).mappings().fetchall()
    return templates.TemplateResponse(request, 'pages/auth/signup-profile.html', {
        'signup_places': places,
        'signup_equipment': equipment,
        'signup_error': request.session.pop('signup_error', None),
    })

@router.get('/signup/terms')
def signup_terms(request: Request):
    route_enter('회원가입 | 약관 동의 화면')
    return templates.TemplateResponse(request, 'pages/auth/signup-terms.html')

@router.get('/signup/verify')
def signup_verify(request: Request):
    route_enter('회원가입 | 본인 인증 화면')
    return templates.TemplateResponse(request, 'pages/auth/signup-verify.html')

@router.get('/signup')
def signup(request: Request):
    route_enter('회원가입 | 시작')
    return templates.TemplateResponse(request, 'pages/auth/signup.html')

# # _signup()
# route_enter('회원가입 | 본인 인증 정보 보관')

# # sms_send()
# route_enter('회원가입 | 문자 인증 확인')

# # id_check()
# route_enter('회원가입 | 아이디 중복 확인')

# # add_profile()
# route_enter('회원가입 | 회원정보·기초건강정보 저장')


# 추가 회원가입 전용 경로
@router.get("/signup/verify/api")
def _signup(request: Request, name: str = None, phone: str = None):
    route_enter('회원가입 | 본인 인증 정보 보관')

    # print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
    # print(name)
    # print(phone)
    # print("@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")

    request.session["name"] = name
    request.session["phone"] = phone



# 추가 회원가입 전용 경로
@router.post('/sms/send')
async def sms_send(request: Request):
    route_enter('회원가입 | 문자 인증 확인')
    try:
        data = await request.json()
        response = requests.post(
            'https://api.octoverse.kr/octomo/v1/public/message/exists',
            headers={'Accept': 'application/json', 'Authorization': f'Octomo {OCTOMO_API_KEY}', 'Content-Type': 'application/json'},
            json=data, timeout=15,
        )
        response.raise_for_status()
        result = response.json()
        # 기존 공급자 응답 {"exists": true/false}와 동일 목적입니다.
        exists = result.get('exists') if isinstance(result, dict) else result
        if isinstance(result, dict) and 'exists' not in result:
            exists = next((value for value in result.values() if isinstance(value, bool) or str(value).lower() in ['true', 'false']), False)
        verified = exists == True or str(exists).lower() == 'true'
        return {'reponse': result, 'verify_status': 'true' if verified else 'false',
                'temp_phone': request.session.get('phone')}
    except (requests.RequestException, ValueError, TypeError):
        return {'verify_status': 'false', 'detail': '문자 인증 확인에 실패했습니다. 다시 시도해주세요.'}




# 추가 회원가입 전용 경로
@router.get("/id_check/{id}")
async def id_check(request: Request, id: str, session: Session = Depends(get_session)):
    route_enter('회원가입 | 아이디 중복 확인')

    # 기존 로그(비활성화): print(id)

    sql = text("""
               select user_id
               from users
               where user_id = :id
               """)

    result = session.exec(sql, params={"id": id})

    already_id = result.mappings().fetchone()
    request.session["id"] = id
    temp_id = request.session.get("id", None)
    # 기존 로그(비활성화): print(temp_id)

    if already_id == None:
        response = {"exists": False, "temp_id": temp_id}
    else:
        response = {"exists": True}

    # 기존 로그(비활성화): print(already_id)

    # return templates.TemplateResponse(request, 'pages/auth/signup-profile.html', {'response': response} )
    return response



# 추가 신규 가입·기존 건강 이력 및 브릿지 저장
@router.post("/signup/profile/api")
def add_profile(
    request: Request,
    user_name: str | None = Form(default=None),
    user_id: str | None = Form(default=None),
    email: str | None = Form(default=None),
    password: str | None = Form(default=None),
# 추가
    password_confirm: str | None = Form(default=None),
    birthdate: str | None = Form(default=None),
    gender: str | None = Form(default=None),
    profile_phone: str | None = Form(default=None),
    region: str | None = Form(default=None),
    district: str | None = Form(default=None),
    address: str | None = Form(default=None),
    session: Session = Depends(get_session),
    height: float | None = Form(default=None),
    weight: float | None = Form(default=None),
    body_fat: float | None = Form(default=None),
    muscle_mass: float | None = Form(default=None),
    exercise_experience: str | None = Form(default=None),
    exercise_years: int | None = Form(default=None),
    exercise_goal: str | None = Form(default=None),
    exercise_duration: int | None = Form(default=None),
    exercise_time: str | None = Form(default=None),
    meal_goal: str | None = Form(default=None),
    activity_level: str | None = Form(default=None),
    exercise_days: list[str] | None = Form(default=[]),
    exercise_place: list[str] | None = Form(default=[]),
    exercise_equipment: list[str] | None = Form(default=[]),
):
# 기존
#     # print(user_name)
#     # print(user_id)
#     # print(email)
#     # print(password)
#     # print(birthdate)
#     # print(gender)
#     # print(profile_phone)
#     # print(region)
#     # print(district)
#     # print(address)
#     # print(height)
#     # print(weight)
#     # print(body_fat)
#     # print(muscle_mass)
#     # print(exercise_experience)
#     # print(exercise_years)
#     # print(exercise_goal)
#     # print(exercise_duration)
#     # print(exercise_time)
#     # print(meal_goal)
#     # print(activity_level)
#     # print(exercise_days)
#     # print(exercise_place)
#     # print(exercise_equipment)
# 추가
    route_enter('인증 | 회원가입 저장')

    def signup_fail(message):
        request.session['signup_error'] = message
        return RedirectResponse('/auth/signup/profile', status_code=303)

    required_values = [user_name, user_id, email, password, password_confirm,
                       birthdate, gender, profile_phone, region, district]
    if any(value == None or value.strip() == '' for value in required_values):
        return signup_fail('필수 입력값을 확인해주세요.')
    user_name = user_name.strip()
    user_id = user_id.strip()
    email = email.strip()
    profile_phone = profile_phone.strip()
    if not (4 <= len(user_id) <= 20) or any(
        ch not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_'
        for ch in user_id
    ):
        return signup_fail('아이디는 영문·숫자·밑줄 4~20자로 입력해주세요.')
    if not (8 <= len(password) <= 16) or password != password_confirm:
        return signup_fail('비밀번호는 8~16자이며 확인값과 같아야 합니다.')
    if '@' not in email or len(email) > 254:
        return signup_fail('이메일을 확인해주세요.')
    if len(profile_phone) != 13 or not profile_phone.startswith('010-') or profile_phone[8] != '-' or not profile_phone.replace('-', '').isdigit():
        return signup_fail('휴대전화 번호를 확인해주세요.')
    gender_names = {'male': '남', 'female': '여', 'other': '미입력'}
    if gender not in gender_names:
        return signup_fail('성별을 선택해주세요.')
    try:
        birthdate = datetime.strptime(birthdate, '%Y-%m-%d').date()
    except ValueError:
        return signup_fail('생년월일을 확인해주세요.')

    health_numbers = [height, weight, body_fat, muscle_mass, exercise_years, exercise_duration]
    health_texts = [exercise_experience, exercise_goal, exercise_time, meal_goal, activity_level]
    has_health_info = (
        any(value != None for value in health_numbers)
        or any(value != None and value.strip() != '' for value in health_texts)
        or bool(exercise_days or exercise_place or exercise_equipment)
    )
    exercise_goal_names = {
        'weight_loss': '체중 감량', 'strength': '근력 향상',
        'fitness': '체력 증진', 'health': '건강 유지',
    }
    if exercise_goal not in [None, ''] and exercise_goal not in exercise_goal_names:
        return signup_fail('운동 목표를 다시 선택해주세요.')
    exercise_goal = exercise_goal_names.get(exercise_goal, '')
    if exercise_experience not in [None, '', 'beginner', 'experienced']:
        return signup_fail('운동 경험을 다시 선택해주세요.')
    if exercise_experience != 'experienced':
        exercise_years = None
    exercise_days = list(dict.fromkeys(exercise_days or []))
    exercise_place = list(dict.fromkeys(exercise_place or []))
    exercise_equipment = list(dict.fromkeys(exercise_equipment or []))
    if '900' in exercise_place:
        exercise_place = ['900']
    if '900' in exercise_equipment:
        exercise_equipment = ['900']

    hashed = crypt(password)
# 기존
#     
#     user_address = f'{region} {district} {address}'
#     print(user_address)
#     
# 추가
    user_address = ' '.join(value.strip() for value in [region, district, address or ''] if value.strip())
    gender_text = gender_names[gender]
    status_code = 901
# 기존
#     
#     match gender:
#         case 'male':
#             gender_text = '남'
#         case 'female':
#             gender_text = '여'
#         case 'other':
#             gender_text = '미입력'
#     
# 추가

    try:
    
# 추가
        duplicate = session.exec(text("""
            select user_code from users
            where user_id = :user_id or user_email = :email or user_phone = :phone
            limit 1
        """), params={'user_id': user_id, 'email': email, 'phone': profile_phone}).mappings().fetchone()
        if duplicate != None:
            session.rollback()
            return signup_fail('이미 사용 중인 아이디·이메일·휴대전화 번호가 있습니다.')

        sql_users = text("""
                INSERT INTO users
                (
                    user_name,
                    user_id,
                    user_email,
                    user_pw_hash,
                    user_birth_date,
                    user_gender,
                    user_phone,
                    user_residential_region,
                    user_addr,
                    user_role
                )
                VALUES
                (
                    :user_name,
                    :user_id,
                    :user_email,
                    :user_pw,
                    :user_birth_date,
                    :user_gender,
                    :user_phone,
                    :user_residential_region,
                    :user_addr,
                    :user_role
                )
                """)
        user_result = session.exec(sql_users, params={'user_name': user_name,
                                        'user_id': user_id,
                                        'user_email': email,
                                        'user_pw': hashed,
                                        'user_birth_date': birthdate,
                                        'user_gender': gender_text,
                                        'user_phone': profile_phone,
                                        'user_residential_region': region,
                                        'user_addr': user_address,
                                        'user_role': '일반'
                                        })
        
        user_code = user_result.lastrowid
        
        sql_status = text('''
                          INSERT INTO member_status
                          (
                              user_code,
                              status_code
                          )
                          VALUES
                          (
                              :user_code,
                              :status_code
                          )
                          ''')
        
# 기존
#         print('가입된 user_code:', user_code)
        
        session.exec(sql_status, params={'user_code': user_code,
                                         'status_code': status_code})
        
        # 키, 몸무게 값이 입력됐을 경우
# 기존
#         if not(height == 0.0 and weight == 0.0):
# 추가
        if has_health_info:
            exp = ''
            prefer = 1
            
            sql_basic_health_info = text('''
                                        INSERT INTO basic_health_info
                                        (
                                            user_code,
                                            info_height,
                                            info_weight,
                                            info_bfp,
                                            info_smm,
                                            info_exercise_exp,
                                            info_exercise_years,
                                            info_exercise_avail_time,
                                            info_exercise_prefer,
                                            info_food_goal,
                                            info_exercise_goal,
                                            info_activity
                                        )
                                        VALUES
                                        (
                                            :user_code,
                                            :info_height,
                                            :info_weight,
                                            :info_bfp,
                                            :info_smm,
                                            :info_exercise_exp,
                                            :info_exercise_years,
                                            :info_exercise_avail_time,
                                            :info_exercise_prefer,
                                            :info_food_goal,
                                            :info_exercise_goal,
                                            :info_activity
                                        )
                                        ''')
            
            
            
            if exercise_experience == "beginner":
                exp = 'N'
            elif exercise_experience == "experienced":
                exp = 'Y'
                
            if exercise_time == '아침':
                prefer = 2
            elif exercise_time == '점심':
                prefer = 3
            elif exercise_time == '저녁':
                prefer = 4
            
            basic_health_info_data = {
                'user_code': user_code,
                'info_height': height,
                'info_weight': weight,
                'info_bfp': body_fat,
                'info_smm': muscle_mass,
                'info_exercise_exp': exp,
                'info_exercise_years': exercise_years,
                'info_exercise_avail_time': exercise_duration,
                'info_exercise_prefer': prefer,
                'info_food_goal': meal_goal,
                'info_exercise_goal': exercise_goal,
                'info_activity': activity_level
                }
            
            basic_health_info_result = session.exec(
                sql_basic_health_info,
                params=basic_health_info_data
                )
            
            info_code = basic_health_info_result.lastrowid
            
# 기존
#             print('생성된 info_code:', info_code)
            
            sql_exercise_days = text('''
                                     INSERT INTO health_info_days
                                     (
                                         info_code,
                                         exercise_day_code
                                     )
                                     VALUES
                                     (
                                         :info_code,
                                         :exercise_day_code
                                     )
                                     ''')
            for day in exercise_days:
                day_name = ''
                match day:
                    case 'mon':
                        day_name = '월요일'
                    case 'tue':
                        day_name = '화요일'
                    case 'wed':
                        day_name = '수요일'
                    case 'thu':
                        day_name = '목요일'
                    case 'fri':
                        day_name = '금요일'
                    case 'sat':
                        day_name = '토요일'
                    case 'sun':
                        day_name = '일요일'
                
                sql_day_code = text('''
                                    select exercise_day_code
                                    from exercise_days
                                    where exercise_day_name = :day
                                    ''')
                day_code = session.exec(sql_day_code, params={'day':day_name}).mappings().fetchone()
# 추가
                if day_code == None:
                    raise ValueError('운동 가능 요일을 다시 선택해주세요.')
                        
                session.exec(
                    sql_exercise_days,
                    params={
                        'info_code': info_code,
                        'exercise_day_code': day_code['exercise_day_code']
                    })
            
# 기존
#             sql_exercise_places = text('''
#                                        INSERT INTO health_info_places
#                                        (
#                                            info_code,
#                                            exercise_place_code
#                                        )
#                                        VALUES
#                                        (
#                                            :info_code,
#                                            :exercise_place_code
#                                        )
#                                        ''')
#             
# 추가
            # 기준 테이블은 조회만 하고, 기존 회원 브릿지에 코드만 저장합니다.
            for place in exercise_place:
# 기존
#                 
#                 sql_place_code = text('''
#                                       select exercise_place_code
#                                       from exercise_places
#                                       where exercise_place_name = :place
#                                       ''')
#                 place_code = session.exec(sql_place_code, params={'place': place}).mappings().fetchone()
#                 
#                 if place_code == None:
#                     sql_add_place = text('''
#                                          INSERT INTO exercise_places
#                                          (
#                                             exercise_place_name
#                                          )
#                                          VALUES
#                                          (
#                                             :place
#                                          )
#                                          ''') 
#                     add_place_result = session.exec(sql_add_place, params={'place':place})
#                     
#                     place_code = add_place_result.lastrowid
#                     
#                 session.exec(
#                     sql_exercise_places,
#                     params={
#                         'info_code':info_code,
#                         'exercise_place_code': place_code
#                     }
#                 )
#                 
#             sql_exercise_equipment = text('''
#                                           INSERT INTO health_info_equip
#                                           (
#                                               info_code,
#                                               exercise_equip_code
#                                           )
#                                           VALUES
#                                           (
#                                               :info_code,
#                                               :exercise_equip_code
#                                           )
#                                           ''')
#             
# 추가
                if not place.isdigit():
                    raise ValueError('등록된 운동 장소를 선택해주세요.')
                row = session.exec(text("""
                    select exercise_place_code from exercise_places
                    where exercise_place_code = :code
                """), params={'code': int(place)}).mappings().fetchone()
                if row == None:
                    raise ValueError('등록된 운동 장소를 선택해주세요.')
                session.exec(text("""
                    insert into health_info_places (info_code, exercise_place_code)
                    values (:info_code, :code)
                """), params={'info_code': info_code, 'code': row['exercise_place_code']})

            for equip in exercise_equipment:
# 기존
#                 sql_equip_code = text('''
#                                         select exercise_equip_code
#                                         from exercise_equipment
#                                         where exercise_equip_name = :equip
#                                         ''')
#                 equip_code = session.exec(sql_equip_code, params={'equip': equip}).mappings().fetchone()
#                 
#                 if equip_code == None:
#                     sql_add_equip = text('''
#                                          INSERT INTO exercise_equipment
#                                          (
#                                             exercise_equip_name
#                                          )
#                                          VALUES
#                                          (
#                                             :equip
#                                          )
#                                          ''') 
#                     add_equip_result = session.exec(sql_add_equip, params={'equip':equip})
#                     
#                     equip_code = add_equip_result.lastrowid
#                     
#                 session.exec(
#                     sql_exercise_equipment,
#                     params={
#                         'info_code':info_code,
#                         'exercise_equip_code': equip_code
#                     }
#                 )
#         
#     except Exception as e:
# 추가
                if not equip.isdigit():
                    raise ValueError('등록된 운동 기구를 선택해주세요.')
                row = session.exec(text("""
                    select exercise_equip_code from exercise_equipment
                    where exercise_equip_code = :code
                """), params={'code': int(equip)}).mappings().fetchone()
                if row == None:
                    raise ValueError('등록된 운동 기구를 선택해주세요.')
                session.exec(text("""
                    insert into health_info_equip (info_code, exercise_equip_code)
                    values (:info_code, :code)
                """), params={'info_code': info_code, 'code': row['exercise_equip_code']})

            history_result = session.exec(text("""
                insert into record_health_info (
                    info_code, record_info_height, record_info_weight,
                    record_info_bfp, record_info_smm, record_info_exercise_exp,
                    record_info_exercise_avail_time, record_info_exercise_prefer,
                    record_info_food_goal, record_info_exercise_goal, record_info_activity
                )
                select info_code, info_height, info_weight, info_bfp, info_smm,
                    info_exercise_exp, info_exercise_avail_time, info_exercise_prefer,
                    info_food_goal, info_exercise_goal, info_activity
                from basic_health_info where info_code = :info_code
            """), params={'info_code': info_code})
            record_info_code = history_result.lastrowid
            session.exec(text("""
                insert into record_health_info_days (record_info_code, exercise_day_code)
                select :record_info_code, exercise_day_code from health_info_days
                where info_code = :info_code
            """), params={'record_info_code': record_info_code, 'info_code': info_code})
            session.exec(text("""
                insert into record_health_info_equip (record_info_code, exercise_equip_code)
                select :record_info_code, exercise_equip_code from health_info_equip
                where info_code = :info_code
            """), params={'record_info_code': record_info_code, 'info_code': info_code})
            session.exec(text("""
                insert into record_health_info_places (record_info_code, exercise_place_code)
                select :record_info_code, exercise_place_code from health_info_places
                where info_code = :info_code
            """), params={'record_info_code': record_info_code, 'info_code': info_code})

        session.commit()
    except IntegrityError:
        session.rollback()
# 기존
#         print('회원가입 에러:', e)
#         raise
#         
#     session.commit()
# 추가
        return signup_fail('중복되거나 올바르지 않은 회원정보가 있습니다. 입력값을 확인해주세요.')
    except ValueError as error:
        session.rollback()
        return signup_fail(str(error))
    except Exception:
        session.rollback()
        return signup_fail('회원가입을 완료하지 못했습니다. 다시 시도해주세요.')

# 기존
#     print('회원 등록 완료')
#     return RedirectResponse(
#         url='/auth/signup/complete',
#         status_code=303
#     )
# 추가
    return RedirectResponse('/auth/signup/complete', status_code=303)
