import os
from decouple import config

class Config:
    """Configurações base da aplicação"""
    SECRET_KEY = config('SECRET_KEY', default='dev-secret-key-change-in-production')
    
    # Database
    DATABASE_URL = config('DATABASE_URL', default='postgresql://user:password@localhost/gossip_stalker')
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Redis
    REDIS_URL = config('REDIS_URL', default='redis://localhost:6379/0')
    
    # Instagram API
    INSTAGRAM_USERNAME = config('INSTAGRAM_USERNAME', default='')
    INSTAGRAM_PASSWORD = config('INSTAGRAM_PASSWORD', default='')
    
    # Rate limiting
    REQUESTS_PER_MINUTE = config('REQUESTS_PER_MINUTE', default=30, cast=int)
    
    # Monitoring
    MONITORING_INTERVAL_HOURS = config('MONITORING_INTERVAL_HOURS', default=24, cast=int)
    
    # Logging
    LOG_LEVEL = config('LOG_LEVEL', default='INFO')
    LOG_FILE = config('LOG_FILE', default='logs/gossip_stalker.log')
    
class DevelopmentConfig(Config):
    """Configurações de desenvolvimento"""
    DEBUG = True
    
class ProductionConfig(Config):
    """Configurações de produção"""
    DEBUG = False
    
config_dict = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}