from pathlib import Path
from fastapi import APIRouter, Request, Query, Form, Depends
from fastapi.templating import Jinja2Templates
# 기존
# from fastapi.responses import RedirectResponse
# 추가
from fastapi.responses import RedirectResponse, JSONResponse
# 추가 기존 진입 로그 사용
from route_log import route_enter
from typing import Annotated
from sqlalchemy import URL, text
from sqlmodel import Session, create_engine
from config import (
    MARIADB_HOST,
    MARIADB_PORT,
    MARIADB_USER,
    MARIADB_PASSWORD,
    MARIADB_DATABASE,
)

from datetime import datetime
import requests

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=MARIADB_USER,
    password=MARIADB_PASSWORD,
    host=MARIADB_HOST,
    port=MARIADB_PORT,
    database=MARIADB_DATABASE,
)
engine = create_engine(DATABASE_URL)


def get_session():
    with Session(engine) as session:
        yield session
        session.commit()


BASE_DIR = Path(__file__).resolve().parent.parent

router = APIRouter(prefix="/board")
templates = Jinja2Templates(directory=BASE_DIR)

# 추가
# 추가 공개 이름 표시·게시판 오류·댓글 수 집계
DELETED_COMMENT_TEXT = '삭제된 댓글입니다.'

# 추가
def board_error(message, status=400):
    return JSONResponse({'detail': message}, status_code=status)

def board_path(category_code):
    return {903: 'health', 904: 'exercise', 905: 'meal'}.get(category_code)

def sync_comment_count(session, board_code):
    session.exec(text("""
        update board_posts set board_comment_count = (
            select count(*) from comments
            where board_code = :code and trim(comment_content) <> :deleted
        ) where board_code = :code
    """), params={'code': board_code, 'deleted': DELETED_COMMENT_TEXT})

def mask_board_name(name):
    name = (name or '').strip()
    if len(name) <= 1:
        return '*' if name else ''
    if len(name) == 2:
        return name[0] + '*'
    return name[0] + '*' * (len(name) - 2) + name[-1]

templates.env.filters['board_name'] = mask_board_name




# 추가 통합 수정 및 삭제 댓글 집계
@router.get("/exercise/{page_num}")
def exercise(
    request: Request,
    page_num: int,
    order_column: str = "",
    keyword: str = "",
    session: Session = Depends(get_session),
):
# 추가
    route_enter('게시판 | 목록 조회')
    if page_num < 1:
        return RedirectResponse('/board/exercise/1', status_code=303)
    import math

    board_list = []
    category_code = 904
    search_word = f"%{keyword}%"
    if order_column.strip() == "":
        order_option = "board_code"
    match (order_column):
        case "번호":
            order_option = "board_code"
        case "제목":
            order_option = "board_title"
        case "작성자":
            order_option = "user_name"
        case "작성일":
            order_option = "board_created_at"
        case "조회":
            order_option = "board_view_count"
        case "추천":
            order_option = "board_up_count"
        case "비추천":
            order_option = "board_down_count"
        case "댓글 수":
            order_option = "board_comment_count"
        case _:
            order_option = "board_code"

    offset_setting = 10 * (page_num - 1)
    paging_number = 0
    
    # 전체 페이지 그룹 수
    paging_group_num = 0
    
    # 페이지 그룹마다 몇 페이지씩 보여줄지
    page_group_size = 10
    
    # 현재 페이지의 페이지 그룹
    curr_page_group = 0
    
    # 페이지 그룹의 시작 페이지
    group_first_page = 0
    
    # 페이지 그룹의 마지막 페이지
    group_final_page = 0
    
# 기존
#     print("현재 페이지: ", page_num)
#     print("js에서 받아온 정렬 옵션:", order_column)
#     print("정렬 옵션:", order_option)
# 추가
    # 기존 로그(비활성화): print("현재 페이지: ", page_num)
    pass  # 추가 개인정보 로그 비활성화
    # 기존 로그(비활성화): print("js에서 받아온 정렬 옵션:", order_column)
    pass  # 추가 개인정보 로그 비활성화
    # 기존 로그(비활성화): print("정렬 옵션:", order_option)
    pass  # 추가 개인정보 로그 비활성화
    try:
# 기존
#         sql_board = text("""
#                 select board_code, board_title, user_name,
#                 date_format(board_created_at, '%Y.%m.%d')as board_created_at,
#                 board_content,
#                 board_view_count,
#                 board_up_count,
#                 board_down_count,
#                 board_comment_count
#                 from board_posts bp
#                 join users u using(user_code)
#                 where category_code = :category_code
#                 and (board_title like :keyword
#                 or board_content like :keyword)
#                 order by {order_option} desc
#                 limit 10 offset :offset_setting
#                 """.format(order_option=order_option))
# 추가
        sql_board = text("""
                select board_code, board_title, user_name,
                date_format(board_created_at, '%Y.%m.%d')as board_created_at,
                board_content,
                board_view_count,
                board_up_count,
                board_down_count,
                (select count(*) from comments active_comments where active_comments.board_code = bp.board_code and trim(active_comments.comment_content) <> '삭제된 댓글입니다.') as board_comment_count
                from board_posts bp
                join users u using(user_code)
                where category_code = :category_code
                and (board_title like :keyword
                or board_content like :keyword)
                order by {order_option} desc
                limit 10 offset :offset_setting
                """.format(order_option=order_option))

        sql_paging = text("""
                          select count(*) as count
                          from board_posts bp
                          join board_categories bc
                          using(category_code)
                          join users u
                          using(user_code)
                          where category_code = :category_code
                          and (board_title like :keyword
                          or board_content like :keyword)
                          """)

        result = session.exec(
            sql_board,
            params={
                "category_code": category_code,
                "offset_setting": offset_setting,
                "keyword": search_word,
            },
        )

        paging_result = session.exec(
            sql_paging, params={"category_code": category_code, "keyword": search_word}
        )

        board_list = result.mappings().fetchall()

        paging_count = paging_result.mappings().fetchone()

# 기존
#         print(paging_count.count)
# 추가
        # 기존 로그(비활성화): print(paging_count.count)
        pass  # 추가 개인정보 로그 비활성화

        paging_number = math.ceil(paging_count.count / 10)

        paging_group_num = math.ceil(paging_number / 10)
        
        curr_page_group = math.floor((page_num - 1) / page_group_size) + 1
        
        group_first_page = (curr_page_group - 1) * 10 + 1
        group_final_page = curr_page_group * 10
        
        if group_final_page > paging_number:
            group_final_page = paging_number

        # if paging_count.count / 10 != 0:
        #     paging_number = math.ceil(paging_count.count / 10)
        # elif paging_count.count / 10 == 0 and paging_count.count % 10 != 0:
        #     paging_number = 1
        # elif paging_count.count / 10 != 0 and paging_count.count % 10 == 0:
        #     paging_number = paging_count.count / 10 + 1
        # print(paging_number)

    except Exception as e:
# 기존
#         print("게시판 이동 오류:", e)
# 추가
        # 기존 로그(비활성화): print("게시판 이동 오류:", e)
        pass  # 추가 개인정보 로그 비활성화

    # print("검색어:", keyword)
    # print("조회된 게시글 수:", len(board_list))

    # print("전체 페이지 그룹 개수:", paging_group_num)
    # print('현재 페이지 그룹:', curr_page_group, '현재 페이지:', page_num)
    # print('페이지 그룹 시작 페이지:', group_first_page)
    # print('페이지 그룹 마지막 페이지:', group_final_page)

    return templates.TemplateResponse(
        request,
        "pages/board/exercise.html",
        {
            "board_list": board_list,
            "paging_number": paging_number,
            "page_num": page_num,
            "keyword": keyword,
            "order_column": order_column,
            "paging_group_num": paging_group_num,
            "curr_page_group": curr_page_group,
            "group_first_page": group_first_page,
            "group_final_page": group_final_page
        },
    )


# 추가

# 추가 통합 수정 및 삭제 댓글 집계
@router.get("/exercise/{page_num}/{board_code}")
def exercise_modal(
    request: Request, board_code: int, session: Session = Depends(get_session)
):
    board_detail = []
    comment_detail = []
# 기존
#     print("/exercise/{page_num}/{board_code} 실행 성공. 가져온 board_code:", board_code)
# 추가
    # 기존 로그(비활성화): print("/exercise/{page_num}/{board_code} 실행 성공. 가져온 board_code:", board_code)
    pass  # 추가 개인정보 로그 비활성화
    try:
# 기존
#         sql_board = text("""
#                    select board_title,
#                    board_code,
#                    category_name,
#                    user_name as board_writer,
#                    board_content,
#                    date_format(board_created_at, '%Y.%m.%d') as board_created_at,
#                    board_view_count,
#                    board_up_count,
#                    board_down_count,
#                    board_comment_count
#                    from board_posts bp
#                    join board_categories bc using(category_code)
#                    join users u using(user_code)
#                    where board_code = :board_code
#                    """)
# 추가
        sql_board = text("""
                   select board_title,
                   board_code,
                   category_name,
                   user_name as board_writer,
                   bp.user_code as board_user_code,
                   board_content,
                   date_format(board_created_at, '%Y.%m.%d') as board_created_at,
                   board_view_count,
                   board_up_count,
                   board_down_count,
                   board_comment_count
                   from board_posts bp
                   join board_categories bc using(category_code)
                   join users u using(user_code)
                   where board_code = :board_code
                   """)

