window.onload = () => {
    const profileTrigger = document.querySelector('.profile-trigger')   
    const profilePopover = document.querySelector('#profile-popover')

    profileTrigger.addEventListener('click', function(){
        profilePopover.classList.toggle('is-open')
    })

    const dataProfileClose = document.querySelector('[data-profile-close]')

    dataProfileClose.addEventListener('click', function(){
        profilePopover.classList.remove('is-open')
    })

    const notificationPopover = document.querySelector('#notification-popover')
    const dataNotificationOpen = document.querySelector('[data-notification-open]')

    dataNotificationOpen.addEventListener('click',function(){
        notificationPopover.classList.toggle('is-open')
    })

    const menuButton = document.querySelector('[data-sidebar-open]');
    const sidebar = document.querySelector('#app-sidebar');

    if (menuButton && sidebar) {
        menuButton.addEventListener('click', function () {
            const isOpen = sidebar.classList.toggle('is-open');
            menuButton.setAttribute('aria-expanded', String(isOpen));
            menuButton.setAttribute('aria-label', isOpen ? '메뉴 닫기' : '메뉴 열기');
        });

        document.addEventListener('click', function (event) {
            if (!sidebar.contains(event.target) && !menuButton.contains(event.target)) {
                sidebar.classList.remove('is-open');
                menuButton.setAttribute('aria-expanded', 'false');
            }
        });
    }

    const themeBtn = document.querySelector('[data-modal-open="theme-settings-modal"]')
    const themeModal = document.querySelector('#theme-settings-modal')
    const themeModalClose = document.querySelector('#theme-close-btn')

    themeBtn.addEventListener('click',function(event){
        event.preventDefault()

        themeModal.classList.add('is-open')
        themeModal.setAttribute('aria-hidden', 'false');
    })

    themeModalClose.addEventListener('click',function(){
        themeModal.classList.remove('is-open')
        themeModal.setAttribute('aria-hidden', 'true');
    })

    const themeLight = document.querySelector('[data-theme-value="light"]')
    const themeDark = document.querySelector('[data-theme-value="dark"]')

    themeLight.addEventListener('click',function(){
        themeDark.classList.remove('is-active')
        themeLight.classList.add('is-active')

        document.documentElement.dataset.theme = 'light'
        localStorage.setItem('theme', 'light');
    })

    themeDark.addEventListener('click',function(){
        themeDark.classList.add('is-active')
        themeLight.classList.remove('is-active')

        document.documentElement.dataset.theme = 'dark'
        localStorage.setItem('theme', 'dark');
    })

}