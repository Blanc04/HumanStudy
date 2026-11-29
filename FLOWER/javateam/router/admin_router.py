from pathlib import Path
from fastapi import APIRouter, Request, Depends, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse

from sqlmodel import create_engine, Session
from sqlalchemy import URL, text
from config import MARIADB_HOST, MARIADB_PORT, MARIADB_USER, MARIADB_PASSWORD, MARIADB_DATABASE

from datetime import date, timedelta, datetime

from fastapi import HTTPException

from route_log import route_enter

BASE_DIR = Path(__file__).resolve().parent.parent

router = APIRouter(prefix="/admin")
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

def check_admin(
    request: Request,
    session: Session = Depends(get_session)
):
    user_code = request.session.get('user_code')

    if user_code == None:
        raise HTTPException(status_code=401, detail='로그인이 필요합니다.')

    sql = text('''
        SELECT u.user_code, u.user_role, ms.status_code
        FROM users u
        LEFT JOIN member_status ms
            ON ms.user_code = u.user_code
        WHERE u.user_code = :user_code
    ''')

    result = session.execute(sql, {
        'user_code': user_code
    }).mappings().fetchone()

    if result == None:
        raise HTTPException(status_code=401, detail='회원 정보를 찾을 수 없습니다.')

    if result['user_role'] != '관리자':
        raise HTTPException(status_code=403, detail='관리자만 이용할 수 있습니다.')

    if result['status_code'] != 901:
        raise HTTPException(status_code=403, detail='정상 상태인 관리자만 이용할 수 있습니다.')

    return result['user_code']


@router.get('/dashboard')
def dashboard(
    request: Request,
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)
):
    route_enter('관리자 | 대시보드')

    sql_user = text('''
        select count(user_code) as signupUser
        from users
    ''')

    result_user = session.execute(sql_user).mappings().fetchone()
    # print(result_user)

    today = date.today()
    start_date = today - timedelta(days=6)
    end_date = today + timedelta(days=1)

    sql_board = text('''
        select count(board_code) as createNew
        from board_posts bp
        where bp.board_created_at >= :start_date
        and bp.board_created_at < :end_date
    ''')

    result_board = session.execute(sql_board, {
        'start_date' : start_date,
        'end_date' : end_date
    })

    boardCount = result_board.mappings().fetchone()

    sql_support = text('''
        select count(*) as waitReply from support_requests sr
        join support_status_codes stc on sr.support_status_code = stc.support_status_code
        where sr.support_status_code = 901
    ''')

    result_support = session.execute(sql_support).mappings().fetchone()

    return templates.TemplateResponse(request, 'pages/admin/dashboard.html',{
        'signupUser' : result_user['signupUser'],
        'createNew' : boardCount['createNew'],
        'waitReply' : result_support['waitReply']
    })

@router.get('/boards')
def boards(request: Request, 
           page: int = 1,
           category: int | None = None,
           keyword: str | None = None,
           admin_code: int = Depends(check_admin),
           session: Session = Depends(get_session)):

    # print(category)
    # print(keyword)
    route_enter('관리자 | 게시글 목록 조회')

    search_keyword = (f"%{keyword.strip()}%" if keyword and keyword.strip() else None)

    if page < 1:
        page = 1

    page_view = (page * 10) - 10

    sql_board = text('''
        select 
            bp.board_code, bp.category_code, bp.board_title, bp.board_content,  bp.board_created_at,
            bc.category_name, us.user_name
        from board_posts bp
        join board_categories bc on (bp.category_code = bc.category_code)
        join users us on (bp.user_code = us.user_code)
        where (:category is null or bp.category_code = :category)
        and (:keyword is null or bp.board_title like :keyword or bp.board_content like :keyword)
        order by bp.board_created_at desc, bp.board_code desc
        limit :page_view, 10
    ''')

    board_result = session.execute(sql_board,{
        'page_view' : page_view,
        'category' : category,
        'keyword': search_keyword,
    }).mappings().fetchall()

    sql_page = text('''
        select count(*) as pageCount
        from board_posts bp
        join board_categories bc on (bp.category_code = bc.category_code)
        join users us on (bp.user_code = us.user_code)
        where (:category is null or bp.category_code = :category)
        and (:keyword is null or bp.board_title like :keyword or bp.board_content like :keyword)
        order by bp.board_created_at desc, bp.board_code desc
    ''')

    pages = session.execute(sql_page, {
        'category' : category,
        'keyword': search_keyword,
    }).mappings().fetchone()
    # print(pages['pageCount'])

    page_count = pages['pageCount']

    total_page = int(page_count / 10)

    if page_count % 10 != 0:
        total_page += 1

    return templates.TemplateResponse(request, 'pages/admin/boards.html',{
        'board_result' : board_result,
        'page_view' : page_view,
        'total_page': total_page,
        'page': page,
        'category' : category,
        'keyword' : keyword
    })

