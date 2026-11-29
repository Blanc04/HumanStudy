document.addEventListener('DOMContentLoaded', function() {

    const boardDetailButton = document.querySelectorAll('[data-modal-open="board-detail"]')
    const boardDetail = document.querySelector('#board-detail')

    const boardDetailClose = document.querySelectorAll('[data-board-detail-close]')

    boardDetailButton.forEach(function(button){
        button.addEventListener('click',function(){
            console.log('나눌림',button)
            boardDetail.classList.add('is-open')
            boardDetail.setAttribute('aria-hidden', 'false')

            let board_code = button.dataset.boardCode

            const data = {
                'board_code' : board_code
            }

            fetch('/board/exercise/click', {
                method: 'POST',
                headers: {
                    'Content-type' : 'application/json'
                },
                body: JSON.stringify(data)
            }).then(function(response){
                return response.json()
            }).then(function(result){
                console.log(result)

                const boardDetailAuthor = document.querySelector('#board-detail-author')
                const authorName = result['result_board_click']['user_name'] || ''
                let maskedName = authorName

                if (authorName.length > 2) {
                    maskedName = authorName.slice(0, 1)
                    for (let i = 1; i < authorName.length - 1; i++) {
                        maskedName += '*'
                    }
                    maskedName += authorName.slice(-1)
                } else if (authorName.length == 2) {
                    maskedName = authorName.slice(0, 1) + '*'
                }

                boardDetailAuthor.textContent = maskedName
            })
        })
    })

    boardDetailClose.forEach(function(button){
        button.addEventListener('click',function(){
            boardDetail.classList.remove('is-open')
            boardDetail.setAttribute('aria-hidden', 'true')
        })
    })
})