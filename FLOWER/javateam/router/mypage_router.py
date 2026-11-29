from pathlib import Path
from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse

from sqlmodel import create_engine, Session
from sqlalchemy import URL, text
from config import MARIADB_HOST, MARIADB_PORT, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE, OCTOMO_API_KEY, GMAIL_ID, GMAIL_PW

from datetime import date, timedelta, datetime
from dateutil.relativedelta import relativedelta

from email.message import EmailMessage

from password_utils import crypt, verify_password

import smtplib

import random
import requests

from route_log import route_enter

BASE_DIR = Path(__file__).resolve().parent.parent

router = APIRouter(prefix="/mypage")
templates = Jinja2Templates(directory=BASE_DIR)

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=MARIADB_USER,
    password=MARIADB_PASSWORD,
    host=MARIADB_HOST,
    port=MARIADB_PORT,
    database=MARIADB_DATABASE,
)
engine = create_engine(DATABASE_URL, echo=True)

def get_session():
    with Session(engine) as session :
        yield session

@router.get('/account')
def account(
    request: Request,
    session: Session = Depends(get_session)):

    route_enter('마이페이지 | 회원정보 조회')

    current_user_code = request.session.get('user_code')

    if current_user_code == None:
        return RedirectResponse('/auth/login', status_code=303)

    sql_account = text('''
        select u.*, ug.exercise_goal_weekly_count, ug.exercise_goal_minutes,
            ug.meal_goal_kcal, ug.meal_goal_description, ug.goal_updated_at
        from users u
        left join user_goals ug on u.user_code = ug.user_code
        where u.user_code = :user_code
    ''')

    result_account = session.execute(sql_account,{
        'user_code' : current_user_code
    }).mappings().fetchone()

    if result_account == None:
        request.session.clear()
        return RedirectResponse('/auth/login', status_code=303)

    phone = result_account['user_phone'] or ''
    masked_phone = phone[:4] + '****' + phone[8:]

    email = (result_account['user_email'] or '').split('@')

    if len(email) < 2:
        email = ['', '']

    len_cnt = 4

    if len(email[0]) <= 4:
        len_cnt = len(email[0]) - 1

    masked = ''
    for i in range(len(email[0][len_cnt:])):
        masked += '*'

    masked_email = email[0][:len_cnt] + masked + '@' + email[1]
    # print(masked_email)

    masked_pw = '•' * 8

    return templates.TemplateResponse(request, 'pages/mypage/account.html',{
        'result_account' : result_account,
        'masked_phone' : masked_phone,
        'masked_email' : masked_email,
        'masked_pw' : masked_pw,
        'today': date.today().isoformat(),
        'account_error' : request.session.pop('account_error', ''),
        'account_message' : request.session.pop('account_message', '')
    })

@router.post('/account/update')
def account_update(
    request:Request,
    user_name: str | None = Form(),
    user_phone: str | None = Form(),
    user_birth_date: date | None = Form(),
    user_gender: str | None = Form(),
    user_residential_region: str | None = Form(),
    user_addr: str | None = Form(),
    session: Session = Depends(get_session)
):

    route_enter('마이페이지 | 회원정보 수정')

    current_user_code = request.session.get('user_code')

    if current_user_code == None:
        return RedirectResponse('/auth/login', status_code=303)

    phone = user_phone.strip().replace('-', '')

    if (not phone.isascii() or not phone.isdigit()
        or len(phone) != 11 or not phone.startswith('010')):
        return {'detail' : '휴대전화 번호는 010으로 시작하는 숫자 11자리로 입력해 주세요.'}
    
    if not date(1900, 1, 1) <= user_birth_date <= date.today():
        return {'detail' : '생년월일은 1900년 1월 1일부터 오늘까지 입력해 주세요.'}

    user_phone = phone[:3] + '-' + phone[3:7] + '-' + phone[7:]

    sql_update = text('''
        update users
        set user_name = :user_name,
            user_phone = :user_phone,
            user_birth_date = :user_birth_date,
            user_gender = :user_gender,
            user_residential_region = :user_residential_region,
            user_addr = :user_addr
        where user_code = :user_code
    ''')

    session.execute(sql_update,{
        'user_name': user_name,
        'user_phone':user_phone, 
        'user_birth_date':user_birth_date,
        'user_gender':user_gender,
        'user_residential_region':user_residential_region,
        'user_addr':user_addr,
        'user_code' : current_user_code
    })

    session.commit()

    return RedirectResponse(url='/mypage/account',status_code=303)

@router.post('/account/sms/code')
def mypage_sms_code():

    route_enter('마이페이지 | 휴대폰 인증번호 발급')

    temp = []

    while len(temp) < 6 :
        temp.append(str(random.randint(0,9)))

    checkCode = ''.join(temp)
    # print(checkCode)

    return {
        'checkCode' : checkCode
    }

@router.post('/account/sms/send')
async def mypage_sms_send(request:Request):

    route_enter('마이페이지 | 휴대폰 문자 인증 확인')

    chkData = await request.json()
    phone_num = chkData.get('phoneNum').replace('-', '')
    checkCode = chkData.get('checkCode')

    # print(phone_num)
    # print(checkCode)

    url = 'https://api.octoverse.kr/octomo/v1/public/message/exists'

    headers = {
        'Accept': 'application/json',
        'Authorization': f'Octomo {OCTOMO_API_KEY}',
        'Content-Type': 'application/json'
    }

    data = {
        'mobileNum': phone_num,
        'text': checkCode
    }

    response = requests.post(
        url,
        headers=headers,
        json=data
    )

    # print(response.text)

    return {
        'response' : response.json()
    }

@router.post('/account/email/code')
async def account_email_code(
    request:Request,
    session: Session = Depends(get_session)):

    route_enter('마이페이지 | 이메일 변경 비밀번호 확인')

    data = await request.json()
    # print(data['changePassword'])

    user_code = request.session.get('user_code')
    changePassword = data['changePassword']

    sql_check = text('''
        SELECT user_pw_hash
        FROM users
        WHERE user_code = :user_code
    ''')

    result_check = session.execute(sql_check, {
        'user_code': user_code
    }).mappings().fetchone()

    if (
        result_check != None
        and verify_password(changePassword, result_check['user_pw_hash'])
    ):
        return {'status': 'success'}

    return {'status': 'failed'}