@router.post('/boards/update')
def board_update(
    request:Request,
    board_code:int | None = Form(default=None),
    category_code:str | None = Form(default=None),
    board_title:str | None = Form(default=None),
    board_content:str | None = Form(default=None),
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)):

    route_enter('관리자 | 게시글 카테고리 변경')

    # print(board_code)
    # print(category_code)
    # print(board_title)
    # print(board_content)

    # sql_update = text('''
    #     update board_posts 
    #     set category_code = :category_code, 
    #         board_title = :board_title, 
    #         board_content = :board_content
    #     where board_code = :board_code
    # ''')
    sql_update = text('''
        update board_posts 
        set category_code = :category_code
        where board_code = :board_code
    ''')

    # session.execute(sql_update, {
    #     'category_code': category_code,
    #     'board_title': board_title,
    #     'board_content': board_content,
    #     'board_code': board_code
    # })
    session.execute(sql_update, {
        'category_code': category_code,
        'board_code': board_code
    })

    session.commit()

    return RedirectResponse(url='/admin/boards',status_code=303)

@router.post('/boards/delete')
def board_delete(
    request:Request,
    board_code:int | None = Form(default=None),
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)):

    route_enter('관리자 | 게시글 삭제')
    
    try:
        sql_delete_reactions = text('''
            delete from board_reactions
            where board_code = :board_code
        ''')

        session.execute(sql_delete_reactions,{
            'board_code' : board_code
        })

        sql_delete_comments_parent = text('''
            update comments
            set parent_comment_code = NULL
            where board_code = :board_code
        ''')

        session.execute(sql_delete_comments_parent,{
            'board_code' : board_code
        })

        sql_delete_comments = text('''
            delete from comments
            where board_code = :board_code
        ''')

        session.execute(sql_delete_comments,{
            'board_code' : board_code
        })

        sql_delete_post = text('''
            delete from board_posts
            where board_code = :board_code
        ''')

        session.execute(sql_delete_post,{
            'board_code' : board_code
        })

        session.commit()

        return RedirectResponse(url='/admin/boards',status_code=303)
    except Exception as e:
        session.rollback()
        print(e)
        return RedirectResponse(url='/admin/boards',status_code=303)

