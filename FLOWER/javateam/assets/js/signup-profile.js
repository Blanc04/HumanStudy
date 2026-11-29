window.onload = () => {
    const search_postcode = document.querySelector('[data-action="lookup-postcode"]')
    const sido = document.getElementById('signup-region');
    // const sido_list = sido.getElementsByTagName('option');
    // const selected_sido = sido.querySelector('option[selected]');
    // const selected_sido = sido.querySelector('option[value=""]');
    const sigungu = document.getElementById('signup-district');
    const addr_detail = document.getElementById('signup-address');
    let temp_id = '';
    // console.log(sido);
    // console.log(selected_sido);
    // console.log(selected_sido_value);
    // console.log(select_sido);
    // for (let i = 0; select_sido.length; i++){
    //     console.log(select_sido[i].value);
    // }
    // sido.addEventListener('change', function () {
    //     // console.log(sido.value);
    //     selected_sido.setAttribute('value', sido.value);
    // })

    search_postcode.addEventListener('click', function () {
        new kakao.Postcode({
            oncomplete: function (data) {
                // console.log(data);
                // console.log(data.address); // 주소 (시,도, 시군구, 도로명 주소)
                // console.log(data.zonecode); // postcode(우편번호)

                // console.log('api로 가져온 시,도 데이터:', data.sido);

                let addr_text = data.address.split(`${data.sigungu}`)[1] + ' (' + data.buildingName + ')';
                if (data.buildingName.trim() == '')
                    addr_text = data.address.split(`${data.sigungu}`)[1];

                // console.log(addr_text);

                if (sido.value == data.sido) {
                    // 이미 입력된 시, 도 데이터와 이후 가져온 api로 가져온 시,도 데이터가 같을 경우
                    sigungu.value = data.sigungu;
                    addr_detail.value = addr_text;
                } else {
                    // 그 외의 경우. 시,도 데이터가 입력돼있지 않은 경우 혹은 이전 데이터와 달라졌을 경우
                    sido.value = data.sido;
                    sigungu.value = data.sigungu;


                    addr_detail.value = addr_text;
                }




                // 상세 주소값 잘 찍히는지 확인.
                // console.log(data.address.split(`${data.sigungu}`)[1]);



                // console.log('select 태그의 시도 value:', sido.value);
                // console.log('현재 select 태그의 option value:', selected_sido.getAttribute('value'));


                // addr_detail.value = `${data.address} (${data.zonecode})`
                // signupAddressDetail.value = ''
            }
        }).open();
    })

    const input_id = document.getElementById('signup-user_id');
    const id_check = document.querySelector('[data-action="check-user_id"]');

    // console.log(input_id);

    // console.log(id_check);

    input_id.addEventListener('input', function () {
        const input_accept = /[^a-zA-Z0-9_]/g;
        this.value = this.value.replace(input_accept, '');
        // console.log(this.value.length);

        if (this.value.length > 20) {
            alert('20글자까지만 된다 했제');
            this.value = this.value.slice(0, 20);
            return;
        }
    })

    id_check.addEventListener('click', async function () {
        // id min값 체크.
        if (input_id.value.length < 4) {
            alert('id는 최소 4글자 이상이어야 합니다.');
            input_id.focus();
            return;
        }

        // GET 방식으로 조회할 땐, 조회 조건 같은 것들을 url에 싸서 보내주면 된다.
        let response = await fetch(`/auth/id_check/${input_id.value}`, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json'
            }
        })

        // let response = await fetch('/auth/profile/idcheck/'+input_id.value, {
        //     method: 'GET',
        //     headers: {
        //         'Content-Type': 'application/json'
        //     }
        // })

        const data = await response.json();

        // console.log(data);
        // console.log(data['exists']);

        if (data['exists'] == false) {
            alert(`${data['temp_id']}는 사용 가능한 아이디입니다.`);
            temp_id = data['temp_id'];
        } else {
            alert('이미 사용중인 아이디입니다.');
            input_id.value = '';
        }

    })

    const input_pw = document.querySelector('#signup-password');
    const input_pwconfirm = document.querySelector('#signup-password-confirm');
    let pw_flag = false;

    input_pwconfirm.addEventListener('input', () => {
        const pw_msg = document.querySelector('label[for="signup-password-confirm"]');
        pw_msg.innerHTML = '비밀번호 확인 <span>필수</span>';
        if (input_pw.value != input_pwconfirm.value) {
            input_pwconfirm.focus();
            pw_msg.innerHTML = `<span>입력하신 비밀번호가 일치하지 않습니다.</span>`;
            pw_flag = false;
        } else
            pw_flag = true;
    })

    // 기초건강정보 입력 modal
    const modal = document.querySelector('.signup-modal');
    const modal_open = document.querySelector('[data-health-open]');
    const modal_close_btn = modal.querySelector('button[data-signup-modal-close]');
    const modal_cancel = document.querySelector('.signup-modal-actions button[data-signup-modal-close]');
    // const email_modal = document.getElementById('signup-email-code-modal');
    // const email_modal_open = document.querySelector('button[data-action="verify-email"]');
    // const email_modal_close = document.querySelector('button[data-signup-email-close]');
    const modal_save = modal.querySelector('button[data-health-save]');

    modal_open.addEventListener('click', () => {
        modal.classList.add('is-open');
        modal.setAttribute('aria-hidden', 'false');
    })

    modal_close_btn.addEventListener('click', () => {
        modal.classList.remove('is-open');
        modal.setAttribute('aria-hidden', 'true');
    })

    modal_cancel.addEventListener('click', () => {
        modal.classList.remove('is-open');
        modal.setAttribute('aria-hidden', 'true');
    })

    modal_save.addEventListener('click', () => {
        alert('저장됐습니다.');
        modal.classList.remove('is-open');
        modal.setAttribute('aria-hidden', 'true');
    })


    // email_modal_open.addEventListener('click', async function() {
    //     email_modal.classList.add('is-open');
    //     email_modal.setAttribute('aria-hidden', 'false');
    //     const email = document.querySelector('#signup-email');

    //     let response = await fetch(`/auth/signup/profile/email/check/${email.value}`, {
    //         method: 'GET',
    //         headers: {
    //             'Content-Type': 'application/json'
    //         }
    //     })

    //     const data = await response.json()

    //     console.log(data);
        
    // })

    // email_modal_close.addEventListener('click', () => {
    //     email_modal.classList.remove('is-open');
    //     email_modal.setAttribute('aria-hidden', 'true');
    // })


    // const next_btn = document.querySelector('.signup-next');