@router.post('/account/email/send')
async def account_email_send(request:Request):

    route_enter('마이페이지 | 이메일 인증번호 발송')

    data = await request.json()
    
    # print(data)
    # print(data['changeEmail'])

    temp = []
    while len(temp) < 6 :
        temp.append(str(random.randint(0,9)))

    checkCode = ''.join(temp)
    # print(checkCode)

    email = data['changeEmail']

    msg = EmailMessage()

    msg['Subject'] = '[JAVA | 나에게 맞는 건강한 하루] 인증번호입니다.'
    msg['From'] = GMAIL_ID
    msg['To'] = email

    msg.set_content(f'''
    JAVA 이메일 변경 인증번호입니다.

    인증번호 : {checkCode}
    ''')

    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as connection:
        connection.starttls()
        connection.login(
            user=GMAIL_ID,
            password=GMAIL_PW
        )
        connection.send_message(msg)

    return {
        'checkCode' : checkCode
    }

@router.post('/account/email/update')
def account_email_update(
    request:Request,
    new_email:str = Form(),
    session: Session = Depends(get_session)
):
    route_enter('마이페이지 | 이메일 변경 저장')
    
    current_user_code = request.session.get('user_code')

    sql_update = text('''
        update users
        set user_email = :new_email
        where user_code = :user_code
    ''')

    session.execute(sql_update,{
        'new_email' : new_email,
        'user_code' : current_user_code
    })

    session.commit()

    return RedirectResponse('/mypage/account', status_code=303)

@router.post('/account/password/check')
async def account_password_check(
    request:Request,
    session: Session = Depends(get_session)):

    route_enter('마이페이지 | /account/password/check')

    data = await request.json()
    # print(data)

    currentUserCode = request.session.get('user_code', None)
    currentPassword = data.get('currentPassword', None)

    # print(currentUserCode)
    # print(currentPassword)

    sql_pw_chk = text('''
        select * from users
        where user_code = :currentUserCode
    ''')

    result_pw_chk = session.execute(sql_pw_chk,{
        'currentUserCode' : currentUserCode
    }).mappings().fetchone()

    # print(result_pw_chk)
    # print(verify_password(currentPassword, result_pw_chk['user_pw_hash']))

    isVerify = verify_password(currentPassword, result_pw_chk['user_pw_hash'])

    if isVerify == False :
        return {
            'status' : 'failed',
            'status_msg' : '현재 비밀번호가 틀렸습니다. \n비밀번호를 다시 입력해주세요.'
        }
    else : 
        return {
            'status' : 'success',
            'status_msg' : '현재 비밀번호가 일치합니다. \n새 비밀번호를 입력해주세요.'
        }

@router.post('/account/password/update')
async def account_password_update(request:Request, session:Session = Depends(get_session)):
    route_enter('마이페이지 | 비밀번호 변경 저장')

    currentUserCode = request.session.get('user_code')

    if currentUserCode == None:
        return RedirectResponse('/auth/login', status_code=303)

    data = await request.form()
    currentPassword = data.get('current_password', '')
    newPassword = data.get('new_password', '')
    newPasswordConfirm = data.get('new_password_confirm', '')

    if newPassword.strip() == '' or len(newPassword) < 8 or len(newPassword) > 16:
        request.session['account_error'] = '새 비밀번호는 8자부터 16자까지 입력해주세요.'
        return RedirectResponse('/mypage/account', status_code=303)

    if newPassword != newPasswordConfirm:
        request.session['account_error'] = '새 비밀번호와 확인이 일치하지 않습니다.'
        return RedirectResponse('/mypage/account', status_code=303)

    sql_check = text('''
        select user_pw_hash from users
        where user_code = :user_code
    ''')

    result_check = session.execute(sql_check, {
        'user_code' : currentUserCode
    }).mappings().fetchone()

    if result_check == None:
        request.session.clear()
        return RedirectResponse('/auth/login', status_code=303)

    if currentPassword == '' or verify_password(currentPassword, result_check['user_pw_hash']) == False:
        request.session['account_error'] = '현재 비밀번호가 일치하지 않습니다.'
        return RedirectResponse('/mypage/account', status_code=303)

    sql_update = text('''
        update users set user_pw_hash = :password
        where user_code = :user_code
    ''')

    session.execute(sql_update, {
        'password' : crypt(newPassword),
        'user_code' : currentUserCode
    })
    session.commit()
    request.session['account_message'] = '비밀번호가 변경되었습니다.'
    return RedirectResponse('/mypage/account', status_code=303)

@router.post('/goals/exercise')
async def mypage_godls_exercise(
    request:Request,
    session:Session = Depends(get_session)):

    route_enter('마이페이지 | /goals/exercise')

    data = await request.form()

    user_code = request.session.get('user_code', None)

    if user_code == None:
        return RedirectResponse('/auth/login', status_code=303)

    weekly_text = data.get('exercise_goal_weekly_count', '').strip()
    minutes_text = data.get('exercise_goal_minutes', '').strip()

    try:
        int(weekly_text)
        int(minutes_text)
    except (ValueError, TypeError):
        request.session['account_error'] = '운동 횟수와 시간을 정수로 입력해주세요.'
        return RedirectResponse('/mypage/account', status_code=303)

    weekly_count = data.get('exercise_goal_weekly_count')
    minutes = data.get('exercise_goal_minutes')

    sql_exercise_goal = text('''
        INSERT INTO user_goals (
            user_code,
            exercise_goal_weekly_count,
            exercise_goal_minutes
        )
        VALUES (
            :user_code,
            :weekly_count,
            :minutes
        )
        ON DUPLICATE KEY UPDATE
            exercise_goal_weekly_count = VALUES(exercise_goal_weekly_count),
            exercise_goal_minutes = VALUES(exercise_goal_minutes),
            goal_updated_at = CURRENT_TIMESTAMP;
    ''')

    session.execute(sql_exercise_goal, {
        'user_code' : user_code,
        'weekly_count' : weekly_count,
        'minutes' : minutes
    })

    session.commit()

    return RedirectResponse('/mypage/account', status_code=303)

@router.post('/goals/meal')
async def mypage_goals_meal(request:Request, session:Session = Depends(get_session)):
    route_enter('마이페이지 | /goals/meal')

    data = await request.form()

    user_code = request.session.get('user_code', None)

    if user_code == None:
        return RedirectResponse('/auth/login', status_code=303)

    kcal_text = data.get('meal_goal_kcal', '').strip()
    number_text = kcal_text.replace('.', '', 1).replace('-', '', 1)

    if kcal_text == '' or not number_text.isascii() or not number_text.isdigit():
        request.session['account_error'] = '목표 열량을 숫자로 입력해주세요.'
        return RedirectResponse('/mypage/account', status_code=303)

    try:
        float(kcal_text)
    except (ValueError, TypeError):
        request.session['account_error'] = '목표 열량을 숫자로 입력해주세요.'
        return RedirectResponse('/mypage/account', status_code=303)

    kcal = data.get('meal_goal_kcal')
    description = data.get('meal_goal_description')

    sql_meal_goal = text('''
        INSERT INTO user_goals (
            user_code,
            meal_goal_kcal,
            meal_goal_description
        )
        VALUES (
            :user_code,
            :kcal,
            :description
        )
        ON DUPLICATE KEY UPDATE
            meal_goal_kcal = VALUES(meal_goal_kcal),
            meal_goal_description = VALUES(meal_goal_description),
            goal_updated_at = CURRENT_TIMESTAMP
    ''')

    session.execute(sql_meal_goal,{
        'user_code' : user_code,
        'kcal' : kcal,
        'description' : description
    })

    session.commit()

    return RedirectResponse('/mypage/account', status_code=303)