@router.get('/members')
def members(
    request: Request, 
    page:int = 1,
    keyword:str | None = None,
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)):

    route_enter('관리자 | 회원 목록 조회')

    if page < 1:
        page = 1

    page_view = (page * 5) - 5

    sql_users = text('''
        select u.user_code, u.user_id, u.user_name, u.user_role, u.user_birth_date,
            count(distinct bp.board_code) as board_count, count(distinct cm.comment_code) as comment_count,
            msc.status_name
        from users u
        left join board_posts bp on (u.user_code = bp.user_code)
        left join comments cm on (u.user_code = cm.user_code)
        left join member_status ms on (u.user_code = ms.user_code)
        left join member_status_codes msc on (ms.status_code = msc.status_code)
        where user_id like :keyword or user_name like :keyword
        group by u.user_code
        order by u.user_code
        limit :page_view, 5;
    ''')

    search_keyword = f'%{keyword or ""}%'

    users = session.execute(sql_users, {
        'keyword' : search_keyword,
        'page_view' : page_view
    }).mappings().fetchall()

    today = date.today()
    users = [dict(user) for user in users]
    for user in users:
        birth = user['user_birth_date']

        if birth != None:
            user['age'] = today.year - birth.year

            if (today.month, today.day) < (birth.month, birth.day):
                user['age'] -= 1
        else:
            user['age'] = None

    # sql_search = text('''
    #     select u.user_code, u.user_id, u.user_name, u.user_role, u.user_birth_date,
    #         count(distinct bp.board_code) as board_count, count(distinct cm.comment_code) as comment_count,
    #         msc.status_name
    #     from users u
    #     left join board_posts bp on (u.user_code = bp.user_code)
    #     left join comments cm on (u.user_code = cm.user_code)
    #     left join member_status ms on (u.user_code = ms.user_code)
    #     left join member_status_codes msc on (ms.status_code = msc.status_code)
    #     where user_id like :keyword or user_name like :keyword
    #     group by u.user_code;
    # ''')
    
    sql_page = text('''
        select count(distinct u.user_code) as pageCount
        from users u
        where u.user_id like :keyword
        or u.user_name like :keyword
    ''')

    pages = session.execute(sql_page, {
        'keyword': search_keyword
    }).mappings().fetchone()

    # print(pages['pageCount'])

    page_count = pages['pageCount']

    total_page = int(page_count / 5)

    if page_count % 5 != 0:
        total_page += 1

    return templates.TemplateResponse(request, 'pages/admin/members.html',{
        'users' : users,
        'keyword' : keyword,
        'total_page': total_page,
        'page': page      
    })

@router.post('/members/suspend')
def members_suspend(
    request:Request,
    user_code:int | None = Form(default=None),
    suspension_type:str | None = Form(default=None),
    suspension_days:int | None = Form(default=None),
    reason:str | None = Form(default=None),
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)
):

    route_enter('관리자 | 회원 활동정지')
    
    # print(suspension_type)
    # print(suspension_days)
    # print(reason)

    myadmin = request.session.get('user_code', None)
    if myadmin == user_code :
        return RedirectResponse(url='/admin/members',status_code=303)

    today = datetime.now()

    sql_user = text('''
        select status_code 
        from member_status
        where user_code = :user_code
    ''')
    result_user = session.execute(sql_user,{
        'user_code' : user_code
    }).mappings().fetchone()

    if result_user == None:
        raise HTTPException(status_code=404, detail='회원 상태를 찾을 수 없습니다.')

    before_status = result_user['status_code']

    if before_status != 901:
        return {'detail' : '정상 상태인 회원만 정지할 수 있습니다.'}

    if suspension_type == 'temporary' :
        if suspension_days == None or suspension_days < 1:
            return {'detail' : '정지 기간은 1일 이상 입력해 주세요.'}
        
        sql_suspend = text('''
            update member_status
            set status_code = '902', 
                status_changed_at = :today, 
                status_suspended_until = :temporary_day 
            where user_code = :user_code
        ''')
        session.execute(sql_suspend, {
            'user_code' : user_code,
            'today' : today,
            'temporary_day' : today + timedelta(days=suspension_days)
        })

        sql_history = text('''
            insert into member_status_history (
                user_code, 
                history_admin_code, 
                history_reason, 
                history_before_status_code, 
                history_after_status_code, 
                history_acted_at )
            values (
                :user_code, 
                :admin_code, 
                :reason,
                :beforeStatus, 
                902, 
                :today)
        ''')

        session.execute(sql_history, {
            'user_code' : user_code,
            'admin_code' : admin_code,
            'reason' : reason,
            'beforeStatus' : before_status,
            'today' : today
        })

    elif suspension_type == 'permanent':
        sql_suspend = text('''
            update member_status
            set status_code = '903', 
                status_changed_at = :today, 
                status_suspended_until = :permanent_day 
            where user_code = :user_code
        ''')
        session.execute(sql_suspend, {
            'user_code' : user_code,
            'today' : today,
            'permanent_day' : datetime.max
        })

        sql_history = text('''
            insert into member_status_history (
                user_code, 
                history_admin_code, 
                history_reason, 
                history_before_status_code, 
                history_after_status_code, 
                history_acted_at )
            values (
                :user_code, 
                :admin_code, 
                :reason,
                :beforeStatus, 
                903, 
                :today)
        ''')

        session.execute(sql_history, {
            'user_code' : user_code,
            'admin_code' : admin_code,
            'reason' : reason,
            'beforeStatus' : before_status,
            'today' : today
        })

    session.commit()

    return RedirectResponse(url='/admin/members',status_code=303)

