from datetime import datetime
from app import db
from sqlalchemy import Index

class Profile(db.Model):
    """Modelo para armazenar informações dos perfis do Instagram"""
    __tablename__ = 'profiles'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(255))
    bio = db.Column(db.Text)
    followers_count = db.Column(db.Integer, default=0)
    following_count = db.Column(db.Integer, default=0)
    posts_count = db.Column(db.Integer, default=0)
    is_verified = db.Column(db.Boolean, default=False)
    is_private = db.Column(db.Boolean, default=False)
    profile_pic_url = db.Column(db.String(500))
    external_url = db.Column(db.String(500))
    category = db.Column(db.String(100))  # ex: musician, actor, influencer
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relacionamentos
    following_relationships = db.relationship('FollowRelationship', 
                                            foreign_keys='FollowRelationship.follower_id',
                                            backref='follower', lazy='dynamic')
    follower_relationships = db.relationship('FollowRelationship', 
                                           foreign_keys='FollowRelationship.following_id',
                                           backref='following', lazy='dynamic')
    
    def __repr__(self):
        return f'<Profile {self.username}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'full_name': self.full_name,
            'followers_count': self.followers_count,
            'following_count': self.following_count,
            'is_verified': self.is_verified,
            'category': self.category,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None
        }

class FollowRelationship(db.Model):
    """Modelo para armazenar relacionamentos de seguimento entre perfis"""
    __tablename__ = 'follow_relationships'
    
    id = db.Column(db.Integer, primary_key=True)
    follower_id = db.Column(db.Integer, db.ForeignKey('profiles.id'), nullable=False)
    following_id = db.Column(db.Integer, db.ForeignKey('profiles.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Índices compostos para performance
    __table_args__ = (
        Index('idx_follower_following', 'follower_id', 'following_id'),
        Index('idx_following_follower', 'following_id', 'follower_id'),
        db.UniqueConstraint('follower_id', 'following_id', name='unique_follow_relationship')
    )
    
    def __repr__(self):
        return f'<FollowRelationship {self.follower_id} -> {self.following_id}>'

class FollowEvent(db.Model):
    """Modelo para registrar eventos de seguir/deixar de seguir"""
    __tablename__ = 'follow_events'
    
    id = db.Column(db.Integer, primary_key=True)
    follower_id = db.Column(db.Integer, db.ForeignKey('profiles.id'), nullable=False)
    following_id = db.Column(db.Integer, db.ForeignKey('profiles.id'), nullable=False)
    event_type = db.Column(db.String(20), nullable=False)  # 'follow' ou 'unfollow'
    detected_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relacionamentos
    follower = db.relationship('Profile', foreign_keys=[follower_id])
    following = db.relationship('Profile', foreign_keys=[following_id])
    
    # Índices para consultas rápidas
    __table_args__ = (
        Index('idx_event_date', 'detected_at'),
        Index('idx_event_type', 'event_type'),
        Index('idx_follower_event', 'follower_id', 'detected_at'),
        Index('idx_following_event', 'following_id', 'detected_at')
    )
    
    def __repr__(self):
        return f'<FollowEvent {self.event_type}: {self.follower_id} -> {self.following_id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'follower': self.follower.to_dict() if self.follower else None,
            'following': self.following.to_dict() if self.following else None,
            'event_type': self.event_type,
            'detected_at': self.detected_at.isoformat()
        }

class MonitoringJob(db.Model):
    """Modelo para controlar jobs de monitoramento"""
    __tablename__ = 'monitoring_jobs'
    
    id = db.Column(db.Integer, primary_key=True)
    job_type = db.Column(db.String(50), nullable=False)  # 'profile_update', 'follow_check'
    status = db.Column(db.String(20), default='pending')  # 'pending', 'running', 'completed', 'failed'
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    profiles_processed = db.Column(db.Integer, default=0)
    total_profiles = db.Column(db.Integer, default=0)
    error_message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<MonitoringJob {self.job_type}: {self.status}>'

class DailyReport(db.Model):
    """Modelo para armazenar relatórios diários"""
    __tablename__ = 'daily_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    report_date = db.Column(db.Date, nullable=False, unique=True)
    total_follow_events = db.Column(db.Integer, default=0)
    total_unfollow_events = db.Column(db.Integer, default=0)
    top_followers_gained = db.Column(db.JSON)  # Lista de perfis que mais ganharam seguidores
    top_followers_lost = db.Column(db.JSON)    # Lista de perfis que mais perderam seguidores
    notable_events = db.Column(db.JSON)        # Eventos mais relevantes do dia
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<DailyReport {self.report_date}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'report_date': self.report_date.isoformat(),
            'total_follow_events': self.total_follow_events,
            'total_unfollow_events': self.total_unfollow_events,
            'top_followers_gained': self.top_followers_gained,
            'top_followers_lost': self.top_followers_lost,
            'notable_events': self.notable_events,
            'generated_at': self.generated_at.isoformat()
        }