@router.get('/health/records')
def health_records(
    request: Request,
    page: int = 1,
    period: str ='all',
    session: Session = Depends(get_session)
):
    route_enter('마이페이지 | 건강 기록 조회')

    if page < 1:
        page = 1

    page_view = (page * 5) - 5

    now = datetime.now()

    oneMonth = now - relativedelta(months=1)
    threeMonth = now - relativedelta(months=3)
    print(oneMonth)
    print(threeMonth)

    if period == '1' :
        start_date = oneMonth
    elif period == '3' :
        start_date = threeMonth
    else :
        period = 'all'
        start_date = None

    currentUser = request.session.get('user_code')

    if currentUser == None:
        return RedirectResponse('/auth/login', status_code=303)

    sql_basic_health = text('''
        select * from basic_health_info
        where user_code = :user_code
    ''')

    result_basic = session.execute(sql_basic_health,{
        'user_code' : currentUser
    }).mappings().fetchone()

    bmi = None

    if result_basic != None:
        height = result_basic['info_height']
        weight = result_basic['info_weight']

        if height != None and weight != None and height > 0:
            bmi = round(weight / ((height / 100) ** 2), 2)

    sql_health_records = text('''
        SELECT *
        FROM health_records
        WHERE user_code = :user_code
        AND (:start_date IS NULL OR health_occurred_at >= :start_date)
        ORDER BY health_occurred_at DESC, health_record_code DESC
        limit :page_view, 5
    ''')

    result_health_records = session.execute(sql_health_records, {
        'user_code': currentUser,
        'page_view' : page_view,
        'start_date' : start_date
    }).mappings().fetchall()

    sql_page = text('''
        SELECT count(*) as pageCount
        FROM health_records
        WHERE user_code = :user_code
        AND (:start_date IS NULL OR health_occurred_at >= :start_date)
    ''')

    pages = session.execute(sql_page,{
        'user_code' : currentUser,
        'start_date' : start_date
    }).mappings().fetchone()

    page_count = pages['pageCount']

    total_page = int(page_count / 5)

    if page_count % 5 != 0:
        total_page += 1    

    return templates.TemplateResponse(request,'pages/mypage/health-records.html',{
        'result_basic' : result_basic,
        'result_health_records' : result_health_records,
        'bmi' : bmi,
        'page_view' : page_view,
        'total_page' : total_page,
        'page' : page,
        'period' : period
    })

@router.post('/health/records/save')
async def health_records_save(request:Request, session:Session = Depends(get_session)):

    route_enter('마이페이지 | /health/records/save')

    data = await request.form()

    currentUser = request.session.get('user_code')

    if currentUser == None:
        return RedirectResponse('/auth/login', status_code=303)

    bmi = None
    now = datetime.now()

    height_text = data.get('health_record_height')
    weight_text = data.get('health_record_weight')

    try:
        height = float(height_text)
        weight = float(weight_text)
    except (ValueError, TypeError):
        return {'detail' : '신장과 체중을 숫자로 입력해주세요.'}

    if height <= 0 or weight <= 0:
        return {'detail' : '신장과 체중은 0보다 커야 합니다.'}

    bmi = round(weight / ((height / 100) ** 2), 2)

    record_code = data.get('health_record_code')

    params = {
        'user_code': currentUser,
        'health_occurred_at': data.get('health_occurred_at'),
        'health_record_content': data.get('health_record_content'),
        'health_record_height': height,
        'health_record_weight': weight,
        'health_record_bfp': data.get('health_record_bfp') or None,
        'health_record_bmi': bmi,
        'health_record_smm': data.get('health_record_smm') or None
    }

    if record_code == None or record_code == '':
        # 추가
        sql_save = text('''
            INSERT INTO health_records (
                user_code,
                health_recorded_at,
                health_occurred_at,
                health_record_content,
                health_record_status,
                health_record_height,
                health_record_weight,
                health_record_bfp,
                health_record_bmi,
                health_record_smm
            )
            VALUES (
                :user_code,
                :health_recorded_at,
                :health_occurred_at,
                :health_record_content,
                '기록완료',
                :health_record_height,
                :health_record_weight,
                :health_record_bfp,
                :health_record_bmi,
                :health_record_smm
            )
        ''')

        params['health_recorded_at'] = now

    else:
        # 수정할 기록 번호 검증
        try:
            record_code = int(record_code)
        except (ValueError, TypeError):
            return {'detail' : '기록 번호가 올바르지 않습니다.'}

        # 로그인한 회원의 기록인지 확인
        sql_check = text('''
            SELECT health_record_code
            FROM health_records
            WHERE health_record_code = :record_code
            AND user_code = :user_code
        ''')

        existing_record = session.execute(sql_check, {
            'record_code': record_code,
            'user_code': currentUser
        }).mappings().fetchone()

        if existing_record == None:
            raise HTTPException(
                status_code=404,
                detail='수정할 기록을 찾을 수 없습니다.'
            )

        sql_save = text('''
            UPDATE health_records
            SET health_occurred_at = :health_occurred_at,
                health_record_content = :health_record_content,
                health_record_height = :health_record_height,
                health_record_weight = :health_record_weight,
                health_record_bfp = :health_record_bfp,
                health_record_bmi = :health_record_bmi,
                health_record_smm = :health_record_smm
            WHERE health_record_code = :record_code
            AND user_code = :user_code
        ''')

        params['record_code'] = record_code

    session.execute(sql_save, params)
    session.commit()

    return RedirectResponse('/mypage/health/records', status_code=303)

@router.post('/health/modal/data')
async def health_modal_data(request:Request, session:Session = Depends(get_session)):
    route_enter('마이페이지 | /health/modal/data')

    data = await request.json()
    # print(data)
    print(data.get('recordCode'))

    recordCode = data.get('recordCode')
    currentUser = request.session.get('user_code')

    if currentUser == None:
        return RedirectResponse('/auth/login', status_code=303)

    sql_modal_data = text('''
        select * from health_records
        where health_record_code = :recordCode
        and user_code = :currentUser
    ''')

    result_data = session.execute(sql_modal_data,{
        'recordCode' : recordCode,
        'currentUser' : currentUser
    }).mappings().fetchone()

    if result_data == None:
        raise HTTPException(
            status_code=404,
            detail='기록을 찾을 수 없습니다.'
        )

    return {
        'result_data': dict(result_data)
    }
