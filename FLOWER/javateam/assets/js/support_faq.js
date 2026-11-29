document.addEventListener('DOMContentLoaded', function() {
    const supportFaqCategory = document.querySelector('#support-faq-category')  
    const supportFaqSearchForm = document.querySelector('[data-form="support-faq-search"]')

    function searchFaq() {
        const category = supportFaqCategory.value
        const keyword = supportFaqSearchForm.querySelector('[name="keyword"]').value.trim()

        let addr = '/support/faq?page=1'

        if(category !== '') {
            addr += '&category=' + encodeURIComponent(category)
        }

        if(keyword !== '') {
            addr += '&keyword=' + encodeURIComponent(keyword)
        }

        window.location.href = addr
    }

    supportFaqCategory.addEventListener('change', searchFaq)

    supportFaqSearchForm.addEventListener('submit', function(event){
        event.preventDefault()
        searchFaq()
    })
})