# 기존
#         sql_comment = text("""
#                            with recursive comment_recu as (
#                             select
#                                 user_name as comment_writer,
#                                 date_format(comment_created_at, '%Y.%m.%d') as comment_created_at,
#                                 comment_code,
#                                 parent_comment_code,
#                                 comment_content,
#                                 lpad(user_id, length(user_id), ' '),
#                                 1 as level,
#                                 cast(comment_code as char(200)) as sort_key
#                             from
#                                 comments c join users u using(user_code)
#                             where
#                                 parent_comment_code is null
#                                 and board_code = :board_code
#                             union all
#                             select
#                                 u.user_name as comment_writer,
#                                 date_format(c.comment_created_at, '%Y.%m.%d') as comment_created_at,
#                                 c.comment_code,
#                                 c.parent_comment_code,
#                                 c.comment_content,
#                                 lpad(u.user_id, (cr.level * 4)+ length(u.user_id), ' '),
#                                 cr.level + 1 as level,
#                                 concat(cr.sort_key, '-', cast(c.comment_code as char(200))) as sort_key
#                             from
#                                 comments c join users u using(user_code)
#                             join comment_recu cr on
#                                 c.parent_comment_code = cr.comment_code
#                             where board_code = :board_code
#                             )
#                             select
#                                 *
#                             from
#                                 comment_recu
#                             order by
#                                 sort_key;
#                            """)
# 추가
        sql_comment = text("""
                           with recursive comment_recu as (
                            select
                                user_name as comment_writer,
                                c.user_code as comment_user_code,
                                date_format(comment_created_at, '%Y.%m.%d') as comment_created_at,
                                comment_code,
                                parent_comment_code,
                                comment_content,
                                lpad(user_id, length(user_id), ' '),
                                1 as level,
                                cast(comment_code as char(200)) as sort_key
                            from
                                comments c join users u using(user_code)
                            where
                                parent_comment_code is null
                                and board_code = :board_code
                            union all
                            select
                                u.user_name as comment_writer,
                                c.user_code as comment_user_code,
                                date_format(c.comment_created_at, '%Y.%m.%d') as comment_created_at,
                                c.comment_code,
                                c.parent_comment_code,
                                c.comment_content,
                                lpad(u.user_id, (cr.level * 4)+ length(u.user_id), ' '),
                                cr.level + 1 as level,
                                concat(cr.sort_key, '-', cast(c.comment_code as char(200))) as sort_key
                            from
                                comments c join users u using(user_code)
                            join comment_recu cr on
                                c.parent_comment_code = cr.comment_code
                            where c.board_code = :board_code
                            )
                            select
                                *
                            from
                                comment_recu
                            order by
                                sort_key;
                           """)

# 기존
#         sql_update_comment_count = text("""
#                                         update board_posts
#                                         set board_comment_count = (
#                                             select count(*)
#                                             from comments
#                                             where board_code = :board_code
#                                         )
#                                         where board_code = :board_code
#                                         """)
# 추가
        sql_update_comment_count = text("""
                                        update board_posts
                                        set board_comment_count = (
                                            select count(*)
                                            from comments
                                            where board_code = :board_code
                                            and trim(comment_content) <> '삭제된 댓글입니다.'
                                        )
                                        where board_code = :board_code
                                        """)

# 추가
        # 추가 상세 반환 전에도 삭제 댓글 제외 수 동기화
        sync_comment_count(session, board_code)
        board_result = session.exec(sql_board, params={"board_code": board_code})
        board_detail = board_result.mappings().fetchone()

        comment_result = session.exec(sql_comment, params={"board_code": board_code})
        comment_detail = comment_result.mappings().fetchall()

        session.exec(sql_update_comment_count, params={"board_code": board_code})

        # print(board_detail)
        # print(comment_detail)
        # print(type(board_detail))
        # print(user_info)
        # print(user_info.user_name)

    except Exception as e:
# 기존
#         print("상세보기 이동 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("상세보기 이동 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        raise

    session.commit()

# 기존
#     return board_detail, comment_detail
# 추가
    if board_detail == None:
        return board_error('게시글을 찾을 수 없습니다.', 404)
    public_board = dict(board_detail)
    public_board['board_writer'] = mask_board_name(public_board['board_writer'])
    public_comments = []
    for row in comment_detail:
        item = dict(row)
        item['comment_writer'] = mask_board_name(item['comment_writer'])
        public_comments.append(item)
    return public_board, public_comments


@router.get("/exercise/{page_num}/{board_code}/view")
async def plus_view_count(board_code: int, session: Session = Depends(get_session)):
    # print("조회수 증가 함수 실행 성공")
    try:
        sql_update_view_count = text("""
                                             update board_posts
                                             set board_view_count = board_view_count +1
                                             where board_code = :board_code
                                             """)
        session.exec(sql_update_view_count, params={"board_code": board_code})

    except Exception as e:
# 기존
#         print("조회수 증가 처리 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("조회수 증가 처리 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        session.rollback()
        raise

    session.commit()

    # return {"message": "조회수 증가 성공"}


@router.get("/exercise/{page_num}/{board_code}/up")
async def plus_up_count(
    request: Request, board_code: int, session: Session = Depends(get_session)
):
    user_code = request.session.get("user_code")
# 기존
#     print("게시글 추천 함수 실행 성공")
# 추가
    # 기존 로그(비활성화): print("게시글 추천 함수 실행 성공")
    pass  # 추가 개인정보 로그 비활성화

    try:
        sql_board_reactions = text("""
                                   select *
                                   from board_reactions
                                   where board_code = :board_code
                                   and user_code = :user_code
                                   """)

        result = session.exec(
            sql_board_reactions,
            params={"board_code": board_code, "user_code": user_code},
        )

        board_reaction = result.mappings().fetchone()
# 기존
#         print(board_reaction)
# 추가
        # 기존 로그(비활성화): print(board_reaction)
        pass  # 추가 개인정보 로그 비활성화

        if board_reaction == None:
            sql_insert_up = text("""
                                 INSERT INTO board_reactions
                                 (
                                    board_code,
                                    user_code,
                                    reaction_type,
                                    reaction_created_at
                                 )
                                 VALUE
                                 (
                                    :board_code,
                                    :user_code,
                                    :reaction_type,
                                    :reaction_created_at
                                 )
                                 """)

            sql_update_board_up = text("""
                                        update board_posts
                                        set board_up_count = board_up_count + 1
                                        where board_code = :board_code
                                        """)

            session.exec(sql_update_board_up, params={"board_code": board_code})

            session.exec(
                sql_insert_up,
                params={
                    "board_code": board_code,
                    "user_code": user_code,
                    "reaction_type": "추천",
                    "reaction_created_at": datetime.now(),
                },
            )
            msg = "추천했습니다."
            return {"msg": msg}
        else:
            # 이미 추천했던 게시글일 경우.
            if board_reaction.reaction_type == "추천":
# 기존
#                 print("이미 추천한 게시글입니다.")
# 추가
                # 기존 로그(비활성화): print("이미 추천한 게시글입니다.")
                pass  # 추가 개인정보 로그 비활성화
                msg = "이미 추천한 게시글입니다."
                return {"msg": msg}

            sql_update_up = text("""
                                update board_reactions
                                set reaction_type = :reaction_type
                                where board_code = :board_code
                                and user_code = :user_code
                                """)
            session.exec(
                sql_update_up,
                params={
                    "reaction_type": "추천",
                    "board_code": board_code,
                    "user_code": user_code,
                },
            )

            sql_update_board_up = text("""
                                    update board_posts
                                    set board_up_count = board_up_count + 1,
                                    board_down_count = board_down_count - 1
                                    where board_code = :board_code
                                    """)

            session.exec(sql_update_board_up, params={"board_code": board_code})

    except Exception as e:
# 기존
#         print("게시글 추천 처리 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("게시글 추천 처리 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        session.rollback()
        raise

    session.commit()
    msg = "추천했습니다."
    return {"msg": msg}


@router.get("/exercise/{page_num}/{board_code}/down")
async def plus_down_count(
    request: Request, board_code: int, session: Session = Depends(get_session)
):
    user_code = request.session.get("user_code")
# 기존
#     print("게시글 비추천 함수 실행 성공")
# 추가
    # 기존 로그(비활성화): print("게시글 비추천 함수 실행 성공")
    pass  # 추가 개인정보 로그 비활성화

    try:
        sql_board_reactions = text("""
                                   select *
                                   from board_reactions
                                   where board_code = :board_code
                                   and user_code = :user_code
                                   """)

        result = session.exec(
            sql_board_reactions,
            params={"board_code": board_code, "user_code": user_code},
        )

        board_reaction = result.mappings().fetchone()
# 기존
#         print(board_reaction)
# 추가
        # 기존 로그(비활성화): print(board_reaction)
        pass  # 추가 개인정보 로그 비활성화

        if board_reaction == None:
            sql_insert_down = text("""
                                 INSERT INTO board_reactions
                                 (
                                    board_code,
                                    user_code,
                                    reaction_type,
                                    reaction_created_at
                                 )
                                 VALUE
                                 (
                                    :board_code,
                                    :user_code,
                                    :reaction_type,
                                    :reaction_created_at
                                 )
                                 """)

            sql_update_board_down = text("""
                                            update board_posts
                                            set board_down_count = board_down_count + 1
                                            where board_code = :board_code
                                            """)

            session.exec(sql_update_board_down, params={"board_code": board_code})

            session.exec(
                sql_insert_down,
                params={
                    "board_code": board_code,
                    "user_code": user_code,
                    "reaction_type": "비추천",
                    "reaction_created_at": datetime.now(),
                },
            )

            msg = "비추천했습니다."
            return {"msg": msg}

        else:
            # 이미 추천했던 게시글일 경우.
            if board_reaction["reaction_type"] == "비추천":