# @router.get('/health/records')
# def health_records(
#     request: Request,
#     session: Session = Depends(get_session)
# ):
#     route_enter('마이페이지 | 건강 기록 조회')

#     currentUser = request.session.get('user_code')

#     if currentUser == None:
#         return RedirectResponse('/auth/login', status_code=303)

#     sql_basic = text('''
#         SELECT *
#         FROM basic_health_info
#         WHERE user_code = :user_code
#     ''')
#     result_basic = session.execute(sql_basic, {'user_code': currentUser}).mappings().fetchone()

#     selected_equip_codes = []
#     selected_day_codes = []
#     selected_place_codes = []

#     if result_basic != None:
#         info_code = result_basic['info_code']

#         sql_equip = text('''
#             SELECT exercise_equip_code
#             FROM health_info_equip
#             WHERE info_code = :info_code
#         ''')
#         equip_rows = session.execute(sql_equip, {'info_code': info_code}).mappings().fetchall()

#         sql_day = text('''
#             SELECT exercise_day_code
#             FROM health_info_days
#             WHERE info_code = :info_code
#         ''')
#         day_rows = session.execute(sql_day, {'info_code': info_code}).mappings().fetchall()

#         sql_place = text('''
#             SELECT exercise_place_code
#             FROM health_info_places
#             WHERE info_code = :info_code
#         ''')
#         place_rows = session.execute(sql_place, {'info_code': info_code}).mappings().fetchall()

#         selected_equip_codes = [ row['exercise_equip_code'] for row in equip_rows ]
#         selected_day_codes = [ row['exercise_day_code'] for row in day_rows ]
#         selected_place_codes = [ row['exercise_place_code'] for row in place_rows ]

#     sql_exercise_equipment = text('''
#         SELECT *
#         FROM exercise_equipment
#         ORDER BY exercise_equip_code
#     ''')
#     exercise_equipment = session.execute(sql_exercise_equipment).mappings().fetchall()

#     sql_exercise_days = text('''
#         SELECT *
#         FROM exercise_days
#         ORDER BY exercise_day_code
#     ''')
#     exercise_days = session.execute(sql_exercise_days).mappings().fetchall()

#     sql_exercise_places = text('''
#         SELECT *
#         FROM exercise_places
#         ORDER BY exercise_place_code
#     ''')
#     exercise_places = session.execute(sql_exercise_places).mappings().fetchall()

#     return templates.TemplateResponse(request,'pages/mypage/health-records.html',{
#         'result_basic': result_basic,
#         'exercise_equipment': exercise_equipment,
#         'exercise_days': exercise_days,
#         'exercise_places': exercise_places,
#         'selected_equip_codes': selected_equip_codes,
#         'selected_day_codes': selected_day_codes,
#         'selected_place_codes': selected_place_codes
#     })

@router.get('/exercise/records')
def exercise_records(
    request:Request,
    page:int = 1,
    period:str = 'all',
    plan_page:int = 1,
    plan_status:str = 'pending',
    session:Session = Depends(get_session)
):
    route_enter('마이페이지 | 운동 기록 조회')

    currentUser = request.session.get('user_code')

    if currentUser == None:
        return RedirectResponse('/auth/login', status_code=303)

    if period == '1':
        start_date = datetime.now() - relativedelta(months=1)
    elif period == '3':
        start_date = datetime.now() - relativedelta(months=3)
    else:
        period = 'all'
        start_date = None

    sql_page = text('''
        select count(*) as pageCount
        from exercise_records
        where user_code = :user_code
        and (:start_date is null or exercise_occurred_at >= :start_date)
    ''')

    pages = session.execute(sql_page, {
        'user_code' : currentUser,
        'start_date' : start_date
    }).mappings().fetchone()

    page_count = pages['pageCount']
    total_page = int(page_count / 5)

    if page_count % 5 != 0:
        total_page += 1

    if total_page < 1:
        total_page = 1

    if page < 1:
        page = 1
    elif page > total_page:
        page = total_page

    page_view = (page * 5) - 5

    sql_records = text('''
        select * from exercise_records
        where user_code = :user_code
        and (:start_date is null or exercise_occurred_at >= :start_date)
        order by exercise_occurred_at desc, exercise_record_code desc
        limit :page_view, 5
    ''')

    result_records = session.execute(sql_records, {
        'user_code' : currentUser,
        'start_date' : start_date,
        'page_view' : page_view
    }).mappings().fetchall()

    if plan_status not in ['pending', 'done', 'all']:
        plan_status = 'pending'

    sql_plan_count = text('''
        select count(*) as plan_count
        from exercise_plans p
        left join exercise_records r on (
            p.exercise_plan_code = r.exercise_plan_code
            and p.user_code = r.user_code
        )
        where p.user_code = :user_code
        and p.is_active = 1
        and (
            :plan_status = 'all'
            or (
                :plan_status = 'pending'
                and r.exercise_record_code is null
            )
            or (
                :plan_status = 'done'
                and r.exercise_record_code is not null
            )
        )
    ''')

    result_plan_count = session.execute(sql_plan_count, {
        'user_code' : currentUser,
        'plan_status' : plan_status
    }).mappings().fetchone()

    plan_count = result_plan_count['plan_count']

    plan_total_page = int(plan_count / 3)

    if plan_count % 3 != 0:
        plan_total_page += 1

    if plan_total_page < 1:
        plan_total_page = 1

    if plan_page < 1:
        plan_page = 1
    elif plan_page > plan_total_page:
        plan_page = plan_total_page

    plan_offset = (plan_page * 3) - 3

    sql_plans = text('''
        select p.*, r.exercise_record_code as linked_record_code
        from exercise_plans p
        left join exercise_records r on (
            p.exercise_plan_code = r.exercise_plan_code
            and p.user_code = r.user_code
        )
        where p.user_code = :user_code
        and p.is_active = 1
        and (
            :plan_status = 'all'
            or (
                :plan_status = 'pending'
                and r.exercise_record_code is null
            )
            or (
                :plan_status = 'done'
                and r.exercise_record_code is not null
            )
        )
        order by p.planned_date desc, p.exercise_plan_code desc
        limit :plan_offset, 3
    ''')

    result_plans = session.execute(sql_plans, {
        'user_code' : currentUser,
        'plan_status' : plan_status,
        'plan_offset' : plan_offset
    }).mappings().fetchall()

    sql_goal = text('''
        select * from user_goals
        where user_code = :user_code
    ''')

    result_goal = session.execute(sql_goal, {
        'user_code' : currentUser
    }).mappings().fetchone()

    if result_goal == None:
        result_goal = {}

    today = datetime.now().replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=7)

    sql_week = text('''
        select count(*) as weekly_done
        from exercise_records
        where user_code = :user_code
        and exercise_record_status = '완료'
        and exercise_occurred_at >= :week_start
        and exercise_occurred_at < :week_end
    ''')

    result_week = session.execute(sql_week, {
        'user_code' : currentUser,
        'week_start' : week_start,
        'week_end' : week_end
    }).mappings().fetchone()

    achievement = None
    weekly_goal = result_goal.get('exercise_goal_weekly_count')

    if weekly_goal != None and weekly_goal > 0:
        achievement = round(
            result_week['weekly_done'] / weekly_goal * 100
        )

    return templates.TemplateResponse(
        request, 'pages/mypage/exercise-records.html', {
            'result_exercise_records' : result_records,
            'exercise_plans' : result_plans,
            'result_goal' : result_goal,
            'weekly_done' : result_week['weekly_done'],
            'achievement' : achievement,
            'page' : page,
            'period' : period,
            'total_page' : total_page,
            'plan_page' : plan_page,
            'plan_status' : plan_status,
            'plan_count' : plan_count,
            'plan_total_page' : plan_total_page
        }
    )

