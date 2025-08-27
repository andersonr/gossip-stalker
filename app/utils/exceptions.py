"""Custom exceptions for Gossip Stalker application"""

from typing import Optional, Dict, Any


class GossipStalkerException(Exception):
    """Base exception for Gossip Stalker application"""
    
    def __init__(self, message: str, error_code: str = None, context: Dict[str, Any] = None):
        self.message = message
        self.error_code = error_code or 'UNKNOWN_ERROR'
        self.context = context or {}
        super().__init__(self.message)
    
    def to_dict(self):
        """Convert exception to dictionary for API responses"""
        return {
            'error': True,
            'error_code': self.error_code,
            'message': self.message,
            'context': self.context
        }


class InstagramAPIException(GossipStalkerException):
    """Instagram API related exceptions"""
    pass


class InstagramRateLimitException(InstagramAPIException):
    """Instagram rate limit exceeded"""
    
    def __init__(self, message: str = "Instagram rate limit exceeded", retry_after: int = None):
        super().__init__(message, 'INSTAGRAM_RATE_LIMIT')
        self.retry_after = retry_after
        if retry_after:
            self.context['retry_after'] = retry_after


class InstagramLoginException(InstagramAPIException):
    """Instagram login failed"""
    
    def __init__(self, message: str = "Instagram login failed"):
        super().__init__(message, 'INSTAGRAM_LOGIN_FAILED')


class InstagramProfileNotFoundException(InstagramAPIException):
    """Instagram profile not found"""
    
    def __init__(self, username: str):
        message = f"Instagram profile '@{username}' not found"
        super().__init__(message, 'INSTAGRAM_PROFILE_NOT_FOUND')
        self.context['username'] = username


class InstagramPrivateProfileException(InstagramAPIException):
    """Instagram profile is private"""
    
    def __init__(self, username: str):
        message = f"Instagram profile '@{username}' is private"
        super().__init__(message, 'INSTAGRAM_PROFILE_PRIVATE')
        self.context['username'] = username


class InstagramConnectionException(InstagramAPIException):
    """Instagram connection failed"""
    
    def __init__(self, message: str = "Failed to connect to Instagram"):
        super().__init__(message, 'INSTAGRAM_CONNECTION_FAILED')


class DatabaseException(GossipStalkerException):
    """Database related exceptions"""
    pass


class DatabaseConnectionException(DatabaseException):
    """Database connection failed"""
    
    def __init__(self, message: str = "Database connection failed"):
        super().__init__(message, 'DATABASE_CONNECTION_FAILED')


class DatabaseTimeoutException(DatabaseException):
    """Database operation timeout"""
    
    def __init__(self, operation: str = "Unknown operation"):
        message = f"Database operation '{operation}' timed out"
        super().__init__(message, 'DATABASE_TIMEOUT')
        self.context['operation'] = operation


class DatabaseConstraintException(DatabaseException):
    """Database constraint violation"""
    
    def __init__(self, constraint: str, table: str = None):
        message = f"Database constraint '{constraint}' violated"
        if table:
            message += f" on table '{table}'"
        super().__init__(message, 'DATABASE_CONSTRAINT_VIOLATION')
        self.context['constraint'] = constraint
        if table:
            self.context['table'] = table


class MonitoringException(GossipStalkerException):
    """Monitoring system exceptions"""
    pass


class MonitoringJobException(MonitoringException):
    """Monitoring job failed"""
    
    def __init__(self, job_type: str, message: str = None):
        message = message or f"Monitoring job '{job_type}' failed"
        super().__init__(message, 'MONITORING_JOB_FAILED')
        self.context['job_type'] = job_type


class ProfileUpdateException(MonitoringException):
    """Profile update failed"""
    
    def __init__(self, username: str, reason: str = None):
        message = f"Failed to update profile '@{username}'"
        if reason:
            message += f": {reason}"
        super().__init__(message, 'PROFILE_UPDATE_FAILED')
        self.context['username'] = username
        if reason:
            self.context['reason'] = reason


class ReportGenerationException(GossipStalkerException):
    """Report generation exceptions"""
    pass


class DailyReportException(ReportGenerationException):
    """Daily report generation failed"""
    
    def __init__(self, date: str, reason: str = None):
        message = f"Failed to generate daily report for {date}"
        if reason:
            message += f": {reason}"
        super().__init__(message, 'DAILY_REPORT_FAILED')
        self.context['date'] = date
        if reason:
            self.context['reason'] = reason


class CeleryTaskException(GossipStalkerException):
    """Celery task exceptions"""
    pass


class TaskExecutionException(CeleryTaskException):
    """Celery task execution failed"""
    
    def __init__(self, task_name: str, reason: str = None):
        message = f"Celery task '{task_name}' execution failed"
        if reason:
            message += f": {reason}"
        super().__init__(message, 'CELERY_TASK_FAILED')
        self.context['task_name'] = task_name
        if reason:
            self.context['reason'] = reason


