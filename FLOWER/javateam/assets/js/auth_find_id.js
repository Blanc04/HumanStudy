window.onload = () => {
    const findIdModal = document.querySelector('#find-id-code-modal')

    document.querySelectorAll('.ui-auth-modal-close').forEach(button => {
        button.addEventListener('click', function () {
            const modal = button.closest('.ui-auth-modal');
            modal.classList.remove('is-open');
            modal.setAttribute('aria-hidden', 'true');
        });
    });

    const resendButton = document.querySelector('[data-action="resend-id-code"]');
    const resendStatus = document.querySelector('#resend-status');

    resendButton.addEventListener('click', function () {
        resendStatus.style.display = 'block';
        resendButton.textContent = '요청 중…';
    });

    if (findIdModal.classList.contains('is-open')) {
        let remainingTime = 300
    
        const countdown = document.querySelector('[data-countdown="id"]')
        const timeExtend = document.querySelector('[data-action="extend-id-code"]')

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