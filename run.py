import os
from app import create_app, db
from app.models import Profile, FollowEvent, FollowRelationship, DailyReport, MonitoringJob
from flask_migrate import upgrade
from loguru import logger

# Configuração de logging
logger.add(
    "logs/gossip_stalker.log",
    rotation="1 day",
    retention="30 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}"
)

app = create_app()

@app.shell_context_processor
def make_shell_context():
    """Contexto do shell Flask"""
    return {
        'db': db,
        'Profile': Profile,
        'FollowEvent': FollowEvent,
        'FollowRelationship': FollowRelationship,
        'DailyReport': DailyReport,
        'MonitoringJob': MonitoringJob
    }

@app.cli.command()
def init_db():
    """Inicializa o banco de dados"""
    db.create_all()
    logger.info("Banco de dados inicializado")

@app.cli.command()
def init_profiles():
    """Inicializa perfis brasileiros no banco de dados"""
    from app.services.instagram_collector import InstagramCollector
    
    collector = InstagramCollector(
        username=os.getenv('INSTAGRAM_USERNAME'),
        password=os.getenv('INSTAGRAM_PASSWORD')
    )
    
    if collector.login():
        logger.info("Login realizado com sucesso")
    else:
        logger.warning("Executando sem login")
    
    collector.initialize_top_profiles(limit=50)  # Começar com 50 perfis para teste
    logger.info("Inicialização de perfis concluída")

@app.cli.command()
def run_monitoring():
    """Executa monitoramento manual"""
    from app.services.monitoring_service import MonitoringService
    
    service = MonitoringService()
    
    if service.collector.login():
        logger.info("Login realizado com sucesso")
    else:
        logger.warning("Executando monitoramento sem login")
    
    profiles = service.get_profiles_for_monitoring(limit=10)
    logger.info(f"Monitorando {len(profiles)} perfis")
    
    results = service.monitor_batch_profiles(profiles, batch_size=3)
    logger.info(f"Monitoramento concluído: {results}")

@app.cli.command()
def generate_report():
    """Gera relatório diário manual"""
    from app.services.report_generator import ReportGenerator
    from datetime import datetime, timedelta
    
    generator = ReportGenerator()
    yesterday = (datetime.utcnow() - timedelta(days=1)).date()
    
    report = generator.generate_daily_report(yesterday)
    if report:
        logger.info(f"Relatório gerado para {yesterday}: ID {report.id}")
    else:
        logger.warning(f"Não foi possível gerar relatório para {yesterday}")

@app.cli.command()
def start_celery_worker():
    """Inicia worker do Celery"""
    os.system('celery -A app.services.monitoring_service.celery worker --loglevel=info')

@app.cli.command()
def start_celery_beat():
    """Inicia scheduler do Celery"""
    os.system('celery -A app.services.monitoring_service.celery beat --loglevel=info')

if __name__ == '__main__':
    # Cria diretório de logs se não existir
    os.makedirs('logs', exist_ok=True)
    
    # Executa a aplicação
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=os.environ.get('FLASK_ENV') == 'development'
    )