# 기존
#                 print("이미 비추천한 게시글입니다.")
# 추가
                # 기존 로그(비활성화): print("이미 비추천한 게시글입니다.")
                pass  # 추가 개인정보 로그 비활성화
                msg = "이미 비추천한 게시글입니다."
                return {"msg": msg}

            sql_update_down = text("""
                                update board_reactions
                                set reaction_type = :reaction_type
                                where board_code = :board_code
                                and user_code = :user_code
                                """)
            session.exec(
                sql_update_down,
                params={
                    "reaction_type": "비추천",
                    "board_code": board_code,
                    "user_code": user_code,
                },
            )

            sql_update_board_down = text("""
                                    update board_posts
                                    set board_down_count = board_down_count + 1,
                                    board_up_count = board_up_count - 1
                                    where board_code = :board_code
                                    """)

            session.exec(sql_update_board_down, params={"board_code": board_code})

    except Exception as e:
# 기존
#         print("게시글 비추천 처리 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("게시글 비추천 처리 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        session.rollback()
        raise

    session.commit()
    msg = "비추천했습니다."
    return {"msg": msg}


# 추가

# 추가 통합 수정 및 삭제 댓글 집계
@router.post("/comments/create")
async def add_comment(
    request: Request,
    page_num: int = Form(),
    board_code: int | None = Form(default=None),
    comment_content: str | None = Form(default=None),
    parent_comment_code: int | None = Form(default=None),
    session: Session = Depends(get_session),
):
    user_code = request.session.get("user_code")
# 기존
#     print("/comments/create 실행됨", board_code, comment_content, parent_comment_code)
# 추가
    if user_code == None:
        return board_error('로그인이 필요합니다.', 401)
    if board_code == None or page_num < 1 or comment_content == None or comment_content.strip() in ['', DELETED_COMMENT_TEXT]:
        return board_error('게시글과 댓글 내용을 확인해주세요.')
    pass  # 개인정보 로그 비활성화
    try:
# 추가
        board = session.exec(text('select category_code from board_posts where board_code = :code for update'), params={'code': board_code}).mappings().fetchone()
        if board == None or board_path(board['category_code']) == None:
            session.rollback()
            return board_error('게시글을 찾을 수 없습니다.', 404)
        if parent_comment_code != None:
            parent = session.exec(text('select comment_content from comments where comment_code = :code and board_code = :board_code for update'), params={'code': parent_comment_code, 'board_code': board_code}).mappings().fetchone()
            if parent == None or parent['comment_content'].strip() == DELETED_COMMENT_TEXT:
                session.rollback()
                return board_error('답글을 달 수 없는 댓글입니다.')
        # data = await request
        # print('js에서 전달받은 데이터:', data)
        sql = text("""
                INSERT INTO comments
                (
                    board_code,
                    user_code,
                    comment_created_at,
                    comment_content,
                    parent_comment_code
                )
                VALUES
                (
                    :board_code,
                    :user_code,
                    :comment_created_at,
                    :comment_content,
                    :parent_comment_code
                )
                """)

        session.exec(
            sql,
            params={
                "board_code": board_code,
                "user_code": user_code,
                "comment_created_at": datetime.now(),
                "comment_content": comment_content,
                "parent_comment_code": parent_comment_code,
            },
        )

        sql_update_comment_count = text("""
                                        update board_posts
                                        set board_comment_count = board_comment_count + 1
                                        where board_code = :board_code
                                        """)

# 기존
#         session.exec(sql_update_comment_count, params={"board_code": board_code})
# 추가
        sync_comment_count(session, board_code)

    except Exception as e:
        session.rollback()
# 기존
#         print("댓글 등록 에러:", e)
#         raise
# 
# 추가
        pass  # 개인정보 로그 비활성화
        return board_error('요청을 처리하지 못했습니다. 다시 시도해주세요.', 500)
    session.commit()

# 기존
#     print("댓글 등록 완료")
# 추가
    pass  # 개인정보 로그 비활성화

# 기존
#     # return response
# 추가
    return {'success': True, 'redirect_url': f"/board/{board_path(board['category_code'])}/{page_num}"}

# 기존
#     # return RedirectResponse(
#     #         url=f"/board/exercise/{page_num}/{board_code}",
#     #         status_code=303
#     #     )
# 
#     return RedirectResponse(
#         url=f"/board/exercise/{page_num}",
#         status_code=303,
#     )


@router.post("/posts/create")
async def add_board_posts(
    request: Request,
    category_code: int = Form(),
    board_title: str = Form(),
    board_content: str = Form(),
    session: Session = Depends(get_session),
):
    match (category_code):
        case 903:
            category_name = "health"
        case 904:
            category_name = "exercise"
        case 905:
            category_name = "meal"
        case _:
            raise

    result_url = f"/board/{category_name}/1"
    init_value = 0
    # print('게시글 작성 실행 성공')
    # print('category_code:', category_code)
    # print('board_title:', board_title)
    # print('board_content:', board_content)
    user_code = request.session.get("user_code")
    try:
        sql_board_posts = text("""
                               INSERT INTO board_posts
                               (
                                   user_code,
                                   category_code,
                                   board_title,
                                   board_content,
                                   board_created_at,
                                   board_view_count,
                                   board_up_count,
                                   board_down_count,
                                   board_comment_count
                               )
                               VALUES
                               (
                                   :user_code,
                                   :category_code,
                                   :board_title,
                                   :board_content,
                                   :board_created_at,
                                   :board_view_count,
                                   :board_up_count,
                                   :board_down_count,
                                   :board_comment_count
                               )
                               """)

        session.exec(
            sql_board_posts,
            params={
                "user_code": user_code,
                "category_code": category_code,
                "board_title": board_title,
                "board_content": board_content,
                "board_created_at": datetime.now(),
                "board_view_count": init_value,
                "board_up_count": init_value,
                "board_down_count": init_value,
                "board_comment_count": init_value,
            },
        )

    except Exception as e:
        session.rollback()
# 기존
#         print("게시글 작성 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("게시글 작성 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        raise

    return RedirectResponse(
        url=result_url,
        status_code=303,
    )


# 추가

# 추가 통합 수정 및 삭제 댓글 집계
@router.post("/edit")
async def board_edit(
    request: Request,
    board_code: int = Form(),
    board_title: str = Form(),
    board_content: str = Form(),
    session: Session = Depends(get_session),
):
# 기존
#     print("게시글 수정 실행 성공")
#     print("전달받은 게시글 코드:", board_code)
#     print("전달받은 게시글 제목:", board_title)
#     print("전달받은 게시글 내용:", board_content)
# 추가
    pass  # 개인정보 로그 비활성화
    pass  # 개인정보 로그 비활성화
    pass  # 개인정보 로그 비활성화
    pass  # 개인정보 로그 비활성화
    user_code = request.session.get('user_code')
    if user_code == None:
        return board_error('로그인이 필요합니다.', 401)
    if board_title.strip() == '' or board_content.strip() == '':
        return board_error('제목과 내용을 입력해주세요.')
    board_cate = ''
    try:
# 추가
        owner = session.exec(text('select user_code from board_posts where board_code = :code for update'), params={'code': board_code}).mappings().fetchone()
        if owner == None:
            session.rollback()
            return board_error('게시글을 찾을 수 없습니다.', 404)
        if owner['user_code'] != user_code:
            session.rollback()
            return board_error('본인이 작성한 게시글만 수정할 수 있습니다.', 403)
        # pass
# 기존
#         sql_board_edit = text("""
#                               update board_posts
#                               set board_title = :board_title,
#                               board_content = :board_content
#                               where board_code = :board_code
#                               """)
# 추가
        sql_board_edit = text("""
                              update board_posts
                              set board_title = :board_title,
                              board_content = :board_content
                              where board_code = :board_code and user_code = :user_code
                              """)
        session.exec(
            sql_board_edit,
            params={
                "board_code": board_code,
# 추가
                "user_code": user_code,
                "board_title": board_title,
                "board_content": board_content,
            },
        )
        
        sql_category_code = text('''
                                 select category_code
                                 from board_posts
                                 where board_code = :board_code
                                 ''')
        result = session.exec(sql_category_code, params={
            'board_code': board_code
        })
        
        category = result.mappings().fetchone()
        if category['category_code'] == 903:
            board_cate = 'health'
        if category['category_code'] == 904:
            board_cate = 'exercise'
        if category['category_code'] == 905:
            board_cate = 'meal'

    except Exception as e:
        session.rollback()
# 기존
#         print("게시글 수정 중 에러:", e)
#         raise
# 추가
        pass  # 개인정보 로그 비활성화
        return board_error('요청을 처리하지 못했습니다. 다시 시도해주세요.', 500)
    session.commit()
    return {'success': True}

# 기존
#     return RedirectResponse(
#         url=f"/board/{board_cate}/1",
#         status_code=303,
#     )


