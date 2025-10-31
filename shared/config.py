"""
Shared configuration module
"""
from typing import Optional, List
from pydantic_settings import BaseSettings
from pydantic import Field, validator


class Settings(BaseSettings):
    """Base settings for all services"""

    # Application
    app_name: str = Field(default="PI-Law-Platform", env="APP_NAME")
    app_env: str = Field(default="development", env="APP_ENV")
    app_debug: bool = Field(default=True, env="APP_DEBUG")
    app_host: str = Field(default="0.0.0.0", env="APP_HOST")
    app_port: int = Field(default=8000, env="APP_PORT")
    secret_key: str = Field(..., env="SECRET_KEY")

    # Database
    database_url: str = Field(..., env="DATABASE_URL")
    database_pool_size: int = Field(default=20, env="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(default=40, env="DATABASE_MAX_OVERFLOW")

    # Redis
    redis_url: str = Field(..., env="REDIS_URL")
    redis_cache_ttl: int = Field(default=3600, env="REDIS_CACHE_TTL")

    # RabbitMQ
    rabbitmq_url: Optional[str] = Field(default=None, env="RABBITMQ_URL")
    rabbitmq_exchange: str = Field(default="pilaw_exchange", env="RABBITMQ_EXCHANGE")

    # Security
    jwt_secret_key: str = Field(..., env="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", env="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(default=60, env="JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
    jwt_refresh_token_expire_days: int = Field(default=7, env="JWT_REFRESH_TOKEN_EXPIRE_DAYS")
    encryption_key: str = Field(..., env="ENCRYPTION_KEY")

    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        env="CORS_ORIGINS"
    )
    cors_allow_credentials: bool = Field(default=True, env="CORS_ALLOW_CREDENTIALS")

    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(default="json", env="LOG_FORMAT")

    # Rate Limiting
    rate_limit_enabled: bool = Field(default=True, env="RATE_LIMIT_ENABLED")
    rate_limit_per_minute: int = Field(default=60, env="RATE_LIMIT_PER_MINUTE")

    # Monitoring
    prometheus_enabled: bool = Field(default=True, env="PROMETHEUS_ENABLED")

    @validator("cors_origins", pre=True)
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    class Config:
        env_file = ".env"
        case_sensitive = False


# Service-specific settings
class AuthServiceSettings(Settings):
    """Auth service specific settings"""
    pass


class CaseServiceSettings(Settings):
    """Case service specific settings"""
    google_maps_api_key: Optional[str] = Field(default=None, env="GOOGLE_MAPS_API_KEY")


class AIServiceSettings(Settings):
    """AI service specific settings"""
    claude_api_key: str = Field(..., env="CLAUDE_API_KEY")
    claude_model: str = Field(default="claude-3-5-sonnet-20241022", env="CLAUDE_MODEL")
    claude_max_tokens: int = Field(default=4096, env="CLAUDE_MAX_TOKENS")


class DocumentServiceSettings(Settings):
    """Document service specific settings"""
    max_upload_size: int = Field(default=104857600, env="MAX_UPLOAD_SIZE")  # 100MB
    allowed_extensions: List[str] = Field(
        default=["pdf", "doc", "docx", "jpg", "jpeg", "png", "txt"],
        env="ALLOWED_EXTENSIONS"
    )

    @validator("allowed_extensions", pre=True)
    def parse_allowed_extensions(cls, v):
        if isinstance(v, str):
            return [ext.strip() for ext in v.split(",")]
        return v


class StorageServiceSettings(Settings):
    """Storage service specific settings"""
    storage_backend: str = Field(default="local", env="STORAGE_BACKEND")
    local_storage_path: str = Field(default="/var/pilaw/documents", env="LOCAL_STORAGE_PATH")

    # AWS S3
    aws_region: Optional[str] = Field(default="us-east-1", env="AWS_REGION")
    aws_access_key_id: Optional[str] = Field(default=None, env="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: Optional[str] = Field(default=None, env="AWS_SECRET_ACCESS_KEY")
    s3_bucket_name: Optional[str] = Field(default=None, env="S3_BUCKET_NAME")

    # Azure / SharePoint
    azure_tenant_id: Optional[str] = Field(default=None, env="AZURE_TENANT_ID")
    azure_client_id: Optional[str] = Field(default=None, env="AZURE_CLIENT_ID")
    azure_client_secret: Optional[str] = Field(default=None, env="AZURE_CLIENT_SECRET")
    sharepoint_site_url: Optional[str] = Field(default=None, env="SHAREPOINT_SITE_URL")


class M365ServiceSettings(Settings):
    """M365 service specific settings"""
    azure_tenant_id: str = Field(..., env="AZURE_TENANT_ID")
    azure_client_id: str = Field(..., env="AZURE_CLIENT_ID")
    azure_client_secret: str = Field(..., env="AZURE_CLIENT_SECRET")


class NotificationServiceSettings(Settings):
    """Notification service specific settings"""
    smtp_host: str = Field(..., env="SMTP_HOST")
    smtp_port: int = Field(default=587, env="SMTP_PORT")
    smtp_username: str = Field(..., env="SMTP_USERNAME")
    smtp_password: str = Field(..., env="SMTP_PASSWORD")
    smtp_from_email: str = Field(..., env="SMTP_FROM_EMAIL")
    smtp_from_name: str = Field(default="PI Law Platform", env="SMTP_FROM_NAME")