@router.post('/exercise/modal/data')
async def exercise_modal_data(
    request:Request,
    session:Session = Depends(get_session)
):
    route_enter('마이페이지 | /exercise/modal/data')

    currentUser = request.session.get('user_code')

    if currentUser == None:
        raise HTTPException(status_code=401, detail='로그인이 필요합니다.')

    data = await request.json()

    try:
        recordCode = int(data.get('recordCode'))
    except (ValueError, TypeError):
        return {'detail' : '기록 번호를 확인해주세요.'}

    sql_modal = text('''
        select * from exercise_records
        where exercise_record_code = :recordCode
        and user_code = :user_code
    ''')

    result_data = session.execute(sql_modal, {
        'recordCode' : recordCode,
        'user_code' : currentUser
    }).mappings().fetchone()

    if result_data == None:
        raise HTTPException(status_code=404, detail='기록을 찾을 수 없습니다.')

    return {
        'result_data' : dict(result_data)
    }


@router.post('/exercise/plan/data')
async def exercise_plan_data(
    request:Request,
    session:Session = Depends(get_session)
):
    route_enter('마이페이지 | /exercise/plan/data')

    currentUser = request.session.get('user_code')

    if currentUser == None:
        raise HTTPException(status_code=401, detail='로그인이 필요합니다.')

    data = await request.json()

    try:
        planCode = int(data.get('planCode'))
    except (ValueError, TypeError):
        return {'detail' : '계획 번호를 확인해주세요.'}

    sql_plan = text('''
        select p.* from exercise_plans p
        where p.exercise_plan_code = :planCode
        and p.user_code = :user_code
        and p.is_active = 1
        and not exists (
            select 1 from exercise_records r
            where r.exercise_plan_code = p.exercise_plan_code
        )
    ''')

    result_data = session.execute(sql_plan, {
        'planCode' : planCode,
        'user_code' : currentUser
    }).mappings().fetchone()

    if result_data == None:
        raise HTTPException(
            status_code=404,
            detail='이미 기록했거나 조회할 수 없는 계획입니다.'
        )

    return {
        'result_data' : dict(result_data)
    }


@router.post('/exercise/records/save')
async def exercise_records_save(
    request:Request,
    session:Session = Depends(get_session)
):
    route_enter('마이페이지 | /exercise/records/save')

    data = await request.form()
    currentUser = request.session.get('user_code')

    if currentUser == None:
        return RedirectResponse('/auth/login', status_code=303)

    recordCode = data.get('exercise_record_code')
    planCode = data.get('exercise_plan_code')

    try:
        if recordCode == None or recordCode == '':
            recordCode = None
        else:
            recordCode = int(recordCode)

        if planCode == None or planCode == '':
            planCode = None
        else:
            planCode = int(planCode)

        minutes = int(data.get('exercise_record_time'))

    except (ValueError, TypeError):
        return {'detail' : '기록 번호와 운동 시간을 확인해주세요.'}

    if minutes < 1 or minutes > 1440:
        return {'detail' : '운동 시간은 1~1440분으로 입력해주세요.'}

    occurred = data.get('exercise_occurred_at')
    exercise_type = data.get('exercise_record_type', '').strip()
    content = data.get('exercise_record_content', '').strip()
    equipment = data.get('exercise_record_equip', '').strip()

    if not occurred or not exercise_type or not content:
        return {'detail' : '운동 일시, 유형, 내용을 입력해주세요.'}

    if len(exercise_type) > 100 or len(equipment) > 255 or len(content) > 5000:
        return {'detail' : '입력한 내용의 길이를 확인해주세요.'}

    if recordCode != None:
        sql_check = text('''
            select * from exercise_records
            where exercise_record_code = :recordCode
            and user_code = :user_code
        ''')

        result_check = session.execute(sql_check, {
            'recordCode' : recordCode,
            'user_code' : currentUser
        }).mappings().fetchone()

        if result_check == None:
            raise HTTPException(
                status_code=404,
                detail='수정할 운동 기록이 없습니다.'
            )

        # 수정할 때에는 기존 계획 연결을 유지
        planCode = result_check['exercise_plan_code']

    elif planCode != None:
        sql_plan = text('''
            select p.* from exercise_plans p
            where p.exercise_plan_code = :planCode
            and p.user_code = :user_code
            and p.is_active = 1
            and not exists (
                select 1 from exercise_records r
                where r.exercise_plan_code = p.exercise_plan_code
            )
        ''')

        result_plan = session.execute(sql_plan, {
            'planCode' : planCode,
            'user_code' : currentUser
        }).mappings().fetchone()

        if result_plan == None:
            return {'detail' : '이미 기록했거나 사용할 수 없는 운동 계획입니다.'}

    if recordCode == None:
        sql_save = text('''
            insert into exercise_records (
                user_code,
                exercise_plan_code,
                exercise_recorded_at,
                exercise_occurred_at,
                exercise_record_type,
                exercise_record_content,
                exercise_record_time,
                exercise_record_equip,
                exercise_record_status
            )
            values (
                :user_code,
                :planCode,
                :recorded_at,
                :occurred,
                :exercise_type,
                :content,
                :minutes,
                :equipment,
                '완료'
            )
        ''')

        session.execute(sql_save, {
            'user_code' : currentUser,
            'planCode' : planCode,
            'recorded_at' : datetime.now(),
            'occurred' : occurred,
            'exercise_type' : exercise_type,
            'content' : content,
            'minutes' : minutes,
            'equipment' : equipment
        })

    else:
        sql_save = text('''
            update exercise_records
            set exercise_occurred_at = :occurred,
                exercise_record_type = :exercise_type,
                exercise_record_content = :content,
                exercise_record_time = :minutes,
                exercise_record_equip = :equipment
            where exercise_record_code = :recordCode
            and user_code = :user_code
        ''')

        session.execute(sql_save, {
            'occurred' : occurred,
            'exercise_type' : exercise_type,
            'content' : content,
            'minutes' : minutes,
            'equipment' : equipment,
            'recordCode' : recordCode,
            'user_code' : currentUser
        })

    session.commit()

    return RedirectResponse('/mypage/exercise/records', status_code=303)

