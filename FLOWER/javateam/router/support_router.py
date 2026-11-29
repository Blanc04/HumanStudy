from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse

from pathlib import Path

from sqlmodel import create_engine, Session
from sqlalchemy import URL, text

from config import MARIADB_HOST, MARIADB_PORT, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE

from datetime import date, timedelta, datetime

from route_log import route_enter

BASE_DIR = Path(__file__).resolve().parent.parent

router = APIRouter(prefix="/support")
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

@router.get('/faq')
def faq(
    request: Request,
    page: int = 1,
    category: str | None = None,
    keyword: str | None = None,
    session: Session = Depends(get_session)):

    route_enter('고객센터 | FAQ 목록 조회')

    category = category.strip() if category else None

    if page < 1:
        page = 1

    page_view = (page * 10) - 10

    sql_faq = text('''
        select * from faqs f
        where f.faq_is_published = 1
        and (
            f.faq_question like :keyword
            or f.faq_answer like :keyword)
        and (:category is null or f.faq_category = :category)
        order by f.faq_code desc
        limit :page_view, 10
    ''')

    search_keyword = f'%{keyword or ""}%'

    result_faqs = session.execute(sql_faq,{
        'keyword': search_keyword,
        'category': category,
        'page_view': page_view
    }).mappings().fetchall()

    sql_page = text('''
        select count(*) as pageCount
        from faqs f
        where f.faq_is_published = 1
        and (f.faq_question like :keyword
            or f.faq_answer like :keyword)
        and (:category is null or f.faq_category = :category)
    ''')

    pages = session.execute(sql_page, {
        'keyword': search_keyword,
        'category' : category
    }).mappings().fetchone()

    # print(pages['pageCount'])

    page_count = pages['pageCount']

    total_page = int(page_count / 10)

    if page_count % 10 != 0:
        total_page += 1

    return templates.TemplateResponse(request, 'pages/support/faq.html',{
        'result_faqs' : result_faqs,
        'keyword': keyword,
        'category' : category,
        'page' : page,
        'total_page' : total_page
    })

@router.get('/inquiries')
def inquiries(
    request: Request,
    page: int = 1,
    status: int | None = None,
    keyword: str | None = None,
    mine: int = 0,
    session: Session = Depends(get_session)
):

    route_enter('고객센터 | 문의 목록 조회')
    
    current_user_code = request.session.get('user_code')

    if current_user_code == None:
        return RedirectResponse('/auth/login', status_code=303)

    sql_user = text('''
        SELECT user_role
        FROM users
        WHERE user_code = :user_code
    ''')

    current_user = session.execute(sql_user, {
        'user_code': current_user_code
    }).mappings().fetchone()

    if current_user == None:
        return RedirectResponse('/auth/login', status_code=303)

    is_admin = current_user['user_role'] == '관리자'
    mine = mine == 1

    if page < 1:
        page = 1

    page_view = (page - 1) * 10
    keyword = keyword.strip() if keyword else ''

    where_sql = '''
        WHERE sr.category_code = 901
          AND (:status IS NULL OR sr.support_status_code = :status)
          AND (:mine = 0 OR sr.user_code = :current_user_code)
          AND (:has_keyword = 0 OR (
                  (
                      vc.visibility_name = '공개'
                      OR sr.user_code = :current_user_code
                      OR :is_admin = 1
                  )
                  AND (
                      sr.support_title LIKE :keyword
                      OR sr.support_content LIKE :keyword
                      OR sr.support_answer LIKE :keyword
                  )
              )
          )
    '''

    params = {
        'status': status,
        'mine': int(mine),
        'current_user_code': current_user_code,
        'is_admin': int(is_admin),
        'has_keyword': int(bool(keyword)),
        'keyword': f'%{keyword}%'
    }

    sql_inquiries = text('''
        SELECT
            sr.support_code,
            sr.user_code,
            sr.support_title,
            sr.support_content,
            sr.support_answer,
            sr.support_asked_at,
            sr.support_answered_at,
            bc.category_name,
            u.user_name,
            vc.visibility_name,
            ssc.support_status_name,
            ssc.support_status_code
        FROM support_requests sr
        JOIN users u ON u.user_code = sr.user_code
        JOIN visibility_codes vc
            ON vc.visibility_code = sr.visibility_code
        JOIN board_categories bc
            ON bc.category_code = sr.category_code
        JOIN support_status_codes ssc
            ON ssc.support_status_code = sr.support_status_code
    ''' + where_sql + '''
        ORDER BY sr.support_code DESC
        LIMIT :page_view, 10
    ''')

    rows = session.execute(sql_inquiries, {
        **params,
        'page_view': page_view
    }).mappings().fetchall()

    result_support = []

    for row in rows:
        support = dict(row)

        support['can_view'] = (
            support['visibility_name'] == '공개'
            or support['user_code'] == current_user_code
            or is_admin
        )

        if not support['can_view']:
            support['support_title'] = None
            support['support_content'] = None
            support['support_answer'] = None
            support['support_answered_at'] = None

        result_support.append(support)

    sql_page = text('''
        SELECT COUNT(*) AS pageCount
        FROM support_requests sr
        JOIN users u ON u.user_code = sr.user_code
        JOIN visibility_codes vc
            ON vc.visibility_code = sr.visibility_code
        JOIN board_categories bc
            ON bc.category_code = sr.category_code
        JOIN support_status_codes ssc
            ON ssc.support_status_code = sr.support_status_code
    ''' + where_sql)

    pages = session.execute(sql_page, params).mappings().fetchone()
    page_count = pages['pageCount']

    total_page = int(page_count / 10)

    if page_count % 10 != 0:
        total_page += 1

    return templates.TemplateResponse(
        request,
        'pages/support/inquiries.html',
        {
            'result_support': result_support,
            'can_view_full_names': is_admin,
            'keyword': keyword,
            'status': status,
            'mine': mine,
            'page': page,
            'total_page': total_page
        }
    )

