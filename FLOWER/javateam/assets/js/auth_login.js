window.onload = () => {
    const uiPasswordToggle = document.querySelector('.ui-password-toggle')   
    const loginPassword = document.querySelector('#login-password')

    const eyeShow = document.querySelector('.ui-eye-show')
    const eyeHide = document.querySelector('.ui-eye-hide')
    
    uiPasswordToggle.addEventListener('click', function(){
        // alert('클릭되었어요');

        if (loginPassword.getAttribute('type') == 'password') {
            loginPassword.setAttribute('type','text');
            eyeShow.style.display = 'none';
            eyeHide.style.display = 'block';

            uiPasswordToggle.setAttribute('aria-pressed', 'true');
            uiPasswordToggle.setAttribute('aria-label', '비밀번호 숨기기');
        } else {
            loginPassword.setAttribute('type','password');
            eyeShow.style.display = 'block';
            eyeHide.style.display = 'none';

            uiPasswordToggle.setAttribute('aria-pressed', 'false');
            uiPasswordToggle.setAttribute('aria-label', '비밀번호 표시');
        }

    })

}