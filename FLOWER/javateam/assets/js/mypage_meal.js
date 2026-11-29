document.addEventListener('DOMContentLoaded', function() {
    const recordModal = document.querySelector('#record-add')
    const recordModalForm = document.querySelector('#meal-record-form')
    const recordModalButtons = document.querySelectorAll('[data-modal-open="record-add"]')
    const recordPlanButtons = document.querySelectorAll('[data-meal-plan-record]')

    const recordCodeInput = document.querySelector('#meal-record-code')
    const recordPlanInput = document.querySelector('#meal-record-plan-code')
    const recordOccurred = document.querySelector('#meal-record-occurred')
    const recordCategory = document.querySelector('#meal-record-category')
    const recordContent = document.querySelector('#meal-record-content')

    const foodList = document.querySelector('#meal-record-food-list')
    const addFoodButton = document.querySelector('#meal-record-add-food')

    let requestCount = 0

    // 음식 입력 한 줄을 복사해 두기
    const foodRow = foodList.querySelector('.record-food-item').cloneNode(true)

    // 음식 수정 시 기존 음식 번호를 전달하는 hidden
    const itemCodeInput = document.createElement('input')
    itemCodeInput.type = 'hidden'
    itemCodeInput.name = 'meal_record_id'
    foodRow.appendChild(itemCodeInput)

    const removeButton = document.createElement('button')
    removeButton.type = 'button'
    removeButton.className = 'ui-button ui-button-ghost meal-food-remove'
    removeButton.textContent = '음식 삭제'
    foodRow.appendChild(removeButton)

    foodList.innerHTML = ''
    foodList.appendChild(foodRow.cloneNode(true))

    addFoodButton.addEventListener('click',function(){
        foodList.appendChild(foodRow.cloneNode(true))
    })

    foodList.addEventListener('click',function(event){
        if (event.target.classList.contains('meal-food-remove')) {
            event.target.parentElement.remove()

            if (foodList.children.length == 0) {
                foodList.appendChild(foodRow.cloneNode(true))
            }
        }
    })

    recordModalButtons.forEach(function(button){
        button.addEventListener('click',function(){
            requestCount += 1
            const currentRequest = requestCount

            recordModalForm.reset()
            recordCodeInput.value = ''
            recordPlanInput.value = ''

            foodList.innerHTML = ''
            foodList.appendChild(foodRow.cloneNode(true))

            const recordCode = button.dataset.recordCode

            if (!recordCode) {
                recordModal.classList.add('is-open')
                recordModal.setAttribute('aria-hidden', 'false')
                return
            }

            fetch('/mypage/meal/modal/data', {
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

                recordCodeInput.value = result['result_data']['meal_record_code']
                recordPlanInput.value = result['result_data']['meal_plan_code'] || ''
                recordOccurred.value = result['result_data']['meal_occurred_at']
                recordCategory.value = result['result_data']['meal_record_category']
                recordContent.value = result['result_data']['meal_record_content'] || ''

                foodList.innerHTML = ''

                result['result_items'].forEach(function(food){
                    const row = foodRow.cloneNode(true)

                    row.querySelectorAll('input').forEach(function(input){
                        if (food[input.name] == null) {
                            input.value = ''
                        } else {
                            input.value = food[input.name]
                        }
                    })

                    if (food['foods_kcal'] == null) {
                        row.querySelector('[name="foods_kcal"]').required = false
                    }

                    const nutritionColumns = [
                        'food_id',
                        'foods_carbohydrate_g',
                        'foods_protein_g',
                        'foods_fat_g',
                        'foods_sugar_g',
                        'foods_sodium_mg',
                        'foods_fiber_g'
                    ]

                    let hasNutrition = false

                    nutritionColumns.forEach(function(column){
                        if (food[column] != null) {
                            hasNutrition = true
                        }
                    })

                    if (hasNutrition) {
                        row.querySelectorAll('input:not([type="hidden"])').forEach(function(input){
                            input.readOnly = true
                        })

                        const help = document.createElement('p')
                        help.className = 'support-modal-help'
                        help.textContent = '영양정보가 연결된 음식입니다. 다른 음식으로 바꾸려면 삭제 후 추가해주세요.'
                        row.appendChild(help)
                    }

                    foodList.appendChild(row)
                })

                if (result['result_items'].length == 0) {
                    foodList.appendChild(foodRow.cloneNode(true))
                }

                recordModal.classList.add('is-open')
                recordModal.setAttribute('aria-hidden', 'false')
            }).catch(function(){
                if (currentRequest == requestCount) {
                    alert('식사 기록을 불러오지 못했습니다.')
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

            foodList.innerHTML = ''
            foodList.appendChild(foodRow.cloneNode(true))

            fetch('/mypage/meal/plan/data', {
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

                const plan = result['result_data']

                recordCodeInput.value = ''
                recordPlanInput.value = plan['meal_plan_code']
                recordCategory.value = plan['meal_category']
                recordContent.value = plan['plan_title']
                    + '\n' + plan['plan_content']

                // 실제로 먹은 식사 일시는 직접 입력
                recordOccurred.value = ''

                foodList.innerHTML = ''

                const row = foodRow.cloneNode(true)

                row.querySelector('[name="meal_record_id"]').value = ''

                if (plan['food_name'] != null) {
                    row.querySelector('[name="foods_name"]').value = plan['food_name']
                } else {
                    row.querySelector('[name="foods_name"]').value = ''
                }

                if (plan['serving_amount'] != null) {
                    row.querySelector('[name="foods_serving"]').value = plan['serving_amount']
                } else {
                    row.querySelector('[name="foods_serving"]').value = ''
                }

                if (plan['serving_unit'] != null) {
                    row.querySelector('[name="foods_serving_unit"]').value = plan['serving_unit']
                } else {
                    row.querySelector('[name="foods_serving_unit"]').value = ''
                }

                if (plan['planned_kcal'] != null) {
                    row.querySelector('[name="foods_kcal"]').value = plan['planned_kcal']
                } else {
                    row.querySelector('[name="foods_kcal"]').value = ''
                }

                row.querySelector('[name="foods_kcal"]').required = false

                const help = document.createElement('p')
                help.className = 'support-modal-help'
                help.textContent = '계획한 음식과 양을 불러왔습니다. 실제 먹은 양이 다르면 섭취량과 해당 열량도 함께 수정해주세요.'
                row.appendChild(help)

                foodList.appendChild(row)

                recordModal.classList.add('is-open')
                recordModal.setAttribute('aria-hidden', 'false')
            }).catch(function(){
                if (currentRequest == requestCount) {
                    alert('식단 계획을 불러오지 못했습니다.')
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

            foodList.innerHTML = ''
            foodList.appendChild(foodRow.cloneNode(true))
        })
    })

    const goalModal = document.querySelector('#meal-goal')
    const goalButton = document.querySelector('[data-modal-open="meal-goal"]')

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