@router.post('/members/release')
def members_release(
    request:Request, 
    user_code:int | None = Form(default=None), 
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)):

    route_enter('관리자 | 회원 활동정지 해제')

    # today = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    today = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    sql_user = text('''
        select status_code 
        from member_status
        where user_code = :user_code
    ''')
    result_user = session.execute(sql_user,{
        'user_code' : user_code
    }).mappings().fetchone()

    if result_user == None:
        raise HTTPException(status_code=404, detail='회원 상태를 찾을 수 없습니다.')

    before_status = result_user['status_code']

    if before_status not in (902, 903):
        return {'detail' : '정지 상태인 회원만 해제할 수 있습니다.'}

    sql_release = text('''
        update member_status
        set status_code = '901', 
            status_changed_at = :today, 
            status_suspended_until = null 
        where user_code = :user_code
    ''')
    session.execute(sql_release, {
        'user_code' : user_code,
        'today' : today
    })

    sql_history = text('''
        insert into member_status_history (
            user_code, 
            history_admin_code, 
            history_reason, 
            history_before_status_code, 
            history_after_status_code, 
            history_acted_at )
        values (
            :user_code, 
            :admin_code, 
            '활동정지 해제', 
            :beforeStatus, 
            901, 
            :today)
    ''')

    session.execute(sql_history, {
        'user_code' : user_code,
        'admin_code' : admin_code,
        'beforeStatus' : before_status,
        'today' : today
    })

    session.commit()

    return RedirectResponse(url='/admin/members',status_code=303)

@router.post('/members/grant-admin')
def members_grant_admin(
    request:Request,
    user_code: int | None = Form(default=None),
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)
):
    # print('유저코드 : ', user_code)
    route_enter('관리자 | 관리자 권한 부여')

    sql_user_role = text('''
        update users
        set user_role = '관리자'
        where user_code = :user_code
    ''')

    session.execute(sql_user_role,{
        'user_code' : user_code
    })

    session.commit()
    
    return RedirectResponse(url='/admin/members',status_code=303)

@router.post('/members/revoke-admin')
def members_revoke_admin(
    request:Request,
    user_code: int | None = Form(default=None),
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)    
):

    route_enter('관리자 | 관리자 권한 해제')

    myadmin = request.session.get('user_code', None)
    if myadmin == user_code :
        return RedirectResponse(url='/admin/members',status_code=303)

    sql_user_role = text('''
        update users
        set user_role = '일반'
        where user_code = :user_code
    ''')

    session.execute(sql_user_role,{
        'user_code' : user_code
    })

    session.commit()
    
    return RedirectResponse(url='/admin/members',status_code=303)

@router.get('/support')
def support(request: Request,
            page:int = 1,
            status: int | None = None,
            keyword:str | None = None,
            admin_code: int = Depends(check_admin),
            session: Session = Depends(get_session)):

    route_enter('관리자 | 문의·건의 목록 조회')

    if page < 1:
        page = 1

    page_view = (page * 10) - 10

    sql_support = text('''
        select bc.category_name, sr.support_title, sr.support_content, u.user_name, vc.visibility_name, 
        ssc.support_status_name, ssc.support_status_code, sr.support_asked_at, sr.support_answered_at,
        sr.support_content, sr.support_answer, sr.support_code
        from support_requests sr 
        join users u on (u.user_code = sr.user_code)
        join visibility_codes vc on (vc.visibility_code = sr.visibility_code)
        join board_categories bc on (bc.category_code = sr.category_code)
        join support_status_codes ssc on (ssc.support_status_code = sr.support_status_code)
        WHERE (sr.support_title LIKE :keyword
            OR sr.support_content LIKE :keyword
            OR sr.support_answer LIKE :keyword)
        AND (:status IS NULL OR sr.support_status_code = :status)
        ORDER BY sr.support_code DESC
        LIMIT :page_view, 10
    ''')

    search_keyword = f'%{keyword or ""}%'

    result_support = session.execute(sql_support,{
        'keyword' : search_keyword,
        'status' : status,
        'page_view' : page_view
    }).mappings().fetchall()

    sql_page = text('''
        SELECT COUNT(*) AS pageCount
        FROM support_requests sr
        WHERE (sr.support_title LIKE :keyword
            OR sr.support_content LIKE :keyword
            OR sr.support_answer LIKE :keyword)
        AND (:status IS NULL OR sr.support_status_code = :status)
    ''')

    pages = session.execute(sql_page, {
        'keyword': search_keyword,
        'status' : status
    }).mappings().fetchone()

    # print(pages['pageCount'])

    page_count = pages['pageCount']

    total_page = int(page_count / 10)

    if page_count % 10 != 0:
        total_page += 1

    return templates.TemplateResponse(request, 'pages/admin/support.html',{
        'result_support' : result_support,
        'keyword' : keyword,
        'total_page': total_page,
        'page': page,
        'status' : status      
    })

@router.post('/support/reply')
def support_reply(
    request:Request,
    support_code:int | None = Form(default=None),
    reply:str | None = Form(default=None),
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)
    ):

    route_enter('관리자 | 문의·건의 답변 저장')

    # print(support_code)
    # print(reply)

    admin_code = request.session.get('user_code', None)
    now = datetime.now()

    sql_support = text('''
        select * from support_requests
        where support_code = :support_code
    ''')

    result_support = session.execute(sql_support, {
        'support_code' : support_code
    }).mappings().fetchone()

    if result_support == None:
        raise HTTPException(
            status_code=404,
            detail='해당 문의·건의를 찾을 수 없습니다.'
        )

    if result_support['support_status_code'] == 901 :
        sql_reply_answer = text('''
            UPDATE support_requests
            SET support_answer = :reply,
                support_answered_at = :now,
                support_answer_admin_code = :admin_code,
                support_status_code = 902
            WHERE support_code = :support_code
        ''')

        session.execute(sql_reply_answer, {
            'reply': reply,
            'now': now,
            'admin_code': admin_code,
            'support_code': support_code
        })

        session.commit()
    elif result_support['support_status_code'] == 902 :
        sql_reply_answer = text('''
            UPDATE support_requests
            SET support_answer = :reply,
                support_answered_at = :now,
                support_answer_admin_code = :admin_code,
                support_status_code = 902
            WHERE support_code = :support_code
        ''')

        session.execute(sql_reply_answer, {
            'reply': reply,
            'now': now,
            'admin_code': admin_code,
            'support_code': support_code
        })

        session.commit()
    
    return RedirectResponse(url='/admin/support',status_code=303)

@router.get('/faq')
def faq(
    request: Request,
    page: int = 1,
    published: int | None = None,
    keyword: str | None = None,
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)):

    route_enter('관리자 | FAQ 목록 조회')

    if page < 1:
        page = 1

    page_view = (page * 10) - 10

    sql_faqs = text('''
        SELECT *
        FROM faqs f
        WHERE (
            f.faq_question LIKE :keyword
            OR f.faq_answer LIKE :keyword
        )
        AND (:published IS NULL OR f.faq_is_published = :published)
        ORDER BY f.faq_code DESC
        LIMIT :page_view, 10
    ''')

    search_keyword = f'%{keyword or ""}%'

    result_faqs = session.execute(sql_faqs, {
        'keyword': search_keyword,
        'published': published,
        'page_view': page_view
    }).mappings().fetchall()

    sql_page = text('''
        select count(*) as pageCount
        from faqs f
        WHERE (
            f.faq_question LIKE :keyword
            OR f.faq_answer LIKE :keyword
        )
        AND (:published IS NULL OR f.faq_is_published = :published)
    ''')

    pages = session.execute(sql_page, {
        'keyword': search_keyword,
        'published' : published
    }).mappings().fetchone()

    # print(pages['pageCount'])

    page_count = pages['pageCount']

    total_page = int(page_count / 10)

    if page_count % 10 != 0:
        total_page += 1

    return templates.TemplateResponse(request, 'pages/admin/faq.html',{
        'result_faqs' : result_faqs,
        'keyword': keyword,
        'published' : published,
        'page' : page,
        'total_page' : total_page
    })

@router.post('/faq/create')
def faq_create(
    request:Request, 
    faq_category:str | None = Form(default=None),
    faq_question:str | None = Form(default=None),
    faq_answer:str | None = Form(default=None),
    faq_is_published: int | None = Form(default=None),
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)
):

    route_enter('관리자 | FAQ 등록')

    # print(faq_category)
    # print(faq_question)
    # print(faq_answer)
    # print(faq_is_published)

    admin_code = request.session.get('user_code', None)

    sql_faq = text('''
        insert into faqs (
            admin_user_code, 
            faq_question,
            faq_answer,
            faq_category,
            faq_is_published
        )
        values (
            :admin_code, 
            :faq_question, 
            :faq_answer, 
            :faq_category, 
            :faq_is_published
        )
    ''')

    session.execute(sql_faq,{
        'admin_code' : admin_code,
        'faq_category' : faq_category,
        'faq_question' : faq_question,
        'faq_answer' : faq_answer,
        'faq_is_published' : faq_is_published
    })

    session.commit()

    return RedirectResponse(url='/admin/faq',status_code=303)

@router.post('/faq/update')
def faq_update(
    request:Request, 
    faq_code:int | None = Form(default=None),
    faq_category: str | None = Form(default=None),
    faq_question:str | None = Form(default=None),
    faq_answer:str | None = Form(default=None),
    faq_is_published: int | None = Form(default=None),
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)
):
    route_enter('관리자 | FAQ 수정')

    # print(faq_code)
    # print(faq_category)
    # print(faq_question)
    # print(faq_answer)
    # print(faq_is_published)

    sql_update = text('''
        update faqs
        set faq_category = :faq_category,
            faq_question = :faq_question,
            faq_answer = :faq_answer,
            faq_is_published = :faq_is_published
        where faq_code = :faq_code
    ''')

    session.execute(sql_update, {
        'faq_category' : faq_category,
        'faq_question' : faq_question,
        'faq_answer' : faq_answer,
        'faq_is_published' : faq_is_published,
        'faq_code' : faq_code
    })

    session.commit()

    return RedirectResponse(url='/admin/faq',status_code=303)

@router.post('/faq/delete')
def faq_delete(
    request:Request,
    faq_code:int | None = Form(default=None),
    admin_code: int = Depends(check_admin),
    session: Session = Depends(get_session)
):
    # print(faq_code)
    route_enter('관리자 | FAQ 삭제')

    sql_delete = text('''
        delete from faqs
        where faq_code = :faq_code
    ''')
    session.execute(sql_delete,{
        'faq_code' : faq_code
    })

    session.commit()

    return RedirectResponse(url='/admin/faq',status_code=303)