from pathlib import Path
from fastapi import APIRouter, Request, Depends, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse

from sqlmodel import create_engine, Session
from sqlalchemy import URL, text
from config import MARIADB_HOST, MARIADB_PORT, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE, GMAIL_ID, GMAIL_PW

from email.message import EmailMessage

from datetime import date, timedelta

import smtplib
import random
import requests

from route_log import route_enter

BASE_DIR = Path(__file__).resolve().parent.parent

router = APIRouter(prefix="/dashboard")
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

@router.get('/index')
def index(
    request: Request,
    session: Session = Depends(get_session)):

    route_enter('대시보드 | 건강 요약·기록 조회')

    # isLogin = request.session.get('isLogin', None)
    login_user_code = request.session.get('user_code', None)
    login_user_id = request.session.get('user_id', None)

    if login_user_code == None or login_user_id == None:
        return RedirectResponse('/auth/login', status_code=303)

    sql = text('''
        select * from users u
        left join health_records hr on (u.user_code = hr.user_code)
        where u.user_code = :login_user_code
        and u.user_id = :login_user_id
        order by hr.health_occurred_at desc
        limit 1;
    ''')

    result = session.execute(sql, {
        'login_user_code' : login_user_code,
        'login_user_id' : login_user_id
    })
    loginUser = result.mappings().fetchone()

    if loginUser == None:
        request.session.clear()
        return RedirectResponse('/auth/login', status_code=303)

    request.session['layout_user_name'] = loginUser['user_name']

    request.session['layout_user_role'] = loginUser['user_role']
    request.session['user_role'] = loginUser['user_role']

    weight = loginUser['health_record_weight']
    height = loginUser['health_record_height']
    bmi = loginUser['health_record_bmi']

    request.session['layout_user_weight'] = (
        float(weight) if weight != None else None
    )
    request.session['layout_user_height'] = (
        float(height) if height != None else None
    )
    request.session['layout_user_bmi'] = (
        float(bmi) if bmi != None else None
    )

    today = date.today()
    start_date = today - timedelta(days=6)
    end_date = today + timedelta(days=1)

    sql_health_info = text('''
        select * from users u
        left join health_records hr on (u.user_code = hr.user_code)
        where u.user_code = :login_user_code
        and u.user_id = :login_user_id
        and hr.health_occurred_at >= :start_date
        and hr.health_occurred_at < :end_date
        ORDER BY hr.health_occurred_at DESC, hr.health_record_code DESC
    ''')

    result_health_info = session.execute(sql_health_info, {
        'login_user_code' : login_user_code,
        'login_user_id' : login_user_id,
        'start_date' : start_date,
        'end_date' : end_date
    })
    userHealthInfo = list(reversed(result_health_info.mappings().fetchall()))

    # chartRecords = [
    #     row for row in userHealthInfo
    #     if row['health_record_weight'] != None
    # ]

    # chartDots = []
    # chartPoints = ''
    # userInfoDate = []

    # if chartRecords:
    #     first_weight = float(chartRecords[0]['health_record_weight'])
    #     count = len(chartRecords)

    #     for index, row in enumerate(chartRecords):
    #         weight = float(row['health_record_weight'])

    #         # 기록 개수에 맞춰 가로 25~535 사이에 균등 배치
    #         x = 25 + index * 510 / (count - 1) if count > 1 else 280
    #         y = 75 + (first_weight - weight) * 30

    #         chartDots.append({'x': round(x, 1), 'y': round(y, 1)})
    #         userInfoDate.append(row['health_occurred_at'].strftime('%m/%d'))

    #     chartPoints = ' '.join(
    #         f"{dot['x']},{dot['y']}" for dot in chartDots
    #     )

    # 그래프에는 날짜별 마지막 체중 기록 하나만 사용
    # userHealthInfo는 현재 오래된 기록 → 최신 기록 순서입니다.
    daily_records = {}

    for row in userHealthInfo:
        if row["health_record_weight"] == None:
            continue

        record_date = row["health_occurred_at"].date()
        daily_records[record_date] = row

    chartRecords = [
        daily_records[record_date]
        for record_date in sorted(daily_records)
    ]

    chartDots = []
    chartPoints = ""
    chartDates = []

    if chartRecords:
        weights = [
            float(row["health_record_weight"])
            for row in chartRecords
        ]

        # 위아래 여백을 포함하여 SVG 안에 표시
        min_weight = min(weights) - 0.5
        max_weight = max(weights) + 0.5
        weight_range = max_weight - min_weight

        count = len(chartRecords)

        for index, row in enumerate(chartRecords):
            weight = float(row["health_record_weight"])

            # 가로 좌표: 25 ~ 535
            x = (
                25 + index * 510 / (count - 1)
                if count > 1
                else 280
            )

            # 세로 좌표: 30 ~ 120, 체중이 높을수록 위에 표시
            y = 120 - ((weight - min_weight) / weight_range) * 90

            chartDots.append({
                "x": round(x, 1),
                "y": round(y, 1),
            })

            chartDates.append(
                row["health_occurred_at"].strftime("%m/%d")
            )

        chartPoints = " ".join(
            f"{dot['x']},{dot['y']}"
            for dot in chartDots
        )

    # print('login_user_code :', login_user_code)
    # print('login_user_id :', login_user_id)
    # print('userHealthInfo :', userHealthInfo)

    userInfoDate = []
    userInfoDateWeek = []
    # userInfoWeightWeek = []

    userHealthWeeks = []

    for i in userHealthInfo :
        userInfoDate.append(i['health_occurred_at'].strftime('%m/%d'))
        userInfoDateWeek.append(i['health_occurred_at'].strftime('%m월 %d일'))
        # userInfoWeightWeek.append(i['health_record_weight'])

        userHealthWeeks.append(f'{i['health_occurred_at'].strftime('%m월 %d일')} · 체중 {i['health_record_weight']} kg')

    # print('userHealthWeeks : ', userHealthWeeks)

    sql_exercise_info = text('''
        select * from users u
        left join exercise_records er on (u.user_code = er.user_code)
        where u.user_code = :login_user_code
        and u.user_id = :login_user_id
        and er.exercise_occurred_at >= :start_date
        and er.exercise_occurred_at < :end_date
        order by er.exercise_occurred_at desc
    ''')

    result_exercise_info = session.execute(sql_exercise_info, {
        'login_user_code' : login_user_code,
        'login_user_id' : login_user_id,
        'start_date' : start_date,
        'end_date' : end_date  
    })
    userExerciseInfo = list(reversed(result_exercise_info.mappings().fetchall()))

    # print('userExerciseInfo : ', userExerciseInfo)

    # userExerciseTotalMin = 0
    userExerciseWeeks = []
    # userExerciseMin = []

    for i in userExerciseInfo :
        userExerciseWeeks.append(f'{i['exercise_occurred_at'].strftime('%m월 %d일')} · {i['exercise_record_content']} · {i['exercise_record_time']}분 ({i['exercise_record_type']})')

    weekdays = ['월', '화', '수', '목', '금', '토', '일']

    # userExerciseDay = []

    # for i in userExerciseInfo :
    #     occurred_at = i['exercise_occurred_at']
    #     userExerciseDay.append(weekdays[occurred_at.weekday()])

    userExerciseDay = []
    userExerciseMinutes = []

    for i in range(7):
        day = start_date + timedelta(days=i)
        total_minutes = 0

        for record in userExerciseInfo:
            if record['exercise_occurred_at'].date() == day:
                total_minutes += record['exercise_record_time'] or 0

        userExerciseDay.append(weekdays[day.weekday()])
        userExerciseMinutes.append(total_minutes)

    userExerciseTotalMin = sum(userExerciseMinutes)

    sql_meal_info = text('''
        select * from users u
        join meal_records mr on (u.user_code = mr.user_code)
        left join meal_record_items mri on (mr.meal_record_code = mri.meal_record_code) 
        where u.user_code = :login_user_code
        and u.user_id = :login_user_id
        and mr.meal_occurred_at >= :start_date
        and mr.meal_occurred_at < :end_date
        order by mr.meal_occurred_at desc
    ''')

    result_meal_info = session.execute(sql_meal_info, {
        'login_user_code' : login_user_code,
        'login_user_id' : login_user_id,
        'start_date' : start_date,
        'end_date' : end_date
    })
    userMealInfo = list(reversed(result_meal_info.mappings().fetchall()))

    userMealWeeks = []

    meal_codes = []

    for i in userMealInfo:
        if i['meal_record_code'] not in meal_codes:
            meal_codes.append(i['meal_record_code'])
            userMealWeeks.append(
                i['meal_occurred_at'].strftime('%m월 %d일') + ' · '
                + (i['meal_record_category'] or '식사') + ' · '
                + (i['meal_record_content'] or '식단 기록')
            )

    health = loginUser
    exercise_minutes = userExerciseTotalMin or 0
    health_weeks = userHealthWeeks or []
    exercise_weeks = userExerciseWeeks or []
    meal_weeks = userMealWeeks or []
    exercise_values = userExerciseMinutes or []
    exercise_scale = max([60] + exercise_values)
    weight_min = 0
    weight_max = 0

    if chartRecords:
        weight_min = min_weight
        weight_max = max_weight

    return templates.TemplateResponse(request, 'pages/dashboard/index.html',{
        'health' : health,
        'exercise_minutes' : exercise_minutes,
        'health_weeks' : health_weeks,
        'exercise_weeks' : exercise_weeks,
        'meal_weeks' : meal_weeks,
        'exercise_values' : exercise_values,
        'exercise_scale' : exercise_scale,
        'weight_min' : weight_min,
        'weight_max' : weight_max,
        'loginUser' : loginUser,
        'userHealthInfo' : userHealthInfo,
        'userInfoDate' : userInfoDate,
        'userInfoDateWeek' : userInfoDateWeek,
        'userExerciseDay' : userExerciseDay,
        'userExerciseMinutes' : userExerciseMinutes,
        'userExerciseTotalMin' : userExerciseTotalMin,
        'userExerciseInfo' : userExerciseInfo,
        'userHealthWeeks' : userHealthWeeks,
        'userExerciseWeeks' : userExerciseWeeks,
        'userMealWeeks': userMealWeeks,
        'chartRecords' : chartRecords,
        'chartDots' : chartDots,
        'chartPoints' : chartPoints,
        "chartDates": chartDates
    })