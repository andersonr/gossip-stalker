from flask import render_template, jsonify, request
from app.main import bp
from app.models import Profile, FollowEvent, DailyReport
from app import db
from datetime import datetime, timedelta
from sqlalchemy import desc, func

@bp.route('/')
def index():
    """Página principal com dashboard"""
    # Estatísticas gerais
    total_profiles = Profile.query.filter_by(is_active=True).count()
    total_events_today = FollowEvent.query.filter(
        FollowEvent.detected_at >= datetime.utcnow().date()
    ).count()
    
    # Eventos recentes
    recent_events = FollowEvent.query.order_by(
        desc(FollowEvent.detected_at)
    ).limit(10).all()
    
    return render_template('dashboard.html', 
                         total_profiles=total_profiles,
                         total_events_today=total_events_today,
                         recent_events=recent_events)

@bp.route('/profiles')
def profiles():
    """Lista de perfis monitorados"""
    page = request.args.get('page', 1, type=int)
    per_page = 50
    
    profiles = Profile.query.filter_by(is_active=True).order_by(
        desc(Profile.followers_count)
    ).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('profiles.html', profiles=profiles)

@bp.route('/profile/<username>')
def profile_detail(username):
    """Detalhes de um perfil específico"""
    profile = Profile.query.filter_by(username=username).first_or_404()
    
    # Eventos recentes deste perfil
    recent_events = FollowEvent.query.filter(
        (FollowEvent.follower_id == profile.id) | 
        (FollowEvent.following_id == profile.id)
    ).order_by(desc(FollowEvent.detected_at)).limit(20).all()
    
    # Estatísticas
    follow_events_count = FollowEvent.query.filter_by(
        follower_id=profile.id, event_type='follow'
    ).count()
    
    unfollow_events_count = FollowEvent.query.filter_by(
        follower_id=profile.id, event_type='unfollow'
    ).count()
    
    return render_template('profile_detail.html', 
                         profile=profile,
                         recent_events=recent_events,
                         follow_events_count=follow_events_count,
                         unfollow_events_count=unfollow_events_count)

@bp.route('/events')
def events():
    """Lista de eventos de seguimento"""
    page = request.args.get('page', 1, type=int)
    event_type = request.args.get('type', 'all')
    date_filter = request.args.get('date')
    per_page = 100
    
    query = FollowEvent.query
    
    if event_type != 'all':
        query = query.filter_by(event_type=event_type)
    
    if date_filter:
        try:
            filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            query = query.filter(
                func.date(FollowEvent.detected_at) == filter_date
            )
        except ValueError:
            pass
    
    events = query.order_by(desc(FollowEvent.detected_at)).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('events.html', events=events, 
                         event_type=event_type, date_filter=date_filter)

@bp.route('/reports')
def reports():
    """Lista de relatórios diários"""
    page = request.args.get('page', 1, type=int)
    per_page = 30
    
    reports = DailyReport.query.order_by(
        desc(DailyReport.report_date)
    ).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('reports.html', reports=reports)

@bp.route('/report/<report_date>')
def report_detail(report_date):
    """Detalhes de um relatório específico"""
    try:
        date_obj = datetime.strptime(report_date, '%Y-%m-%d').date()
        report = DailyReport.query.filter_by(report_date=date_obj).first_or_404()
        
        # Eventos do dia
        events = FollowEvent.query.filter(
            func.date(FollowEvent.detected_at) == date_obj
        ).order_by(desc(FollowEvent.detected_at)).all()
        
        return render_template('report_detail.html', report=report, events=events)
    except ValueError:
        return "Data inválida", 400

@bp.route('/stats')
def stats():
    """Página de estatísticas"""
    # Estatísticas dos últimos 30 dias
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    
    daily_stats = db.session.query(
        func.date(FollowEvent.detected_at).label('date'),
        func.count(FollowEvent.id).label('total_events'),
        func.sum(func.case([(FollowEvent.event_type == 'follow', 1)], else_=0)).label('follows'),
        func.sum(func.case([(FollowEvent.event_type == 'unfollow', 1)], else_=0)).label('unfollows')
    ).filter(
        FollowEvent.detected_at >= thirty_days_ago
    ).group_by(
        func.date(FollowEvent.detected_at)
    ).order_by(
        func.date(FollowEvent.detected_at)
    ).all()
    
    # Top perfis por atividade
    top_active_profiles = db.session.query(
        Profile,
        func.count(FollowEvent.id).label('event_count')
    ).join(
        FollowEvent, Profile.id == FollowEvent.follower_id
    ).filter(
        FollowEvent.detected_at >= thirty_days_ago
    ).group_by(
        Profile.id
    ).order_by(
        desc(func.count(FollowEvent.id))
    ).limit(20).all()
    
    return render_template('stats.html', 
                         daily_stats=daily_stats,
                         top_active_profiles=top_active_profiles)