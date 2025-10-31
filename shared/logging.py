"""
Structured logging configuration
"""
import sys
import logging
import structlog
from typing import Any
from pythonjsonlogger import jsonlogger


def configure_logging(log_level: str = "INFO", log_format: str = "json"):
    """Configure structured logging for the application"""

    # Set log level
    level = getattr(logging, log_level.upper(), logging.INFO)

    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=level,
    )

    # Configure structlog
    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    if log_format == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer(colors=True))

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> Any:
    """Get a structured logger instance"""
    return structlog.get_logger(name)


class AuditLogger:
    """HIPAA-compliant audit logger"""

    def __init__(self):
        self.logger = get_logger("audit")

    def log_access(
        self,
        user_id: str,
        resource_type: str,
        resource_id: str,
        action: str,
        ip_address: str = None,
        user_agent: str = None,
        success: bool = True,
        details: dict = None,
    ):
        """Log access to sensitive resources"""
        self.logger.info(
            "resource_access",
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            details=details or {},
        )

    def log_authentication(
        self,
        user_id: str = None,
        email: str = None,
        success: bool = True,
        failure_reason: str = None,
        ip_address: str = None,
        user_agent: str = None,
    ):
        """Log authentication attempts"""
        self.logger.info(
            "authentication",
            user_id=user_id,
            email=email,
            success=success,
            failure_reason=failure_reason,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    def log_data_modification(
        self,
        user_id: str,
        resource_type: str,
        resource_id: str,
        action: str,
        changes: dict = None,
        ip_address: str = None,
    ):
        """Log data modifications"""
        self.logger.info(
            "data_modification",
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            changes=changes or {},
            ip_address=ip_address,
        )

    def log_security_event(
        self,
        event_type: str,
        severity: str,
        description: str,
        user_id: str = None,
        ip_address: str = None,
        details: dict = None,
    ):
        """Log security-related events"""
        self.logger.warning(
            "security_event",
            event_type=event_type,
            severity=severity,
            description=description,
            user_id=user_id,
            ip_address=ip_address,
            details=details or {},
        )


# Global audit logger instance
audit_logger = AuditLogger()