# 게시글 삭제 라우터
# 추가

# 추가 통합 수정 및 삭제 댓글 집계
@router.delete("/delete")
async def delete_board(request: Request, session: Session = Depends(get_session)):
# 추가
    user_code = request.session.get('user_code')
    if user_code == None:
        return board_error('로그인이 필요합니다.', 401)
    data = await request.json()
    # print(data)
    # print(type((data['board_code'])))
    # print(int(data['board_code']))
    # print((type(int(data['board_code']))))
    board_code = int(data["board_code"])
    board_cate = ''
# 기존
#     print("삭제 실행 성공")
# 추가
    pass  # 개인정보 로그 비활성화
    try:
# 추가
        sql_category_code = text('''
                                         select category_code, user_code
                                         from board_posts
                                         where board_code = :board_code for update
                                         ''')
        result = session.exec(sql_category_code, params={
                    'board_code': board_code
                })
                
        category = result.mappings().fetchone()
        if category == None:
            session.rollback()
            return board_error('게시글을 찾을 수 없습니다.', 404)
        if category['user_code'] != user_code:
            session.rollback()
            return board_error('본인이 작성한 게시글만 삭제할 수 있습니다.', 403)
        if category['category_code'] == 903:
            board_cate = 'health'
        if category['category_code'] == 904:
            board_cate = 'exercise'
        if category['category_code'] == 905:
            board_cate = 'meal'

        # 과거에 다른 글과 연결된 답글은 연결만 해제하고 내용은 유지합니다.
        session.exec(text("""
            update comments child join comments parent
            on child.parent_comment_code = parent.comment_code
            set child.parent_comment_code = null where parent.board_code = :board_code
        """), params={'board_code': board_code})

        # 게시글 삭제 전 댓글 삭제가 선행돼야 하므로
        sql_parent_comment_code_update = text("""
                                              update comments
                                              set parent_comment_code = null
                                              where board_code = :board_code
                                              """)

        session.exec(sql_parent_comment_code_update, params={"board_code": board_code})

        sql_comment_delete = text("""
                                  delete from comments
                                  where board_code = :board_code
                                  """)

        session.exec(sql_comment_delete, params={"board_code": board_code})

        sql_board_reaction_delete = text("""
                                         delete from board_reactions
                                         where board_code = :board_code
                                         """)

        session.exec(sql_board_reaction_delete, params={"board_code": board_code})

        sql_board_delete = text("""
                                delete from board_posts
                                where board_code = :board_code
                                """)

        session.exec(sql_board_delete, params={"board_code": board_code})
        
# 기존
#         sql_category_code = text('''
#                                          select category_code
#                                          from board_posts
#                                          where board_code = :board_code
#                                          ''')
#         result = session.exec(sql_category_code, params={
#                     'board_code': board_code
#                 })
#                 
#         category = result.mappings().fetchone()
#         if category['category_code'] == 903:
#             board_cate = 'health'
#         if category['category_code'] == 904:
#             board_cate = 'exercise'
#         if category['category_code'] == 905:
#             board_cate = 'meal'
# 
    except Exception as e:
        session.rollback()
# 기존
#         print("게시글 삭제 중 에러 발생:", e)
#         raise
# 
#     return RedirectResponse(
#         url=f"/board/{board_cate}/1",
#         status_code=303,
#     )
# 추가
        pass  # 개인정보 로그 비활성화
        return board_error('요청을 처리하지 못했습니다. 다시 시도해주세요.', 500)
    session.commit()
    return {'success': True, 'redirect_url': f'/board/{board_cate}/1'}


# 추가


# 추가 통합 수정 및 삭제 댓글 집계
@router.patch("/comments/edit")
async def edit_comment(request: Request, session: Session = Depends(get_session)):

# 추가
    user_code = request.session.get('user_code')
    if user_code == None:
        return board_error('로그인이 필요합니다.', 401)
    data = await request.json()
# 기존
#     page_num = data["page_num"]
# 추가
    page_num = data.get("page_num", 1)
    board_cate = ''
# 기존
#     print("댓글 수정 실행 성공")
# 추가
    pass  # 개인정보 로그 비활성화
    # print(data)
    # print(data['comment_code'], data['comment_content'])
    try:
# 기존
#         sql_comment_update = text("""
#                                   update comments
#                                   set comment_content = :comment_content
#                                   where comment_code = :comment_code
#                                   """)
# 추가
        owner = session.exec(text('select user_code, board_code, comment_content from comments where comment_code = :code for update'), params={'code': data['comment_code']}).mappings().fetchone()
        if owner == None:
            session.rollback()
            return board_error('댓글을 찾을 수 없습니다.', 404)
        if owner['user_code'] != user_code:
            session.rollback()
            return board_error('본인이 작성한 댓글만 변경할 수 있습니다.', 403)
        if owner['comment_content'].strip() == DELETED_COMMENT_TEXT:
            session.rollback()
            return board_error('이미 삭제된 댓글입니다.')
        if not isinstance(data.get('comment_content'), str) or data['comment_content'].strip() in ['', DELETED_COMMENT_TEXT]:
            session.rollback()
            return board_error('댓글 내용을 확인해주세요.')
        sql_comment_update = text("""
                                  update comments
                                  set comment_content = :comment_content
                                  where comment_code = :comment_code and user_code = :user_code
                                  """)

        session.exec(
            sql_comment_update,
            params={
                "comment_code": data["comment_code"],
# 추가
                "user_code": user_code,
                "comment_content": data["comment_content"],
            },
        )
        
        sql_category_code = text('''
                                         select category_code
                                         from comments c
                                         join board_posts bp
                                         using(board_code)
                                         where comment_code = :comment_code
                                         ''')
        result = session.exec(sql_category_code, params={
                    'comment_code': data["comment_code"]
                })
                
        category = result.mappings().fetchone()
        if category['category_code'] == 903:
            board_cate = 'health'
        if category['category_code'] == 904:
            board_cate = 'exercise'
        if category['category_code'] == 905:
            board_cate = 'meal'

    except Exception as e:
        session.rollback()
# 기존
#         print("댓글 수정 중 에러 발생:", e)
#         raise
# 
# 추가
        pass  # 개인정보 로그 비활성화
        return board_error('요청을 처리하지 못했습니다. 다시 시도해주세요.', 500)
    sync_comment_count(session, owner['board_code'])
    session.commit()

# 기존
#     return RedirectResponse(
#         url=f"/board/{board_cate}/{page_num}",
#         status_code=303,
#     )
# 추가
    return {'success': True}


# 추가


# 추가 통합 수정 및 삭제 댓글 집계
@router.patch("/comments/delete")
async def delete_comments(request: Request, session: Session = Depends(get_session)):
# 추가
    user_code = request.session.get('user_code')
    if user_code == None:
        return board_error('로그인이 필요합니다.', 401)
    data = await request.json()
    delete_content = "삭제된 댓글입니다."
# 기존
#     page_num = data["page_num"]
# 추가
    page_num = data.get("page_num", 1)
    board_cate = ''
# 기존
#     print("댓글 삭제 실행됨")
#     print(data)
#     print(data["comment_code"])
# 추가
    pass  # 개인정보 로그 비활성화
    pass  # 개인정보 로그 비활성화
    pass  # 개인정보 로그 비활성화

    try:
# 기존
#         sql_comment_delete = text("""
#                                   update comments
#                                   set comment_content = :comment_content
#                                   where comment_code = :comment_code
#                                   """)
# 추가
        owner = session.exec(text('select user_code, board_code, comment_content from comments where comment_code = :code for update'), params={'code': data['comment_code']}).mappings().fetchone()
        if owner == None:
            session.rollback()
            return board_error('댓글을 찾을 수 없습니다.', 404)
        if owner['user_code'] != user_code:
            session.rollback()
            return board_error('본인이 작성한 댓글만 변경할 수 있습니다.', 403)
        if owner['comment_content'].strip() == DELETED_COMMENT_TEXT:
            session.rollback()
            return board_error('이미 삭제된 댓글입니다.')
        sql_comment_delete = text("""
                                  update comments
                                  set comment_content = :comment_content
                                  where comment_code = :comment_code and user_code = :user_code
                                  """)
        session.exec(
            sql_comment_delete,
            params={
                "comment_code": data["comment_code"],
# 추가
                "user_code": user_code,
                "comment_content": delete_content,
            },
        )
        
        sql_category_code = text('''
                                    select category_code
                                    from comments c
                                    join board_posts bp
                                    using(board_code)
                                    where comment_code = :comment_code
                                    ''')
        result = session.exec(sql_category_code, params={
                    'comment_code': data["comment_code"]
                })
                
        category = result.mappings().fetchone()
        if category['category_code'] == 903:
            board_cate = 'health'
        if category['category_code'] == 904:
            board_cate = 'exercise'
        if category['category_code'] == 905:
            board_cate = 'meal'
        
        

    except Exception as e:
        session.rollback()
# 기존
#         print("댓글 삭제 처리 중 오류 발생:", e)
#         raise
# 
# 추가
        pass  # 개인정보 로그 비활성화
        return board_error('요청을 처리하지 못했습니다. 다시 시도해주세요.', 500)
    sync_comment_count(session, owner['board_code'])
    session.commit()

# 기존
#     return RedirectResponse(
#         url=f"/board/{board_cate}/{page_num}",
#         status_code=303,
#     )
# 추가
    return {'success': True}