// 기존
//     const next_btn = document.querySelector('[data-next-step="4"]');
//     const input_require_check = document.querySelectorAll('[required]');
// 추가
// [추가된 코드] 가입 검증
const next_btn = document.querySelector('[data-next-step="4"]');
const signupForm = document.getElementById('signup-main-form');
next_btn.disabled = false;
signupForm.addEventListener('submit', function (event) {
    const passwordInput = signupForm.elements.namedItem('password');
    const confirmInput = signupForm.elements.namedItem('password_confirm');
    if (passwordInput.value != confirmInput.value) {
        event.preventDefault();
        alert('비밀번호와 비밀번호 확인이 일치하지 않습니다.');
        confirmInput.focus();
        return;
    }
    // 기존 아이디 중복확인 결과와 현재 입력값을 비교합니다.
    if (temp_id != input_id.value) {
        event.preventDefault();
        alert('아이디 중복확인을 해주세요.');
    }
});
signupForm.addEventListener('invalid', function (event) {
    if (modal.contains(event.target)) {
        modal.classList.add('is-open');
        modal.setAttribute('aria-hidden', 'false');
    }
}, true);

// 기존
//     // next_btn.addEventListener('click', function () {
//     //     alert('다음눌림')
//     // })
// 
//     for (let i = 0; i < input_require_check.length; i++) {
//         input_require_check[i].addEventListener('blur', function () {
//             let nameList = []
//             // blur_flag = true;
// 
//             input_require_check.forEach(function (input) {
//                 next_btn.disabled = true;
// 
//                 if (input.value.trim() != '') {
//                     // console.log('들어있음')
//                     input.setAttribute('empty', 'false')
//                     if (String(input.getAttribute('name')) in nameList) {
//                         nameList.remove(String(input.getAttribute('name')))
//                     }
//                 } else {
//                     input.removeAttribute('empty')
//                     input.getAttribute('name');
//                     // console.log(typeof(input.getAttribute('name')));
//                     nameList.push(String(input.getAttribute('name')));
//                     console.log('비어있는 필수값들 : ', nameList);
//                 }
// 
//                 if (((nameList.length == 0 || nameList == []) && pw_flag == true) && (temp_id == input_id.value)){
//                     next_btn.disabled = false;
//                 } else {
//                     console.log('nameList : ', nameList)
//                     console.log('nameList : ', input.getAttribute('name'))
//                     console.log(String(input.getAttribute('name')) in nameList)
// 
//                     // if (input.getAttribute('name') == nameList[0]) {
//                     //     input.focus()
//                     // }
//                 }
//             })
// 
// 
//         })
//     }
// 
//     next_btn.addEventListener('click',function(){
//         // alert('ㅗㅗ');
//     })
    //     let cnt = 0

    //     input_require_check.forEach(function(input){
    //         if(input.value.trim() != ''){
    //             cnt++
    //             return;
    //         } else {
    //             input.style.bgcolor = 'red'
    //         }
    //         console.log('모두통과')
    //     })

    //     console.log(cnt)
    // })




    // let testCnt = 0
    // let totalCnt = 0

    // for(let i=0; i<input_require_check.length; i++){
    //     console.log(input_require_check[i])
    //     console.log(input_require_check[i].value)
    //     // if(input_require_check[i].value.trim() == ''){
    //     //     next_btn.disabled = true;
    //     //     break;
    //     // }
    //     // next_btn.disabled = false;
    //     input_require_check[i].addEventListener('blur',function(){
    //         if(input_require_check[i].value != '') {
    //             input_require_check[i].setAttribute('empty', 'false')
    //             // testCnt = 1
    //             // totalCnt += testCnt
    //             // console.log(testCnt)
    //             // console.log(totalCnt)
    //         } else {
    //             input_require_check[i].removeAttribute('empty')
    //             // testCnt = 0
    //             // totalCnt -= 1
    //             // console.log(testCnt)
    //             // console.log(totalCnt)
    //         }

    //         for(let j=0; j<input_require_check.length;j++) {
    //             if(input_require_check[j].getAttribute('empty', null) != null){
    //                 console.log('아닙니다', j)
    //                 console.log('---------------------')
    //                 if(j == 9 ){
    //                     next_btn.disabled = false;
    //                 } else {
    //                     next_btn.disabled = true;
    //                 }

    //             }
    //         }

    //     })

    // }

    // input_require_check.forEach(function (input) {
    //     input.addEventListener('blur', function () {
    //         // alert('나왔어요')
    //         // if (input.value == '') {
    //         //     alert('비어있음')
    //         //     next_btn.disabled = true;
    //         //     return;
    //         // }
    //         // console.log(input.value)
    //     })
    //     console.log(input_require_check)

    //     // for(let i=0; i<input_require_check.length; i++) {
    //     //     console.log(input_require_check[i].value)
    //     // }


    //     // if(input.value != '') {
    //     //     next_btn.disabled = false;
    //     // }

    // })


    // input_require_check.forEach(function (input) {

    //     input.addEventListener('change', function(){
    //         inputCnt += 1
    //         // if (input.value != ''){
    //         //     inputCnt += 1
    //         //     console.log(input, inputCnt)
    //         //     // next_btn.removeAttribute('disabled');
    //         // }

    //         console.log('input_require_check.length : ', input_require_check.length)
    //         console.log('inputCnt : ', inputCnt)

    //         if(Number(input_require_check.length) != Number(inputCnt)) {
    //             next_btn.disabled = true
    //         } else {
    //             next_btn.disabled = false
    //         }

    //     })

    //     // if(input_require_check.length != inputCnt) {
    //     //     next_btn.disabled = true
    //     // } else {
    //     //     next_btn.disabled = false
    //     // }

    //     // if(input_require_check.length == inputCnt){
    //     //     next_btn.disabled = false
    //     // } else {
    //     //     next_btn.disabled = true
    //     // }
    //     // console.log(input)
    //     // // console.log(input.ariaRequired)

    //     // if (input.value == '') {
    //     //     // console.log('모두 비어있음');
    //     //     // next_btn.disabled = false
    //     //     next_btn.setAttribute('disabled', '');
    //     //     next_btn.removeAttribute('onclick');
    //     // }
    //     // next_btn.removeAttribute('disabled');
    //     // next_btn.setAttribute('onclick', 'location.href="/auth/signup/complete"');

    // })


    // console.log(input_require_check.length);

    // for (let i = 0; input_require_check.length; i++) {
    // console.log(input_require_check[i]);
    // if (input_require_check[i].value == '') {
    //     next_btn.setAttribute('disabled', '');
    //     next_btn.removeAttribute('onclick');
    // }
    // next_btn.removeAttribute('disabled');
    // next_btn.setAttribute('onclick', 'location.href="/auth/signup/complete"');
    // }

    // const resendButton = document.querySelector('[data-action="resend-signup-email-code"]');
    // const resendStatus = document.querySelector('#resend-status');

    // resendButton.addEventListener('click', function () {
    //     resendStatus.style.display = 'block';
    //     resendButton.textContent = '요청 중…';
    // });

    // if (email_modal.classList.contains('is-open')) {
    //     let remainingTime = 300

    //     const countdown = document.querySelector('[data-countdown="id"]')
    //     const timeExtend = document.querySelector('[data-action="extend-signup-email-code"]')

    //     timeExtend.addEventListener('click', function(){
    //         remainingTime += 300

    //         if(remainingTime > 600) {
    //             remainingTime -= 300
    //             return alert('시간을 더 이상 연장하실 수 없습니다.')
    //         }
    //     })

    //     const timer = setInterval(function () {
    //         remainingTime--

    //         const minute = Math.floor(remainingTime / 60)
    //         const second = remainingTime % 60

    //         countdown.textContent = `${String(minute).padStart(2, '0')}:${String(second).padStart(2, '0')}`

    //         if (remainingTime <= 0) {
    //             clearInterval(timer)
    //             countdown.textContent = '00:00'

    //             findIdModal.classList.remove('is-open')
    //         }
    //     }, 1000)
    // }

// 기존
//     const exp = document.querySelector('#signup-exercise-exp');
//     const ex_years = document.getElementById('signup-exercise-years');
//     if (exp.value == 'experienced')
//         ex_years.removeAttribute('disabled');
//     else
//         ex_years.setAttribute('disabled', '');
// 추가
// [추가된 코드] 경력 상태·미기재 단독 선택
const exp = document.getElementById('signup-exercise-exp');
const ex_years = document.getElementById('signup-exercise-years');
function updateExperience() {
    ex_years.disabled = exp.value != 'experienced';
    if (ex_years.disabled) ex_years.value = '';
}
exp.addEventListener('change', updateExperience);
updateExperience();
function bindUnspecified(name) {
    const inputs = document.querySelectorAll(`input[name="${name}"][type="checkbox"]`);
    inputs.forEach(function (input) {
        input.addEventListener('change', function () {
            if (!input.checked) return;
            inputs.forEach(function (other) {
                if (input.value == '900' && other != input) other.checked = false;
                if (input.value != '900' && other.value == '900') other.checked = false;
            });
        });
    });
}
bindUnspecified('exercise_place');
bindUnspecified('exercise_equipment');

}