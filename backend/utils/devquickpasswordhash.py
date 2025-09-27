from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str):
    """Хеширует пароль"""
    print(pwd_context.hash(password))

get_password_hash("admin")