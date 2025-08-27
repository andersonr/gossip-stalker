import instaloader
import time
import random
from typing import List, Dict, Optional, Tuple
from loguru import logger
from ratelimit import limits, sleep_and_retry
from app.models import Profile, FollowRelationship, FollowEvent
from app import db
from datetime import datetime
from sqlalchemy.exc import IntegrityError

class InstagramCollector:
    """Classe para coletar dados do Instagram"""
    
    def __init__(self, username: str = None, password: str = None):
        self.loader = instaloader.Instaloader(
            download_videos=False,
            download_video_thumbnails=False,
            download_geotags=False,
            download_comments=False,
            save_metadata=False,
            compress_json=False
        )
        
        self.username = username
        self.password = password
        self.is_logged_in = False
        
        # Rate limiting: 30 requests per minute
        self.requests_per_minute = 30
        
    def login(self) -> bool:
        """Faz login no Instagram"""
        if not self.username or not self.password:
            logger.warning("Credenciais não fornecidas, usando modo anônimo")
            return False
            
        try:
            self.loader.login(self.username, self.password)
            self.is_logged_in = True
            logger.info(f"Login realizado com sucesso para {self.username}")
            return True
        except Exception as e:
            logger.error(f"Erro no login: {e}")
            return False
    
    @sleep_and_retry
    @limits(calls=30, period=60)  # 30 calls per minute
    def _rate_limited_request(self, func, *args, **kwargs):
        """Executa uma função com rate limiting"""
        return func(*args, **kwargs)
    
    def get_profile_info(self, username: str) -> Optional[Dict]:
        """Obtém informações básicas de um perfil"""
        try:
            profile = self._rate_limited_request(
                instaloader.Profile.from_username, 
                self.loader.context, 
                username
            )
            
            return {
                'username': profile.username,
                'full_name': profile.full_name,
                'bio': profile.biography,
                'followers_count': profile.followers,
                'following_count': profile.followees,
                'posts_count': profile.mediacount,
                'is_verified': profile.is_verified,
                'is_private': profile.is_private,
                'profile_pic_url': profile.profile_pic_url,
                'external_url': profile.external_url
            }
        except Exception as e:
            logger.error(f"Erro ao obter perfil {username}: {e}")
            return None
    
    def get_following_list(self, username: str, max_count: int = 1000) -> List[str]:
        """Obtém lista de usuários que um perfil segue"""
        try:
            profile = self._rate_limited_request(
                instaloader.Profile.from_username,
                self.loader.context,
                username
            )
            
            if profile.is_private and not self.is_logged_in:
                logger.warning(f"Perfil {username} é privado e não estamos logados")
                return []
            
            following_list = []
            count = 0
            
            for followee in profile.get_followees():
                if count >= max_count:
                    break
                    
                following_list.append(followee.username)
                count += 1
                
                # Delay aleatório entre requests
                time.sleep(random.uniform(1, 3))
            
            logger.info(f"Coletados {len(following_list)} seguindo de {username}")
            return following_list
            
        except Exception as e:
            logger.error(f"Erro ao obter lista de seguindo de {username}: {e}")
            return []
    
    def update_profile_in_db(self, username: str) -> Optional[Profile]:
        """Atualiza informações de um perfil no banco de dados"""
        profile_info = self.get_profile_info(username)
        if not profile_info:
            return None
        
        try:
            # Busca perfil existente ou cria novo
            profile = Profile.query.filter_by(username=username).first()
            
            if profile:
                # Atualiza perfil existente
                profile.full_name = profile_info['full_name']
                profile.bio = profile_info['bio']
                profile.followers_count = profile_info['followers_count']
                profile.following_count = profile_info['following_count']
                profile.posts_count = profile_info['posts_count']
                profile.is_verified = profile_info['is_verified']
                profile.is_private = profile_info['is_private']
                profile.profile_pic_url = profile_info['profile_pic_url']
                profile.external_url = profile_info['external_url']
                profile.last_updated = datetime.utcnow()
            else:
                # Cria novo perfil
                profile = Profile(
                    username=profile_info['username'],
                    full_name=profile_info['full_name'],
                    bio=profile_info['bio'],
                    followers_count=profile_info['followers_count'],
                    following_count=profile_info['following_count'],
                    posts_count=profile_info['posts_count'],
                    is_verified=profile_info['is_verified'],
                    is_private=profile_info['is_private'],
                    profile_pic_url=profile_info['profile_pic_url'],
                    external_url=profile_info['external_url']
                )
                db.session.add(profile)
            
            db.session.commit()
            logger.info(f"Perfil {username} atualizado no banco de dados")
            return profile
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Erro ao atualizar perfil {username} no banco: {e}")
            return None
    
    def monitor_following_changes(self, username: str) -> List[Dict]:
        """Monitora mudanças na lista de seguindo de um perfil"""
        profile = Profile.query.filter_by(username=username).first()
        if not profile:
            logger.warning(f"Perfil {username} não encontrado no banco de dados")
            return []
        
        # Obtém lista atual de seguindo
        current_following = self.get_following_list(username)
        if not current_following:
            return []
        
        # Obtém lista anterior do banco de dados
        previous_following = db.session.query(Profile.username).join(
            FollowRelationship,
            Profile.id == FollowRelationship.following_id
        ).filter(
            FollowRelationship.follower_id == profile.id,
            FollowRelationship.is_active == True
        ).all()
        
        previous_following_set = {row.username for row in previous_following}
        current_following_set = set(current_following)
        
        # Detecta mudanças
        new_follows = current_following_set - previous_following_set
        unfollows = previous_following_set - current_following_set
        
        events = []
        
        # Processa novos follows
        for followed_username in new_follows:
            followed_profile = self.update_profile_in_db(followed_username)
            if followed_profile:
                # Cria relacionamento
                relationship = FollowRelationship(
                    follower_id=profile.id,
                    following_id=followed_profile.id
                )
                
                # Cria evento
                event = FollowEvent(
                    follower_id=profile.id,
                    following_id=followed_profile.id,
                    event_type='follow'
                )
                
                try:
                    db.session.add(relationship)
                    db.session.add(event)
                    db.session.commit()
                    
                    events.append({
                        'type': 'follow',
                        'follower': username,
                        'following': followed_username,
                        'timestamp': datetime.utcnow()
                    })
                    
                    logger.info(f"{username} começou a seguir {followed_username}")
                    
                except IntegrityError:
                    db.session.rollback()
                    logger.warning(f"Relacionamento {username} -> {followed_username} já existe")
        
        # Processa unfollows
        for unfollowed_username in unfollows:
            unfollowed_profile = Profile.query.filter_by(username=unfollowed_username).first()
            if unfollowed_profile:
                # Desativa relacionamento
                relationship = FollowRelationship.query.filter_by(
                    follower_id=profile.id,
                    following_id=unfollowed_profile.id,
                    is_active=True
                ).first()
                
                if relationship:
                    relationship.is_active = False
                    
                    # Cria evento
                    event = FollowEvent(
                        follower_id=profile.id,
                        following_id=unfollowed_profile.id,
                        event_type='unfollow'
                    )
                    
                    db.session.add(event)
                    db.session.commit()
                    
                    events.append({
                        'type': 'unfollow',
                        'follower': username,
                        'following': unfollowed_username,
                        'timestamp': datetime.utcnow()
                    })
                    
                    logger.info(f"{username} parou de seguir {unfollowed_username}")
        
        return events
    
    def get_top_brazilian_profiles(self, limit: int = 10000) -> List[str]:
        """Obtém lista dos top perfis brasileiros (simulado - seria necessário uma fonte de dados)"""
        # Esta é uma implementação simulada
        # Na prática, você precisaria de uma fonte de dados dos top perfis brasileiros
        # Pode ser uma lista manual, API externa, ou scraping de sites de ranking
        
        brazilian_celebrities = [
            'neymarjr', 'anitta', 'whinderssonnunes', 'luisasonza', 'brunomars',
            'mariliamendonca', 'gusttavolima', 'larissaemanoela', 'kevinho',
            'maisa', 'jottape', 'loreimprota', 'feliperet', 'tirullipa',
            'carlinhosmaia', 'gkay', 'viihrocha', 'juliette', 'pocah',
            'rafaella', 'brunogagliasso', 'giovannalancellotti', 'thaispacheco'
        ]
        
        # Retorna uma lista limitada para teste
        return brazilian_celebrities[:min(limit, len(brazilian_celebrities))]
    
    def initialize_top_profiles(self, limit: int = 100):
        """Inicializa o banco de dados com os top perfis brasileiros"""
        top_profiles = self.get_top_brazilian_profiles(limit)
        
        logger.info(f"Inicializando {len(top_profiles)} perfis no banco de dados")
        
        for username in top_profiles:
            try:
                self.update_profile_in_db(username)
                time.sleep(random.uniform(2, 5))  # Delay entre requests
            except Exception as e:
                logger.error(f"Erro ao inicializar perfil {username}: {e}")
                continue
        
        logger.info("Inicialização de perfis concluída")