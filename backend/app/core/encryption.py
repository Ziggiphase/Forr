from cryptography.fernet import Fernet

from app.config import settings

fernet = Fernet(settings.ENCRYPTION_KEY.encode())

def encrypt_token(token: str) -> str:
    """Encrypt a raw token string."""
    if not token:
        return None
    return fernet.encrypt(token.encode()).decode()

def decrypt_token(encrypted_token: str) -> str:
    """Decrypt an encrypted token string."""
    if not encrypted_token:
        return None
    return fernet.decrypt(encrypted_token.encode()).decode()
