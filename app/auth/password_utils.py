import bcrypt


def generate_salt() -> str:
    return bcrypt.gensalt().decode("utf-8")


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    raw_salt = salt.encode("utf-8") if salt else bcrypt.gensalt()
    password_hash = bcrypt.hashpw(password.encode("utf-8"), raw_salt)
    return password_hash.decode("utf-8"), raw_salt.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))