# 추가


# 추가 통합 수정 및 삭제 댓글 집계
@router.get("/health/{page_num}")
def health(
    request: Request,
    page_num: int,
    order_column: str = "",
    keyword: str = "",
    session: Session = Depends(get_session),
):
# 추가
    route_enter('게시판 | 목록 조회')
    if page_num < 1:
        return RedirectResponse('/board/health/1', status_code=303)
    import math

    board_list = []
    category_code = 903
    search_word = f"%{keyword}%"
    if order_column.strip() == "":
        order_option = "board_code"
    match (order_column):
        case "번호":
            order_option = "board_code"
        case "제목":
            order_option = "board_title"
        case "작성자":
            order_option = "user_name"
        case "작성일":
            order_option = "board_created_at"
        case "조회":
            order_option = "board_view_count"
        case "추천":
            order_option = "board_up_count"
        case "비추천":
            order_option = "board_down_count"
        case "댓글 수":
            order_option = "board_comment_count"
        case _:
            order_option = "board_code"

    offset_setting = 10 * (page_num - 1)
    paging_number = 0
    
    # 전체 페이지 그룹 수
    paging_group_num = 0
    
    # 페이지 그룹마다 몇 페이지씩 보여줄지
    page_group_size = 10
    
    # 현재 페이지의 페이지 그룹
    curr_page_group = 0
    
    # 페이지 그룹의 시작 페이지
    group_first_page = 0
    
    # 페이지 그룹의 마지막 페이지
    group_final_page = 0
    
# 기존
#     print("현재 페이지: ", page_num)
#     print("js에서 받아온 정렬 옵션:", order_column)
#     print("정렬 옵션:", order_option)
# 추가
    # 기존 로그(비활성화): print("현재 페이지: ", page_num)
    pass  # 추가 개인정보 로그 비활성화
    # 기존 로그(비활성화): print("js에서 받아온 정렬 옵션:", order_column)
    pass  # 추가 개인정보 로그 비활성화
    # 기존 로그(비활성화): print("정렬 옵션:", order_option)
    pass  # 추가 개인정보 로그 비활성화
    try:
# 기존
#         sql_board = text("""
#                 select board_code, board_title, user_name,
#                 date_format(board_created_at, '%Y.%m.%d')as board_created_at,
#                 board_content,
#                 board_view_count,
#                 board_up_count,
#                 board_down_count,
#                 board_comment_count
#                 from board_posts bp
#                 join users u using(user_code)
#                 where category_code = :category_code
#                 and (board_title like :keyword
#                 or board_content like :keyword)
#                 order by {order_option} desc
#                 limit 10 offset :offset_setting
#                 """.format(order_option=order_option))
# 추가
        sql_board = text("""
                select board_code, board_title, user_name,
                date_format(board_created_at, '%Y.%m.%d')as board_created_at,
                board_content,
                board_view_count,
                board_up_count,
                board_down_count,
                (select count(*) from comments active_comments where active_comments.board_code = bp.board_code and trim(active_comments.comment_content) <> '삭제된 댓글입니다.') as board_comment_count
                from board_posts bp
                join users u using(user_code)
                where category_code = :category_code
                and (board_title like :keyword
                or board_content like :keyword)
                order by {order_option} desc
                limit 10 offset :offset_setting
                """.format(order_option=order_option))

        sql_paging = text("""
                          select count(*) as count
                          from board_posts bp
                          join board_categories bc
                          using(category_code)
                          join users u
                          using(user_code)
                          where category_code = :category_code
                          and (board_title like :keyword
                          or board_content like :keyword)
                          """)

        result = session.exec(
            sql_board,
            params={
                "category_code": category_code,
                "offset_setting": offset_setting,
                "keyword": search_word,
            },
        )

        paging_result = session.exec(
            sql_paging, params={"category_code": category_code, "keyword": search_word}
        )

        board_list = result.mappings().fetchall()

        paging_count = paging_result.mappings().fetchone()

# 기존
#         print(paging_count.count)
# 추가
        # 기존 로그(비활성화): print(paging_count.count)
        pass  # 추가 개인정보 로그 비활성화

        paging_number = math.ceil(paging_count.count / 10)

        paging_group_num = math.ceil(paging_number / 10)
        
        curr_page_group = math.floor((page_num - 1) / page_group_size) + 1
        
        group_first_page = (curr_page_group - 1) * 10 + 1
        group_final_page = curr_page_group * 10
        
        if group_final_page > paging_number:
            group_final_page = paging_number

    except Exception as e:
# 기존
#         print("게시판 이동 오류:", e)
# 추가
        # 기존 로그(비활성화): print("게시판 이동 오류:", e)
        pass  # 추가 개인정보 로그 비활성화

    return templates.TemplateResponse(
        request,
        "pages/board/health.html",
        {
            "board_list": board_list,
            "paging_number": paging_number,
            "page_num": page_num,
            "keyword": keyword,
            "order_column": order_column,
            "paging_group_num": paging_group_num,
            "curr_page_group": curr_page_group,
            "group_first_page": group_first_page,
            "group_final_page": group_final_page
        },
    )


# 추가

# 추가 통합 수정 및 삭제 댓글 집계
@router.get("/health/{page_num}/{board_code}")
def health_modal(
    request: Request, board_code: int, session: Session = Depends(get_session)
):
    board_detail = []
    comment_detail = []
    try:
# 기존
#         sql_board = text("""
#                    select board_title,
#                    board_code,
#                    category_name,
#                    user_name as board_writer,
#                    board_content,
#                    date_format(board_created_at, '%Y.%m.%d') as board_created_at,
#                    board_view_count,
#                    board_up_count,
#                    board_down_count,
#                    board_comment_count
#                    from board_posts bp
#                    join board_categories bc using(category_code)
#                    join users u using(user_code)
#                    where board_code = :board_code
#                    """)
# 추가
        sql_board = text("""
                   select board_title,
                   board_code,
                   category_name,
                   user_name as board_writer,
                   bp.user_code as board_user_code,
                   board_content,
                   date_format(board_created_at, '%Y.%m.%d') as board_created_at,
                   board_view_count,
                   board_up_count,
                   board_down_count,
                   board_comment_count
                   from board_posts bp
                   join board_categories bc using(category_code)
                   join users u using(user_code)
                   where board_code = :board_code
                   """)

# 기존
#         sql_comment = text("""
#                            with recursive comment_recu as (
#                             select
#                                 user_name as comment_writer,
#                                 date_format(comment_created_at, '%Y.%m.%d') as comment_created_at,
#                                 comment_code,
#                                 parent_comment_code,
#                                 comment_content,
#                                 lpad(user_id, length(user_id), ' '),
#                                 1 as level,
#                                 cast(comment_code as char(200)) as sort_key
#                             from
#                                 comments c join users u using(user_code)
#                             where
#                                 parent_comment_code is null
#                                 and board_code = :board_code
#                             union all
#                             select
#                                 u.user_name as comment_writer,
#                                 date_format(c.comment_created_at, '%Y.%m.%d') as comment_created_at,
#                                 c.comment_code,
#                                 c.parent_comment_code,
#                                 c.comment_content,
#                                 lpad(u.user_id, (cr.level * 4)+ length(u.user_id), ' '),
#                                 cr.level + 1 as level,
#                                 concat(cr.sort_key, '-', cast(c.comment_code as char(200))) as sort_key
#                             from
#                                 comments c join users u using(user_code)
#                             join comment_recu cr on
#                                 c.parent_comment_code = cr.comment_code
#                             where board_code = :board_code
#                             )
#                             select
#                                 *
#                             from
#                                 comment_recu
#                             order by
#                                 sort_key;
#                            """)
# 추가
        sql_comment = text("""
                           with recursive comment_recu as (
                            select
                                user_name as comment_writer,
                                c.user_code as comment_user_code,
                                date_format(comment_created_at, '%Y.%m.%d') as comment_created_at,
                                comment_code,
                                parent_comment_code,
                                comment_content,
                                lpad(user_id, length(user_id), ' '),
                                1 as level,
                                cast(comment_code as char(200)) as sort_key
                            from
                                comments c join users u using(user_code)
                            where
                                parent_comment_code is null
                                and board_code = :board_code
                            union all
                            select
                                u.user_name as comment_writer,
                                c.user_code as comment_user_code,
                                date_format(c.comment_created_at, '%Y.%m.%d') as comment_created_at,
                                c.comment_code,
                                c.parent_comment_code,
                                c.comment_content,
                                lpad(u.user_id, (cr.level * 4)+ length(u.user_id), ' '),
                                cr.level + 1 as level,
                                concat(cr.sort_key, '-', cast(c.comment_code as char(200))) as sort_key
                            from
                                comments c join users u using(user_code)
                            join comment_recu cr on
                                c.parent_comment_code = cr.comment_code
                            where c.board_code = :board_code
                            )
                            select
                                *
                            from
                                comment_recu
                            order by
                                sort_key;
                           """)

# 기존
#         sql_update_comment_count = text("""
#                                         update board_posts
#                                         set board_comment_count = (
#                                             select count(*)
#                                             from comments
#                                             where board_code = :board_code
#                                         )
#                                         where board_code = :board_code
#                                         """)
# 추가
        sql_update_comment_count = text("""
                                        update board_posts
                                        set board_comment_count = (
                                            select count(*)
                                            from comments
                                            where board_code = :board_code
                                            and trim(comment_content) <> '삭제된 댓글입니다.'
                                        )
                                        where board_code = :board_code
                                        """)

