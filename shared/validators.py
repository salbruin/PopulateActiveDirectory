"""
Data validation utilities
"""
import re
from typing import Optional
from datetime import date, datetime
from pydantic import BaseModel, Field, validator
import phonenumbers
from email_validator import validate_email as email_validate, EmailNotValidError
from .security import SecurityValidator
from .logging import get_logger

logger = get_logger(__name__)


class AddressValidator:
    """Address validation (can integrate with Google Maps API)"""

    def __init__(self, google_api_key: Optional[str] = None):
        self.google_api_key = google_api_key

    @staticmethod
    def validate_zip_code(zip_code: str, state: str = "GA") -> bool:
        """Validate US ZIP code format"""
        # Basic ZIP code validation (5 digits or 5+4 format)
        pattern = r'^\d{5}(-\d{4})?$'
        return bool(re.match(pattern, zip_code))

    @staticmethod
    def validate_state(state: str) -> bool:
        """Validate US state code"""
        valid_states = {
            'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA',
            'HI', 'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD',
            'MA', 'MI', 'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ',
            'NM', 'NY', 'NC', 'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC',
            'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA', 'WV', 'WI', 'WY', 'DC'
        }
        return state.upper() in valid_states

    async def verify_address(self, address_data: dict) -> tuple[bool, Optional[dict]]:
        """
        Verify address using Google Maps API
        Returns (is_valid, verified_address_data)
        """
        if not self.google_api_key:
            # Basic validation without API
            return self._basic_address_validation(address_data)

        # TODO: Integrate with Google Maps Geocoding API
        # For now, return basic validation
        return self._basic_address_validation(address_data)

    def _basic_address_validation(self, address_data: dict) -> tuple[bool, Optional[dict]]:
        """Basic address validation without API"""
        required_fields = ['address_line1', 'city', 'state', 'zip_code']

        for field in required_fields:
            if not address_data.get(field):
                return False, None

        # Validate state
        if not self.validate_state(address_data['state']):
            return False, None

        # Validate ZIP code
        if not self.validate_zip_code(address_data['zip_code'], address_data['state']):
            return False, None

        return True, address_data


class PhoneValidator:
    """Phone number validation"""

    @staticmethod
    def validate_us_phone(phone: str) -> tuple[bool, Optional[str]]:
        """
        Validate and format US phone number
        Returns (is_valid, formatted_phone)
        """
        try:
            parsed = phonenumbers.parse(phone, "US")
            if phonenumbers.is_valid_number(parsed):
                formatted = phonenumbers.format_number(
                    parsed,
                    phonenumbers.PhoneNumberFormat.E164
                )
                return True, formatted
            return False, None
        except phonenumbers.NumberParseException:
            return False, None


class EmailValidator:
    """Email validation"""

    @staticmethod
    def validate(email: str) -> tuple[bool, Optional[str]]:
        """
        Validate email address
        Returns (is_valid, normalized_email)
        """
        try:
            validation = email_validate(email, check_deliverability=False)
            return True, validation.normalized
        except EmailNotValidError as e:
            logger.debug(f"Email validation failed: {e}")
            return False, None


class DateValidator:
    """Date validation"""

    @staticmethod
    def validate_past_date(date_value: date) -> bool:
        """Validate that date is in the past"""
        return date_value < date.today()

    @staticmethod
    def validate_future_date(date_value: date) -> bool:
        """Validate that date is in the future"""
        return date_value > date.today()

    @staticmethod
    def validate_date_range(start_date: date, end_date: date) -> bool:
        """Validate that start_date is before end_date"""
        return start_date < end_date

    @staticmethod
    def validate_age(birth_date: date, min_age: int = 0, max_age: int = 150) -> bool:
        """Validate age based on birth date"""
        today = date.today()
        age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
        return min_age <= age <= max_age


class CaseValidator:
    """Case-specific validation"""

    @staticmethod
    def validate_case_number(case_number: str) -> bool:
        """Validate case number format"""
        # Example format: GA-PI-2024-00001
        pattern = r'^[A-Z]{2}-[A-Z]{2,4}-\d{4}-\d{5}$'
        return bool(re.match(pattern, case_number))

    @staticmethod
    def generate_case_number(state: str = "GA", year: Optional[int] = None, sequence: int = 1) -> str:
        """Generate a case number"""
        if year is None:
            year = datetime.now().year

        return f"{state.upper()}-PI-{year}-{sequence:05d}"

    @staticmethod
    def validate_statute_of_limitations(
        incident_date: date,
        jurisdiction: str = "Georgia",
        case_type: str = "motor_vehicle_accident"
    ) -> tuple[bool, date]:
        """
        Validate statute of limitations
        Returns (is_within_limit, expiration_date)

        Georgia SOL:
        - Personal Injury: 2 years
        - Medical Malpractice: 2 years
        - Wrongful Death: 2 years
        - Product Liability: 2 years
        """
        # Default to 2 years for Georgia personal injury
        years_limit = 2

        from datetime import timedelta
        expiration_date = incident_date + timedelta(days=365 * years_limit)

        is_within = date.today() < expiration_date

        return is_within, expiration_date


class SecurityValidationMixin:
    """Mixin for security validation in Pydantic models"""

    @validator('*', pre=True)
    def validate_security(cls, v, field):
        """Validate all string fields for security issues"""
        if isinstance(v, str) and v:
            # Check for XSS
            if SecurityValidator.check_xss(v):
                raise ValueError(f"Potential XSS detected in {field.name}")

            # Check for SQL injection
            if SecurityValidator.check_sql_injection(v):
                raise ValueError(f"Potential SQL injection detected in {field.name}")

            # Sanitize input
            return SecurityValidator.sanitize_input(v)

        return v


# Example validated models
class ValidatedAddress(BaseModel):
    """Validated address model"""
    address_line1: str = Field(..., min_length=1, max_length=255)
    address_line2: Optional[str] = Field(None, max_length=255)
    city: str = Field(..., min_length=1, max_length=100)
    state: str = Field(..., min_length=2, max_length=2)
    zip_code: str = Field(..., pattern=r'^\d{5}(-\d{4})?$')

    @validator('state')
    def validate_state_code(cls, v):
        if not AddressValidator.validate_state(v):
            raise ValueError("Invalid state code")
        return v.upper()


class ValidatedPhone(BaseModel):
    """Validated phone number model"""
    phone: str

    @validator('phone')
    def validate_phone_number(cls, v):
        is_valid, formatted = PhoneValidator.validate_us_phone(v)
        if not is_valid:
            raise ValueError("Invalid phone number")
        return formatted


class ValidatedEmail(BaseModel):
    """Validated email model"""
    email: str

    @validator('email')
    def validate_email_address(cls, v):
        is_valid, normalized = EmailValidator.validate(v)
        if not is_valid:
            raise ValueError("Invalid email address")
        return normalized
