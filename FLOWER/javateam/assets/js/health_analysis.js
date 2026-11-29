document.addEventListener('DOMContentLoaded', function() {
    const analysisForm = document.querySelector('#health-analysis-form')
    const questionInput = document.querySelector('#question')
    const submitButton = document.querySelector('#health-analysis-submit')
    const statusMessage = document.querySelector('#health-analysis-status')
    const errorMessage = document.querySelector('#health-analysis-error')

    analysisForm.addEventListener('submit',function(event){
        event.preventDefault()

        if (submitButton.disabled) return

        if (questionInput.value.trim() == '') {
            errorMessage.textContent = '질문을 입력해주세요.'
            errorMessage.hidden = false
            return
        }

        errorMessage.hidden = true

        statusMessage.textContent = '기록을 확인하고 분석하고 있습니다. 잠시 기다려주세요.'
        statusMessage.hidden = false

        submitButton.disabled = true
        submitButton.textContent = '분석 중...'

        fetch(analysisForm.action, {
            method:'POST',
            body: new FormData(analysisForm)
        }).then(function(response){
            return response.json()
        }).then(function(result){
            if (result.url) {
                window.location.href = result.url
                return
            }

            errorMessage.textContent = '분석 요청을 처리하지 못했습니다.'

            if (typeof result.detail == 'string') {
                errorMessage.textContent = result.detail
            }

            errorMessage.hidden = false
            statusMessage.hidden = true

            submitButton.disabled = false
            submitButton.textContent = '분석하기'
        }).catch(function(){
            errorMessage.textContent = '분석 요청에 실패했습니다. 로그인 상태와 서버 연결을 확인해주세요.'
            errorMessage.hidden = false
            statusMessage.hidden = true

            submitButton.disabled = false
            submitButton.textContent = '분석하기'
        })
    })

    if (questionInput.value.trim() != '') {
        analysisForm.requestSubmit()
    }
})