# 추가
        # 추가 상세 반환 전에도 삭제 댓글 제외 수 동기화
        sync_comment_count(session, board_code)
        board_result = session.exec(sql_board, params={"board_code": board_code})
        board_detail = board_result.mappings().fetchone()

        comment_result = session.exec(sql_comment, params={"board_code": board_code})
        comment_detail = comment_result.mappings().fetchall()

        session.exec(sql_update_comment_count, params={"board_code": board_code})

    except Exception as e:
# 기존
#         print("상세보기 이동 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("상세보기 이동 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        raise

    session.commit()

# 기존
#     return board_detail, comment_detail
# 추가
    if board_detail == None:
        return board_error('게시글을 찾을 수 없습니다.', 404)
    public_board = dict(board_detail)
    public_board['board_writer'] = mask_board_name(public_board['board_writer'])
    public_comments = []
    for row in comment_detail:
        item = dict(row)
        item['comment_writer'] = mask_board_name(item['comment_writer'])
        public_comments.append(item)
    return public_board, public_comments


@router.get("/health/{page_num}/{board_code}/view")
async def plus_view_count(board_code: int, session: Session = Depends(get_session)):
    # print("조회수 증가 함수 실행 성공")
    try:
        sql_update_view_count = text("""
                                             update board_posts
                                             set board_view_count = board_view_count +1
                                             where board_code = :board_code
                                             """)
        session.exec(sql_update_view_count, params={"board_code": board_code})

    except Exception as e:
# 기존
#         print("조회수 증가 처리 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("조회수 증가 처리 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        session.rollback()
        raise

    session.commit()

    # return {"message": "조회수 증가 성공"}


@router.get("/health/{page_num}/{board_code}/up")
async def plus_up_count(
    request: Request, board_code: int, session: Session = Depends(get_session)
):
    user_code = request.session.get("user_code")
# 기존
#     print("게시글 추천 함수 실행 성공")
# 추가
    # 기존 로그(비활성화): print("게시글 추천 함수 실행 성공")
    pass  # 추가 개인정보 로그 비활성화

    try:
        sql_board_reactions = text("""
                                   select *
                                   from board_reactions
                                   where board_code = :board_code
                                   and user_code = :user_code
                                   """)

        result = session.exec(
            sql_board_reactions,
            params={"board_code": board_code, "user_code": user_code},
        )

        board_reaction = result.mappings().fetchone()
# 기존
#         print(board_reaction)
# 추가
        # 기존 로그(비활성화): print(board_reaction)
        pass  # 추가 개인정보 로그 비활성화

        if board_reaction == None:
            sql_insert_up = text("""
                                 INSERT INTO board_reactions
                                 (
                                    board_code,
                                    user_code,
                                    reaction_type,
                                    reaction_created_at
                                 )
                                 VALUE
                                 (
                                    :board_code,
                                    :user_code,
                                    :reaction_type,
                                    :reaction_created_at
                                 )
                                 """)

            sql_update_board_up = text("""
                                        update board_posts
                                        set board_up_count = board_up_count + 1
                                        where board_code = :board_code
                                        """)

            session.exec(sql_update_board_up, params={"board_code": board_code})

            session.exec(
                sql_insert_up,
                params={
                    "board_code": board_code,
                    "user_code": user_code,
                    "reaction_type": "추천",
                    "reaction_created_at": datetime.now(),
                },
            )
            msg = "추천했습니다."
            return {"msg": msg}
        else:
            # 이미 추천했던 게시글일 경우.
            if board_reaction.reaction_type == "추천":
# 기존
#                 print("이미 추천한 게시글입니다.")
# 추가
                # 기존 로그(비활성화): print("이미 추천한 게시글입니다.")
                pass  # 추가 개인정보 로그 비활성화
                msg = "이미 추천한 게시글입니다."
                return {"msg": msg}

            sql_update_up = text("""
                                update board_reactions
                                set reaction_type = :reaction_type
                                where board_code = :board_code
                                and user_code = :user_code
                                """)
            session.exec(
                sql_update_up,
                params={
                    "reaction_type": "추천",
                    "board_code": board_code,
                    "user_code": user_code,
                },
            )

            sql_update_board_up = text("""
                                    update board_posts
                                    set board_up_count = board_up_count + 1,
                                    board_down_count = board_down_count - 1
                                    where board_code = :board_code
                                    """)

            session.exec(sql_update_board_up, params={"board_code": board_code})

    except Exception as e:
# 기존
#         print("게시글 추천 처리 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("게시글 추천 처리 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        session.rollback()
        raise

    session.commit()
    msg = "추천했습니다."
    return {"msg": msg}


@router.get("/health/{page_num}/{board_code}/down")
async def plus_down_count(
    request: Request, board_code: int, session: Session = Depends(get_session)
):
    user_code = request.session.get("user_code")
# 기존
#     print("게시글 비추천 함수 실행 성공")
# 추가
    # 기존 로그(비활성화): print("게시글 비추천 함수 실행 성공")
    pass  # 추가 개인정보 로그 비활성화

    try:
        sql_board_reactions = text("""
                                   select *
                                   from board_reactions
                                   where board_code = :board_code
                                   and user_code = :user_code
                                   """)

        result = session.exec(
            sql_board_reactions,
            params={"board_code": board_code, "user_code": user_code},
        )

        board_reaction = result.mappings().fetchone()
# 기존
#         print(board_reaction)
# 추가
        # 기존 로그(비활성화): print(board_reaction)
        pass  # 추가 개인정보 로그 비활성화

        if board_reaction == None:
            sql_insert_down = text("""
                                 INSERT INTO board_reactions
                                 (
                                    board_code,
                                    user_code,
                                    reaction_type,
                                    reaction_created_at
                                 )
                                 VALUE
                                 (
                                    :board_code,
                                    :user_code,
                                    :reaction_type,
                                    :reaction_created_at
                                 )
                                 """)

            sql_update_board_down = text("""
                                            update board_posts
                                            set board_down_count = board_down_count + 1
                                            where board_code = :board_code
                                            """)

            session.exec(sql_update_board_down, params={"board_code": board_code})

            session.exec(
                sql_insert_down,
                params={
                    "board_code": board_code,
                    "user_code": user_code,
                    "reaction_type": "비추천",
                    "reaction_created_at": datetime.now(),
                },
            )

            msg = "비추천했습니다."
            return {"msg": msg}

        else:
            # 이미 추천했던 게시글일 경우.
            if board_reaction["reaction_type"] == "비추천":
# 기존
#                 print("이미 비추천한 게시글입니다.")
# 추가
                # 기존 로그(비활성화): print("이미 비추천한 게시글입니다.")
                pass  # 추가 개인정보 로그 비활성화
                msg = "이미 비추천한 게시글입니다."
                return {"msg": msg}

            sql_update_down = text("""
                                update board_reactions
                                set reaction_type = :reaction_type
                                where board_code = :board_code
                                and user_code = :user_code
                                """)
            session.exec(
                sql_update_down,
                params={
                    "reaction_type": "비추천",
                    "board_code": board_code,
                    "user_code": user_code,
                },
            )

            sql_update_board_down = text("""
                                    update board_posts
                                    set board_down_count = board_down_count + 1,
                                    board_up_count = board_up_count - 1
                                    where board_code = :board_code
                                    """)

            session.exec(sql_update_board_down, params={"board_code": board_code})

    except Exception as e:
# 기존
#         print("게시글 비추천 처리 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("게시글 비추천 처리 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        session.rollback()
        raise

    session.commit()
    msg = "비추천했습니다."
    return {"msg": msg}


# @router.get("/health")
# def health(request: Request, session: Session = Depends(get_session)):
#     return templates.TemplateResponse(request, "pages/board/health.html")


# 추가

# 추가 통합 수정 및 삭제 댓글 집계
@router.get("/index")
def index(request: Request, session: Session = Depends(get_session)):
    board_list = []
    try:
# 기존
#         sql_board = text("""
#                 select board_title, category_name, user_name,
#                 date_format(board_created_at, '%Y.%m.%d')as board_created_at,
#                 board_comment_count
#                 from board_posts bp
#                 join users u using(user_code)
#                 join board_categories bc using(category_code)
#                 order by board_created_at desc
#                 limit 3;
#                 """)
# 추가
        sql_board = text("""
                select board_title, category_name, user_name,
                date_format(board_created_at, '%Y.%m.%d')as board_created_at,
                (select count(*) from comments active_comments where active_comments.board_code = bp.board_code and trim(active_comments.comment_content) <> '삭제된 댓글입니다.') as board_comment_count
                from board_posts bp
                join users u using(user_code)
                join board_categories bc using(category_code)
                order by board_created_at desc
                limit 3;
                """)

        result = session.exec(sql_board)

        board_list = result.mappings().fetchall()

    except Exception as e:
# 기존
#         print("게시판 이동 오류:", e)
# 추가
        # 기존 로그(비활성화): print("게시판 이동 오류:", e)
        pass  # 추가 개인정보 로그 비활성화

    return templates.TemplateResponse(
        request, "pages/board/index.html", {"board_list": board_list}
    )


# 추가

