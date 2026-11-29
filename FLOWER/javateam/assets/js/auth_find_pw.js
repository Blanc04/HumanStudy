window.onload = () => {
    const stageUsername = document.querySelector('[data-stage="username"]')
    const stageIdentity = document.querySelector('[data-stage="identity"]')
    const stagePreviousUsername = document.querySelector('[data-previous-stage="username"]')

    const previousPW = document.querySelector('.previousPW')

    stagePreviousUsername.addEventListener('click',function(){
        stageUsername.classList.add('is-active')
        stageIdentity.classList.remove('is-active')

        stageUsername.setAttribute('aria-hidden', 'false')
        stageIdentity.setAttribute('aria-hidden', 'true')

        if (previousPW) {
            previousPW.textContent = '';
        }
    })

    const findIdModal = document.querySelector('#find-password-code-modal')

    document.querySelectorAll('.ui-auth-modal-close').forEach(button => {
        button.addEventListener('click', function () {
            const modal = button.closest('.ui-auth-modal');
            modal.classList.remove('is-open');
            modal.setAttribute('aria-hidden', 'true');
        });
    });

    const resendButton = document.querySelector('[data-action="resend-password-code"]');
    const resendStatus = document.querySelector('#resend-status');

    resendButton.addEventListener('click', function () {
        resendStatus.style.display = 'block';
        resendButton.textContent = '요청 중…';
    });

    if (findIdModal.classList.contains('is-open')) {
        let remainingTime = 300
    
        const countdown = document.querySelector('[data-countdown="password"]')
        const timeExtend = document.querySelector('[data-action="extend-password-code"]')

        timeExtend.addEventListener('click', function(){
            remainingTime += 300

            if(remainingTime > 600) {
                remainingTime -= 300
                return alert('시간을 더 이상 연장하실 수 없습니다.')
            }
        })

        const timer = setInterval(function () {
            remainingTime--
    
            const minute = Math.floor(remainingTime / 60)
            const second = remainingTime % 60
    
            countdown.textContent = `${String(minute).padStart(2, '0')}:${String(second).padStart(2, '0')}`
    
            if (remainingTime <= 0) {
                clearInterval(timer)
                countdown.textContent = '00:00'

                findIdModal.classList.remove('is-open')
            }
        }, 1000)
    }
}