@router.get('/meal/records')
def meal_records(
    request:Request,
    page:int = 1,
    period:str = 'all',
    plan_page:int = 1,
    plan_status:str = 'pending',
    session:Session = Depends(get_session)
):
    route_enter('마이페이지 | 식단 기록 조회')

    currentUser = request.session.get('user_code')

    if currentUser == None:
        return RedirectResponse('/auth/login', status_code=303)

    if period == '1':
        start_date = datetime.now() - relativedelta(months=1)
    elif period == '3':
        start_date = datetime.now() - relativedelta(months=3)
    else:
        period = 'all'
        start_date = None

    sql_page = text('''
        select count(*) as pageCount
        from meal_records
        where user_code = :user_code
        and (:start_date is null or meal_occurred_at >= :start_date)
    ''')

    pages = session.execute(sql_page, {
        'user_code' : currentUser,
        'start_date' : start_date
    }).mappings().fetchone()

    page_count = pages['pageCount']
    total_page = int(page_count / 5)

    if page_count % 5 != 0:
        total_page += 1

    if total_page < 1:
        total_page = 1

    if page < 1:
        page = 1
    elif page > total_page:
        page = total_page

    page_view = (page * 5) - 5

    sql_records = text('''
        select * from meal_records
        where user_code = :user_code
        and (:start_date is null or meal_occurred_at >= :start_date)
        order by meal_occurred_at desc, meal_record_code desc
        limit :page_view, 5
    ''')

    result_records = session.execute(sql_records, {
        'user_code' : currentUser,
        'start_date' : start_date,
        'page_view' : page_view
    }).mappings().fetchall()

    if plan_status not in ['pending', 'done', 'all']:
        plan_status = 'pending'

    sql_plan_count = text('''
        select count(*) as plan_count
        from meal_plans p
        left join meal_records r on (
            p.meal_plan_code = r.meal_plan_code
            and p.user_code = r.user_code
        )
        where p.user_code = :user_code
        and p.is_active = 1
        and (
            :plan_status = 'all'
            or (:plan_status = 'pending' and r.meal_record_code is null)
            or (:plan_status = 'done' and r.meal_record_code is not null)
        )
    ''')

    result_plan_count = session.execute(sql_plan_count, {
        'user_code' : currentUser,
        'plan_status' : plan_status
    }).mappings().fetchone()

    plan_count = result_plan_count['plan_count']
    plan_total_page = int(plan_count / 3)

    if plan_count % 3 != 0:
        plan_total_page += 1

    if plan_total_page < 1:
        plan_total_page = 1

    if plan_page < 1:
        plan_page = 1
    elif plan_page > plan_total_page:
        plan_page = plan_total_page

    plan_offset = (plan_page * 3) - 3

    sql_plans = text('''
        select p.*, r.meal_record_code as linked_record_code
        from meal_plans p
        left join meal_records r on (
            p.meal_plan_code = r.meal_plan_code
            and p.user_code = r.user_code
        )
        where p.user_code = :user_code
        and p.is_active = 1
        and (
            :plan_status = 'all'
            or (:plan_status = 'pending' and r.meal_record_code is null)
            or (:plan_status = 'done' and r.meal_record_code is not null)
        )
        order by p.planned_date desc, p.meal_plan_code desc
        limit :plan_offset, 3
    ''')

    result_plans = session.execute(sql_plans, {
        'user_code' : currentUser,
        'plan_status' : plan_status,
        'plan_offset' : plan_offset
    }).mappings().fetchall()

    sql_goal = text('''
        select * from user_goals
        where user_code = :user_code
    ''')

    result_goal = session.execute(sql_goal, {
        'user_code' : currentUser
    }).mappings().fetchone()

    if result_goal == None:
        result_goal = {}

    today = datetime.now().replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    tomorrow = today + timedelta(days=1)

    print('오늘 집계 시작:', today)
    print('오늘 집계 종료:', tomorrow)

    sql_today = text('''
        select coalesce(sum(i.foods_kcal), 0) as today_kcal
        from meal_records r
        join meal_record_items i on (
            r.meal_record_code = i.meal_record_code
        )
        where r.user_code = :user_code
        and r.meal_occurred_at >= :today
        and r.meal_occurred_at < :tomorrow
    ''')

    result_today = session.execute(sql_today, {
        'user_code' : currentUser,
        'today' : today,
        'tomorrow' : tomorrow
    }).mappings().fetchone()

    sql_unknown = text('''
        select count(*) as unknown_food_count
        from meal_records r
        join meal_record_items i on (
            r.meal_record_code = i.meal_record_code
        )
        where r.user_code = :user_code
        and r.meal_occurred_at >= :today
        and r.meal_occurred_at < :tomorrow
        and i.foods_kcal is null
    ''')

    result_unknown = session.execute(sql_unknown, {
        'user_code' : currentUser,
        'today' : today,
        'tomorrow' : tomorrow
    }).mappings().fetchone()

    unknown_food_count = result_unknown['unknown_food_count']

    remaining_kcal = None
    kcal_goal = result_goal.get('meal_goal_kcal')

    if kcal_goal != None:
        remaining_kcal = (
            float(kcal_goal) - float(result_today['today_kcal'])
        )

    return templates.TemplateResponse(
        request, 'pages/mypage/meal-records.html', {
            'result_meal_records' : result_records,
            'meal_plans' : result_plans,
            'result_goal' : result_goal,
            'today_kcal' : result_today['today_kcal'],
            'unknown_food_count' : unknown_food_count,
            'remaining_kcal' : remaining_kcal,
            'page' : page,
            'period' : period,
            'total_page' : total_page,
            'plan_page' : plan_page,
            'plan_status' : plan_status,
            'plan_count' : plan_count,
            'plan_total_page' : plan_total_page
        }
    )

