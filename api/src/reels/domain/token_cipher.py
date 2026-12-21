"""Encryption of stored third-party tokens (Instagram) with `APP_ENCRYPTION_KEY` (Fernet)."""

from cryptography.fernet import Fernet, InvalidToken


class TokenCipher:
    def __init__(self, key: str) -> None:
        self._fernet = Fernet(key.encode()) if key else None

    @property
    def available(self) -> bool:
        return self._fernet is not None

    def encrypt(self, plain: str) -> str:
        if self._fernet is None:
            raise ValueError("encryption key is not configured")
        return self._fernet.encrypt(plain.encode()).decode()

    def decrypt(self, cipher: str) -> str | None:
        """The plain token, or None when it cannot be decrypted (wrong key, corrupted)."""
        if self._fernet is None:
            return None
        try:
            return self._fernet.decrypt(cipher.encode()).decode()
        except InvalidToken:
            return None
