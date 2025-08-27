from celery import Celery
from datetime import datetime, timedelta
from loguru import logger
from app.models import Profile, MonitoringJob, FollowEvent, DailyReport
from app.services.instagram_collector import InstagramCollector
from app.services.report_generator import ReportGenerator
from app import db, create_app
from sqlalchemy import func
import os
from typing import List, Dict

# Configuração do Celery
celery = Celery('gossip_stalker')
celery.conf.update(
    broker_url=os.getenv('REDIS_URL', 'redis://localhost:6379/0'),
    result_backend=os.getenv('REDIS_URL', 'redis://localhost:6379/0'),
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='America/Sao_Paulo',
    enable_utc=True,
    beat_schedule={
        'daily-monitoring': {
            'task': 'app.services.monitoring_service.run_daily_monitoring',
            'schedule': 3600.0,  # A cada hora
        },
        'generate-daily-report': {
            'task': 'app.services.monitoring_service.generate_daily_report',
            'schedule': 86400.0,  # A cada 24 horas
        },
        'update-profiles': {
            'task': 'app.services.monitoring_service.update_all_profiles',
            'schedule': 21600.0,  # A cada 6 horas
        }
    }
)

class MonitoringService:
    """Serviço de monitoramento de perfis do Instagram"""
    
    def __init__(self):
        self.collector = InstagramCollector(
            username=os.getenv('INSTAGRAM_USERNAME'),
            password=os.getenv('INSTAGRAM_PASSWORD')
        )
        self.report_generator = ReportGenerator()
        
    def start_monitoring_job(self, job_type: str) -> MonitoringJob:
        """Inicia um novo job de monitoramento"""
        job = MonitoringJob(
            job_type=job_type,
            status='running',
            started_at=datetime.utcnow()
        )
        db.session.add(job)
        db.session.commit()
        
        logger.info(f"Job de monitoramento iniciado: {job_type} (ID: {job.id})")
        return job
    
    def complete_monitoring_job(self, job: MonitoringJob, success: bool = True, error_message: str = None):
        """Completa um job de monitoramento"""
        job.status = 'completed' if success else 'failed'
        job.completed_at = datetime.utcnow()
        if error_message:
            job.error_message = error_message
        
        db.session.commit()
        
        status = 'concluído' if success else 'falhou'
        logger.info(f"Job {job.job_type} (ID: {job.id}) {status}")
    
    def monitor_profile_following(self, profile: Profile) -> List[Dict]:
        """Monitora mudanças de seguimento de um perfil específico"""
        try:
            events = self.collector.monitor_following_changes(profile.username)
            logger.info(f"Monitoramento de {profile.username}: {len(events)} eventos detectados")
            return events
        except Exception as e:
            logger.error(f"Erro ao monitorar {profile.username}: {e}")
            return []
    
    def monitor_batch_profiles(self, profiles: List[Profile], batch_size: int = 10) -> Dict:
        """Monitora um lote de perfis"""
        total_events = 0
        processed_profiles = 0
        errors = 0
        
        for i in range(0, len(profiles), batch_size):
            batch = profiles[i:i + batch_size]
            
            for profile in batch:
                try:
                    events = self.monitor_profile_following(profile)
                    total_events += len(events)
                    processed_profiles += 1
                    
                    # Atualiza informações básicas do perfil
                    self.collector.update_profile_in_db(profile.username)
                    
                except Exception as e:
                    logger.error(f"Erro ao processar perfil {profile.username}: {e}")
                    errors += 1
            
            # Pausa entre lotes para evitar rate limiting
            import time
            time.sleep(30)
        
        return {
            'processed_profiles': processed_profiles,
            'total_events': total_events,
            'errors': errors
        }
    
    def get_profiles_for_monitoring(self, limit: int = 100) -> List[Profile]:
        """Obtém perfis que precisam ser monitorados"""
        # Prioriza perfis que não foram atualizados recentemente
        cutoff_time = datetime.utcnow() - timedelta(hours=6)
        
        profiles = Profile.query.filter(
            Profile.is_active == True,
            Profile.last_updated < cutoff_time
        ).order_by(
            Profile.last_updated.asc(),
            Profile.followers_count.desc()
        ).limit(limit).all()
        
        if not profiles:
            # Se todos os perfis foram atualizados recentemente, pega os top por seguidores
            profiles = Profile.query.filter_by(is_active=True).order_by(
                Profile.followers_count.desc()
            ).limit(limit).all()
        
        return profiles