@router.post('/meal/modal/data')
async def meal_modal_data(
    request:Request,
    session:Session = Depends(get_session)
):
    route_enter('마이페이지 | /meal/modal/data')

    currentUser = request.session.get('user_code')

    if currentUser == None:
        raise HTTPException(status_code=401, detail='로그인이 필요합니다.')

    data = await request.json()

    try:
        recordCode = int(data.get('recordCode'))
    except (ValueError, TypeError):
        return {'detail' : '기록 번호를 확인해주세요.'}

    sql_modal = text('''
        select * from meal_records
        where meal_record_code = :recordCode
        and user_code = :user_code
    ''')

    result_data = session.execute(sql_modal, {
        'recordCode' : recordCode,
        'user_code' : currentUser
    }).mappings().fetchone()

    if result_data == None:
        raise HTTPException(status_code=404, detail='기록을 찾을 수 없습니다.')

    sql_items = text('''
        select * from meal_record_items
        where meal_record_code = :recordCode
        order by meal_record_id
    ''')

    result_items = session.execute(sql_items, {
        'recordCode' : recordCode
    }).mappings().fetchall()

    items = []

    for row in result_items:
        items.append(dict(row))

    return {
        'result_data' : dict(result_data),
        'result_items' : items
    }


@router.post('/meal/plan/data')
async def meal_plan_data(
    request:Request,
    session:Session = Depends(get_session)
):
    route_enter('마이페이지 | /meal/plan/data')

    currentUser = request.session.get('user_code')

    if currentUser == None:
        raise HTTPException(status_code=401, detail='로그인이 필요합니다.')

    data = await request.json()

    try:
        planCode = int(data.get('planCode'))
    except (ValueError, TypeError):
        return {'detail' : '계획 번호를 확인해주세요.'}

    sql_plan = text('''
        select p.* from meal_plans p
        where p.meal_plan_code = :planCode
        and p.user_code = :user_code
        and p.is_active = 1
        and not exists (
            select 1 from meal_records r
            where r.meal_plan_code = p.meal_plan_code
        )
    ''')

    result_data = session.execute(sql_plan, {
        'planCode' : planCode,
        'user_code' : currentUser
    }).mappings().fetchone()

    if result_data == None:
        raise HTTPException(
            status_code=404,
            detail='이미 기록했거나 조회할 수 없는 계획입니다.'
        )

    return {
        'result_data' : dict(result_data)
    }


@router.post('/meal/records/save')
async def meal_records_save(
    request:Request,
    session:Session = Depends(get_session)
):
    route_enter('마이페이지 | /meal/records/save')

    data = await request.form()
    currentUser = request.session.get('user_code')

    if currentUser == None:
        return RedirectResponse('/auth/login', status_code=303)

    recordCode = data.get('meal_record_code')
    planCode = data.get('meal_plan_code')

    try:
        if recordCode == None or recordCode == '':
            recordCode = None
        else:
            recordCode = int(recordCode)

        if planCode == None or planCode == '':
            planCode = None
        else:
            planCode = int(planCode)

    except (ValueError, TypeError):
        return {'detail' : '기록 번호를 확인해주세요.'}

    occurred = data.get('meal_occurred_at')
    category = data.get('meal_record_category')
    content = data.get('meal_record_content', '').strip()

    if not occurred or category not in ['아침', '점심', '저녁', '간식']:
        return {'detail' : '식사 일시와 구분을 확인해주세요.'}

    if len(content) > 5000:
        return {'detail' : '메모는 5000자 이하로 입력해주세요.'}

    old_items = {}

    if recordCode != None:
        sql_check = text('''
            select * from meal_records
            where meal_record_code = :recordCode
            and user_code = :user_code
        ''')

        result_check = session.execute(sql_check, {
            'recordCode' : recordCode,
            'user_code' : currentUser
        }).mappings().fetchone()

        if result_check == None:
            raise HTTPException(
                status_code=404,
                detail='수정할 식사 기록이 없습니다.'
            )

        planCode = result_check['meal_plan_code']

        sql_old_items = text('''
            select * from meal_record_items
            where meal_record_code = :recordCode
        ''')

        result_old_items = session.execute(sql_old_items, {
            'recordCode' : recordCode
        }).mappings().fetchall()

        for row in result_old_items:
            old_items[row['meal_record_id']] = row

    elif planCode != None:
        sql_plan = text('''
            select p.* from meal_plans p
            where p.meal_plan_code = :planCode
            and p.user_code = :user_code
            and p.is_active = 1
            and not exists (
                select 1 from meal_records r
                where r.meal_plan_code = p.meal_plan_code
            )
        ''')

        result_plan = session.execute(sql_plan, {
            'planCode' : planCode,
            'user_code' : currentUser
        }).mappings().fetchone()

        if result_plan == None:
            return {'detail' : '이미 기록했거나 사용할 수 없는 식단 계획입니다.'}

    item_codes = data.getlist('meal_record_id')
    names = data.getlist('foods_name')
    servings = data.getlist('foods_serving')
    units = data.getlist('foods_serving_unit')
    kcals = data.getlist('foods_kcal')

    if len(names) == 0 or not (
        len(names) == len(item_codes) == len(servings) == len(units) == len(kcals)
    ):
        return {'detail' : '음식 입력 항목을 확인해주세요.'}

    foods = []
    keep_codes = []

    for i in range(len(names)):
        name = names[i].strip()
        unit = units[i].strip() or None

        if name == '' or len(name) > 255 or (
            unit != None and len(unit) > 20
        ):
            return {'detail' : '음식명과 단위를 확인해주세요.'}

        try:
            if item_codes[i] == '':
                itemCode = None
            else:
                itemCode = int(item_codes[i])

            if servings[i] == '':
                serving = None
            else:
                serving = float(servings[i])

            if kcals[i] == '':
                kcal = None
            else:
                kcal = float(kcals[i])

        except (ValueError, TypeError):
            return {'detail' : '섭취량과 열량을 숫자로 입력해주세요.'}

        if serving != None and not (
            serving > 0 and serving <= 99999999
        ):
            return {'detail' : '섭취량을 확인해주세요.'}

        if kcal != None and not (
            kcal >= 0 and kcal <= 99999999
        ):
            return {'detail' : '열량을 확인해주세요.'}

        if itemCode != None:
            if itemCode not in old_items or itemCode in keep_codes:
                return {'detail' : '음식 기록 번호가 올바르지 않습니다.'}

            keep_codes.append(itemCode)
            old = old_items[itemCode]

            old_serving = None
            old_kcal = None

            if old['foods_serving'] != None:
                old_serving = float(old['foods_serving'])

            if old['foods_kcal'] != None:
                old_kcal = float(old['foods_kcal'])

            # 기존 상세 영양정보가 있는 음식인지 확인
            has_nutrition = False

            nutrition_columns = [
                'food_id',
                'foods_carbohydrate_g',
                'foods_protein_g',
                'foods_fat_g',
                'foods_sugar_g',
                'foods_sodium_mg',
                'foods_fiber_g'
            ]

            for column in nutrition_columns:
                if old[column] != None:
                    has_nutrition = True

            if has_nutrition:
                if (
                    name != old['foods_name']
                    or unit != old['foods_serving_unit']
                    or serving != old_serving
                    or kcal != old_kcal
                ):
                    return {'detail' : '영양정보가 연결된 음식은 삭제 후 새 음식으로 추가해주세요.'}

        foods.append({
            'itemCode' : itemCode,
            'name' : name,
            'serving' : serving,
            'unit' : unit,
            'kcal' : kcal
        })

    try:
        if recordCode == None:
            sql_save = text('''
                insert into meal_records (
                    user_code,
                    meal_plan_code,
                    meal_recorded_at,
                    meal_occurred_at,
                    meal_record_content,
                    meal_record_category,
                    meal_record_status
                )
                values (
                    :user_code,
                    :planCode,
                    :recorded_at,
                    :occurred,
                    :content,
                    :category,
                    '기록완료'
                )
            ''')

            session.execute(sql_save, {
                'user_code' : currentUser,
                'planCode' : planCode,
                'recorded_at' : datetime.now(),
                'occurred' : occurred,
                'content' : content,
                'category' : category
            })

            # 방금 추가한 식사 번호를 가져와 음식들을 연결
            sql_new_code = text('''
                select last_insert_id() as meal_record_code
            ''')

            result_new_code = session.execute(
                sql_new_code
            ).mappings().fetchone()

            recordCode = result_new_code['meal_record_code']

        else:
            sql_save = text('''
                update meal_records
                set meal_occurred_at = :occurred,
                    meal_record_content = :content,
                    meal_record_category = :category
                where meal_record_code = :recordCode
                and user_code = :user_code
            ''')

            session.execute(sql_save, {
                'occurred' : occurred,
                'content' : content,
                'category' : category,
                'recordCode' : recordCode,
                'user_code' : currentUser
            })

        for food in foods:
            if food['itemCode'] == None:
                sql_food = text('''
                    insert into meal_record_items (
                        meal_record_code,
                        foods_name,
                        foods_serving,
                        foods_serving_unit,
                        foods_kcal,
                        foods_is_estimated
                    )
                    values (
                        :recordCode,
                        :name,
                        :serving,
                        :unit,
                        :kcal,
                        1
                    )
                ''')

                session.execute(sql_food, {
                    'recordCode' : recordCode,
                    'name' : food['name'],
                    'serving' : food['serving'],
                    'unit' : food['unit'],
                    'kcal' : food['kcal']
                })

            else:
                sql_food = text('''
                    update meal_record_items
                    set foods_name = :name,
                        foods_serving = :serving,
                        foods_serving_unit = :unit,
                        foods_kcal = :kcal
                    where meal_record_id = :itemCode
                    and meal_record_code = :recordCode
                ''')

                session.execute(sql_food, {
                    'name' : food['name'],
                    'serving' : food['serving'],
                    'unit' : food['unit'],
                    'kcal' : food['kcal'],
                    'itemCode' : food['itemCode'],
                    'recordCode' : recordCode
                })

        # 화면에서 삭제한 음식만 DB에서도 삭제
        for itemCode in old_items:
            if itemCode not in keep_codes:
                sql_delete = text('''
                    delete from meal_record_items
                    where meal_record_id = :itemCode
                    and meal_record_code = :recordCode
                ''')

                session.execute(sql_delete, {
                    'itemCode' : itemCode,
                    'recordCode' : recordCode
                })

        session.commit()

    except Exception:
        session.rollback()
        raise

    return RedirectResponse('/mypage/meal/records', status_code=303)

