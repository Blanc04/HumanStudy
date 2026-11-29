document.addEventListener('DOMContentLoaded', function() {
    const selectStatus = document.querySelector('#support-answer-status')
    const searchForm = document.querySelector('[data-form="admin-support-search"]')

    if (!selectStatus || !searchForm) {
        console.log('답변 상태 select 또는 검색 form을 찾지 못했습니다.')
        return
    }

    function searchSupport() {
        const status = selectStatus.value
        const keyword = searchForm.querySelector('[name="keyword"]').value.trim()

        let addr = '/admin/support?page=1'

        if (status !== '') {
            addr += '&status=' + status
        }

        if (keyword !== '') {
            addr += '&keyword=' + encodeURIComponent(keyword)
        }

        window.location.href = addr
    }

    selectStatus.addEventListener('change', searchSupport)

    searchForm.addEventListener('submit', function(event) {
        event.preventDefault()
        searchSupport()
    })

    const dataModalOpen = document.querySelectorAll('[data-modal-open="admin-support-detail"]')
    const adminSupportModel = document.querySelector('#admin-support-detail')
    const dataModalClose = document.querySelectorAll('[data-modal-close]')

    const adminSupportType = document.querySelector('#admin-support-type')
    const adminSupportAuthor = document.querySelector('#admin-support-author')
    const adminSupportAsked = document.querySelector('#admin-support-created')
    const adminSupportVisibility = document.querySelector('#admin-support-visibility')
    const adminSupportStatus = document.querySelector('#admin-support-status')
    const adminSupportAnswered = document.querySelector('#admin-support-answered')
    const adminSupportTitle = document.querySelector('#admin-support-subject')
    const adminSupportContent = document.querySelector('#admin-support-content')
    const adminSupportReply = document.querySelector('#admin-support-reply')
    const adminSupportCode = document.querySelector('#admin-support-code')

    dataModalOpen.forEach(function(button){
        button.addEventListener('click',function(){
            adminSupportModel.classList.add('is-open')

            adminSupportType.textContent = button.dataset.supportCategory
            adminSupportAuthor.textContent = button.dataset.supportUser
            adminSupportAsked.textContent = button.dataset.supportAsked
            adminSupportVisibility.textContent = button.dataset.supportVisibility
            adminSupportStatus.textContent = button.dataset.supportStatus
            adminSupportAnswered.textContent = button.dataset.supportAnswered
            adminSupportTitle.textContent = button.dataset.supportTitle
            adminSupportContent.textContent = button.dataset.supportContent
            adminSupportReply.value = button.dataset.supportAnswer
            adminSupportCode.value = button.dataset.supportCode
        })
    })

    dataModalClose.forEach(function(button){
        button.addEventListener('click',function(){
            adminSupportModel.classList.remove('is-open')
        })        
    })


})