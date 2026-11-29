document.addEventListener('DOMContentLoaded', function() {
    const selectStatus = document.querySelector('#support-list-status')
    const searchForm = document.querySelector('[data-form="support-list-search"]')
    const mineCheckbox = searchForm.querySelector('[name="mine"]')

    function searchSupport() {
        const status = selectStatus.value
        const keyword = searchForm.querySelector('[name="keyword"]').value.trim()

        let addr = '/support/suggestions?page=1'

        if (status !== '') {
            addr += '&status=' + encodeURIComponent(status)
        }

        if (keyword !== '') {
            addr += '&keyword=' + encodeURIComponent(keyword)
        }

        if (mineCheckbox.checked) {
            addr += '&mine=1'
        }

        window.location.href = addr
    }

    selectStatus.addEventListener('change', searchSupport)
    mineCheckbox.addEventListener('change', searchSupport)

    searchForm.addEventListener('submit', function(event) {
        event.preventDefault()
        searchSupport()
    })

    const supportModal = document.querySelector('#support-detail')
    const privateModal = document.querySelector('#support-private')

    const supportAuthor = document.querySelector('#support-detail-author')
    const supportAsked = document.querySelector('#support-detail-created')
    const supportVisibility = document.querySelector('#support-detail-visibility')
    const supportStatus = document.querySelector('#support-detail-status')
    const supportAnswered = document.querySelector('#support-detail-answered')
    const supportTitle = document.querySelector('#support-detail-subject')
    const supportContent = document.querySelector('#support-detail-content')
    const supportReply = document.querySelector('#support-detail-reply')
    const supportPending = document.querySelector('#support-detail-pending')

    function openModal(modal) {
        modal.classList.add('is-open')
        modal.setAttribute('aria-hidden', 'false')
    }

    function closeModal(modal) {
        modal.classList.remove('is-open')
        modal.setAttribute('aria-hidden', 'true')
    }

    document.querySelectorAll('[data-modal-open="support-detail"]')
        .forEach(function(button) {
            button.addEventListener('click', function() {
                supportAuthor.textContent = button.dataset.supportUser
                supportAsked.textContent = button.dataset.supportAsked
                supportVisibility.textContent = button.dataset.supportVisibility
                supportStatus.textContent = button.dataset.supportStatus

                supportAnswered.textContent =
                    button.dataset.supportAnswered || '아직 답변하지 않았습니다.'

                supportTitle.textContent = button.dataset.supportTitle
                supportContent.textContent = button.dataset.supportContent

                const answer = button.dataset.supportAnswer || ''

                supportReply.textContent = answer
                supportReply.hidden = answer.trim() === ''
                supportPending.hidden = answer.trim() !== ''

                openModal(supportModal)
            })
        })

    supportModal.querySelectorAll('[data-modal-close]')
        .forEach(function(button) {
            button.addEventListener('click', function() {
                closeModal(supportModal)
            })
        })

    document.querySelectorAll('[data-modal-open="support-private"]')
        .forEach(function(button) {
            button.addEventListener('click', function() {
                openModal(privateModal)
            })
        })

    privateModal.querySelectorAll('[data-support-private-close]')
        .forEach(function(button) {
            button.addEventListener('click', function() {
                closeModal(privateModal)
            })
        })

    const supportWriteButton = document.querySelector('[data-modal-open="support-write"]')
    const supportWriteModal = document.querySelector('#support-write')

    supportWriteButton.addEventListener('click', function() {
        openModal(supportWriteModal)
    })

    supportWriteModal.querySelectorAll('[data-support-write-close]')
        .forEach(function(button) {
            button.addEventListener('click', function() {
                closeModal(supportWriteModal)
            })
        })
})