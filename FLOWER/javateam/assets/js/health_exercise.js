document.addEventListener('DOMContentLoaded', function() {
    const video = document.querySelector('#exercise-video')
    const source = document.querySelector('#exercise-video-source')
    const errorMessage = document.querySelector('#exercise-video-error')

    if (video) {
        video.addEventListener('error',function(){
            errorMessage.hidden = false
        })
    }

    if (source) {
        source.addEventListener('error',function(){
            errorMessage.hidden = false
        })
    }
})

document.addEventListener('DOMContentLoaded', function() {
    const planButton = document.querySelector('[data-modal-open="exercise-plan-modal"]')
    const planModal = document.querySelector('#exercise-plan-modal')
    const planForm = document.querySelector('#exercise-plan-form')

    if (!planButton || !planModal || !planForm) {
        return
    }

    const errorMessage = document.querySelector('#exercise-plan-error')
    const submitButton = document.querySelector('#exercise-plan-submit')

    planButton.addEventListener('click',function(){
        planForm.reset()
        errorMessage.hidden = true
        errorMessage.textContent = ''
        planModal.classList.add('is-open')
        planModal.setAttribute('aria-hidden', 'false')
        document.querySelector('#exercise-plan-date').focus()
    })

    planModal.querySelectorAll('[data-modal-close]').forEach(function(button){
        button.addEventListener('click',function(){
            if (submitButton.disabled) {
                return
            }

            planModal.classList.remove('is-open')
            planModal.setAttribute('aria-hidden', 'true')
            planForm.reset()
            errorMessage.hidden = true
            planButton.focus()
        })
    })

    document.addEventListener('keydown',function(event){
        if (event.key == 'Escape' && planModal.classList.contains('is-open')) {
            if (submitButton.disabled) {
                return
            }

            planModal.classList.remove('is-open')
            planModal.setAttribute('aria-hidden', 'true')
            planForm.reset()
            errorMessage.hidden = true
            planButton.focus()
        }
    })

    planForm.addEventListener('submit',function(event){
        event.preventDefault()

        if (submitButton.disabled) {
            return
        }

        errorMessage.hidden = true
        errorMessage.textContent = ''
        submitButton.disabled = true
        submitButton.textContent = '저장 중...'

        fetch(planForm.action, {
            method: 'POST',
            body: new FormData(planForm)
        }).then(function(response){
            return response.json()
        }).then(function(result){
            if (result['url']) {
                window.location.href = result['url']
                return
            }

            if (typeof result['detail'] == 'string') {
                errorMessage.textContent = result['detail']
            } else {
                errorMessage.textContent = '입력 내용을 확인한 뒤 다시 시도해주세요.'
            }

            errorMessage.hidden = false
            submitButton.disabled = false
            submitButton.textContent = '계획에 추가'
        }).catch(function(){
            errorMessage.textContent = '저장 결과를 확인하지 못했습니다. 운동 기록에서 계획을 먼저 확인해주세요.'
            errorMessage.hidden = false
            submitButton.disabled = false
            submitButton.textContent = '계획에 추가'
        })
    })
})
