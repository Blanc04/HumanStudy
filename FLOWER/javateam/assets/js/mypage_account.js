document.addEventListener('DOMContentLoaded', function() {

    const accountEditButton = document.querySelector('[data-modal-open="account-edit"]')
    const accountEditModal = document.querySelector('#account-edit')
    const accountEditModalClose = document.querySelectorAll('[data-account-modal-close]')

    const accountEditForm = document.querySelector('#account-edit-form')
    const emailEditForm = document.querySelector('#email-change-form')

    const accountPhoneVerify = document.querySelector('#account-phone-verification')

    const emailSendStatus = document.querySelector('#email-change-send-status')

    const passwordChangeModal = document.querySelector('#password-change')
    const passwordChangeForm = document.querySelector('#password-change-form')
    const passwordChangeCheckStatus = document.querySelector('#password-change-check-status')
    const passwordChangeError = document.querySelector('#password-change-error')



    accountEditButton.addEventListener('click',function(){
        accountEditModal.classList.add('is-open')
        accountEditModal.setAttribute('aria-hidden', 'false')
    })

    accountEditModalClose.forEach(function(button){
        button.addEventListener('click',function(){
            accountEditForm.reset()
            emailEditForm.reset()

            accountEditModal.classList.remove('is-open')
            accountEditModal.setAttribute('aria-hidden', 'true')

            accountPhoneVerify.setAttribute('hidden', '')

            emailChangeModal.classList.remove('is-open')
            emailChangeModal.setAttribute('aria-hidden', 'true')

            emailSendStatus.setAttribute('hidden', '')

            passwordChangeForm.reset()
            passwordChangeModal.classList.remove('is-open')
            passwordChangeModal.setAttribute('aria-hidden', 'true')
            passwordChangeCheckStatus.setAttribute('hidden', '')

            passwordChangeError.hidden = true

        })
    })

    const accountEditAddressSearch = document.querySelector('#account-edit-address-search')
    const accountEditAddress = document.querySelector('#account-edit-address')
    const accountEditRegion = document.querySelector('#account-edit-region')
        
    accountEditAddressSearch.addEventListener('click',function(){
        new kakao.Postcode({
            oncomplete: function(data) {
                console.log(data)
                console.log(data.address)
                console.log(data.zonecode)

                accountEditRegion.value = `${data.sido}`
                accountEditAddress.value = `${data.address}`
            }
        }).open();
    })

    const accountSendCodeButton = document.querySelector('#account-phone-send-code')
    const accountEditPhone = document.querySelector('#account-edit-phone')
    const accountPhoneCode = document.querySelector('#account-phone-code')
    const accountPhoneVerifyCode = document.querySelector('#account-phone-verify-code')

    let checkCode = ''

    const submitButton = document.querySelector('#account-edit-form [type="submit"]')

    accountSendCodeButton.addEventListener('click',function(){
        accountPhoneVerify.removeAttribute('hidden')

        fetch('/mypage/account/sms/code',{
            method:'POST',
            headers:{
                'Content-Type': 'application/json'
            },
            body: JSON.stringify()
        }).then(function(response){
            return response.json()
        }).then(function(result){
            console.log(result)
            console.log(result.checkCode)

            accountPhoneCode.textContent = result.checkCode
            checkCode = result.checkCode
        })
    })

    let loginFlag = false
    const originalPhone = accountEditPhone.value.replaceAll('-', '')

    accountPhoneVerifyCode.addEventListener('click',function(){
        const phoneNum = accountEditPhone.value

        const data = {
            'phoneNum' : phoneNum,
            'checkCode' : checkCode
        }

        fetch('/mypage/account/sms/send',{
            method:'POST',
            headers:{
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        }).then(function(response){
            return response.json()
        }).then(function(result){
            console.log(result)
            console.log(result['response']['exists'])
            console.log(typeof(result['response']['exists']))

            if (result['response']['exists'] == true) {
                loginFlag = true
            } 

            if (loginFlag == true) {
                alert('휴대폰 인증이 완료되었습니다.')
            } else {
                alert('문자 전송 내역을 확인하지 못했습니다.')
            }
        })
    })

    accountEditPhone.addEventListener('input',function(){
        loginFlag = false
    })
    
    accountEditForm.addEventListener('submit', function(event) {
        const currentPhone = accountEditPhone.value.replaceAll('-', '')

        if (currentPhone !== originalPhone && !loginFlag) {
            event.preventDefault()
            alert('변경할 휴대폰 번호를 인증해 주세요.')
        }
    })

    const emailChange = document.querySelector('[data-modal-open="email-change"]')
    const emailChangeModal = document.querySelector('#email-change')

    emailChange.addEventListener('click',function(){
        emailChangeModal.classList.add('is-open')
    })

    const emailChangeSendButtn = document.querySelector('#email-change-send-code')
    const emailChangePssword = document.querySelector('#email-change-password')
    const emailChangeCode = document.querySelector('#email-change-code')
    const emailInput = document.querySelector('#email-change-new')

    let emailCheckCode = ''
    let sentEmail = ''

    emailChangeSendButtn.addEventListener('click',function(){
        emailInput.value = emailInput.value.trim()
        emailSendStatus.hidden = false

        if (emailInput.value === '') {
            emailSendStatus.textContent = '새 이메일 주소를 입력해 주세요.'
            return
        }

        if (!emailInput.checkValidity()) {
            emailSendStatus.textContent = '올바른 이메일 주소를 입력해 주세요.'
            return
        }

        const changePassword = emailChangePssword.value
        const changeEmail = emailInput.value

        emailCheckCode = ''
        sentEmail = ''
        emailChangeCode.value = ''

        emailChangeSendButtn.disabled = true
        emailSendStatus.textContent = '인증번호를 발송하고 있습니다.'

        fetch('/mypage/account/email/code',{
            method:'POST',
            headers:{
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                'changePassword': changePassword
            })
        }).then(function(response){
            return response.json()
        }).then(function(result){
            console.log(result)
            if (result.status !== 'success') {
                emailSendStatus.textContent = '비밀번호가 올바르지 않습니다. 다시 확인해 주세요.'
                return
            }

            return fetch('/mypage/account/email/send',{
                method:'POST',
                headers:{
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    'changeEmail': changeEmail
                })
            }).then(function(response){
                return response.json()
            }).then(function(result){
                emailCheckCode = result.checkCode
                sentEmail = changeEmail

                emailSendStatus.textContent = '새 이메일로 인증번호를 보냈습니다.\n메일이 보이지 않으면 스팸함도 확인해 주세요.'
            })
        }).catch(function(error){
            emailSendStatus.textContent = '인증번호를 발송하지 못했습니다. 다시 시도해 주세요.'
            console.error(error)
        }).finally(function() {
            emailChangeSendButtn.disabled = false
        })

    })
    emailEditForm.addEventListener('submit', function(event) {
        if (emailCheckCode === '') {
            event.preventDefault()
            alert('인증번호를 먼저 발송해 주세요.')
            return
        }

        if (emailInput.value.trim() !== sentEmail) {
            event.preventDefault()
            alert('이메일 주소가 변경되었습니다. 인증번호를 다시 발송해 주세요.')
            return
        }

        if (emailChangeCode.value.trim() !== emailCheckCode) {
            event.preventDefault()
            alert('인증번호를 다시 확인해 주세요.')
            return
        }
    })

    const passwordChangeModalButton = document.querySelector('[data-modal-open="password-change"]')

    passwordChangeModalButton.addEventListener('click',function(){
        passwordChangeModal.classList.add('is-open')
        passwordChangeModal.setAttribute('aria-hidden','false')
    })

    const passwordChangeCheck = document.querySelector('#password-change-check')
    const passwordChangeCurrent = document.querySelector('#password-change-current')
    
    let passwordVerified = false

    passwordChangeCheck.addEventListener('click', function() {
        const currentPassword = passwordChangeCurrent.value
        passwordVerified = false

        const data = {
            'currentPassword': currentPassword
        }

        fetch('/mypage/account/password/check', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        })
        .then(function(response) {
            return response.json()
        })
        .then(function(result) {
            if (passwordChangeCurrent.value !== currentPassword) {
                return
            }

            passwordChangeCheckStatus.textContent = result['status_msg']
            passwordChangeCheckStatus.hidden = false

            if (result['status'] === 'success') {
                passwordVerified = true
                passwordChangeCheckStatus.style.color = 'green'
            } else {
                passwordVerified = false
                passwordChangeCheckStatus.style.color = 'red'
            }
        }).catch(function(error) {
            passwordVerified = false
            passwordChangeCheckStatus.textContent = '비밀번호 확인 중 오류가 발생했습니다.'
            passwordChangeCheckStatus.hidden = false
            passwordChangeCheckStatus.style.color = 'red'
            console.error(error)
        })
    })

    passwordChangeCurrent.addEventListener('input', function() {
        passwordVerified = false
        passwordChangeCheckStatus.hidden = true
    })

    const passwordChangeNew = document.querySelector('#password-change-new')
    const passwordChangeConfirm = document.querySelector('#password-change-confirm')

    let passwordNewVerified = false

    passwordChangeNew.addEventListener('input',function(){
        if (passwordChangeNew.value != passwordChangeConfirm.value) {
            passwordChangeError.textContent = '새 비밀번호가 일치하지 않습니다.'
            passwordChangeError.style.color = 'red'
            passwordChangeError.hidden = false
            passwordNewVerified = false
        } else if (passwordChangeNew.value == passwordChangeConfirm.value) {
            passwordChangeError.textContent = '새 비밀번호가 일치합니다.'
            passwordChangeError.style.color = 'green'
            passwordChangeError.hidden = false
            passwordNewVerified = true
        }
    })
    passwordChangeConfirm.addEventListener('input',function(){
        if (passwordChangeNew.value != passwordChangeConfirm.value) {
            passwordChangeError.textContent = '새 비밀번호가 일치하지 않습니다.'
            passwordChangeError.style.color = 'red'
            passwordChangeError.hidden = false
            passwordNewVerified = false
        } else if (passwordChangeNew.value == passwordChangeConfirm.value) {
            passwordChangeError.textContent = '새 비밀번호가 일치합니다.'
            passwordChangeError.style.color = 'green'
            passwordChangeError.hidden = false
            passwordNewVerified = true
        }
    })

    passwordChangeForm.addEventListener('submit', function(event) {
        if (passwordVerified === false) {
            event.preventDefault()
            alert('입력하신 현재 비밀번호를 다시 확인해 주세요.')
            return
        }

        if(passwordNewVerified === false) {
            event.preventDefault()
            alert('입력하신 새 비밀번호가 일치하는지 다시 확인해 주세요.')
            return
        }
    })

    const exerciseGoalButton = document.querySelector('[data-modal-open="exercise-goal"]')
    const exerciseGoalModal = document.querySelector('#exercise-goal')
    const exerciseGoalForm = document.querySelector('#exercise-goal-form')
    
    const mealGoalButton = document.querySelector('[data-modal-open="meal-goal"]')
    const mealGoalModal = document.querySelector('#meal-goal')
    const mealGodlForm = document.querySelector('#meal-goal-form')

    const recordModalClose = document.querySelectorAll('[data-record-modal-close]')
    recordModalClose.forEach(function(button){
        button.addEventListener('click',function(){
            exerciseGoalForm.reset()
            exerciseGoalModal.classList.remove('is-open')
            exerciseGoalModal.setAttribute('aria-hidden', 'true')

            mealGodlForm.reset()
            mealGoalModal.classList.remove('is-open')
            mealGoalModal.setAttribute('aria-hidden','true')
        })
    })
    
    exerciseGoalButton.addEventListener('click',function(){
        exerciseGoalModal.classList.add('is-open')
        exerciseGoalModal.setAttribute('aria-hidden','false')
    })

    mealGoalButton.addEventListener('click',function(){
        mealGoalModal.classList.add('is-open')
        mealGoalModal.setAttribute('aria-hidden','false')
    })
    


    // passwordChangeCheck.addEventListener('click',function(){
        //     const currentPassword = passwordChangeCurrent.value

        //     data = {
        //         'currentPassword' : currentPassword
        //     }

        //     fetch('/mypage/account/password/check',{
        //         method:'POST',
        //         headers:{
        //             'Content-type' : 'application/json'
        //         },
        //         body: JSON.stringify(data)
        //     }).then(function(response){
        //         return response.json()
        //     }).then(function(result){
        //         console.log(result)

        //         passwordChangeCheckStatus.textContent = result['status_msg']
        //         passwordChangeCheckStatus.removeAttribute('hidden')

        //         if (result['status'] == 'failed'){
        //             passwordChangeCheckStatus.style.color = 'red'
        //             passwordChangeForm.addEventListener('submit',function(event){
        //                 event.preventDefault()
        //                 alert('먼저 비밀번호가 맞는지 확인해주세요.')
        //             })
        //         } else {
        //             passwordChangeCheckStatus.style.color = 'black'
        //         }

        //         currentPassword.addEventListener('input',function(){
        //             result['status'] = 'failed'
        //         })
                
        //     })
        // })
})