@router.post('/inquiries/create')
def inquiries_create(
    request:Request,
    support_title:str | None = Form(),
    support_content: str | None = Form(),
    visibility: str | None = Form(),
    session: Session = Depends(get_session)):

    route_enter('고객센터 | 문의 등록')

    write_user_code = request.session.get('user_code')

    sql_inquiries_create = text('''
        insert into support_requests (
            user_code,
            category_code,
            support_status_code,
            visibility_code,
            support_title,
            support_asked_at,
            support_content
        )
        values (
            :user_code,
            901,
            901,
            :visibility_code,
            :support_title,
            :support_asked_at,
            :support_content
        )
    ''')

    visibility_code = 0
    if visibility == 'private' :
        visibility_code = 902
    elif visibility == 'public' :
        visibility_code = 901
    else :
        return {'detail' : '공개 여부를 선택해 주세요.'}

    today = datetime.now()

    session.execute(sql_inquiries_create,{
        'user_code': write_user_code,
        'visibility_code': visibility_code,
        'support_title': support_title,
        'support_asked_at': today,
        'support_content' : support_content
    })

    session.commit()

    return RedirectResponse(url='/support/inquiries',status_code=303)

@router.get('/suggestions')
def suggestions(
    request: Request,
    page: int = 1,
    status: int | None = None,
    keyword: str | None = None,
    mine: int = 0,
    session: Session = Depends(get_session)
):

    route_enter('고객센터 | 건의 목록 조회')
    
    current_user_code = request.session.get('user_code')

    if current_user_code == None:
        return RedirectResponse('/auth/login', status_code=303)

    sql_user = text('''
        SELECT user_role
        FROM users
        WHERE user_code = :user_code
    ''')

    current_user = session.execute(sql_user, {
        'user_code': current_user_code
    }).mappings().fetchone()

    if current_user == None:
        return RedirectResponse('/auth/login', status_code=303)

    is_admin = current_user['user_role'] == '관리자'
    mine = mine == 1

    if page < 1:
        page = 1

    page_view = (page - 1) * 10
    keyword = keyword.strip() if keyword else ''

    where_sql = '''
        WHERE sr.category_code = 902
          AND (:status IS NULL OR sr.support_status_code = :status)
          AND (:mine = 0 OR sr.user_code = :current_user_code)
          AND (
              :has_keyword = 0
              OR (
                  (
                      vc.visibility_name = '공개'
                      OR sr.user_code = :current_user_code
                      OR :is_admin = 1
                  )
                  AND (
                      sr.support_title LIKE :keyword
                      OR sr.support_content LIKE :keyword
                      OR sr.support_answer LIKE :keyword
                  )
              )
          )
    '''

    params = {
        'status': status,
        'mine': int(mine),
        'current_user_code': current_user_code,
        'is_admin': int(is_admin),
        'has_keyword': int(bool(keyword)),
        'keyword': f'%{keyword}%'
    }

    sql_inquiries = text('''
        SELECT
            sr.support_code,
            sr.user_code,
            sr.support_title,
            sr.support_content,
            sr.support_answer,
            sr.support_asked_at,
            sr.support_answered_at,
            bc.category_name,
            u.user_name,
            vc.visibility_name,
            ssc.support_status_name,
            ssc.support_status_code
        FROM support_requests sr
        JOIN users u ON u.user_code = sr.user_code
        JOIN visibility_codes vc
            ON vc.visibility_code = sr.visibility_code
        JOIN board_categories bc
            ON bc.category_code = sr.category_code
        JOIN support_status_codes ssc
            ON ssc.support_status_code = sr.support_status_code
    ''' + where_sql + '''
        ORDER BY sr.support_code DESC
        LIMIT :page_view, 10
    ''')

    rows = session.execute(sql_inquiries, {
        **params,
        'page_view': page_view
    }).mappings().fetchall()

    result_support = []

    for row in rows:
        support = dict(row)

        support['can_view'] = (
            support['visibility_name'] == '공개'
            or support['user_code'] == current_user_code
            or is_admin
        )

        if not support['can_view']:
            support['support_title'] = None
            support['support_content'] = None
            support['support_answer'] = None
            support['support_answered_at'] = None

        result_support.append(support)

    sql_page = text('''
        SELECT COUNT(*) AS pageCount
        FROM support_requests sr
        JOIN users u ON u.user_code = sr.user_code
        JOIN visibility_codes vc
            ON vc.visibility_code = sr.visibility_code
        JOIN board_categories bc
            ON bc.category_code = sr.category_code
        JOIN support_status_codes ssc
            ON ssc.support_status_code = sr.support_status_code
    ''' + where_sql)

    pages = session.execute(sql_page, params).mappings().fetchone()
    page_count = pages['pageCount']

    total_page = int(page_count / 10)

    if page_count % 10 != 0:
        total_page += 1

    return templates.TemplateResponse(
        request,
        'pages/support/suggestions.html',
        {
            'result_support': result_support,
            'can_view_full_names': is_admin,
            'keyword': keyword,
            'status': status,
            'mine': mine,
            'page': page,
            'total_page': total_page
        }
    )

@router.post('/suggestions/create')
def suggestions_create(
    request:Request,
    support_title:str | None = Form(),
    support_content: str | None = Form(),
    visibility: str | None = Form(),
    session: Session = Depends(get_session)):

    route_enter('고객센터 | 건의 등록')

    write_user_code = request.session.get('user_code')

    if write_user_code == None:
        return RedirectResponse('/auth/login', status_code=303)

    sql_inquiries_create = text('''
        insert into support_requests (
            user_code,
            category_code,
            support_status_code,
            visibility_code,
            support_title,
            support_asked_at,
            support_content
        )
        values (
            :user_code,
            902,
            901,
            :visibility_code,
            :support_title,
            :support_asked_at,
            :support_content
        )
    ''')

    visibility_code = 0
    if visibility == 'private' :
        visibility_code = 902
    elif visibility == 'public' :
        visibility_code = 901
    else :
        return {'detail' : '공개 여부를 선택해 주세요.'}

    today = datetime.now()

    session.execute(sql_inquiries_create,{
        'user_code': write_user_code,
        'visibility_code': visibility_code,
        'support_title': support_title,
        'support_asked_at': today,
        'support_content' : support_content
    })

    session.commit()

    return RedirectResponse(url='/support/suggestions',status_code=303)