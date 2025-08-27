from datetime import datetime, date, timedelta
from typing import Dict, List, Optional
from loguru import logger
from app.models import Profile, FollowEvent, DailyReport
from app import db
from sqlalchemy import func, desc, and_
import json

class ReportGenerator:
    """Classe para gerar relatórios de atividade do Instagram"""
    
    def __init__(self):
        pass
    
    def generate_daily_report(self, report_date: date) -> Optional[DailyReport]:
        """Gera relatório diário para uma data específica"""
        try:
            logger.info(f"Gerando relatório diário para {report_date}")
            
            # Verifica se já existe relatório para esta data
            existing_report = DailyReport.query.filter_by(report_date=report_date).first()
            if existing_report:
                logger.info(f"Relatório para {report_date} já existe")
                return existing_report
            
            # Obtém eventos do dia
            events = self._get_events_for_date(report_date)
            
            if not events:
                logger.warning(f"Nenhum evento encontrado para {report_date}")
                return None
            
            # Calcula estatísticas
            stats = self._calculate_daily_stats(events)
            
            # Identifica eventos notáveis
            notable_events = self._identify_notable_events(events)
            
            # Calcula top perfis
            top_followers_gained = self._get_top_followers_gained(report_date)
            top_followers_lost = self._get_top_followers_lost(report_date)
            
            # Cria relatório
            report = DailyReport(
                report_date=report_date,
                total_follow_events=stats['total_follows'],
                total_unfollow_events=stats['total_unfollows'],
                top_followers_gained=top_followers_gained,
                top_followers_lost=top_followers_lost,
                notable_events=notable_events
            )
            
            db.session.add(report)
            db.session.commit()
            
            logger.info(f"Relatório diário criado para {report_date} com {len(events)} eventos")
            return report
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Erro ao gerar relatório diário para {report_date}: {e}")
            return None
    
    def _get_events_for_date(self, target_date: date) -> List[FollowEvent]:
        """Obtém todos os eventos de uma data específica"""
        start_datetime = datetime.combine(target_date, datetime.min.time())
        end_datetime = start_datetime + timedelta(days=1)
        
        events = FollowEvent.query.filter(
            and_(
                FollowEvent.detected_at >= start_datetime,
                FollowEvent.detected_at < end_datetime
            )
        ).all()
        
        return events
    
    def _calculate_daily_stats(self, events: List[FollowEvent]) -> Dict:
        """Calcula estatísticas dos eventos do dia"""
        total_follows = sum(1 for event in events if event.event_type == 'follow')
        total_unfollows = sum(1 for event in events if event.event_type == 'unfollow')
        
        return {
            'total_events': len(events),
            'total_follows': total_follows,
            'total_unfollows': total_unfollows
        }
    
    def _identify_notable_events(self, events: List[FollowEvent]) -> List[Dict]:
        """Identifica eventos notáveis do dia"""
        notable_events = []
        
        # Agrupa eventos por follower para identificar atividade alta
        follower_activity = {}
        for event in events:
            follower_id = event.follower_id
            if follower_id not in follower_activity:
                follower_activity[follower_id] = {'follows': 0, 'unfollows': 0}
            
            if event.event_type == 'follow':
                follower_activity[follower_id]['follows'] += 1
            else:
                follower_activity[follower_id]['unfollows'] += 1
        
        # Identifica perfis com alta atividade (mais de 10 ações)
        high_activity_threshold = 10
        for follower_id, activity in follower_activity.items():
            total_activity = activity['follows'] + activity['unfollows']
            if total_activity >= high_activity_threshold:
                follower = Profile.query.get(follower_id)
                if follower:
                    notable_events.append({
                        'type': 'high_activity',
                        'profile': {
                            'username': follower.username,
                            'full_name': follower.full_name,
                            'followers_count': follower.followers_count,
                            'is_verified': follower.is_verified
                        },
                        'activity': {
                            'follows': activity['follows'],
                            'unfollows': activity['unfollows'],
                            'total': total_activity
                        },
                        'description': f'{follower.username} teve alta atividade: {total_activity} ações'
                    })
        
        # Identifica follows entre celebridades (ambos verificados)
        celebrity_interactions = []
        for event in events:
            if event.event_type == 'follow':
                follower = Profile.query.get(event.follower_id)
                following = Profile.query.get(event.following_id)
                
                if follower and following and follower.is_verified and following.is_verified:
                    celebrity_interactions.append({
                        'type': 'celebrity_follow',
                        'follower': {
                            'username': follower.username,
                            'full_name': follower.full_name,
                            'followers_count': follower.followers_count
                        },
                        'following': {
                            'username': following.username,
                            'full_name': following.full_name,
                            'followers_count': following.followers_count
                        },
                        'description': f'{follower.username} começou a seguir {following.username}',
                        'timestamp': event.detected_at.isoformat()
                    })
        
        notable_events.extend(celebrity_interactions)
        
        # Limita a 50 eventos notáveis
        return notable_events[:50]
    
    def _get_top_followers_gained(self, target_date: date, limit: int = 10) -> List[Dict]:
        """Obtém perfis que mais ganharam seguidores no dia"""
        # Esta é uma implementação simplificada
        # Na prática, seria necessário comparar o número de seguidores
        # entre diferentes momentos do dia
        
        start_datetime = datetime.combine(target_date, datetime.min.time())
        end_datetime = start_datetime + timedelta(days=1)
        
        # Conta quantas vezes cada perfil foi seguido
        follow_counts = db.session.query(
            Profile,
            func.count(FollowEvent.id).label('follow_count')
        ).join(
            FollowEvent, Profile.id == FollowEvent.following_id
        ).filter(
            and_(
                FollowEvent.event_type == 'follow',
                FollowEvent.detected_at >= start_datetime,
                FollowEvent.detected_at < end_datetime
            )
        ).group_by(
            Profile.id
        ).order_by(
            desc(func.count(FollowEvent.id))
        ).limit(limit).all()
        
        return [{
            'username': profile.username,
            'full_name': profile.full_name,
            'followers_count': profile.followers_count,
            'is_verified': profile.is_verified,
            'new_followers': follow_count
        } for profile, follow_count in follow_counts]
    
    def _get_top_followers_lost(self, target_date: date, limit: int = 10) -> List[Dict]:
        """Obtém perfis que mais perderam seguidores no dia"""
        start_datetime = datetime.combine(target_date, datetime.min.time())
        end_datetime = start_datetime + timedelta(days=1)
        
        # Conta quantas vezes cada perfil foi deixado de seguir
        unfollow_counts = db.session.query(
            Profile,
            func.count(FollowEvent.id).label('unfollow_count')
        ).join(
            FollowEvent, Profile.id == FollowEvent.following_id
        ).filter(
            and_(
                FollowEvent.event_type == 'unfollow',
                FollowEvent.detected_at >= start_datetime,
                FollowEvent.detected_at < end_datetime
            )
        ).group_by(
            Profile.id
        ).order_by(
            desc(func.count(FollowEvent.id))
        ).limit(limit).all()
        
        return [{
            'username': profile.username,
            'full_name': profile.full_name,
            'followers_count': profile.followers_count,
            'is_verified': profile.is_verified,
            'lost_followers': unfollow_count
        } for profile, unfollow_count in unfollow_counts]
    
    def generate_weekly_summary(self, end_date: date) -> Dict:
        """Gera resumo semanal"""
        start_date = end_date - timedelta(days=6)
        
        # Obtém relatórios da semana
        weekly_reports = DailyReport.query.filter(
            and_(
                DailyReport.report_date >= start_date,
                DailyReport.report_date <= end_date
            )
        ).order_by(DailyReport.report_date).all()
        
        if not weekly_reports:
            return {'error': 'Nenhum relatório encontrado para a semana'}
        
        # Calcula totais da semana
        total_follows = sum(report.total_follow_events for report in weekly_reports)
        total_unfollows = sum(report.total_unfollow_events for report in weekly_reports)
        
        # Identifica tendências
        daily_activity = [{
            'date': report.report_date.isoformat(),
            'follows': report.total_follow_events,
            'unfollows': report.total_unfollow_events,
            'total': report.total_follow_events + report.total_unfollow_events
        } for report in weekly_reports]
        
        return {
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            },
            'totals': {
                'follows': total_follows,
                'unfollows': total_unfollows,
                'total_events': total_follows + total_unfollows
            },
            'daily_activity': daily_activity,
            'reports_count': len(weekly_reports)
        }
    
    def generate_profile_activity_report(self, username: str, days: int = 30) -> Dict:
        """Gera relatório de atividade de um perfil específico"""
        profile = Profile.query.filter_by(username=username).first()
        if not profile:
            return {'error': 'Perfil não encontrado'}
        
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Eventos como follower (quem o perfil seguiu/parou de seguir)
        follower_events = FollowEvent.query.filter(
            and_(
                FollowEvent.follower_id == profile.id,
                FollowEvent.detected_at >= start_date
            )
        ).order_by(desc(FollowEvent.detected_at)).all()
        
        # Eventos como following (quem seguiu/parou de seguir o perfil)
        following_events = FollowEvent.query.filter(
            and_(
                FollowEvent.following_id == profile.id,
                FollowEvent.detected_at >= start_date
            )
        ).order_by(desc(FollowEvent.detected_at)).all()
        
        # Estatísticas
        follows_made = sum(1 for event in follower_events if event.event_type == 'follow')
        unfollows_made = sum(1 for event in follower_events if event.event_type == 'unfollow')
        followers_gained = sum(1 for event in following_events if event.event_type == 'follow')
        followers_lost = sum(1 for event in following_events if event.event_type == 'unfollow')
        
        return {
            'profile': profile.to_dict(),
            'period': {
                'start_date': start_date.date().isoformat(),
                'end_date': end_date.date().isoformat(),
                'days': days
            },
            'activity_as_follower': {
                'follows_made': follows_made,
                'unfollows_made': unfollows_made,
                'total_actions': follows_made + unfollows_made
            },
            'activity_as_following': {
                'followers_gained': followers_gained,
                'followers_lost': followers_lost,
                'net_followers': followers_gained - followers_lost
            },
            'recent_events': {
                'as_follower': [{
                    'type': event.event_type,
                    'target_username': Profile.query.get(event.following_id).username if Profile.query.get(event.following_id) else 'Unknown',
                    'timestamp': event.detected_at.isoformat()
                } for event in follower_events[:20]],
                'as_following': [{
                    'type': event.event_type,
                    'source_username': Profile.query.get(event.follower_id).username if Profile.query.get(event.follower_id) else 'Unknown',
                    'timestamp': event.detected_at.isoformat()
                } for event in following_events[:20]]
            }
        }