# 추가 통합 수정 및 삭제 댓글 집계
@router.get("/meal/{page_num}")
def meal(
    request: Request,
    page_num: int,
    order_column: str = "",
    keyword: str = "",
    session: Session = Depends(get_session),
):
# 추가
    route_enter('게시판 | 목록 조회')
    if page_num < 1:
        return RedirectResponse('/board/meal/1', status_code=303)
    import math

    board_list = []
    category_code = 905
    search_word = f"%{keyword}%"
    if order_column.strip() == "":
        order_option = "board_code"
    match (order_column):
        case "번호":
            order_option = "board_code"
        case "제목":
            order_option = "board_title"
        case "작성자":
            order_option = "user_name"
        case "작성일":
            order_option = "board_created_at"
        case "조회":
            order_option = "board_view_count"
        case "추천":
            order_option = "board_up_count"
        case "비추천":
            order_option = "board_down_count"
        case "댓글 수":
            order_option = "board_comment_count"
        case _:
            order_option = "board_code"

    offset_setting = 10 * (page_num - 1)
    paging_number = 0
    
    # 전체 페이지 그룹 수
    paging_group_num = 0
    
    # 페이지 그룹마다 몇 페이지씩 보여줄지
    page_group_size = 10
    
    # 현재 페이지의 페이지 그룹
    curr_page_group = 0
    
    # 페이지 그룹의 시작 페이지
    group_first_page = 0
    
    # 페이지 그룹의 마지막 페이지
    group_final_page = 0
    
# 기존
#     print("현재 페이지: ", page_num)
#     print("js에서 받아온 정렬 옵션:", order_column)
#     print("정렬 옵션:", order_option)
# 추가
    # 기존 로그(비활성화): print("현재 페이지: ", page_num)
    pass  # 추가 개인정보 로그 비활성화
    # 기존 로그(비활성화): print("js에서 받아온 정렬 옵션:", order_column)
    pass  # 추가 개인정보 로그 비활성화
    # 기존 로그(비활성화): print("정렬 옵션:", order_option)
    pass  # 추가 개인정보 로그 비활성화
    try:
# 기존
#         sql_board = text("""
#                 select board_code, board_title, user_name,
#                 date_format(board_created_at, '%Y.%m.%d')as board_created_at,
#                 board_content,
#                 board_view_count,
#                 board_up_count,
#                 board_down_count,
#                 board_comment_count
#                 from board_posts bp
#                 join users u using(user_code)
#                 where category_code = :category_code
#                 and (board_title like :keyword
#                 or board_content like :keyword)
#                 order by {order_option} desc
#                 limit 10 offset :offset_setting
#                 """.format(order_option=order_option))
# 추가
        sql_board = text("""
                select board_code, board_title, user_name,
                date_format(board_created_at, '%Y.%m.%d')as board_created_at,
                board_content,
                board_view_count,
                board_up_count,
                board_down_count,
                (select count(*) from comments active_comments where active_comments.board_code = bp.board_code and trim(active_comments.comment_content) <> '삭제된 댓글입니다.') as board_comment_count
                from board_posts bp
                join users u using(user_code)
                where category_code = :category_code
                and (board_title like :keyword
                or board_content like :keyword)
                order by {order_option} desc
                limit 10 offset :offset_setting
                """.format(order_option=order_option))

        sql_paging = text("""
                          select count(*) as count
                          from board_posts bp
                          join board_categories bc
                          using(category_code)
                          join users u
                          using(user_code)
                          where category_code = :category_code
                          and (board_title like :keyword
                          or board_content like :keyword)
                          """)

        result = session.exec(
            sql_board,
            params={
                "category_code": category_code,
                "offset_setting": offset_setting,
                "keyword": search_word,
            },
        )

        paging_result = session.exec(
            sql_paging, params={"category_code": category_code, "keyword": search_word}
        )

        board_list = result.mappings().fetchall()

        paging_count = paging_result.mappings().fetchone()

# 기존
#         print(paging_count.count)
# 추가
        # 기존 로그(비활성화): print(paging_count.count)
        pass  # 추가 개인정보 로그 비활성화

        paging_number = math.ceil(paging_count.count / 10)

        paging_group_num = math.ceil(paging_number / 10)
        
        curr_page_group = math.floor((page_num - 1) / page_group_size) + 1
        
        group_first_page = (curr_page_group - 1) * 10 + 1
        group_final_page = curr_page_group * 10
        
        if group_final_page > paging_number:
            group_final_page = paging_number

    except Exception as e:
# 기존
#         print("게시판 이동 오류:", e)
# 추가
        # 기존 로그(비활성화): print("게시판 이동 오류:", e)
        pass  # 추가 개인정보 로그 비활성화

    return templates.TemplateResponse(
        request,
        "pages/board/meal.html",
        {
            "board_list": board_list,
            "paging_number": paging_number,
            "page_num": page_num,
            "keyword": keyword,
            "order_column": order_column,
            "paging_group_num": paging_group_num,
            "curr_page_group": curr_page_group,
            "group_first_page": group_first_page,
            "group_final_page": group_final_page
        },
    )


# 추가

# 추가 통합 수정 및 삭제 댓글 집계
@router.get("/meal/{page_num}/{board_code}")
def meal_modal(
    request: Request, board_code: int, session: Session = Depends(get_session)
):
    board_detail = []
    comment_detail = []
    try:
# 기존
#         sql_board = text("""
#                    select board_title,
#                    board_code,
#                    category_name,
#                    user_name as board_writer,
#                    board_content,
#                    date_format(board_created_at, '%Y.%m.%d') as board_created_at,
#                    board_view_count,
#                    board_up_count,
#                    board_down_count,
#                    board_comment_count
#                    from board_posts bp
#                    join board_categories bc using(category_code)
#                    join users u using(user_code)
#                    where board_code = :board_code
#                    """)
# 추가
        sql_board = text("""
                   select board_title,
                   board_code,
                   category_name,
                   user_name as board_writer,
                   bp.user_code as board_user_code,
                   board_content,
                   date_format(board_created_at, '%Y.%m.%d') as board_created_at,
                   board_view_count,
                   board_up_count,
                   board_down_count,
                   board_comment_count
                   from board_posts bp
                   join board_categories bc using(category_code)
                   join users u using(user_code)
                   where board_code = :board_code
                   """)

# 기존
#         sql_comment = text("""
#                            with recursive comment_recu as (
#                             select
#                                 user_name as comment_writer,
#                                 date_format(comment_created_at, '%Y.%m.%d') as comment_created_at,
#                                 comment_code,
#                                 parent_comment_code,
#                                 comment_content,
#                                 lpad(user_id, length(user_id), ' '),
#                                 1 as level,
#                                 cast(comment_code as char(200)) as sort_key
#                             from
#                                 comments c join users u using(user_code)
#                             where
#                                 parent_comment_code is null
#                                 and board_code = :board_code
#                             union all
#                             select
#                                 u.user_name as comment_writer,
#                                 date_format(c.comment_created_at, '%Y.%m.%d') as comment_created_at,
#                                 c.comment_code,
#                                 c.parent_comment_code,
#                                 c.comment_content,
#                                 lpad(u.user_id, (cr.level * 4)+ length(u.user_id), ' '),
#                                 cr.level + 1 as level,
#                                 concat(cr.sort_key, '-', cast(c.comment_code as char(200))) as sort_key
#                             from
#                                 comments c join users u using(user_code)
#                             join comment_recu cr on
#                                 c.parent_comment_code = cr.comment_code
#                             where board_code = :board_code
#                             )
#                             select
#                                 *
#                             from
#                                 comment_recu
#                             order by
#                                 sort_key;
#                            """)
# 추가
        sql_comment = text("""
                           with recursive comment_recu as (
                            select
                                user_name as comment_writer,
                                c.user_code as comment_user_code,
                                date_format(comment_created_at, '%Y.%m.%d') as comment_created_at,
                                comment_code,
                                parent_comment_code,
                                comment_content,
                                lpad(user_id, length(user_id), ' '),
                                1 as level,
                                cast(comment_code as char(200)) as sort_key
                            from
                                comments c join users u using(user_code)
                            where
                                parent_comment_code is null
                                and board_code = :board_code
                            union all
                            select
                                u.user_name as comment_writer,
                                c.user_code as comment_user_code,
                                date_format(c.comment_created_at, '%Y.%m.%d') as comment_created_at,
                                c.comment_code,
                                c.parent_comment_code,
                                c.comment_content,
                                lpad(u.user_id, (cr.level * 4)+ length(u.user_id), ' '),
                                cr.level + 1 as level,
                                concat(cr.sort_key, '-', cast(c.comment_code as char(200))) as sort_key
                            from
                                comments c join users u using(user_code)
                            join comment_recu cr on
                                c.parent_comment_code = cr.comment_code
                            where c.board_code = :board_code
                            )
                            select
                                *
                            from
                                comment_recu
                            order by
                                sort_key;
                           """)

# 기존
#         sql_update_comment_count = text("""
#                                         update board_posts
#                                         set board_comment_count = (
#                                             select count(*)
#                                             from comments
#                                             where board_code = :board_code
#                                         )
#                                         where board_code = :board_code
#                                         """)
# 추가
        sql_update_comment_count = text("""
                                        update board_posts
                                        set board_comment_count = (
                                            select count(*)
                                            from comments
                                            where board_code = :board_code
                                            and trim(comment_content) <> '삭제된 댓글입니다.'
                                        )
                                        where board_code = :board_code
                                        """)

