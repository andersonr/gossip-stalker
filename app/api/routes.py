from flask import jsonify, request
from app.api import bp
from app.models import Profile, FollowEvent, DailyReport, MonitoringJob
from app import db
from datetime import datetime, timedelta
from sqlalchemy import desc, func

@bp.route('/profiles', methods=['GET'])
def get_profiles():
    """Retorna lista de perfis com paginação"""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 50, type=int), 100)
    
    profiles = Profile.query.filter_by(is_active=True).order_by(
        desc(Profile.followers_count)
    ).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'profiles': [profile.to_dict() for profile in profiles.items],
        'total': profiles.total,
        'pages': profiles.pages,
        'current_page': page,
        'per_page': per_page
    })

@bp.route('/profiles/<username>', methods=['GET'])
def get_profile(username):
    """Retorna detalhes de um perfil específico"""
    profile = Profile.query.filter_by(username=username).first()
    if not profile:
        return jsonify({'error': 'Perfil não encontrado'}), 404
    
    return jsonify(profile.to_dict())

@bp.route('/events', methods=['GET'])
def get_events():
    """Retorna eventos de seguimento com filtros"""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 100, type=int), 500)
    event_type = request.args.get('type')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    follower_id = request.args.get('follower_id', type=int)
    following_id = request.args.get('following_id', type=int)
    
    query = FollowEvent.query
    
    # Filtros
    if event_type and event_type in ['follow', 'unfollow']:
        query = query.filter_by(event_type=event_type)
    
    if follower_id:
        query = query.filter_by(follower_id=follower_id)
    
    if following_id:
        query = query.filter_by(following_id=following_id)
    
    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(FollowEvent.detected_at >= date_from_obj)
        except ValueError:
            return jsonify({'error': 'Formato de data inválido para date_from'}), 400
    
    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(FollowEvent.detected_at < date_to_obj)
        except ValueError:
            return jsonify({'error': 'Formato de data inválido para date_to'}), 400
    
    events = query.order_by(desc(FollowEvent.detected_at)).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'events': [event.to_dict() for event in events.items],
        'total': events.total,
        'pages': events.pages,
        'current_page': page,
        'per_page': per_page
    })

@bp.route('/events/today', methods=['GET'])
def get_today_events():
    """Retorna eventos do dia atual"""
    today = datetime.utcnow().date()
    
    events = FollowEvent.query.filter(
        func.date(FollowEvent.detected_at) == today
    ).order_by(desc(FollowEvent.detected_at)).all()
    
    follow_count = sum(1 for event in events if event.event_type == 'follow')
    unfollow_count = sum(1 for event in events if event.event_type == 'unfollow')
    
    return jsonify({
        'date': today.isoformat(),
        'total_events': len(events),
        'follow_events': follow_count,
        'unfollow_events': unfollow_count,
        'events': [event.to_dict() for event in events]
    })

@bp.route('/reports', methods=['GET'])
def get_reports():
    """Retorna relatórios diários"""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 30, type=int), 100)
    
    reports = DailyReport.query.order_by(
        desc(DailyReport.report_date)
    ).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'reports': [report.to_dict() for report in reports.items],
        'total': reports.total,
        'pages': reports.pages,
        'current_page': page,
        'per_page': per_page
    })

@bp.route('/reports/<report_date>', methods=['GET'])
def get_report(report_date):
    """Retorna relatório de uma data específica"""
    try:
        date_obj = datetime.strptime(report_date, '%Y-%m-%d').date()
        report = DailyReport.query.filter_by(report_date=date_obj).first()
        
        if not report:
            return jsonify({'error': 'Relatório não encontrado'}), 404
        
        return jsonify(report.to_dict())
    except ValueError:
        return jsonify({'error': 'Formato de data inválido'}), 400

@bp.route('/stats/summary', methods=['GET'])
def get_stats_summary():
    """Retorna estatísticas resumidas"""
    # Estatísticas gerais
    total_profiles = Profile.query.filter_by(is_active=True).count()
    total_events = FollowEvent.query.count()
    
    # Eventos de hoje
    today = datetime.utcnow().date()
    today_events = FollowEvent.query.filter(
        func.date(FollowEvent.detected_at) == today
    ).count()
    
    # Eventos dos últimos 7 dias
    week_ago = datetime.utcnow() - timedelta(days=7)
    week_events = FollowEvent.query.filter(
        FollowEvent.detected_at >= week_ago
    ).count()
    
    # Último job de monitoramento
    last_job = MonitoringJob.query.order_by(
        desc(MonitoringJob.created_at)
    ).first()
    
    return jsonify({
        'total_profiles': total_profiles,
        'total_events': total_events,
        'today_events': today_events,
        'week_events': week_events,
        'last_monitoring_job': {
            'status': last_job.status if last_job else None,
            'completed_at': last_job.completed_at.isoformat() if last_job and last_job.completed_at else None
        }
    })

@bp.route('/stats/daily', methods=['GET'])
def get_daily_stats():
    """Retorna estatísticas diárias dos últimos 30 dias"""
    days = request.args.get('days', 30, type=int)
    days = min(days, 90)  # Máximo 90 dias
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    daily_stats = db.session.query(
        func.date(FollowEvent.detected_at).label('date'),
        func.count(FollowEvent.id).label('total_events'),
        func.sum(func.case([(FollowEvent.event_type == 'follow', 1)], else_=0)).label('follows'),
        func.sum(func.case([(FollowEvent.event_type == 'unfollow', 1)], else_=0)).label('unfollows')
    ).filter(
        FollowEvent.detected_at >= start_date
    ).group_by(
        func.date(FollowEvent.detected_at)
    ).order_by(
        func.date(FollowEvent.detected_at)
    ).all()
    
    return jsonify({
        'period_days': days,
        'stats': [{
            'date': stat.date.isoformat(),
            'total_events': stat.total_events,
            'follows': stat.follows,
            'unfollows': stat.unfollows
        } for stat in daily_stats]
    })

@bp.route('/profiles/top', methods=['GET'])
def get_top_profiles():
    """Retorna top perfis por diferentes critérios"""
    criteria = request.args.get('criteria', 'followers')  # followers, activity, recent_activity
    limit = min(request.args.get('limit', 20, type=int), 100)
    
    if criteria == 'followers':
        profiles = Profile.query.filter_by(is_active=True).order_by(
            desc(Profile.followers_count)
        ).limit(limit).all()
    
    elif criteria == 'activity':
        # Perfis mais ativos (que mais seguem/param de seguir)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        profiles_with_activity = db.session.query(
            Profile,
            func.count(FollowEvent.id).label('activity_count')
        ).join(
            FollowEvent, Profile.id == FollowEvent.follower_id
        ).filter(
            FollowEvent.detected_at >= thirty_days_ago,
            Profile.is_active == True
        ).group_by(
            Profile.id
        ).order_by(
            desc(func.count(FollowEvent.id))
        ).limit(limit).all()
        
        profiles = [{
            **profile.to_dict(),
            'activity_count': activity_count
        } for profile, activity_count in profiles_with_activity]
        
        return jsonify({
            'criteria': criteria,
            'profiles': profiles
        })
    
    else:
        return jsonify({'error': 'Critério inválido'}), 400
    
    return jsonify({
        'criteria': criteria,
        'profiles': [profile.to_dict() for profile in profiles]
    })