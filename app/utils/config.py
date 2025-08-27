"""Configuration management for Gossip Stalker application"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional, Union
from dataclasses import dataclass, field
from urllib.parse import urlparse

from .exceptions import ConfigurationException
from .logger import GossipStalkerLogger


@dataclass
class DatabaseConfig:
    """Database configuration"""
    host: str = 'localhost'
    port: int = 5432
    name: str = 'gossip_stalker'
    user: str = 'postgres'
    password: str = ''
    pool_size: int = 10
    max_overflow: int = 20
    pool_timeout: int = 30
    pool_recycle: int = 3600
    echo: bool = False
    
    @property
    def url(self) -> str:
        """Get database URL"""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"
    
    def validate(self) -> None:
        """Validate database configuration"""
        if not self.host:
            raise ConfigurationException("Database host is required")
        if not self.name:
            raise ConfigurationException("Database name is required")
        if not self.user:
            raise ConfigurationException("Database user is required")
        if self.port < 1 or self.port > 65535:
            raise ConfigurationException("Invalid database port")


@dataclass
class RedisConfig:
    """Redis configuration"""
    host: str = 'localhost'
    port: int = 6379
    db: int = 0
    password: Optional[str] = None
    socket_timeout: int = 30
    socket_connect_timeout: int = 30
    socket_keepalive: bool = True
    socket_keepalive_options: Dict[str, int] = field(default_factory=dict)
    connection_pool_max_connections: int = 50
    retry_on_timeout: bool = True
    health_check_interval: int = 30
    
    @property
    def url(self) -> str:
        """Get Redis URL"""
        auth = f":{self.password}@" if self.password else ""
        return f"redis://{auth}{self.host}:{self.port}/{self.db}"
    
    def validate(self) -> None:
        """Validate Redis configuration"""
        if not self.host:
            raise ConfigurationException("Redis host is required")
        if self.port < 1 or self.port > 65535:
            raise ConfigurationException("Invalid Redis port")
        if self.db < 0:
            raise ConfigurationException("Invalid Redis database number")


@dataclass
class CeleryConfig:
    """Celery configuration"""
    broker_url: str = 'redis://localhost:6379/0'
    result_backend: str = 'redis://localhost:6379/0'
    task_serializer: str = 'json'
    accept_content: list = field(default_factory=lambda: ['json'])
    result_serializer: str = 'json'
    timezone: str = 'America/Sao_Paulo'
    enable_utc: bool = True
    task_track_started: bool = True
    task_time_limit: int = 30 * 60  # 30 minutes
    task_soft_time_limit: int = 25 * 60  # 25 minutes
    worker_prefetch_multiplier: int = 1
    worker_max_tasks_per_child: int = 1000
    worker_disable_rate_limits: bool = False
    beat_schedule: Dict[str, Any] = field(default_factory=dict)
    
    def validate(self) -> None:
        """Validate Celery configuration"""
        if not self.broker_url:
            raise ConfigurationException("Celery broker URL is required")
        if not self.result_backend:
            raise ConfigurationException("Celery result backend is required")


@dataclass
class InstagramConfig:
    """Instagram API configuration"""
    username: str = ''
    password: str = ''
    session_file: str = 'instagram_session'
    user_agent: str = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    request_timeout: int = 30
    max_retries: int = 3
    retry_delay: int = 5
    rate_limit_delay: int = 2
    max_requests_per_hour: int = 200
    max_requests_per_day: int = 1000
    use_proxy: bool = False
    proxy_list: list = field(default_factory=list)
    headless_browser: bool = True
    browser_timeout: int = 30
    download_pictures: bool = False
    download_videos: bool = False
    download_comments: bool = False
    
    def validate(self) -> None:
        """Validate Instagram configuration"""
        if not self.username:
            raise ConfigurationException("Instagram username is required")
        if not self.password:
            raise ConfigurationException("Instagram password is required")
        if self.request_timeout < 1:
            raise ConfigurationException("Invalid request timeout")
        if self.max_retries < 0:
            raise ConfigurationException("Invalid max retries")


@dataclass
class MonitoringConfig:
    """Monitoring configuration"""
    enabled: bool = True
    check_interval: int = 3600  # 1 hour
    batch_size: int = 100
    max_workers: int = 5
    retry_failed_profiles: bool = True
    max_profile_age_days: int = 30
    cleanup_old_events_days: int = 90
    generate_daily_reports: bool = True
    report_time: str = '08:00'
    alert_on_errors: bool = True
    alert_threshold: int = 10
    
    def validate(self) -> None:
        """Validate monitoring configuration"""
        if self.check_interval < 60:
            raise ConfigurationException("Check interval must be at least 60 seconds")
        if self.batch_size < 1 or self.batch_size > 1000:
            raise ConfigurationException("Batch size must be between 1 and 1000")
        if self.max_workers < 1 or self.max_workers > 20:
            raise ConfigurationException("Max workers must be between 1 and 20")


@dataclass
class WebConfig:
    """Web interface configuration"""
    host: str = '0.0.0.0'
    port: int = 5000
    debug: bool = False
    secret_key: str = ''
    session_timeout: int = 3600
    max_content_length: int = 16 * 1024 * 1024  # 16MB
    cors_enabled: bool = True
    cors_origins: list = field(default_factory=lambda: ['*'])
    rate_limiting: bool = True
    rate_limit_per_minute: int = 60
    pagination_per_page: int = 20
    max_pagination_per_page: int = 100
    
    def validate(self) -> None:
        """Validate web configuration"""
        if self.port < 1 or self.port > 65535:
            raise ConfigurationException("Invalid web port")
        if not self.secret_key:
            raise ConfigurationException("Web secret key is required")
        if self.session_timeout < 60:
            raise ConfigurationException("Session timeout must be at least 60 seconds")


@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: str = 'INFO'
    format: str = '{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}'
    file_enabled: bool = True
    file_path: str = 'logs/gossip_stalker.log'
    file_rotation: str = '10 MB'
    file_retention: str = '30 days'
    console_enabled: bool = True
    error_file_enabled: bool = True
    error_file_path: str = 'logs/errors.log'
    instagram_log_enabled: bool = True
    instagram_log_path: str = 'logs/instagram.log'
    monitoring_log_enabled: bool = True
    monitoring_log_path: str = 'logs/monitoring.log'
    
    def validate(self) -> None:
        """Validate logging configuration"""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if self.level.upper() not in valid_levels:
            raise ConfigurationException(f"Invalid log level: {self.level}")


@dataclass
class SecurityConfig:
    """Security configuration"""
    encryption_key: str = ''
    jwt_secret_key: str = ''
    jwt_expiration_hours: int = 24
    password_min_length: int = 8
    password_require_uppercase: bool = True
    password_require_lowercase: bool = True
    password_require_numbers: bool = True
    password_require_symbols: bool = False
    max_login_attempts: int = 5
    lockout_duration_minutes: int = 30
    
    def validate(self) -> None:
        """Validate security configuration"""
        if len(self.encryption_key) < 32:
            raise ConfigurationException("Encryption key must be at least 32 characters")
        if len(self.jwt_secret_key) < 32:
            raise ConfigurationException("JWT secret key must be at least 32 characters")


class ConfigManager:
    """Configuration manager"""
    
    def __init__(self, config_file: Optional[str] = None):
        self.logger = GossipStalkerLogger().get_logger('config')
        self.config_file = config_file or self._find_config_file()
        self._config_data = {}
        self._load_config()
        
        # Initialize configuration objects
        self.database = DatabaseConfig(**self._get_section('database', {}))
        self.redis = RedisConfig(**self._get_section('redis', {}))
        self.celery = CeleryConfig(**self._get_section('celery', {}))
        self.instagram = InstagramConfig(**self._get_section('instagram', {}))
        self.monitoring = MonitoringConfig(**self._get_section('monitoring', {}))
        self.web = WebConfig(**self._get_section('web', {}))
        self.logging = LoggingConfig(**self._get_section('logging', {}))
        self.security = SecurityConfig(**self._get_section('security', {}))
        
        # Override with environment variables
        self._load_env_overrides()
        
        # Validate all configurations
        self.validate_all()
    
    def _find_config_file(self) -> Optional[str]:
        """Find configuration file"""
        possible_paths = [
            'config.yaml',
            'config.yml',
            'app/config.yaml',
            'app/config.yml',
            os.path.join(os.path.dirname(__file__), '..', '..', 'config.yaml'),
            os.path.join(os.path.dirname(__file__), '..', '..', 'config.yml')
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        return None
    
    def _load_config(self) -> None:
        """Load configuration from file"""
        if not self.config_file or not os.path.exists(self.config_file):
            self.logger.warning(f"Configuration file not found: {self.config_file}")
            return
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                self._config_data = yaml.safe_load(f) or {}
            self.logger.info(f"Configuration loaded from: {self.config_file}")
        except Exception as e:
            self.logger.error(f"Error loading configuration: {e}")
            raise ConfigurationException(f"Failed to load configuration: {e}")
    
    def _get_section(self, section_name: str, default: Dict[str, Any]) -> Dict[str, Any]:
        """Get configuration section"""
        return self._config_data.get(section_name, default)
    
    def _load_env_overrides(self) -> None:
        """Load environment variable overrides"""
        env_mappings = {
            # Database
            'DATABASE_HOST': ('database', 'host'),
            'DATABASE_PORT': ('database', 'port'),
            'DATABASE_NAME': ('database', 'name'),
            'DATABASE_USER': ('database', 'user'),
            'DATABASE_PASSWORD': ('database', 'password'),
            'DATABASE_URL': ('database', 'url'),
            
            # Redis
            'REDIS_HOST': ('redis', 'host'),
            'REDIS_PORT': ('redis', 'port'),
            'REDIS_DB': ('redis', 'db'),
            'REDIS_PASSWORD': ('redis', 'password'),
            'REDIS_URL': ('redis', 'url'),
            
            # Celery
            'CELERY_BROKER_URL': ('celery', 'broker_url'),
            'CELERY_RESULT_BACKEND': ('celery', 'result_backend'),
            
            # Instagram
            'INSTAGRAM_USERNAME': ('instagram', 'username'),
            'INSTAGRAM_PASSWORD': ('instagram', 'password'),
            
            # Web
            'WEB_HOST': ('web', 'host'),
            'WEB_PORT': ('web', 'port'),
            'WEB_SECRET_KEY': ('web', 'secret_key'),
            'SECRET_KEY': ('web', 'secret_key'),
            
            # Security
            'ENCRYPTION_KEY': ('security', 'encryption_key'),
            'JWT_SECRET_KEY': ('security', 'jwt_secret_key'),
            
            # Logging
            'LOG_LEVEL': ('logging', 'level'),
        }
        
        for env_var, (section, key) in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                # Convert value to appropriate type
                if key in ['port', 'db', 'session_timeout', 'max_workers']:
                    try:
                        value = int(value)
                    except ValueError:
                        continue
                elif key in ['debug', 'enabled', 'headless_browser']:
                    value = value.lower() in ('true', '1', 'yes', 'on')
                
                # Set the value
                if hasattr(self, section):
                    setattr(getattr(self, section), key, value)
        
        # Handle special DATABASE_URL parsing
        database_url = os.getenv('DATABASE_URL')
        if database_url:
            parsed = urlparse(database_url)
            if parsed.scheme == 'postgresql':
                self.database.host = parsed.hostname or 'localhost'
                self.database.port = parsed.port or 5432
                self.database.name = parsed.path.lstrip('/') if parsed.path else 'gossip_stalker'
                self.database.user = parsed.username or 'postgres'
                self.database.password = parsed.password or ''
    
    def validate_all(self) -> None:
        """Validate all configurations"""
        configs = [
            self.database, self.redis, self.celery, self.instagram,
            self.monitoring, self.web, self.logging, self.security
        ]
        
        for config in configs:
            try:
                config.validate()
            except ConfigurationException as e:
                self.logger.error(f"Configuration validation error: {e}")
                raise
    
    def get_celery_config(self) -> Dict[str, Any]:
        """Get Celery configuration dictionary"""
        return {
            'broker_url': self.celery.broker_url,
            'result_backend': self.celery.result_backend,
            'task_serializer': self.celery.task_serializer,
            'accept_content': self.celery.accept_content,
            'result_serializer': self.celery.result_serializer,
            'timezone': self.celery.timezone,
            'enable_utc': self.celery.enable_utc,
            'task_track_started': self.celery.task_track_started,
            'task_time_limit': self.celery.task_time_limit,
            'task_soft_time_limit': self.celery.task_soft_time_limit,
            'worker_prefetch_multiplier': self.celery.worker_prefetch_multiplier,
            'worker_max_tasks_per_child': self.celery.worker_max_tasks_per_child,
            'worker_disable_rate_limits': self.celery.worker_disable_rate_limits,
            'beat_schedule': self.celery.beat_schedule,
        }
    
    def get_flask_config(self) -> Dict[str, Any]:
        """Get Flask configuration dictionary"""
        return {
            'SECRET_KEY': self.web.secret_key,
            'SQLALCHEMY_DATABASE_URI': self.database.url,
            'SQLALCHEMY_TRACK_MODIFICATIONS': False,
            'SQLALCHEMY_ENGINE_OPTIONS': {
                'pool_size': self.database.pool_size,
                'max_overflow': self.database.max_overflow,
                'pool_timeout': self.database.pool_timeout,
                'pool_recycle': self.database.pool_recycle,
                'echo': self.database.echo,
            },
            'MAX_CONTENT_LENGTH': self.web.max_content_length,
            'PERMANENT_SESSION_LIFETIME': self.web.session_timeout,
            'CORS_ORIGINS': self.web.cors_origins if self.web.cors_enabled else [],
        }
    
    def create_directories(self) -> None:
        """Create necessary directories"""
        directories = [
            os.path.dirname(self.logging.file_path),
            os.path.dirname(self.logging.error_file_path),
            os.path.dirname(self.logging.instagram_log_path),
            os.path.dirname(self.logging.monitoring_log_path),
            'data',
            'reports',
            'temp',
        ]
        
        for directory in directories:
            if directory:
                Path(directory).mkdir(parents=True, exist_ok=True)
    
    def save_config(self, file_path: Optional[str] = None) -> None:
        """Save current configuration to file"""
        file_path = file_path or self.config_file or 'config.yaml'
        
        config_dict = {
            'database': self.database.__dict__,
            'redis': self.redis.__dict__,
            'celery': self.celery.__dict__,
            'instagram': self.instagram.__dict__,
            'monitoring': self.monitoring.__dict__,
            'web': self.web.__dict__,
            'logging': self.logging.__dict__,
            'security': self.security.__dict__,
        }
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                yaml.dump(config_dict, f, default_flow_style=False, indent=2)
            self.logger.info(f"Configuration saved to: {file_path}")
        except Exception as e:
            self.logger.error(f"Error saving configuration: {e}")
            raise ConfigurationException(f"Failed to save configuration: {e}")


# Global configuration instance
_config_manager = None


def get_config() -> ConfigManager:
    """Get global configuration manager instance"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


def reload_config() -> ConfigManager:
    """Reload configuration"""
    global _config_manager
    _config_manager = ConfigManager()
    return _config_manager