// window.onload = () => {
document.addEventListener('DOMContentLoaded', function () {
// 기존
//     console.log('스크립트 실행됨');
// 추가
    // 개인정보 로그 비활성화: console.log('스크립트 실행됨');

    // 정렬 조건 주기 위한 타겟.
    const order_columns = document.querySelectorAll('[scope="col"]');
    // const order_table = document.querySelector('.ui-table');

    // 검색어 가져오기
    const search_input = document.getElementById('search');

    order_columns.forEach(function (column) {
        column.addEventListener('click', async function () {
            // 현재 url 주소 가져와서 담아줄 변수 선언.
            const url = new URL(window.location.href);

            // 쿼리 매개변수 담을 변수 선언.
            // const params = new URLSearchParams();

            let path = window.location.pathname;
            let selected_column = column.textContent.trim();
// 기존
//             console.log(selected_column);
// 추가
            // 개인정보 로그 비활성화: console.log(selected_column);

            let keyword = search_input.value.trim();

// 기존
//             let query_string = `?order_column=${encodeURIComponent(selected_column)}`;
// 
//             // encodeURI = 깨지지 않게 전달해주기 위한 내장함수?
//             // let order_column = encodeURI(selected_column);
//             // params.set("order_column", selected_column)
// 
//             if (keyword) {
//                 query_string += `$keyword=${encodeURIComponent(keyword)}`;
//             }
// 추가
            const params = new URLSearchParams({order_column: selected_column, keyword: keyword});
            let query_string = '?' + params.toString();

            // url.searchParams.set(params);

            // let order_column_id = column.textContent
            // order_table.setAttribute('id', `${order_column_id}`);
// 기존
//             console.log(column.textContent);
//             console.log(path);
//             console.log("클릭한 요소:", column);
//             console.log("태그 이름:", column.tagName);
//             console.log("정렬 컬럼명:", JSON.stringify(column.textContent));
// 추가
            // 개인정보 로그 비활성화: console.log(column.textContent);
            // 개인정보 로그 비활성화: console.log(path);
            // 개인정보 로그 비활성화: console.log("클릭한 요소:", column);
            // 개인정보 로그 비활성화: console.log("태그 이름:", column.tagName);
            // 개인정보 로그 비활성화: console.log("정렬 컬럼명:", JSON.stringify(column.textContent));
            // console.log(params);
// 기존
//             let response = await fetch(`${path}${query_string}`,
//                 { method: 'GET' }
//             )
// 
            window.location.href = path + query_string;

        })
    })

    // 게시글 작성 관련
    const write_modal = document.getElementById('board-write');
    const write_modal_open = document.querySelector('[data-modal-open="board-write"]');
    const write_modal_close = document.querySelectorAll('button[data-board-write-close]');

    write_modal_open.addEventListener('click', () => {
        const select_category = document.querySelector('#board-write-category');
        // console.log(path);
        // console.log(path.split('/')[2]);
        // console.log(select_category);
        const options = select_category.querySelectorAll('option');
        for (let i = 0; i < options.length; i++){
            if (path.split('/')[2] == 'health'){
                options[0].setAttribute('selected', '');
                options[1].removeAttribute('selected');
                options[2].removeAttribute('selected');
            }
            else if (path.split('/')[2] == 'exercise'){
                options[0].removeAttribute('selected');
                options[1].setAttribute('selected', '');
                options[2].removeAttribute('selected');
            }
            else if (path.split('/')[2] == 'meal'){
                options[0].removeAttribute('selected');
                options[1].removeAttribute('selected');
                options[2].setAttribute('selected', '');
            }
        }
        write_modal.classList.add('is-open');
        write_modal.setAttribute('aria-hidden', 'false');
    })

    write_modal_close.forEach(function (button) {
        button.addEventListener('click', () => {
            write_modal.classList.remove('is-open');
            write_modal.setAttribute('aria-hidden', 'true');
        }
        )
    })

    // 로그인 유저 정보
// 기존
//     const login_user = document.querySelector('strong[data-field="member-name"]');
// 추가
    const login_user = Number(document.getElementById('board-login-user-code').value);

    // console.log('로그인한 유저:', login_user.textContent);

    // modal 관련
    const detail_modal = document.getElementById('board-detail');
    const detail_modal_open = document.querySelectorAll('button[data-modal-open="board-detail"]');
    const detail_modal_close = document.querySelectorAll('button[data-board-detail-close]');

    // modal data 넣을 타겟들
    const board_title = document.getElementById('board-detail-title');
    const board_category = document.getElementById('board-detail-category');
    const board_writer = document.getElementById('board-detail-author');
    const board_created = document.getElementById('board-detail-created');
    const board_content = document.getElementById('board-detail-content');
    const board_view = document.getElementById('board-detail-views');
    const board_up = document.getElementById('board-detail-up-count');
    const board_down = document.getElementById('board-detail-down-count');
    const board_comment_count = document.getElementById('board-detail-comment-count');
    const board_comment_empty = document.getElementById('board-comment-empty');
    const board_comment_list = document.getElementById('board-comment-list');

    // 댓글 작성 관련
    const comment_page_num = document.getElementById('board-page-num');
    const comment_board_code = document.getElementById('board-comment-board-code');

    // 추천/비추천
    const up = document.getElementById('board-detail-up');
    const down = document.getElementById('board-detail-down');

    let path = window.location.pathname;

    let category_name = path.split('/')[2];

// 기존
//     console.log(path);
// 추가
    // 개인정보 로그 비활성화: console.log(path);

    up.addEventListener('click', async function () {
        let response = await fetch(`${path}/${comment_board_code.value}/up`, {
            method: 'GET'
        })

        const data = await response.json()
        // console.log(data)
        // console.log(data.msg);
        // console.log(data['msg'])

// 기존
//         alert(data.msg)
// 추가
        alert(data.msg);
        await refreshBoardCounts();
        // console.log('response.text() : ', response.text());
        // console.log('response.text() : ', response.text('PromiseResult'));
        // console.log('response.json() : ', response.json());
        // console.log('response : ', response);
    })

    down.addEventListener('click', async function () {
        let response = await fetch(`${path}/${comment_board_code.value}/down`, {
            method: 'GET'
        })
        const data = await response.json()
// 기존
//         alert(data.msg)
// 추가
        alert(data.msg);
        await refreshBoardCounts();
    })

    detail_modal_open.forEach(function (button) {
        button.addEventListener('click', async function () {
// 추가
            clearReply();
            document.getElementById('board-comment-content').value = '';
            detail_modal.querySelectorAll('details[open]').forEach(function (item) { item.open = false; });
            // console.log('전체 URL:', window.location.href);
            // console.log('경로:', window.location.pathname);  
            // alert('나눌림')

            let comment_list = document.querySelectorAll('.board-comment-item');
            for (let i = 0; i < comment_list.length; i++) {
                comment_list[i].remove();
            }

            // let path = window.location.pathname;

// 기존
//             let page_num = path.slice(-1);
// 추가
            let page_num = Number(path.split('/').filter(Boolean).pop());
            // console.log('page_num:', page_num);
            // console.log(path)

            // console.log('게시글 눌림', button);
            // console.log('눌린 게시글 번호:', button.value);

            let view_cnt_resp = await fetch(`${path}/${button.value}/view`, {
                method: 'GET'
            })

            let response = await fetch(`${path}/${button.value}`, {
                method: 'GET'
            })

            const data = await response.json();
// 추가
            if (!response.ok || !Array.isArray(data) || !data[0]) {
                alert(data.detail || '게시글을 찾을 수 없습니다.');
                return;
            }

            // console.log(data);
            // console.log(data[0]);
            // console.log(data[1]);

            // 게시글 수정 관련
            const board_edit = document.getElementById('board-post-owner-actions');
            const edit_bcode = document.getElementById('board-post-edit-code');

// 기존
//             if (data[0].board_writer == login_user.textContent)
// 추가
            if (Number(data[0].board_user_code) == login_user)
                board_edit.hidden = false;
            else
                board_edit.hidden = true;

// 기존
//             board_edit.addEventListener('click', async function (event) {
//                 // 부모로 전달되는 것 막기
//                 event.stopPropagation();
// 
//                 // 의도한대로 이벤트 동작이 일어나는지 확인.
//                 // console.log(event.target);
// 
//                 if (event.target.textContent.trim() == '게시글 수정') {
//                     // console.log('게시글 수정 눌림');
//                     edit_bcode.value = data[0].board_code;
//                 }
//                 else if (event.target.textContent.trim() == '게시글 삭제') {
//                     console.log('게시글 삭제 눌림');
//                     // 게시글 삭제
//                     const delete_board = document.querySelector('[data-board-post-delete]');
//                     // console.log('게시글 삭제의 삭제하기 버튼 가져와짐', delete_board);
//                     delete_board.addEventListener('click', async function () {
//                         console.log('board_code : ', button.value)
//                         let data = {
//                             'board_code': button.value
//                         }
// 
//                         let response = await fetch('/board/delete',
//                             {
//                                 method: 'DELETE',
//                                 headers: {
//                                     'Content-type': 'application/json'
//                                 },
//                                 body: JSON.stringify(data)
//                                 // body: JSON.stringify({
//                                 //     'board_code': button.value
//                                 // })
//                             })
// 
//                         result = response.json()
//                     })
//                 }
// 
//             })
// 추가
            edit_bcode.value = data[0].board_code;
            document.getElementById('board-post-delete-code').value = data[0].board_code;
            document.getElementById('board-post-edit-title').value = data[0].board_title;
            document.getElementById('board-post-edit-content').value = data[0].board_content;

            comment_board_code.value = data[0].board_code;
            comment_page_num.value = page_num;

// 기존
//             board_title.textContent = data[0].board_title;
// 추가
            board_title.textContent = '게시글 상세';
            document.getElementById('board-detail-subject').textContent = data[0].board_title;
            board_category.textContent = data[0].category_name;
            board_writer.textContent = data[0].board_writer;
            board_created.textContent = data[0].board_created_at;
            board_content.textContent = data[0].board_content
            board_view.textContent = data[0].board_view_count;
            board_up.textContent = data[0].board_up_count;
            board_down.textContent = data[0].board_down_count;
// 기존
//             board_comment_count.textContent = data[1].length;
// 추가
            board_comment_count.textContent = data[1].filter(function (item) { return item.comment_content.trim() != '삭제된 댓글입니다.'; }).length;

            // 게시글에 댓글이 없다면
            if (data[1].length == 0)
                board_comment_empty.hidden = false;

            // 게시글에 댓글이 있다면
            if (data[1].length > 0) {
                board_comment_empty.setAttribute('hidden', 'true');
                for (let i = 0; i < data[1].length; i++) {
                    // console.log(`현재 댓글 : ${i}번째`, data[1][i]);
                    const template = document.getElementById('board-comment-template');
                    // template tag 출력
                    // console.log(template);

                    // template tag값 복제
                    // console.log(document.importNode(template));
                    // console.log(document.importNode(template.content));

                    // template tag값 복제, true = option. 기본값 = false.
                    // true로 줄 시 자식 컨텐츠들까지 복제됨.
                    // 배열 같은 걸 따로 선언해주지 않아도 importNode 또한 횟수만큼 반복됨.
                    // element.content = importNode의 전달인자 느낌.
                    // .content로 접근하면 복제한 template의 내용물인 #document-fragment 복제. 
                    // console.log(document.importNode(template, true));
                    // console.log(document.importNode(template.content, true));

                    const comment = document.importNode(template.content, true);

                    // 댓글 수정 관련
                    const comment_edit = comment.querySelector('[data-comment-owner-actions]');
                    const edit_ccode = comment.querySelector('[data-comment-edit-code]');
                    const comment_edit_content = comment.querySelector('[data-comment-edit-content]');
// 추가
                    edit_ccode.value = data[1][i].comment_code;
                    comment_edit_content.value = data[1][i].comment_content;
                    comment.querySelector('li').id = 'board-comment-' + data[1][i].comment_code;

// 기존
//                     if (data[1][i].comment_writer == login_user.textContent)
// 추가
                    if (Number(data[1][i].comment_user_code) == login_user)
                        comment_edit.hidden = false;
                    else
                        comment_edit.hidden = true;

                    comment_edit.addEventListener('click', async function (event) {
                        event.stopPropagation();
                        // console.log(event.target);
                        if (event.target.textContent.trim() == '댓글 수정') {
// 기존
//                             console.log('댓글 수정 눌림');
// 추가
                            // 개인정보 로그 비활성화: console.log('댓글 수정 눌림');
                            edit_ccode.value = data[1][i].comment_code;
                        }

                        else if (event.target.textContent.trim() == '댓글 삭제') {
// 기존
//                             console.log('댓글 삭제 눌림');
// 추가
                            // 개인정보 로그 비활성화: console.log('댓글 삭제 눌림');
                            edit_ccode.value = data[1][i].comment_code;
                        }


                        // 댓글 수정
                        // const save_edit_comm = document.querySelector('button[data-comment-update]');
                        // const comment_edit_content = document.querySelector('[data-comment-edit-content]');


                        if (event.target.textContent.trim() == '변경 저장') {
// 기존
//                             console.log('댓글 변경 저장 눌림');
// 추가
                            // 개인정보 로그 비활성화: console.log('댓글 변경 저장 눌림');
                            // console.log('event.target:', event.target, 'event.target.value:', event.target.value);
                            // console.log('value인지 textContent인지 테스트. 이건 value:', comment_edit_content.value);
                            // console.log('value인지 textContent인지 테스트. 이건 textContent:', comment_edit_content.textContent);
                            let data = {
                                'page_num': page_num,
                                'comment_code': edit_ccode.value,
                                'comment_content': comment_edit_content.value
                            }
// 기존
//                             console.log(data);
// 추가
                            // 개인정보 로그 비활성화: console.log(data);
                            let response = await fetch('/board/comments/edit',
                                {
                                    method: 'PATCH',
                                    headers: {
// 기존
//                                         'Content-type': 'applicataion/json'
// 추가
                                        'Content-type': 'application/json'
                                    },
                                    body: JSON.stringify(data)
                                })
// 기존
//                             result = response.json()
//                             console.log('데이터 fetch로 보내고 돌아옴');
// 추가
                            const result = await response.json();
                            if (!response.ok || result.detail) {
                                alert(result.detail || '요청에 실패했습니다.');
                                return;
                            }
                            window.location.reload()
                            // 개인정보 로그 비활성화: console.log('데이터 fetch로 보내고 돌아옴');
                        }

                        if (event.target.textContent.trim() == '삭제하기') {
// 기존
//                             console.log('삭제하기 버튼 눌림');
// 추가
                            // 개인정보 로그 비활성화: console.log('삭제하기 버튼 눌림');
                            let response = await fetch('/board/comments/delete', {
                                method: 'PATCH',
                                headers: {
                                    'Content-type': 'application/json'
                                },
                                body: JSON.stringify(
                                    {
                                        'page_num': page_num,
                                        'comment_code': edit_ccode.value
                                    }
                                )
                            })
// 기존
//                             result = response.json();
// 추가
                            const result = await response.json();
                            if (!response.ok || result.detail) {
                                alert(result.detail || '요청에 실패했습니다.');
                                return;
                            }
                            window.location.reload();
                        }

                        // 애초에 부모에 위임을 해둬서 click이 추가가 될 리가 없음.
                        // 이미 전부 click 이벤트가 등록돼있기에
                        // save_edit_comm.addEventListener('click', async function () {
                        // console.log('댓글 변경 저장 눌림');
                        // let data = {
                        //     'page_num': page_num,
                        //     'board_content': comment_edit_content.value
                        // }
                        // console.log(data);
                        // let response = await fetch('/board/comments/edit',
                        //     {
                        //         method: 'PATCH',
                        //         headers: {
// 기존
//                         //             'Content-type': 'applicataion/json'
// 추가
                        //             'Content-type': 'application/json'
                        //         },
                        //         body: JSON.stringify(data)
                        //     })
                        // result = response.json()
                        // console.log('데이터 fetch로 보내고 돌아옴');
                        // })
                    })


                    comment.querySelector('.board-comment-author').textContent = data[1][i].comment_writer;
                    comment.querySelector('.board-comment-created').textContent = data[1][i].comment_created_at;
                    comment.querySelector('.board-comment-text').textContent = data[1][i].comment_content;

                    if (data[1][i].comment_content.trim() == '삭제된 댓글입니다.') {
                        comment_edit.hidden = true;
                        comment_edit.disabled = true;
                        // comment_reply_btn.hidden = true;
                        // comment_reply_btn.disabled = true;
                    }

// 기존
//                     let levelmargin = `${data[1][i].level} * ${20}px`;
//                     if (data[1][i].level >= 3)
//                         levelmargin = `${20 * data[1][i].level}px`
// 추가
                    let levelmargin = `${Math.min(100, 20 * (Number(data[1][i].level) - 1))}px`;


                    if (data[1][i].parent_comment_code != null) {
                        // console.log('부모 댓글 있는 대댓글 요소', comment.querySelector('li'));
                        comment.querySelector('li').classList.add('is-reply');
                        if (data[1][i].level >= 2) {
                            // console.log('데이터 Lv3 이상 : ', data[1][i], data[1][i].level)
                            // comment.style.marginLeft = '30px';
                            //  = { marginLeft: '30px', paddingLeft: '21px' };
                            comment.querySelector('li').style.marginLeft = levelmargin;
                            // comment.style.paddingLeft = '21px';
                        }
                    }

                    board_comment_list.append(comment);

                }

                // 답글 작성
                const comment_reply_btn = document.querySelectorAll('button[data-comment-reply]');
                const reply = document.getElementById('board-comment-parent-code');

                for (let i = 0; i < data[1].length; i++) {
                    // 삭제된 댓글일 경우
                    if (data[1][i].comment_content.trim() == '삭제된 댓글입니다.') {
                        comment_reply_btn[i].hidden = true;
                        comment_reply_btn[i].disabled = true;
                    }
                    // 답글 버튼 누를 시
                    comment_reply_btn[i].addEventListener('click', () => {
                        // if (open_reply.hidden == false) {
                        //     alert(`현재 '${data[1][i].comment_writer}' 님에게 답글 작성중입니다.`);
                        //     return;
                        // }
                        // console.log(`${i}번째 댓글 답글 버튼 눌림`);
                        const open_reply = document.getElementById('board-comment-reply-target');
// 기존
//                         this.setAttribute('data-comment-code', data[1][i].comment_code);
//                         this.setAttribute('data-comment-user-name', data[1][i].comment_writer);
// 추가
                        comment_reply_btn[i].setAttribute('data-comment-code', data[1][i].comment_code);
                        comment_reply_btn[i].setAttribute('data-comment-user-name', data[1][i].comment_writer);

                        reply.value = data[1][i].comment_code;

                        document.getElementById('board-comment-reply-name').textContent = data[1][i].comment_writer;
// 기존
//                         console.log(this);
//                         open_reply.toggleAttribute('hidden');
// 추가
                        // 개인정보 로그 비활성화: console.log(this);
                        open_reply.hidden = false;

                        if (open_reply.hidden == true) {
// 기존
//                             this.setAttribute('data-comment-code', '');
//                             this.setAttribute('data-comment-user-name', '');
// 추가
                            comment_reply_btn[i].setAttribute('data-comment-code', '');
                            comment_reply_btn[i].setAttribute('data-comment-user-name', '');
                            document.getElementById('board-comment-reply-name').textContent = '';
                            reply.value = '';
                            // console.log(this);
                            // console.log(reply.value);
                        }
                    })

                }

            }

            // const comment_form = document.getElementById('board-comment-form');
            // comment_form.addEventListener('submit', async function (event) {
            //     event.preventDefault();
            //     console.log('댓글 작성 버튼 눌림');

            //     const form_data = new FormData(comment_form);

            //     console.log(form_data);

            //     for (const entry of form_data.entries()){
            //         console.log(entry);
            //         console.log('전달될 필드 name:',entry[0]);
            //         console.log('전달될 필드 value:',entry[1]);
            //     }

            //     let response = await fetch('/board/comments/create/', {
            //         method: 'POST',
            //         body: form_data
            //     })

            //     const response_data = await response.json();

            //     console.log('요청 처리 성공');
            //     console.log(response_data);

            // })
            detail_modal.classList.add('is-open');
            detail_modal.setAttribute('aria-hidden', 'false');
// 추가
            const targetCode = new URLSearchParams(window.location.search).get('comment_code');
            if (targetCode) {
                const target = document.getElementById('board-comment-' + targetCode);
                if (target) { target.classList.add('is-target'); target.scrollIntoView({block: 'center'}); }
            }

        })
    })

    detail_modal_close.forEach(function (button) {
        button.addEventListener('click', () => {
            // let path = window.location.pathname;
            // let response = await fetch(`${path}`, {
            //     method: 'GET'
            // }
            // )
            // console.log(response);
// 기존
//             console.log('닫기 버튼 눌림');
// 추가
            // 개인정보 로그 비활성화: console.log('닫기 버튼 눌림');
            // const comment = document.querySelector('.board-comment-text');
            // comment.textContent = '';
// 추가
            clearReply();
            comment_board_code.value = '';
            detail_modal.classList.remove('is-open');
            detail_modal.setAttribute('aria-hidden', 'true');
        })
    })
// 추가

    function clearReply() {
        document.getElementById('board-comment-parent-code').value = '';
        document.getElementById('board-comment-reply-target').hidden = true;
        document.getElementById('board-comment-reply-name').textContent = '';
    }
    document.getElementById('board-comment-reply-cancel').addEventListener('click', clearReply);

    async function refreshBoardCounts() {
        const code = comment_board_code.value;
        if (!code) return;
        const response = await fetch(`${path}/${code}`);
        const data = await response.json();
        if (!response.ok || !data[0] || comment_board_code.value != code) return;
        board_up.textContent = data[0].board_up_count;
        board_down.textContent = data[0].board_down_count;
        board_comment_count.textContent = data[0].board_comment_count;
        detail_modal_open.forEach(function (button) {
            if (button.value != code) return;
            const row = button.closest('tr');
            row.querySelector('[data-field="post-likes"]').textContent = data[0].board_up_count;
            row.querySelector('[data-field="post-dislikes"]').textContent = data[0].board_down_count;
            row.querySelector('[data-field="post-comments"]').textContent = data[0].board_comment_count;
        });
    }

    const delete_board = document.querySelector('[data-board-post-delete]');
    delete_board.addEventListener('click', async function () {
        if (delete_board.disabled || !comment_board_code.value) return;
        delete_board.disabled = true;
        try {
            const response = await fetch('/board/delete', {
                method: 'DELETE', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({board_code: comment_board_code.value})
            });
            const result = await response.json();
            if (!response.ok || result.detail) { alert(result.detail || '삭제하지 못했습니다.'); return; }
            window.location.href = result.redirect_url;
        } catch (error) { alert('삭제 요청에 실패했습니다. 다시 시도해주세요.'); }
        finally { delete_board.disabled = false; }
    });

    function bindBoardForm(id) {
        const form = document.getElementById(id);
        let busy = false;
        form.addEventListener('submit', async function (event) {
            event.preventDefault();
            if (busy) return;
            busy = true;
            try {
                const response = await fetch(form.action, {method: 'POST', body: new FormData(form)});
                const result = await response.json();
                if (!response.ok || result.detail) { alert(result.detail || '저장하지 못했습니다.'); return; }
                if (result.redirect_url) window.location.href = result.redirect_url;
                else window.location.reload();
            } catch (error) { alert('저장 요청에 실패했습니다. 다시 시도해주세요.'); }
            finally { busy = false; }
        });
    }
    bindBoardForm('board-post-edit-form');
    bindBoardForm('board-comment-form');

    // 마이페이지 목록에서 원문과 해당 댓글로 바로 이동합니다.
    const openCode = new URLSearchParams(window.location.search).get('board_code');
    if (openCode) {
        detail_modal_open.forEach(function (button) {
            if (button.value == openCode) button.click();
        });
    }

})
// }











// 휴지통
// const board_comment_author = document.getElementsByClassName('board-comment-author');
// const board_comment_created = document.getElementsByClassName('board-comment-created');
// board_comment_author[i].textContent = data[1][i].comment_writer;
// board_comment_created[i].textContent = data[1][i].comment_created_at;

// board_comment_meta.append(board_comment_author[i]);
// board_comment_meta.append(board_comment_created[i]);

// const comment_list_item = document.createElement('div');
// comment_list_item.innerHTML = `<li class="board-comment-item">
//         <div class="board-comment-meta">
//             <strong class="board-comment-author">${data[1][i].comment_writer}</strong>
//             <time class="board-comment-created">${data[1][i].comment_created_at}</time>
//         </div>

//         <p class="board-comment-text">${data[1][i].comment_content}</p>

//         <button type="button"
//             class="ui-table-link"
//             data-comment-reply
//             data-comment-code=""
//             data-comment-user-name="">
//             답글
//         </button>
//     </li>`
// board_comment_list.append(comment_list_item);
// board_comment_list.append(board_comment_meta);