class TaskTimeoutException(CeleryTaskException):
    """Celery task timeout"""
    
    def __init__(self, task_name: str, timeout: int):
        message = f"Celery task '{task_name}' timed out after {timeout} seconds"
        super().__init__(message, 'CELERY_TASK_TIMEOUT')
        self.context['task_name'] = task_name
        self.context['timeout'] = timeout


class ValidationException(GossipStalkerException):
    """Data validation exceptions"""
    pass


class InvalidUsernameException(ValidationException):
    """Invalid Instagram username"""
    
    def __init__(self, username: str):
        message = f"Invalid Instagram username: '{username}'"
        super().__init__(message, 'INVALID_USERNAME')
        self.context['username'] = username


class InvalidDateRangeException(ValidationException):
    """Invalid date range"""
    
    def __init__(self, start_date: str, end_date: str):
        message = f"Invalid date range: {start_date} to {end_date}"
        super().__init__(message, 'INVALID_DATE_RANGE')
        self.context['start_date'] = start_date
        self.context['end_date'] = end_date


class ConfigurationException(GossipStalkerException):
    """Configuration related exceptions"""
    pass


class MissingConfigException(ConfigurationException):
    """Required configuration missing"""
    
    def __init__(self, config_key: str):
        message = f"Required configuration '{config_key}' is missing"
        super().__init__(message, 'MISSING_CONFIG')
        self.context['config_key'] = config_key


class InvalidConfigException(ConfigurationException):
    """Invalid configuration value"""
    
    def __init__(self, config_key: str, value: str, expected: str = None):
        message = f"Invalid configuration '{config_key}': {value}"
        if expected:
            message += f" (expected: {expected})"
        super().__init__(message, 'INVALID_CONFIG')
        self.context['config_key'] = config_key
        self.context['value'] = value
        if expected:
            self.context['expected'] = expected


class APIException(GossipStalkerException):
    """API related exceptions"""
    pass


class InvalidAPIRequestException(APIException):
    """Invalid API request"""
    
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message, 'INVALID_API_REQUEST')
        self.status_code = status_code
        self.context['status_code'] = status_code


class APIRateLimitException(APIException):
    """API rate limit exceeded"""
    
    def __init__(self, limit: int, window: int):
        message = f"API rate limit exceeded: {limit} requests per {window} seconds"
        super().__init__(message, 'API_RATE_LIMIT')
        self.context['limit'] = limit
        self.context['window'] = window


class ResourceNotFoundException(APIException):
    """Requested resource not found"""
    
    def __init__(self, resource_type: str, resource_id: str):
        message = f"{resource_type} '{resource_id}' not found"
        super().__init__(message, 'RESOURCE_NOT_FOUND')
        self.status_code = 404
        self.context['resource_type'] = resource_type
        self.context['resource_id'] = resource_id


# Exception mapping for error handling
EXCEPTION_MAPPING = {
    'instagram_rate_limit': InstagramRateLimitException,
    'instagram_login': InstagramLoginException,
    'instagram_not_found': InstagramProfileNotFoundException,
    'instagram_private': InstagramPrivateProfileException,
    'instagram_connection': InstagramConnectionException,
    'database_connection': DatabaseConnectionException,
    'database_timeout': DatabaseTimeoutException,
    'database_constraint': DatabaseConstraintException,
    'monitoring_job': MonitoringJobException,
    'profile_update': ProfileUpdateException,
    'report_generation': DailyReportException,
    'celery_task': TaskExecutionException,
    'celery_timeout': TaskTimeoutException,
    'validation': ValidationException,
    'invalid_username': InvalidUsernameException,
    'invalid_date_range': InvalidDateRangeException,
    'missing_config': MissingConfigException,
    'invalid_config': InvalidConfigException,
    'api_request': InvalidAPIRequestException,
    'api_rate_limit': APIRateLimitException,
    'resource_not_found': ResourceNotFoundException,
}


def create_exception(exception_type: str, *args, **kwargs):
    """Factory function to create exceptions by type"""
    exception_class = EXCEPTION_MAPPING.get(exception_type, GossipStalkerException)
    return exception_class(*args, **kwargs)


def handle_exception(exception: Exception, context: Dict[str, Any] = None):
    """Convert any exception to GossipStalkerException"""
    if isinstance(exception, GossipStalkerException):
        return exception
    
    # Convert common exceptions
    if 'rate limit' in str(exception).lower():
        return InstagramRateLimitException(str(exception))
    elif 'login' in str(exception).lower():
        return InstagramLoginException(str(exception))
    elif 'not found' in str(exception).lower():
        return ResourceNotFoundException('Resource', str(exception))
    elif 'connection' in str(exception).lower():
        return DatabaseConnectionException(str(exception))
    elif 'timeout' in str(exception).lower():
        return DatabaseTimeoutException(str(exception))
    else:
        return GossipStalkerException(
            str(exception),
            'UNKNOWN_ERROR',
            context or {'original_exception': type(exception).__name__}
        )