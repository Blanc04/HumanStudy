document.addEventListener('DOMContentLoaded', function(){
    const modal = document.querySelector('#meal-plan-modal')
    const form = document.querySelector('#meal-plan-form')
    const openButton = document.querySelector('[data-modal-open="meal-plan-modal"]')
    if (!modal || !form || !openButton) return

    const amount = document.querySelector('#meal-plan-amount')
    const kcal = document.querySelector('#meal-plan-kcal')
    const errorMessage = document.querySelector('#meal-plan-error')
    const submitButton = document.querySelector('#meal-plan-submit')

    amount.addEventListener('input',function(){
        const basis = Number(form.dataset.basis)
        const energyText = form.dataset.energy
        if (energyText == '' || amount.value == '' || basis <= 0) {
            kcal.value = '미확인'
        } else {
            kcal.value = (Number(energyText) * Number(amount.value) / basis).toFixed(2)
        }
    })

    openButton.addEventListener('click',function(){
        form.reset()
        errorMessage.hidden = true
        modal.classList.add('is-open')
        modal.setAttribute('aria-hidden', 'false')
        document.querySelector('#meal-plan-date').focus()
    })

    modal.querySelectorAll('[data-meal-plan-close]').forEach(function(button){
        button.addEventListener('click',function(){
            if (submitButton.disabled) return
            modal.classList.remove('is-open')
            modal.setAttribute('aria-hidden', 'true')
            openButton.focus()
        })
    })

    document.addEventListener('keydown',function(event){
        if (event.key == 'Escape' && modal.classList.contains('is-open') && !submitButton.disabled) {
            modal.classList.remove('is-open')
            modal.setAttribute('aria-hidden', 'true')
            openButton.focus()
        }
    })

    form.addEventListener('submit',function(event){
        event.preventDefault()
        if (submitButton.disabled) return
        errorMessage.hidden = true
        submitButton.disabled = true
        submitButton.textContent = '저장 중...'

        fetch(form.action, {
            method: 'POST', body: new FormData(form)
        }).then(function(response){
            return response.json()
        }).then(function(result){
            if (result['url']) {
                window.location.href = result['url']
                return
            }
            errorMessage.textContent = result['detail'] || '저장하지 못했습니다.'
            errorMessage.hidden = false
            submitButton.disabled = false
            submitButton.textContent = '계획에 추가'
        }).catch(function(){
            errorMessage.textContent = '저장 결과를 확인하지 못했습니다. 식단 기록에서 계획을 먼저 확인해주세요.'
            errorMessage.hidden = false
            submitButton.disabled = false
            submitButton.textContent = '계획에 추가'
        })
    })
})
