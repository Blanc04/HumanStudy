document.addEventListener('DOMContentLoaded', function() {
    const selectPublished = document.querySelector('#faq-publish-status')
    const faqSearchForm = document.querySelector('[data-form="admin-faq-search"]')
    
    function searchFaq() {
        const published = selectPublished.value
        const keyword = faqSearchForm.querySelector('[name="keyword"]').value.trim()
    
        let addr = '/admin/faq?page=1'
    
        if (published !== '') {
            addr += '&published=' + published
        }
    
        if (keyword !== '') {
            addr += '&keyword=' + encodeURIComponent(keyword)
        }
    
        window.location.href = addr
    }
    
    selectPublished.addEventListener('change', searchFaq)
    
    faqSearchForm.addEventListener('submit', function(event) {
        event.preventDefault()
        searchFaq()
    })

    const faqCreateBtn = document.querySelector('[data-modal-open="faq-create"]')
    const faqCreateModal = document.querySelector('#faq-create')
    const faqModalClose = document.querySelectorAll('[data-faq-close]')

    faqCreateBtn.addEventListener('click',function(){
        faqCreateModal.classList.add('is-open')
        faqCreateModal.setAttribute('aria-hidden', 'false')
    })

    faqModalClose.forEach(function(button){
        button.addEventListener('click',function(){
            faqCreateModal.classList.remove('is-open')
            faqCreateModal.setAttribute('aria-hidden', 'true')

            faqManage.classList.remove('is-open')
            faqManage.setAttribute('aria-hidden', 'true')
        })
    })

    const faqManageBtn = document.querySelectorAll('[data-modal-open="faq-manage"]')
    const faqManage = document.querySelector('#faq-manage')

    const faqCode = document.querySelector('#faq-manage-code')
    const faqCategory = document.querySelector('#faq-manage-category')
    const faqQuestion = document.querySelector('#faq-manage-question')
    const faqAnswer = document.querySelector('#faq-manage-answer')
    const faqPublished = document.querySelector('#faq-manage-published')
    const faqDeleteCode = document.querySelector('#faq-delete-code')

    faqManageBtn.forEach(function(button){
        button.addEventListener('click',function(){
            faqManage.classList.add('is-open')
            faqManage.setAttribute('aria-hidden', 'false')

            faqCode.value = button.dataset.faqCode
            faqCategory.value = button.dataset.faqCategory
            faqQuestion.value = button.dataset.faqQuestion
            faqAnswer.value = button.dataset.faqAnswer
            faqPublished.value = button.dataset.faqPublished
            faqDeleteCode.value = button.dataset.faqCode
        })
    })
})