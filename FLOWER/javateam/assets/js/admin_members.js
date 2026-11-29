// window.onload = () => {
document.addEventListener('DOMContentLoaded', function() {
 
    const suspendOpen = document.querySelectorAll('.suspend-open')
    const suspendModal = document.querySelector('#suspend-modal')
    const suspendUser = document.querySelector('#suspend-user-name')
    const suspendModalClose = suspendModal.querySelector('.suspend-modal-close')
    const suspendModalCancle = suspendModal.querySelector('.suspend-modal-cancel')
    const suspendUserCode = document.querySelector('#suspend-user-code')

    const releaseOpen = document.querySelectorAll('.release-open')
    const releaseModal = document.querySelector('#release-modal')
    const releaseUser = document.querySelector('#release-user-name')
    const releaseModalClose = releaseModal.querySelector('.release-modal-close')
    const releaseModalCancle = releaseModal.querySelector('.release-modal-cancel')
    const releaseUserCode = document.querySelector('#release-user-code')

    suspendOpen.forEach(function(button){
        button.addEventListener('click',function(){
            suspendModal.classList.add('is-open')
            suspendModal.setAttribute('aria-hidden', 'false')

            suspendUser.textContent = button.dataset.userName
            suspendUserCode.setAttribute('value', button.dataset.userCode)
        })
    })

    releaseOpen.forEach(function(button){
        button.addEventListener('click',function(){
            releaseModal.classList.add('is-open')
            releaseModal.setAttribute('aria-hidden', 'false')

            releaseUser.textContent = button.dataset.userName
            releaseUserCode.setAttribute('value', button.dataset.userCode)
        })
    })

    suspendModalClose.addEventListener('click',function(){
        suspendModal.classList.remove('is-open')
        suspendModal.setAttribute('aria-hidden', 'true')
    })
    suspendModalCancle.addEventListener('click',function(){
        suspendModal.classList.remove('is-open')
        suspendModal.setAttribute('aria-hidden', 'true')
    })

    releaseModalClose.addEventListener('click',function(){
        releaseModal.classList.remove('is-open')
        releaseModal.setAttribute('aria-hidden', 'true')
    })
    releaseModalCancle.addEventListener('click',function(){
        releaseModal.classList.remove('is-open')
        releaseModal.setAttribute('aria-hidden', 'true')
    })

    const adminRoleOpen = document.querySelectorAll('.admin-role-open')
    const adminRoleModal = document.querySelector('#admin-role-modal')
    const adminRoleClose = document.querySelectorAll('[data-admin-role-close]')

    const adminRoleUserName = document.querySelector('#admin-role-user-name')
    const adminRoleUserId = document.querySelector('#admin-role-user-id')
    const adminRoleUserCode = document.querySelector('#admin-role-user-code')

    adminRoleOpen.forEach(function(button){
        button.addEventListener('click',function(){
            adminRoleUserName.textContent = button.dataset.userName
            adminRoleUserId.textContent = button.dataset.userId
            adminRoleUserCode.value = button.dataset.userCode

            adminRoleModal.classList.add('is-open')
            adminRoleModal.setAttribute('aria-hidden', 'false')
        })
    })

    adminRoleClose.forEach(function(button){
        button.addEventListener('click',function(){
            adminRoleModal.classList.remove('is-open')
            adminRoleModal.setAttribute('aria-hidden', 'true')
        })
    })

    const adminRoleRemoveOpen = document.querySelectorAll('.admin-role-remove-open')
    const adminRoleRemoveModal = document.querySelector('#admin-role-remove-modal')
    const adminRoleRemoveClose = document.querySelectorAll('[data-admin-role-remove-close]')

    const adminRoleRemoveUserName = document.querySelector('#admin-role-remove-user-name')
    const adminRoleRemoveUserId = document.querySelector('#admin-role-remove-user-id')
    const adminRoleRemoveUserCode = document.querySelector('#admin-role-remove-user-code')

    adminRoleRemoveOpen.forEach(function(button){
        button.addEventListener('click',function(){
            adminRoleRemoveUserName.textContent = button.dataset.userName
            adminRoleRemoveUserId.textContent = button.dataset.userId
            adminRoleRemoveUserCode.value = button.dataset.userCode

            adminRoleRemoveModal.classList.add('is-open')
            adminRoleRemoveModal.setAttribute('aria-hidden', 'false')
        })
    })

    adminRoleRemoveClose.forEach(function(button){
        button.addEventListener('click',function(){
            adminRoleRemoveModal.classList.remove('is-open')
            adminRoleRemoveModal.setAttribute('aria-hidden', 'true')
        })
    })

})