from passlib.context import CryptContext

ctx_pw = CryptContext(
    schemes=['argon2'],
    deprecated='auto'
)

def crypt(txt: str) -> str:
    return ctx_pw.hash(txt)

def verify_password(txt: str, saved_hash: str) -> bool:
    if not txt or not saved_hash:
        return False

    try:
        return ctx_pw.verify(txt, saved_hash)
    except (ValueError, TypeError):
        return False