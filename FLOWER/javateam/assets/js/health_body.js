document.addEventListener('DOMContentLoaded', function(){
    const modal = document.querySelector('#health-profile-modal')
    const form = document.querySelector('#health-profile-form')
    const openButton = document.querySelector('[data-modal-open="health-profile-modal"]')
    const submitButton = document.querySelector('#health-profile-submit')
    const errorMessage = document.querySelector('#health-profile-error')

    const choiceNames = [
        'exercise_equip_code',
        'exercise_place_code'
    ]

    choiceNames.forEach(function(name){

        const checkboxes = form.querySelectorAll(
            'input[type="checkbox"][name="' + name + '"]'
        )

        checkboxes.forEach(function(checkbox){

            checkbox.addEventListener('change',function(){

                if (checkbox.checked == false) {
                    return
                }

                // 미기재를 선택하면 같은 그룹의 다른 항목 해제
                if (checkbox.value == '900') {

                    checkboxes.forEach(function(otherCheckbox){

                        if (otherCheckbox != checkbox) {
                            otherCheckbox.checked = false
                        }
                    })

                } else {

                    // 다른 항목을 선택하면 미기재 해제
                    checkboxes.forEach(function(otherCheckbox){

                        if (otherCheckbox.value == '900') {
                            otherCheckbox.checked = false
                        }
                    })
                }
            })
        })
    })

    openButton.addEventListener('click',function(){
        form.reset()
        errorMessage.hidden = true
        modal.classList.add('is-open')
        modal.setAttribute('aria-hidden', 'false')
        document.querySelector('#info_height').focus()
    })

    modal.querySelectorAll('[data-health-profile-close]').forEach(function(button){
        button.addEventListener('click',function(){
            if (submitButton.disabled) return
            modal.classList.remove('is-open')
            modal.setAttribute('aria-hidden', 'true')
            form.reset()
            openButton.focus()
        })
    })

    document.addEventListener('keydown',function(event){
        if (event.key == 'Escape' && !submitButton.disabled) {
            modal.classList.remove('is-open')
            modal.setAttribute('aria-hidden', 'true')
        }
    })

    form.addEventListener('submit',function(event){
        event.preventDefault()
        if (submitButton.disabled) return
        errorMessage.hidden = true
        submitButton.disabled = true
        submitButton.textContent = '저장 중...'

        fetch(form.action, {
            method: 'POST',
            body: new FormData(form)
        }).then(function(response){
            return response.json()
        }).then(function(result){
            if (result['url']) {
                window.location.href = result['url']
                return
            }
            errorMessage.textContent = result['detail'] || '입력 내용을 확인해주세요.'
            errorMessage.hidden = false
            submitButton.disabled = false
            submitButton.textContent = '변경 저장'
        }).catch(function(){
            errorMessage.textContent = '저장 결과를 확인하지 못했습니다. 페이지를 새로고침해 정보를 확인해주세요.'
            errorMessage.hidden = false
            submitButton.disabled = false
            submitButton.textContent = '변경 저장'
        })
    })
})
