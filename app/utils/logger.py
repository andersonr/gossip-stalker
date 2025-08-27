import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from pathlib import Path
import sys


class GossipStalkerLogger:
    """Custom logger for Gossip Stalker application"""
    
    def __init__(self, name='gossip_stalker', log_dir='logs'):
        self.name = name
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # Prevent duplicate handlers
        if not self.logger.handlers:
            self._setup_handlers()
    
    def _setup_handlers(self):
        """Setup different log handlers"""
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        
        # File handler for general logs (rotating by size)
        general_log_file = self.log_dir / 'gossip_stalker.log'
        file_handler = RotatingFileHandler(
            general_log_file,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        
        # Error handler (rotating daily)
        error_log_file = self.log_dir / 'errors.log'
        error_handler = TimedRotatingFileHandler(
            error_log_file,
            when='midnight',
            interval=1,
            backupCount=30
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(file_formatter)
        
        # Instagram API handler
        instagram_log_file = self.log_dir / 'instagram_api.log'
        instagram_handler = RotatingFileHandler(
            instagram_log_file,
            maxBytes=5*1024*1024,  # 5MB
            backupCount=3
        )
        instagram_handler.setLevel(logging.DEBUG)
        instagram_handler.addFilter(InstagramLogFilter())
        instagram_handler.setFormatter(file_formatter)
        
        # Monitoring handler
        monitoring_log_file = self.log_dir / 'monitoring.log'
        monitoring_handler = TimedRotatingFileHandler(
            monitoring_log_file,
            when='midnight',
            interval=1,
            backupCount=7
        )
        monitoring_handler.setLevel(logging.INFO)
        monitoring_handler.addFilter(MonitoringLogFilter())
        monitoring_handler.setFormatter(file_formatter)
        
        # Add handlers to logger
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
        self.logger.addHandler(error_handler)
        self.logger.addHandler(instagram_handler)
        self.logger.addHandler(monitoring_handler)
    
    def get_logger(self):
        """Get the configured logger instance"""
        return self.logger
    
    def log_instagram_request(self, username, action, success=True, error=None):
        """Log Instagram API requests"""
        if success:
            self.logger.info(
                f"Instagram API - {action} for @{username} - SUCCESS",
                extra={'category': 'instagram'}
            )
        else:
            self.logger.error(
                f"Instagram API - {action} for @{username} - FAILED: {error}",
                extra={'category': 'instagram'}
            )
    
    def log_monitoring_event(self, event_type, profile_count, events_detected):
        """Log monitoring events"""
        self.logger.info(
            f"Monitoring - {event_type} - Profiles: {profile_count}, Events: {events_detected}",
            extra={'category': 'monitoring'}
        )
    
    def log_database_operation(self, operation, table, success=True, error=None):
        """Log database operations"""
        if success:
            self.logger.debug(f"Database - {operation} on {table} - SUCCESS")
        else:
            self.logger.error(f"Database - {operation} on {table} - FAILED: {error}")
    
    def log_celery_task(self, task_name, status, duration=None, error=None):
        """Log Celery task execution"""
        if status == 'started':
            self.logger.info(f"Celery Task - {task_name} - STARTED")
        elif status == 'completed':
            self.logger.info(f"Celery Task - {task_name} - COMPLETED in {duration}s")
        elif status == 'failed':
            self.logger.error(f"Celery Task - {task_name} - FAILED: {error}")
    
    def log_rate_limit(self, service, limit_type, wait_time):
        """Log rate limiting events"""
        self.logger.warning(
            f"Rate Limit - {service} - {limit_type} - Waiting {wait_time}s"
        )
    
    def log_system_metrics(self, cpu_percent, memory_percent, disk_usage):
        """Log system performance metrics"""
        self.logger.debug(
            f"System Metrics - CPU: {cpu_percent}%, Memory: {memory_percent}%, Disk: {disk_usage}%"
        )


class InstagramLogFilter(logging.Filter):
    """Filter for Instagram-related logs"""
    
    def filter(self, record):
        return hasattr(record, 'category') and record.category == 'instagram'


class MonitoringLogFilter(logging.Filter):
    """Filter for monitoring-related logs"""
    
    def filter(self, record):
        return hasattr(record, 'category') and record.category == 'monitoring'


class ErrorHandler:
    """Custom error handler with context"""
    
    def __init__(self, logger):
        self.logger = logger
    
    def handle_instagram_error(self, error, username=None, action=None):
        """Handle Instagram API errors"""
        error_context = {
            'error_type': type(error).__name__,
            'username': username,
            'action': action,
            'timestamp': datetime.now().isoformat()
        }
        
        if 'rate limit' in str(error).lower():
            self.logger.warning(
                f"Instagram Rate Limit - {username} - {action}: {error}",
                extra={'category': 'instagram', 'context': error_context}
            )
            return 'rate_limit'
        elif 'login' in str(error).lower():
            self.logger.error(
                f"Instagram Login Error - {username}: {error}",
                extra={'category': 'instagram', 'context': error_context}
            )
            return 'login_error'
        elif 'not found' in str(error).lower():
            self.logger.warning(
                f"Instagram Profile Not Found - {username}: {error}",
                extra={'category': 'instagram', 'context': error_context}
            )
            return 'not_found'
        else:
            self.logger.error(
                f"Instagram Unknown Error - {username} - {action}: {error}",
                extra={'category': 'instagram', 'context': error_context}
            )
            return 'unknown_error'
    
    def handle_database_error(self, error, operation=None, table=None):
        """Handle database errors"""
        error_context = {
            'error_type': type(error).__name__,
            'operation': operation,
            'table': table,
            'timestamp': datetime.now().isoformat()
        }
        
        self.logger.error(
            f"Database Error - {operation} on {table}: {error}",
            extra={'context': error_context}
        )
        
        # Return error category for handling
        if 'connection' in str(error).lower():
            return 'connection_error'
        elif 'timeout' in str(error).lower():
            return 'timeout_error'
        elif 'constraint' in str(error).lower():
            return 'constraint_error'
        else:
            return 'database_error'
    
    def handle_celery_error(self, error, task_name=None):
        """Handle Celery task errors"""
        error_context = {
            'error_type': type(error).__name__,
            'task_name': task_name,
            'timestamp': datetime.now().isoformat()
        }
        
        self.logger.error(
            f"Celery Task Error - {task_name}: {error}",
            extra={'context': error_context}
        )
        
        return 'celery_error'
    
    def handle_general_error(self, error, context=None):
        """Handle general application errors"""
        error_context = {
            'error_type': type(error).__name__,
            'context': context,
            'timestamp': datetime.now().isoformat()
        }
        
        self.logger.error(
            f"Application Error - {context}: {error}",
            extra={'context': error_context}
        )
        
        return 'application_error'


# Global logger instance
_logger_instance = None
_error_handler_instance = None


def get_logger(name='gossip_stalker'):
    """Get or create logger instance"""
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = GossipStalkerLogger(name)
    return _logger_instance.get_logger()


def get_error_handler():
    """Get or create error handler instance"""
    global _error_handler_instance
    if _error_handler_instance is None:
        logger = get_logger()
        _error_handler_instance = ErrorHandler(logger)
    return _error_handler_instance


def setup_logging(app=None):
    """Setup logging for Flask app"""
    logger = get_logger()
    
    if app:
        # Configure Flask app logging
        app.logger.handlers.clear()
        app.logger.addHandler(logger.handlers[0])  # Console handler
        app.logger.addHandler(logger.handlers[1])  # File handler
        app.logger.setLevel(logging.INFO)
        
        # Log app startup
        logger.info("Gossip Stalker application started")
    
    return logger


# Decorator for logging function calls
def log_function_call(category=None):
    """Decorator to log function calls"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            logger = get_logger()
            func_name = func.__name__
            
            # Log function start
            logger.debug(
                f"Function {func_name} called with args: {args}, kwargs: {kwargs}",
                extra={'category': category} if category else {}
            )
            
            try:
                result = func(*args, **kwargs)
                logger.debug(
                    f"Function {func_name} completed successfully",
                    extra={'category': category} if category else {}
                )
                return result
            except Exception as e:
                logger.error(
                    f"Function {func_name} failed: {e}",
                    extra={'category': category} if category else {}
                )
                raise
        
        return wrapper
    return decorator