# 추가: 내 게시글·댓글 목록과 원문 연결. 기존 테이블만 조회합니다.
def my_board_activity(request: Request, session: Session, page: int, mode: str):
    user_code = request.session.get('user_code')
    if user_code == None:
        return RedirectResponse('/auth/login', status_code=303)
    if mode == 'posts':
        count_sql = text('select count(*) from board_posts where user_code = :user_code')
        list_sql = text("""
            select bp.board_code, bp.category_code, bp.board_title, bp.board_created_at,
                bc.category_name,
                (select count(*) from comments c where c.board_code = bp.board_code
                 and trim(c.comment_content) <> :deleted) as comment_count,
                (select count(*) from board_posts newer where newer.category_code = bp.category_code
                 and newer.board_code > bp.board_code) as newer_count
            from board_posts bp join board_categories bc using(category_code)
            where bp.user_code = :user_code
            order by bp.board_code desc limit 10 offset :offset
        """)
    else:
        count_sql = text("""
            select count(*) from comments c join board_posts bp using(board_code)
            where c.user_code = :user_code and trim(c.comment_content) <> :deleted
        """)
        list_sql = text("""
            select c.comment_code, c.comment_content, c.comment_created_at,
                bp.board_code, bp.category_code, bp.board_title, bc.category_name,
                (select count(*) from board_posts newer where newer.category_code = bp.category_code
                 and newer.board_code > bp.board_code) as newer_count
            from comments c join board_posts bp using(board_code)
            join board_categories bc using(category_code)
            where c.user_code = :user_code and trim(c.comment_content) <> :deleted
            order by c.comment_code desc limit 10 offset :offset
        """)
    params = {'user_code': user_code, 'deleted': '삭제된 댓글입니다.'}
    total = session.execute(count_sql, params).scalar() or 0
    total_pages = max(1, (total + 9) // 10)
    page = min(max(1, page), total_pages)
    params['offset'] = (page - 1) * 10
    rows = session.execute(list_sql, params).mappings().fetchall()
    items = []
    for row in rows:
        item = dict(row)
        category = {903: 'health', 904: 'exercise', 905: 'meal'}.get(item['category_code'])
        if category == None:
            continue
        board_page = item['newer_count'] // 10 + 1
        item['board_url'] = f"/board/{category}/{board_page}?board_code={item['board_code']}"
        if mode == 'comments':
            item['board_url'] += f"&comment_code={item['comment_code']}"
        items.append(item)
    return templates.TemplateResponse(request, 'pages/mypage/board-activity.html', {
        'mode': mode, 'items': items, 'total': total, 'page': page, 'total_pages': total_pages,
    })

@router.get('/posts')
def my_posts(request: Request, page: int = 1, session: Session = Depends(get_session)):
    route_enter('마이페이지 | 내가 쓴 게시글')
    return my_board_activity(request, session, page, 'posts')

@router.get('/comments')
def my_comments(request: Request, page: int = 1, session: Session = Depends(get_session)):
    route_enter('마이페이지 | 내가 쓴 댓글')
    return my_board_activity(request, session, page, 'comments')
