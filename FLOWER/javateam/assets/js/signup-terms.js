window.onload = () => {
    const agree_all = document.querySelector('[data-agree-all]');
    const agree = document.querySelectorAll('input[type="checkbox"][required]');
    const next_btn = document.querySelector('.signup-next');

    // for (let i = 0; i < agree.length; i++) {
    //     console.log(agree[i]);
    //     console.log(agree[i].checked);
    // }

    agree_all.addEventListener('click', () => {
        if (agree_all.checked) {
            for (let i = 0; i < agree.length; i++) {
                if (agree[i].checked == false) {
                    agree[i].checked = true;
                }
            }

            next_btn.removeAttribute('disabled');
            next_btn.setAttribute('onclick', 'location.href="/auth/signup/profile"');

        } else {
            for (let i = 0; i < agree.length; i++) {
                if (agree[i].checked) {
                    agree[i].checked = false;
                }
            }

            next_btn.setAttribute('disabled', '');
            next_btn.removeAttribute('onclick');

        }
    })

    for (let i = 0; i < agree.length; i++) {
        agree[i].addEventListener('click', () => {
            if (agree[0].checked && agree[1].checked) {
                agree_all.checked = true;
                next_btn.removeAttribute('disabled');
                next_btn.setAttribute('onclick', 'location.href="/auth/signup/profile"');
            }
            else {
                agree_all.checked = false;
                next_btn.setAttribute('disabled', '');
                next_btn.removeAttribute('onclick');
            }
        })
    }



    // for (let i = 0; i < agree.length; i++) {

    // agree_all.checked = false;
    // next_btn.setAttribute('disabled', '');
    // next_btn.removeAttribute('onclick');


    // agree_all.checked = true;
    // next_btn.removeAttribute('disabled');
    // next_btn.setAttribute('onclick', 'location.href="/auth/signup/profile"');

    //     console.log('check_box 체크 여부:', agree[i].checked);
    // }


}