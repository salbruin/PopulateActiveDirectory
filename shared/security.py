"""
Security utilities for authentication, encryption, and validation
"""
import re
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from passlib.context import CryptContext
from jose import JWTError, jwt
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
from cryptography.hazmat.backends import default_backend
import base64
from .logging import get_logger, audit_logger

logger = get_logger(__name__)

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class PasswordHasher:
    """Password hashing and verification"""

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt"""
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False

    @staticmethod
    def validate_password_strength(password: str) -> tuple[bool, str]:
        """
        Validate password strength
        Requirements:
        - At least 12 characters
        - Contains uppercase and lowercase letters
        - Contains at least one number
        - Contains at least one special character
        """
        if len(password) < 12:
            return False, "Password must be at least 12 characters long"

        if not re.search(r"[a-z]", password):
            return False, "Password must contain lowercase letters"

        if not re.search(r"[A-Z]", password):
            return False, "Password must contain uppercase letters"

        if not re.search(r"\d", password):
            return False, "Password must contain at least one number"

        if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?]", password):
            return False, "Password must contain at least one special character"

        return True, "Password is strong"


class JWTHandler:
    """JWT token creation and validation"""

    def __init__(self, secret_key: str, algorithm: str = "HS256"):
        self.secret_key = secret_key
        self.algorithm = algorithm

    def create_access_token(
        self,
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        """Create a JWT access token"""
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=60)

        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access"
        })

        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt

    def create_refresh_token(
        self,
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        """Create a JWT refresh token"""
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(days=7)

        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh"
        })

        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt

    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify and decode a JWT token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError as e:
            logger.warning(f"JWT verification failed: {e}")
            return None

    def decode_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Decode a JWT token without verification (for debugging)"""
        try:
            return jwt.decode(token, self.secret_key, algorithms=[self.algorithm], options={"verify_signature": False})
        except Exception as e:
            logger.error(f"Token decode error: {e}")
            return None


class DataEncryption:
    """Encryption for sensitive data (HIPAA compliance)"""

    def __init__(self, encryption_key: str):
        """Initialize with a 32-character encryption key"""
        # Derive a proper encryption key from the provided key
        kdf = PBKDF2(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'pilaw-salt-2024',  # In production, use a random salt
            iterations=100000,
            backend=default_backend()
        )
        key = base64.urlsafe_b64encode(kdf.derive(encryption_key.encode()))
        self.cipher = Fernet(key)

    def encrypt(self, data: str) -> str:
        """Encrypt sensitive data"""
        if not data:
            return ""
        try:
            encrypted = self.cipher.encrypt(data.encode())
            return base64.urlsafe_b64encode(encrypted).decode()
        except Exception as e:
            logger.error(f"Encryption error: {e}")
            raise

    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        if not encrypted_data:
            return ""
        try:
            decoded = base64.urlsafe_b64decode(encrypted_data.encode())
            decrypted = self.cipher.decrypt(decoded)
            return decrypted.decode()
        except Exception as e:
            logger.error(f"Decryption error: {e}")
            raise

    def encrypt_bytes(self, data: bytes) -> bytes:
        """Encrypt binary data"""
        if not data:
            return b""
        return self.cipher.encrypt(data)

    def decrypt_bytes(self, encrypted_data: bytes) -> bytes:
        """Decrypt binary data"""
        if not encrypted_data:
            return b""
        return self.cipher.decrypt(encrypted_data)


class SecurityValidator:
    """Security validation utilities"""

    @staticmethod
    def sanitize_input(text: str) -> str:
        """Sanitize user input to prevent XSS and injection attacks"""
        if not text:
            return ""

        # Remove potentially dangerous characters
        dangerous_chars = ['<', '>', '"', "'", '&', '`']
        sanitized = text

        for char in dangerous_chars:
            if char == '<':
                sanitized = sanitized.replace(char, '&lt;')
            elif char == '>':
                sanitized = sanitized.replace(char, '&gt;')
            elif char == '"':
                sanitized = sanitized.replace(char, '&quot;')
            elif char == "'":
                sanitized = sanitized.replace(char, '&#x27;')
            elif char == '&':
                sanitized = sanitized.replace(char, '&amp;')
            elif char == '`':
                sanitized = sanitized.replace(char, '&#x60;')

        return sanitized

    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))

    @staticmethod
    def validate_phone(phone: str) -> bool:
        """Validate US phone number format"""
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone)

        # US phone numbers should have 10 digits (or 11 with country code)
        if len(digits) == 10 or (len(digits) == 11 and digits[0] == '1'):
            return True
        return False

    @staticmethod
    def validate_ssn(ssn: str) -> bool:
        """Validate Social Security Number format"""
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', ssn)

        # SSN should have exactly 9 digits
        if len(digits) != 9:
            return False

        # Check for invalid SSN patterns
        invalid_patterns = [
            '000', '666',  # Invalid area numbers
            '000000000', '111111111', '222222222',  # Sequential numbers
            '123456789', '987654321'  # Common test numbers
        ]

        if digits in invalid_patterns or digits[:3] in invalid_patterns[:2]:
            return False

        return True

    @staticmethod
    def generate_secure_token(length: int = 32) -> str:
        """Generate a cryptographically secure random token"""
        return secrets.token_urlsafe(length)

    @staticmethod
    def check_sql_injection(text: str) -> bool:
        """Check for potential SQL injection patterns"""
        sql_patterns = [
            r"(\bunion\b.*\bselect\b)",
            r"(\bselect\b.*\bfrom\b)",
            r"(\binsert\b.*\binto\b)",
            r"(\bdelete\b.*\bfrom\b)",
            r"(\bdrop\b.*\btable\b)",
            r"(\bexec\b|\bexecute\b)",
            r"(;|\-\-|\/\*|\*\/)",
        ]

        text_lower = text.lower()
        for pattern in sql_patterns:
            if re.search(pattern, text_lower):
                audit_logger.log_security_event(
                    event_type="sql_injection_attempt",
                    severity="high",
                    description="Potential SQL injection detected",
                    details={"input": text}
                )
                return True
        return False

    @staticmethod
    def check_xss(text: str) -> bool:
        """Check for potential XSS patterns"""
        xss_patterns = [
            r"<script[^>]*>.*?</script>",
            r"javascript:",
            r"on\w+\s*=",
            r"<iframe",
            r"<object",
            r"<embed",
        ]

        text_lower = text.lower()
        for pattern in xss_patterns:
            if re.search(pattern, text_lower):
                audit_logger.log_security_event(
                    event_type="xss_attempt",
                    severity="high",
                    description="Potential XSS attack detected",
                    details={"input": text}
                )
                return True
        return False