@celery.task(bind=True)
def run_daily_monitoring(self):
    """Task do Celery para executar monitoramento diário"""
    app = create_app()
    
    with app.app_context():
        service = MonitoringService()
        
        # Login no Instagram
        if not service.collector.login():
            logger.warning("Executando monitoramento sem login")
        
        # Inicia job de monitoramento
        job = service.start_monitoring_job('follow_check')
        
        try:
            # Obtém perfis para monitorar
            profiles = service.get_profiles_for_monitoring(limit=50)
            job.total_profiles = len(profiles)
            db.session.commit()
            
            logger.info(f"Iniciando monitoramento de {len(profiles)} perfis")
            
            # Monitora perfis em lotes
            results = service.monitor_batch_profiles(profiles, batch_size=5)
            
            job.profiles_processed = results['processed_profiles']
            
            # Completa o job
            service.complete_monitoring_job(job, success=True)
            
            logger.info(f"Monitoramento concluído: {results}")
            return results
            
        except Exception as e:
            logger.error(f"Erro no monitoramento diário: {e}")
            service.complete_monitoring_job(job, success=False, error_message=str(e))
            raise

@celery.task(bind=True)
def update_all_profiles(self):
    """Task para atualizar informações básicas de todos os perfis"""
    app = create_app()
    
    with app.app_context():
        service = MonitoringService()
        
        # Login no Instagram
        if not service.collector.login():
            logger.warning("Executando atualização sem login")
        
        # Inicia job de atualização
        job = service.start_monitoring_job('profile_update')
        
        try:
            # Obtém todos os perfis ativos
            profiles = Profile.query.filter_by(is_active=True).order_by(
                Profile.last_updated.asc()
            ).limit(200).all()
            
            job.total_profiles = len(profiles)
            db.session.commit()
            
            logger.info(f"Atualizando {len(profiles)} perfis")
            
            processed = 0
            for profile in profiles:
                try:
                    service.collector.update_profile_in_db(profile.username)
                    processed += 1
                    
                    if processed % 10 == 0:
                        job.profiles_processed = processed
                        db.session.commit()
                        
                except Exception as e:
                    logger.error(f"Erro ao atualizar perfil {profile.username}: {e}")
                    continue
            
            job.profiles_processed = processed
            service.complete_monitoring_job(job, success=True)
            
            logger.info(f"Atualização de perfis concluída: {processed} perfis processados")
            return {'processed_profiles': processed}
            
        except Exception as e:
            logger.error(f"Erro na atualização de perfis: {e}")
            service.complete_monitoring_job(job, success=False, error_message=str(e))
            raise

@celery.task(bind=True)
def generate_daily_report(self):
    """Task para gerar relatório diário"""
    app = create_app()
    
    with app.app_context():
        service = MonitoringService()
        
        try:
            # Gera relatório para ontem
            yesterday = (datetime.utcnow() - timedelta(days=1)).date()
            
            # Verifica se já existe relatório para esta data
            existing_report = DailyReport.query.filter_by(report_date=yesterday).first()
            if existing_report:
                logger.info(f"Relatório para {yesterday} já existe")
                return {'status': 'already_exists'}
            
            report = service.report_generator.generate_daily_report(yesterday)
            
            if report:
                logger.info(f"Relatório diário gerado para {yesterday}")
                return {'status': 'generated', 'report_id': report.id}
            else:
                logger.warning(f"Não foi possível gerar relatório para {yesterday}")
                return {'status': 'failed'}
                
        except Exception as e:
            logger.error(f"Erro ao gerar relatório diário: {e}")
            raise

@celery.task(bind=True)
def initialize_profiles_task(self, limit: int = 100):
    """Task para inicializar perfis no banco de dados"""
    app = create_app()
    
    with app.app_context():
        service = MonitoringService()
        
        # Login no Instagram
        if not service.collector.login():
            logger.warning("Executando inicialização sem login")
        
        try:
            service.collector.initialize_top_profiles(limit)
            logger.info(f"Inicialização de {limit} perfis concluída")
            return {'status': 'completed', 'profiles_initialized': limit}
            
        except Exception as e:
            logger.error(f"Erro na inicialização de perfis: {e}")
            raise