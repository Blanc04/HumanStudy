document.addEventListener('DOMContentLoaded', function() {
    const recordModal = document.querySelector('#record-add')
    const recordModalForm = document.querySelector('#health-record-form')
    const recordModalButtons = document.querySelectorAll('[data-modal-open="record-add"]')
    const recordEditModalButtons = document.querySelectorAll('[data-record-edit]')
    const recordCodeInput = document.querySelector('#health-record-code')

    recordModalButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            recordModalForm.reset()
            recordCodeInput.value = ''

            recordModal.classList.add('is-open')
            recordModal.setAttribute('aria-hidden', 'false')
        })
    })

    recordEditModalButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            recordModal.classList.add('is-open')
            recordModal.setAttribute('aria-hidden', 'false')

            const recordCode = button.dataset.recordCode
            console.log(recordCode)

            fetch('/mypage/health/modal/data', {
                method:'POST',
                headers:{
                    'Content-type' : 'application/json'
                },
                body: JSON.stringify({
                    'recordCode' : recordCode
                })
            }).then(function(response){
                return response.json()
            }).then(function(result){
                console.log(result)

                const recordOccurred = document.querySelector('#health-record-occurred')
                const recordHeight = document.querySelector('#health-record-height')
                const recordWeight = document.querySelector('#health-record-weight')
                const recordBfp = document.querySelector('#health-record-bfp')
                const recordSmm = document.querySelector('#health-record-smm')
                const recordContent = document.querySelector('#health-record-content')

                recordOccurred.value = result['result_data']['health_occurred_at']
                recordHeight.value = result['result_data']['health_record_height']
                recordWeight.value = result['result_data']['health_record_weight']
                recordBfp.value = result['result_data']['health_record_bfp']
                recordSmm.value = result['result_data']['health_record_smm']
                recordContent.value = result['result_data']['health_record_content']
                recordCodeInput.value = result['result_data']['health_record_code']
            })
        })
    })

    recordModal.querySelectorAll('[data-record-modal-close]').forEach(function(button) {
        button.addEventListener('click', function() {
            recordModal.classList.remove('is-open')
            recordModal.setAttribute('aria-hidden', 'true')
            recordModalForm.reset()
            recordCodeInput.value = ''
        })
    })
})