# 추가
        # 추가 상세 반환 전에도 삭제 댓글 제외 수 동기화
        sync_comment_count(session, board_code)
        board_result = session.exec(sql_board, params={"board_code": board_code})
        board_detail = board_result.mappings().fetchone()

        comment_result = session.exec(sql_comment, params={"board_code": board_code})
        comment_detail = comment_result.mappings().fetchall()

        session.exec(sql_update_comment_count, params={"board_code": board_code})

    except Exception as e:
# 기존
#         print("상세보기 이동 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("상세보기 이동 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        raise

    session.commit()

# 기존
#     return board_detail, comment_detail
# 추가
    if board_detail == None:
        return board_error('게시글을 찾을 수 없습니다.', 404)
    public_board = dict(board_detail)
    public_board['board_writer'] = mask_board_name(public_board['board_writer'])
    public_comments = []
    for row in comment_detail:
        item = dict(row)
        item['comment_writer'] = mask_board_name(item['comment_writer'])
        public_comments.append(item)
    return public_board, public_comments


@router.get("/meal/{page_num}/{board_code}/view")
async def plus_view_count(board_code: int, session: Session = Depends(get_session)):
    # print("조회수 증가 함수 실행 성공")
    try:
        sql_update_view_count = text("""
                                             update board_posts
                                             set board_view_count = board_view_count +1
                                             where board_code = :board_code
                                             """)
        session.exec(sql_update_view_count, params={"board_code": board_code})

    except Exception as e:
# 기존
#         print("조회수 증가 처리 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("조회수 증가 처리 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        session.rollback()
        raise

    session.commit()

    # return {"message": "조회수 증가 성공"}


@router.get("/meal/{page_num}/{board_code}/up")
async def plus_up_count(
    request: Request, board_code: int, session: Session = Depends(get_session)
):
    user_code = request.session.get("user_code")
# 기존
#     print("게시글 추천 함수 실행 성공")
# 추가
    # 기존 로그(비활성화): print("게시글 추천 함수 실행 성공")
    pass  # 추가 개인정보 로그 비활성화

    try:
        sql_board_reactions = text("""
                                   select *
                                   from board_reactions
                                   where board_code = :board_code
                                   and user_code = :user_code
                                   """)

        result = session.exec(
            sql_board_reactions,
            params={"board_code": board_code, "user_code": user_code},
        )

        board_reaction = result.mappings().fetchone()
# 기존
#         print(board_reaction)
# 추가
        # 기존 로그(비활성화): print(board_reaction)
        pass  # 추가 개인정보 로그 비활성화

        if board_reaction == None:
            sql_insert_up = text("""
                                 INSERT INTO board_reactions
                                 (
                                    board_code,
                                    user_code,
                                    reaction_type,
                                    reaction_created_at
                                 )
                                 VALUE
                                 (
                                    :board_code,
                                    :user_code,
                                    :reaction_type,
                                    :reaction_created_at
                                 )
                                 """)

            sql_update_board_up = text("""
                                        update board_posts
                                        set board_up_count = board_up_count + 1
                                        where board_code = :board_code
                                        """)

            session.exec(sql_update_board_up, params={"board_code": board_code})

            session.exec(
                sql_insert_up,
                params={
                    "board_code": board_code,
                    "user_code": user_code,
                    "reaction_type": "추천",
                    "reaction_created_at": datetime.now(),
                },
            )
            msg = "추천했습니다."
            return {"msg": msg}
        else:
            # 이미 추천했던 게시글일 경우.
            if board_reaction.reaction_type == "추천":
# 기존
#                 print("이미 추천한 게시글입니다.")
# 추가
                # 기존 로그(비활성화): print("이미 추천한 게시글입니다.")
                pass  # 추가 개인정보 로그 비활성화
                msg = "이미 추천한 게시글입니다."
                return {"msg": msg}

            sql_update_up = text("""
                                update board_reactions
                                set reaction_type = :reaction_type
                                where board_code = :board_code
                                and user_code = :user_code
                                """)
            session.exec(
                sql_update_up,
                params={
                    "reaction_type": "추천",
                    "board_code": board_code,
                    "user_code": user_code,
                },
            )

            sql_update_board_up = text("""
                                    update board_posts
                                    set board_up_count = board_up_count + 1,
                                    board_down_count = board_down_count - 1
                                    where board_code = :board_code
                                    """)

            session.exec(sql_update_board_up, params={"board_code": board_code})

    except Exception as e:
# 기존
#         print("게시글 추천 처리 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("게시글 추천 처리 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        session.rollback()
        raise

    session.commit()
    msg = "추천했습니다."
    return {"msg": msg}


@router.get("/meal/{page_num}/{board_code}/down")
async def plus_down_count(
    request: Request, board_code: int, session: Session = Depends(get_session)
):
    user_code = request.session.get("user_code")
# 기존
#     print("게시글 비추천 함수 실행 성공")
# 추가
    # 기존 로그(비활성화): print("게시글 비추천 함수 실행 성공")
    pass  # 추가 개인정보 로그 비활성화

    try:
        sql_board_reactions = text("""
                                   select *
                                   from board_reactions
                                   where board_code = :board_code
                                   and user_code = :user_code
                                   """)

        result = session.exec(
            sql_board_reactions,
            params={"board_code": board_code, "user_code": user_code},
        )

        board_reaction = result.mappings().fetchone()
# 기존
#         print(board_reaction)
# 추가
        # 기존 로그(비활성화): print(board_reaction)
        pass  # 추가 개인정보 로그 비활성화

        if board_reaction == None:
            sql_insert_down = text("""
                                 INSERT INTO board_reactions
                                 (
                                    board_code,
                                    user_code,
                                    reaction_type,
                                    reaction_created_at
                                 )
                                 VALUE
                                 (
                                    :board_code,
                                    :user_code,
                                    :reaction_type,
                                    :reaction_created_at
                                 )
                                 """)

            sql_update_board_down = text("""
                                            update board_posts
                                            set board_down_count = board_down_count + 1
                                            where board_code = :board_code
                                            """)

            session.exec(sql_update_board_down, params={"board_code": board_code})

            session.exec(
                sql_insert_down,
                params={
                    "board_code": board_code,
                    "user_code": user_code,
                    "reaction_type": "비추천",
                    "reaction_created_at": datetime.now(),
                },
            )

            msg = "비추천했습니다."
            return {"msg": msg}

        else:
            # 이미 추천했던 게시글일 경우.
            if board_reaction["reaction_type"] == "비추천":
# 기존
#                 print("이미 비추천한 게시글입니다.")
# 추가
                # 기존 로그(비활성화): print("이미 비추천한 게시글입니다.")
                pass  # 추가 개인정보 로그 비활성화
                msg = "이미 비추천한 게시글입니다."
                return {"msg": msg}

            sql_update_down = text("""
                                update board_reactions
                                set reaction_type = :reaction_type
                                where board_code = :board_code
                                and user_code = :user_code
                                """)
            session.exec(
                sql_update_down,
                params={
                    "reaction_type": "비추천",
                    "board_code": board_code,
                    "user_code": user_code,
                },
            )

            sql_update_board_down = text("""
                                    update board_posts
                                    set board_down_count = board_down_count + 1,
                                    board_up_count = board_up_count - 1
                                    where board_code = :board_code
                                    """)

            session.exec(sql_update_board_down, params={"board_code": board_code})

    except Exception as e:
# 기존
#         print("게시글 비추천 처리 중 오류:", e)
# 추가
        # 기존 로그(비활성화): print("게시글 비추천 처리 중 오류:", e)
        pass  # 추가 개인정보 로그 비활성화
        session.rollback()
        raise

    session.commit()
    msg = "비추천했습니다."
    return {"msg": msg}

# @router.get("/meal")
# def meal(request: Request, session: Session = Depends(get_session)):
#     return templates.TemplateResponse(request, "pages/board/meal.html")


# 휴지통
# @router.get('/exercise/api/')
# def exercise_modal(request: Request,
#                    board_code: int,
#                    session: Session = Depends(get_session)):
#     # board_detail = []
#     print('/exercise/api 실행 성공. 가져온 board_code:', board_code)
#     try:
#         sql = text('''
#                    select board_title,
#                    category_name,
#                    (select user_name
#                    from board_posts bp
#                    join users u using(user_code)
#                    where board_code = :board_code) as board_writer,
#                    board_content,
#                    date_format(board_created_at, '%Y.%m.%d') as board_created_at,
#                    board_view_count,
#                    board_up_count,
#                    board_down_count,
#                    board_comment_count,
#                    date_format(comment_created_at, '%Y.%m.%d') as comment_created_at,
#                    (select user_name
#                    from comments c
#                    join users u using(user_code)
#                    where board_code = :board_code) as comment_writer,
#                    comment_content
#                    from board_posts bp
#                    join board_categories bc using(category_code)
#                    join users u using(user_code)
#                    join comments c using(board_code)
#                    where board_code = :board_code
#                    ''')
#         result = session.exec(sql, params={'board_code': board_code})
#         board_detail = result.mappings().fetchall()

#         print(board_detail)


#     except Exception as e:
#         print('상세보기 이동 중 오류:', e)

#     return templates.TemplateResponse(
#                     request, "pages/board/detail-modal.html", {"board_detail": board_detail
#                                                         }
#                 )
# 추가


