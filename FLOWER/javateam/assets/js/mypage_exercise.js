document.addEventListener('DOMContentLoaded', function() {
    const recordModal = document.querySelector('#record-add')
    const recordModalForm = document.querySelector('#exercise-record-form')
    const recordModalButtons = document.querySelectorAll('[data-modal-open="record-add"]')
    const recordPlanButtons = document.querySelectorAll('[data-exercise-plan-record]')

    const recordCodeInput = document.querySelector('#exercise-record-code')
    const recordPlanInput = document.querySelector('#exercise-record-plan-code')
    const recordOccurred = document.querySelector('#exercise-record-occurred')
    const recordType = document.querySelector('#exercise-record-type')
    const recordContent = document.querySelector('#exercise-record-content')
    const recordTime = document.querySelector('#exercise-record-time')
    const recordEquip = document.querySelector('#exercise-record-equip')

    let requestCount = 0

    recordModalButtons.forEach(function(button){
        button.addEventListener('click',function(){
            requestCount += 1
            const currentRequest = requestCount

            recordModalForm.reset()
            recordCodeInput.value = ''
            recordPlanInput.value = ''

            const recordCode = button.dataset.recordCode

            // 기록 번호가 없으면 추가
            if (!recordCode) {
                recordModal.classList.add('is-open')
                recordModal.setAttribute('aria-hidden', 'false')
                return
            }

            // 기록 번호가 있으면 수정
            fetch('/mypage/exercise/modal/data', {
                method:'POST',
                headers:{
                    'Content-Type' : 'application/json'
                },
                body: JSON.stringify({
                    'recordCode' : recordCode
                })
            }).then(function(response){
                return response.json()
            }).then(function(result){
                if (currentRequest != requestCount) return

                if (result.detail) {
                    alert(result.detail)
                    return
                }

                recordCodeInput.value = result['result_data']['exercise_record_code']
                recordPlanInput.value = result['result_data']['exercise_plan_code'] || ''
                recordOccurred.value = result['result_data']['exercise_occurred_at']
                recordType.value = result['result_data']['exercise_record_type'] || ''
                recordContent.value = result['result_data']['exercise_record_content'] || ''
                recordTime.value = result['result_data']['exercise_record_time']
                recordEquip.value = result['result_data']['exercise_record_equip'] || ''

                recordModal.classList.add('is-open')
                recordModal.setAttribute('aria-hidden', 'false')
            }).catch(function(){
                if (currentRequest == requestCount) {
                    alert('운동 기록을 불러오지 못했습니다.')
                }
            })
        })
    })

    recordPlanButtons.forEach(function(button){
        button.addEventListener('click',function(){
            requestCount += 1
            const currentRequest = requestCount

            recordModalForm.reset()
            recordCodeInput.value = ''
            recordPlanInput.value = ''

            fetch('/mypage/exercise/plan/data', {
                method:'POST',
                headers:{
                    'Content-Type' : 'application/json'
                },
                body: JSON.stringify({
                    'planCode' : button.dataset.planCode
                })
            }).then(function(response){
                return response.json()
            }).then(function(result){
                if (currentRequest != requestCount) return

                if (result.detail) {
                    alert(result.detail)
                    return
                }

                recordPlanInput.value = result['result_data']['exercise_plan_code']
                recordType.value = result['result_data']['exercise_type']
                recordContent.value = result['result_data']['plan_title']
                    + '\n' + result['result_data']['plan_content']
                recordEquip.value = result['result_data']['equipment'] || ''

                // 실제 운동 일시와 시간은 직접 입력
                recordOccurred.value = ''
                recordTime.value = ''

                recordModal.classList.add('is-open')
                recordModal.setAttribute('aria-hidden', 'false')
            }).catch(function(){
                if (currentRequest == requestCount) {
                    alert('운동 계획을 불러오지 못했습니다.')
                }
            })
        })
    })

    recordModal.querySelectorAll('[data-record-modal-close]').forEach(function(button){
        button.addEventListener('click',function(){
            requestCount += 1

            recordModal.classList.remove('is-open')
            recordModal.setAttribute('aria-hidden', 'true')

            recordModalForm.reset()
            recordCodeInput.value = ''
            recordPlanInput.value = ''
        })
    })

    const goalModal = document.querySelector('#exercise-goal')
    const goalButton = document.querySelector('[data-modal-open="exercise-goal"]')

    goalButton.addEventListener('click',function(){
        goalModal.classList.add('is-open')
        goalModal.setAttribute('aria-hidden', 'false')
    })

    goalModal.querySelectorAll('[data-record-modal-close]').forEach(function(button){
        button.addEventListener('click',function(){
            goalModal.classList.remove('is-open')
            goalModal.setAttribute('aria-hidden', 'true')
            goalModal.querySelector('form').reset()
        })
    })
})