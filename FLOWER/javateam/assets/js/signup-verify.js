window.onload = () => {
    // const verify_btn = document.querySelector('.signup-verify-button');

    // data-phone-open과 같은 건 [] 대괄호로 가져올 수 있다.
    const verify_btn = document.querySelector('[data-phone-open]');
    const verify_phone = document.querySelector('#signup-phone');
    const verify_name = document.querySelector('#signup-name');
    const modal = document.querySelector('.signup-modal-box');
    const signup_modal = document.querySelector('[data-phone-modal]');
    // const modal_close_btn = modal.querySelector('.signup-modal-heading button');
    const modal_close_btn = modal.querySelector('[data-signup-modal-close]');
    // const modal_verify_btn = document.querySelector('.signup-modal .signup-verify-button');
    const verify_confirm = document.querySelector('[data-phone-confirm]');
    let mobileNum = '';
// 추가
    // [추가된 코드] 입력 전 참조되는 인증 상태 변수
    let temp_phone = '';
    let verify_status = 'false';
    let verify_num = parseInt(Math.random() * 1000000);
    let verify_flag = false;

    const koreanOnly = /[^ㄱ-힣]/g;

    verify_name.addEventListener('input', function () {
        this.value = this.value.replace(koreanOnly, '');



        if (this.value.length > 10) {
            alert('10글자까지만 된다 했제')
            this.value = this.value.slice(0, 10)
            verify_name.focus()
            return
        }
    })

// 추가
    // [추가된 코드] 직접 입력·붙여넣기·지우기 시 전화번호 형식 유지
    verify_phone.addEventListener('input', function () {
// 기존
// 
//         this.value = this.value.replace(/[^0-9-]/g, '')
// 
//         // number = this.value;
// 
//         // if(number.length == 11) {
//         //     num1 = number.slice(0,3)
//         //     num2 = number.slice(3,7)
//         //     num3 = number.slice(7,11)
// 
//         //     result = `${num1}-${num2}-${num3}`
// 
//         //     this.value = result
//         // }
// 
//         // if(this.value.length > 11) {
//         //     this.value = result
//         // }
// 
//         let phone_hyphon = verify_phone.value;
//         // // console.log(phone_hyphon.length);
//         // // console.log(phone_hyphon[0]);
// 
//         let phone_num = '';
//         phone_num += phone_hyphon;
//         // console.log('현재 phone_num length:', phone_num.length, '현재 phone_num :', phone_num);
//         // console.log('현재 verify_phone:', verify_phone.value);
//         // console.log('현재 phone_hyphon:', phone_hyphon);
// 
// 
//         if ((phone_num.length == 3) || (phone_num.length == 8)) {
//             verify_phone.value += '-';
//             // verify_phone.value = verify_phone.value.replace(/[^0-9-]/g, '')
//         } else if (phone_num.length == 9) {
//             verify_phone.value = phone_hyphon.slice(0, 8);
//         } else if (phone_num.length == 4) {
//             verify_phone.value = phone_hyphon.slice(0, 3);
//         }
// 
//         // console.log(phone_num);
// 
//         // 13자리 초과 방지.
//         if (phone_num.length > 13) {
//             verify_phone.value = verify_phone.value.slice(0, 13);
//         }
//         mobileNum = verify_phone.value.slice(0, 3) + verify_phone.value.slice(4, 8) + verify_phone.value.slice(9, 13);
//         // console.log(mobileNum);
// 
//         if ((temp_phone != verify_phone.value) && (verify_flag == true)) {
//             alert('휴대전화 번호 변경이 감지됐습니다. 재인증이 필요합니다.');
// 추가
        const digits = this.value.replace(/\D/g, '').slice(0, 11);
        this.value = digits.length > 7 ? digits.slice(0,3) + '-' + digits.slice(3,7) + '-' + digits.slice(7)
            : digits.length > 3 ? digits.slice(0,3) + '-' + digits.slice(3) : digits;
        mobileNum = digits;
        if (verify_flag && temp_phone != this.value) {
            verify_flag = false;
            next_btn.disabled = true;
// 추가
            alert('휴대전화 번호가 변경되어 재인증이 필요합니다.');
        }
// 기존
// 
//     })
//     verify_btn.addEventListener('click', async function () {
//         let input_name = verify_name.value;
//         let input_phone = verify_phone.value;
//         if ((input_name.trim().length >= 3) && (input_phone.trim().length == 13)) {
//             signup_modal.classList.add('is-open');
//             signup_modal.setAttribute('aria-hidden', 'false');
//         } else if ((input_name.trim().length == 0) && (input_phone.trim().length == 0)) {
//             alert('필수 입력값을 입력해주세요. 이름, 휴대전화 번호는 필수 입력값입니다.');
//         } else if (input.name.trim() == '') {
//             alert('이름을 입력해주세요.');
//             input_name.focus();
//         } else if (input_name.trim().length < 3) {
//             alert('이름은 3글자 이상이어야 합니다.');
//             input_name.focus();
//         } else if (input.phone.trim().length < 13) {
//             alert('휴대전화 번호를 입력해주세요.');
//             input_phone.focus();
//         }
//         let testResponse = await fetch(`/auth/signup/verify/api?name=${input_name}&phone=${input_phone}`, {
//             method: 'GET'
//         })
// 
//         // const testData = await testResponse.json()
//         // console.log(testData);
// 추가
    });
// [추가된 코드] 이름·전화 검사
verify_btn.addEventListener('click', async function () {
    const name = verify_name.value.trim();
    const phone = verify_phone.value.trim();
    if (name == '') {
        alert('이름을 입력해주세요.');
        verify_name.focus();
        return;
// 기존
//     })
// 추가
    }
    if (!/^010-\d{4}-\d{4}$/.test(phone)) {
        alert('휴대전화 번호를 010-0000-0000 형식으로 입력해주세요.');
        verify_phone.focus();
        return;
    }
    try {
        const params = new URLSearchParams({name: name, phone: phone});
        const response = await fetch('/auth/signup/verify/api?' + params.toString());
        if (!response.ok) throw new Error('입력 정보를 전달하지 못했습니다.');
        signup_modal.classList.add('is-open');
        signup_modal.setAttribute('aria-hidden', 'false');
    } catch (error) {
        alert(error.message);
    }
});

    modal_close_btn.addEventListener('click', () => {
        signup_modal.classList.remove('is-open');
        signup_modal.setAttribute('aria-hidden', 'true');
        const guide = document.querySelector('#phone-sms-guide');
        guide.setAttribute('hidden', '');
    })

    const dataSend = document.querySelector('[data-phone-send]')
    // console.log(dataSend)

    dataSend.addEventListener('click', function () {
        const smsCode = document.querySelector('#phone-sms-code');

        // 인증번호 6자리가 계속 이어붙을 수 있으니 누를 때마다 먼저 초기화.
        smsCode.innerHTML = '';

        verify_num = parseInt(Math.random() * 1000000);

        // console.log('데이터센드 눌림')

        const guide = document.querySelector('#phone-sms-guide');

        // console.log('가이드', guide);

        guide.removeAttribute('hidden');


        smsCode.innerHTML += verify_num;

        // console.log('핸드폰 번호:', verify_phone.value);
        // console.log('인증번호:', verify_num);
    })

    const next_btn = document.querySelector('.signup-controls .signup-next');
    next_btn.disabled = true;

    verify_confirm.addEventListener('click', async function () {

        let response = await fetch('/auth/sms/send', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                mobileNum: `${mobileNum}`,
                text: `${verify_num}`
            })
        })

        const data = await response.json()

        // let testReponse = await fetch(`/auth/signup/verify/api?name=${verify_name.value}&phone=${verify_phone.value}`,{
        //     method: 'GET'
        // })

        // const testData = await response.json()

// 기존
//         console.log(data);
//         console.log(data['verify_status']);
// 추가
        // 기존 로그(비활성화): console.log(data);
        // 기존 로그(비활성화): console.log(data['verify_status']);
        // console.log(typeof (data['verify_status']))

        verify_status = data['verify_status']
        temp_phone = data['temp_phone'];
        // console.log(temp_phone);

        if (verify_status == 'true') {
            const status_test = document.querySelector('[data-phone-status]');

            status_test.innerHTML = '휴대폰 인증이 완료됐습니다.'

            // next_btn.removeAttribute('disabled');
            // next_btn.setAttribute('href', '/signup/terms');

            // next_btn.setAttribute('onclick', 'location.href="/auth/signup/terms"')

            alert('인증 처리가 완료됐습니다.')
            verify_flag = true;
            next_btn.disabled = false;
            signup_modal.classList.remove('is-open');
            signup_modal.setAttribute('aria-hidden', 'true');
            const guide = document.querySelector('#phone-sms-guide');
            guide.setAttribute('hidden', '');
        }
    })

    // next_btn.addEventListener('click',function(){
    //     window.location.href = 'http://localhost:8000/auth/signup/terms'
    // })
}