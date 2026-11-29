document.addEventListener('DOMContentLoaded', function() {
    const boardManageBtn = document.querySelectorAll('[data-modal-open="board-manage"]')
    const boardManage = document.querySelector('#board-manage')
    const boardManageClose = document.querySelectorAll('[data-modal-close]')

    const boardAuthor = document.querySelector('#board-manage-author')
    const boardCreated = document.querySelector('#board-manage-created-at')
    const boardSubject = document.querySelector('#board-manage-subject')
    const boardContent = document.querySelector('#board-manage-content')
    const boardCategory = document.querySelector('#board-manage-category')
    const boardManageCode = document.querySelector('#board-manage-code')
    const boardDeleteCode = document.querySelector('#board-delete-code')
    
    boardManageBtn.forEach(function(button){
        button.addEventListener('click', function(){
            boardManage.classList.add('is-open')

            boardAuthor.textContent = button.dataset.userName
            boardCreated.textContent = button.dataset.boardCreated
            // boardSubject.value = button.dataset.boardTitle
            // boardContent.value = button.dataset.boardContent
            boardSubject.textContent = button.dataset.boardTitle
            boardContent.textContent = button.dataset.boardContent
            boardCategory.value = button.dataset.boardCategory
            boardManageCode.value = button.dataset.boardCode
            boardDeleteCode.value = button.dataset.boardCode
        })

    })

    boardManageClose.forEach(function(button){
        button.addEventListener('click',function(){
            boardManage.classList.remove('is-open')
        })
    })

    const selectCategory = document.querySelector('.ui-toolbar [name="category"]')
    console.log(selectCategory)

    selectCategory.addEventListener('change', async function(){
        console.log('change : ', selectCategory.value)

        const category = selectCategory.value
        const keyword = document.querySelector('.ui-toolbar [name="keyword"]').value

        let addr = '/admin/boards?page=1'

        if(category !== '') {
            addr += '&category=' + category
        } 

        if(keyword.trim() !== ''){
            addr += '&keyword=' + keyword
        }

        window.location.href = addr
    })

})