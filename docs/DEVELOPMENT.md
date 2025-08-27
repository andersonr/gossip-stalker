# Guia de Desenvolvimento - Gossip Stalker

## Visão Geral

Este guia fornece informações detalhadas para desenvolvedores que desejam contribuir ou modificar o Gossip Stalker.

## Arquitetura do Sistema

### Estrutura Geral

```
gossip-stalker/
├── app/                    # Aplicação principal
│   ├── api/               # Endpoints da API REST
│   ├── core/              # Funcionalidades principais
│   ├── models/            # Modelos do banco de dados
│   ├── services/          # Lógica de negócio
│   ├── tasks/             # Tarefas Celery
│   ├── utils/             # Utilitários e helpers
│   ├── web/               # Interface web
│   └── notifications/     # Sistema de notificações
├── config/                # Configurações
├── docs/                  # Documentação
├── scripts/               # Scripts utilitários
├── tests/                 # Testes automatizados
├── frontend/              # Interface React (opcional)
└── monitoring/            # Configurações de monitoramento
```

### Componentes Principais

1. **Flask Application**: API REST e interface web
2. **Celery Workers**: Processamento assíncrono
3. **PostgreSQL**: Banco de dados principal
4. **Redis**: Cache e broker de mensagens
5. **React Frontend**: Interface moderna (opcional)

### Fluxo de Dados

```mermaid
graph TD
    A[Instagram API] --> B[Data Collector]
    B --> C[Data Processor]
    C --> D[PostgreSQL]
    D --> E[API Endpoints]
    E --> F[Web Interface]
    E --> G[External Clients]
    
    H[Celery Scheduler] --> I[Background Tasks]
    I --> B
    I --> J[Report Generator]
    I --> K[Notification System]
    
    L[Redis] --> M[Cache]
    L --> N[Session Storage]
    L --> O[Task Queue]
```

## Configuração do Ambiente de Desenvolvimento

### 1. Pré-requisitos

```bash
# Python 3.9+
python --version

# Node.js 16+ (para frontend)
node --version
npm --version

# PostgreSQL
psql --version

# Redis
redis-server --version

# Git
git --version
```

### 2. Configuração Inicial

```bash
# Clonar repositório
git clone https://github.com/seu-usuario/gossip-stalker.git
cd gossip-stalker

# Criar ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/macOS
# ou
venv\Scripts\activate  # Windows

# Instalar dependências de desenvolvimento
pip install -r requirements-dev.txt

# Instalar hooks do pre-commit
pre-commit install

# Configurar variáveis de ambiente
cp .env.example .env.dev
```

### 3. Configuração do Banco de Dados

```bash
# Criar banco de desenvolvimento
createdb gossip_stalker_dev

# Executar migrações
export FLASK_ENV=development
flask db upgrade

# Carregar dados de teste
python scripts/load_test_data.py
```

### 4. Executar em Modo de Desenvolvimento

```bash
# Terminal 1 - Aplicação Flask
export FLASK_ENV=development
export FLASK_DEBUG=1
flask run --port=5000

# Terminal 2 - Worker Celery
celery -A app.celery worker --loglevel=debug

# Terminal 3 - Scheduler Celery
celery -A app.celery beat --loglevel=debug

# Terminal 4 - Frontend (se usando React)
cd frontend
npm start
```

## Padrões de Código

### Estrutura de Arquivos

```python
# app/services/exemplo_service.py
"""
Serviço de exemplo seguindo padrões do projeto.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime

from app.models import Profile
from app.utils.exceptions import ValidationError
from app.utils.validators import DataValidator
from app.utils.helpers import DateTimeHelper


class ExemploService:
    """
    Serviço responsável por [descrição da funcionalidade].
    
    Este serviço implementa a lógica de negócio para [explicar o que faz].
    """
    
    def __init__(self):
        self.validator = DataValidator()
        
    def processar_dados(self, dados: Dict[str, Any]) -> Dict[str, Any]:
        """
        Processa dados de entrada e retorna resultado.
        
        Args:
            dados: Dicionário com dados de entrada
            
        Returns:
            Dicionário com dados processados
            
        Raises:
            ValidationError: Se dados são inválidos
        """
        # Validar entrada
        if not self.validator.validate_dict(dados, required_fields=['id']):
            raise ValidationError("Dados inválidos")
            
        # Processar
        resultado = self._processar_interno(dados)
        
        # Retornar
        return {
            'resultado': resultado,
            'processado_em': DateTimeHelper.get_current_datetime_iso()
        }
        
    def _processar_interno(self, dados: Dict[str, Any]) -> Any:
        """Método interno para processamento."""
        # Implementação interna
        pass
```

### Convenções de Nomenclatura

- **Classes**: PascalCase (`ProfileService`, `DataCollector`)
- **Funções/Métodos**: snake_case (`get_profile_data`, `process_events`)
- **Variáveis**: snake_case (`user_id`, `profile_data`)
- **Constantes**: UPPER_SNAKE_CASE (`MAX_RETRIES`, `DEFAULT_TIMEOUT`)
- **Arquivos**: snake_case (`profile_service.py`, `data_collector.py`)

### Documentação de Código

```python
def collect_profile_data(profile_id: int, include_followers: bool = False) -> Dict[str, Any]:
    """
    Coleta dados de um perfil do Instagram.
    
    Esta função faz a coleta completa dos dados de um perfil,
    incluindo informações básicas e opcionalmente a lista de seguidores.
    
    Args:
        profile_id: ID único do perfil no sistema
        include_followers: Se deve incluir lista de seguidores
        
    Returns:
        Dicionário contendo:
        - profile: Dados básicos do perfil
        - followers: Lista de seguidores (se solicitado)
        - collected_at: Timestamp da coleta
        
    Raises:
        ProfileNotFoundError: Se perfil não existe
        InstagramAPIError: Se erro na API do Instagram
        RateLimitError: Se limite de requisições excedido
        
    Example:
        >>> data = collect_profile_data(123, include_followers=True)
        >>> print(data['profile']['username'])
        'exemplo_usuario'
    """
    pass
```

### Tratamento de Erros

```python
from app.utils.exceptions import (
    ProfileNotFoundError,
    InstagramAPIError,
    ValidationError
)
from app.utils.helpers import StringHelper
import logging

logger = logging.getLogger(__name__)

def exemplo_com_tratamento_erro():
    try:
        # Código que pode falhar
        resultado = operacao_perigosa()
        
    except ProfileNotFoundError as e:
        logger.warning(f"Perfil não encontrado: {e}")
        return {'error': 'Perfil não encontrado', 'code': 'PROFILE_NOT_FOUND'}
        
    except InstagramAPIError as e:
        logger.error(f"Erro na API do Instagram: {e}")
        # Tentar novamente ou usar cache
        return {'error': 'Erro temporário', 'code': 'API_ERROR'}
        
    except ValidationError as e:
        logger.warning(f"Dados inválidos: {e}")
        return {'error': str(e), 'code': 'VALIDATION_ERROR'}
        
    except Exception as e:
        logger.exception("Erro inesperado")
        return {'error': 'Erro interno', 'code': 'INTERNAL_ERROR'}
        
    return {'success': True, 'data': resultado}
```

## Desenvolvimento de APIs

### Estrutura de Endpoints

```python
# app/api/profiles.py

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.services.profile_service import ProfileService
from app.utils.validators import DataValidator
from app.utils.decorators import validate_json, rate_limit
from app.utils.pagination import paginate_query

profiles_bp = Blueprint('profiles', __name__, url_prefix='/api/profiles')
profile_service = ProfileService()
validator = DataValidator()


@profiles_bp.route('', methods=['GET'])
@jwt_required()
@rate_limit(requests=100, window=60)  # 100 req/min
def list_profiles():
    """
    Lista perfis com paginação e filtros.
    
    Query Parameters:
        page (int): Página (padrão: 1)
        per_page (int): Itens por página (padrão: 20)
        search (str): Busca por username ou nome
        verified (bool): Filtrar por perfis verificados
        
    Returns:
        JSON com lista de perfis e informações de paginação
    """
    try:
        # Validar parâmetros
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        search = request.args.get('search', '')
        verified = request.args.get('verified', type=bool)
        
        # Buscar perfis
        profiles = profile_service.list_profiles(
            page=page,
            per_page=per_page,
            search=search,
            verified=verified
        )
        
        return jsonify({
            'profiles': [p.to_dict() for p in profiles.items],
            'pagination': {
                'page': profiles.page,
                'per_page': profiles.per_page,
                'total': profiles.total,
                'pages': profiles.pages,
                'has_prev': profiles.has_prev,
                'has_next': profiles.has_next
            }
        })
        
    except Exception as e:
        logger.exception("Erro ao listar perfis")
        return jsonify({'error': 'Erro interno'}), 500


@profiles_bp.route('/<int:profile_id>', methods=['GET'])
@jwt_required()
@rate_limit(requests=200, window=60)
def get_profile(profile_id: int):
    """
    Obtém detalhes de um perfil específico.
    
    Args:
        profile_id: ID do perfil
        
    Returns:
        JSON com dados completos do perfil
    """
    try:
        profile = profile_service.get_profile_by_id(profile_id)
        if not profile:
            return jsonify({'error': 'Perfil não encontrado'}), 404
            
        return jsonify(profile.to_dict(include_stats=True))
        
    except Exception as e:
        logger.exception(f"Erro ao buscar perfil {profile_id}")
        return jsonify({'error': 'Erro interno'}), 500


@profiles_bp.route('', methods=['POST'])
@jwt_required()
@validate_json(['username'])
@rate_limit(requests=10, window=60)
def create_profile():
    """
    Cria um novo perfil para monitoramento.
    
    Request Body:
        {
            "username": "string",
            "category": "string" (opcional)
        }
        
    Returns:
        JSON com dados do perfil criado
    """
    try:
        data = request.get_json()
        
        # Validar dados
        if not validator.validate_instagram_username(data['username']):
            return jsonify({'error': 'Username inválido'}), 400
            
        # Criar perfil
        profile = profile_service.create_profile(
            username=data['username'],
            category=data.get('category')
        )
        
        return jsonify(profile.to_dict()), 201
        
    except Exception as e:
        logger.exception("Erro ao criar perfil")
        return jsonify({'error': 'Erro interno'}), 500
```

### Decoradores Úteis

```python
# app/utils/decorators.py

from functools import wraps
from flask import request, jsonify
from app.utils.validators import DataValidator

def validate_json(required_fields=None):
    """
    Valida se request contém JSON válido com campos obrigatórios.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not request.is_json:
                return jsonify({'error': 'Content-Type deve ser application/json'}), 400
                
            data = request.get_json()
            if not data:
                return jsonify({'error': 'JSON inválido'}), 400
                
            if required_fields:
                missing = [field for field in required_fields if field not in data]
                if missing:
                    return jsonify({
                        'error': 'Campos obrigatórios ausentes',
                        'missing_fields': missing
                    }), 400
                    
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def rate_limit(requests=100, window=60):
    """
    Implementa rate limiting por usuário.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Implementar lógica de rate limiting
            # usando Redis para armazenar contadores
            return f(*args, **kwargs)
        return decorated_function
    return decorator
```

## Desenvolvimento de Tarefas Celery

### Estrutura de Tarefas

```python
# app/tasks/data_collection.py

from celery import current_task
from app.celery import celery
from app.services.instagram_service import InstagramService
from app.services.profile_service import ProfileService
from app.utils.exceptions import InstagramAPIError
import logging

logger = logging.getLogger(__name__)


@celery.task(bind=True, max_retries=3, default_retry_delay=300)
def collect_profile_data(self, profile_id: int):
    """
    Coleta dados de um perfil específico.
    
    Args:
        profile_id: ID do perfil no banco de dados
        
    Returns:
        Dict com resultado da coleta
    """
    try:
        logger.info(f"Iniciando coleta para perfil {profile_id}")
        
        # Atualizar progresso
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 0, 'total': 100, 'status': 'Iniciando coleta'}
        )
        
        # Serviços
        instagram_service = InstagramService()
        profile_service = ProfileService()
        
        # Buscar perfil
        profile = profile_service.get_profile_by_id(profile_id)
        if not profile:
            raise ValueError(f"Perfil {profile_id} não encontrado")
            
        # Coletar dados básicos
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 25, 'total': 100, 'status': 'Coletando dados básicos'}
        )
        
        basic_data = instagram_service.get_profile_info(profile.username)
        
        # Coletar seguidores
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 50, 'total': 100, 'status': 'Coletando seguidores'}
        )
        
        followers = instagram_service.get_followers(profile.username)
        
        # Salvar dados
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 75, 'total': 100, 'status': 'Salvando dados'}
        )
        
        result = profile_service.update_profile_data(
            profile_id=profile_id,
            basic_data=basic_data,
            followers=followers
        )
        
        # Concluído
        current_task.update_state(
            state='SUCCESS',
            meta={'current': 100, 'total': 100, 'status': 'Concluído'}
        )
        
        logger.info(f"Coleta concluída para perfil {profile_id}")
        return result
        
    except InstagramAPIError as e:
        logger.warning(f"Erro da API Instagram para perfil {profile_id}: {e}")
        
        # Retry com backoff exponencial
        countdown = 2 ** self.request.retries * 60  # 1min, 2min, 4min
        raise self.retry(exc=e, countdown=countdown)
        
    except Exception as e:
        logger.exception(f"Erro inesperado na coleta do perfil {profile_id}")
        
        # Retry apenas se não for erro crítico
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e)
        else:
            # Falha definitiva
            current_task.update_state(
                state='FAILURE',
                meta={'error': str(e), 'profile_id': profile_id}
            )
            raise


@celery.task
def collect_all_profiles():
    """
    Agenda coleta para todos os perfis ativos.
    """
    try:
        profile_service = ProfileService()
        active_profiles = profile_service.get_active_profiles()
        
        logger.info(f"Agendando coleta para {len(active_profiles)} perfis")
        
        # Agendar tarefas individuais
        for profile in active_profiles:
            collect_profile_data.delay(profile.id)
            
        return {
            'scheduled': len(active_profiles),
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.exception("Erro ao agendar coleta de perfis")
        raise


@celery.task(bind=True)
def generate_daily_report(self, date_str: str = None):
    """
    Gera relatório diário.
    
    Args:
        date_str: Data no formato YYYY-MM-DD (padrão: ontem)
    """
    try:
        from app.services.report_service import ReportService
        from datetime import datetime, timedelta
        
        # Data padrão: ontem
        if not date_str:
            date_str = (datetime.utcnow() - timedelta(days=1)).strftime('%Y-%m-%d')
            
        logger.info(f"Gerando relatório diário para {date_str}")
        
        report_service = ReportService()
        report = report_service.generate_daily_report(date_str)
        
        # Enviar notificações
        from app.notifications import NotificationManager
        notification_manager = NotificationManager()
        notification_manager.send_daily_report(report)
        
        logger.info(f"Relatório diário gerado para {date_str}")
        return {'report_id': report.id, 'date': date_str}
        
    except Exception as e:
        logger.exception(f"Erro ao gerar relatório diário para {date_str}")
        raise
```

### Agendamento de Tarefas

```python
# app/celery.py

from celery.schedules import crontab

# Configuração de tarefas periódicas
celery.conf.beat_schedule = {
    # Coleta diária às 6h
    'collect-all-profiles': {
        'task': 'app.tasks.data_collection.collect_all_profiles',
        'schedule': crontab(hour=6, minute=0),
    },
    
    # Relatório diário às 8h
    'generate-daily-report': {
        'task': 'app.tasks.reports.generate_daily_report',
        'schedule': crontab(hour=8, minute=0),
    },
    
    # Limpeza de dados antigos (semanal)
    'cleanup-old-data': {
        'task': 'app.tasks.maintenance.cleanup_old_data',
        'schedule': crontab(hour=2, minute=0, day_of_week=0),  # Domingo 2h
    },
    
    # Verificação de saúde do sistema (a cada 5 min)
    'health-check': {
        'task': 'app.tasks.monitoring.health_check',
        'schedule': crontab(minute='*/5'),
    },
}
```

## Testes

### Estrutura de Testes

```python
# tests/test_profile_service.py

import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from app.services.profile_service import ProfileService
from app.models import Profile
from app.utils.exceptions import ProfileNotFoundError


class TestProfileService:
    """
    Testes para o ProfileService.
    """
    
    def setup_method(self):
        """Configuração executada antes de cada teste."""
        self.service = ProfileService()
        
    @pytest.fixture
    def sample_profile(self):
        """Fixture com perfil de exemplo."""
        return Profile(
            id=1,
            username='exemplo',
            full_name='Exemplo da Silva',
            followers_count=1000,
            following_count=500,
            is_verified=True
        )
        
    def test_get_profile_by_id_success(self, sample_profile):
        """Testa busca de perfil por ID com sucesso."""
        with patch.object(Profile, 'query') as mock_query:
            mock_query.get.return_value = sample_profile
            
            result = self.service.get_profile_by_id(1)
            
            assert result == sample_profile
            mock_query.get.assert_called_once_with(1)
            
    def test_get_profile_by_id_not_found(self):
        """Testa busca de perfil inexistente."""
        with patch.object(Profile, 'query') as mock_query:
            mock_query.get.return_value = None
            
            with pytest.raises(ProfileNotFoundError):
                self.service.get_profile_by_id(999)
                
    def test_create_profile_success(self):
        """Testa criação de perfil com sucesso."""
        with patch('app.services.profile_service.db') as mock_db:
            result = self.service.create_profile(
                username='novo_usuario',
                category='celebrity'
            )
            
            assert result.username == 'novo_usuario'
            assert result.category == 'celebrity'
            mock_db.session.add.assert_called_once()
            mock_db.session.commit.assert_called_once()
            
    @patch('app.services.profile_service.InstagramService')
    def test_update_profile_data(self, mock_instagram_service, sample_profile):
        """Testa atualização de dados do perfil."""
        # Mock do serviço Instagram
        mock_instagram = mock_instagram_service.return_value
        mock_instagram.get_profile_info.return_value = {
            'followers_count': 1500,
            'following_count': 600,
            'biography': 'Nova bio'
        }
        
        with patch.object(self.service, 'get_profile_by_id', return_value=sample_profile):
            with patch('app.services.profile_service.db') as mock_db:
                result = self.service.update_profile_data(1)
                
                assert sample_profile.followers_count == 1500
                assert sample_profile.following_count == 600
                assert sample_profile.biography == 'Nova bio'
                mock_db.session.commit.assert_called_once()


# tests/test_api_profiles.py

import json
from unittest.mock import patch

def test_list_profiles_success(client, auth_headers):
    """Testa listagem de perfis com sucesso."""
    with patch('app.api.profiles.profile_service') as mock_service:
        # Mock da resposta do serviço
        mock_profiles = Mock()
        mock_profiles.items = [Mock(to_dict=lambda: {'id': 1, 'username': 'test'})]
        mock_profiles.page = 1
        mock_profiles.per_page = 20
        mock_profiles.total = 1
        mock_profiles.pages = 1
        mock_profiles.has_prev = False
        mock_profiles.has_next = False
        
        mock_service.list_profiles.return_value = mock_profiles
        
        response = client.get('/api/profiles', headers=auth_headers)
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'profiles' in data
        assert 'pagination' in data
        assert len(data['profiles']) == 1
        
def test_get_profile_not_found(client, auth_headers):
    """Testa busca de perfil inexistente."""
    with patch('app.api.profiles.profile_service') as mock_service:
        mock_service.get_profile_by_id.return_value = None
        
        response = client.get('/api/profiles/999', headers=auth_headers)
        
        assert response.status_code == 404
        data = json.loads(response.data)
        assert 'error' in data
```

### Configuração de Testes

```python
# tests/conftest.py

import pytest
from app import create_app, db
from app.models import User, Profile
from flask_jwt_extended import create_access_token


@pytest.fixture
def app():
    """Cria aplicação para testes."""
    app = create_app('testing')
    
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()
        
@pytest.fixture
def client(app):
    """Cliente de teste."""
    return app.test_client()
    
@pytest.fixture
def auth_headers(app):
    """Headers de autenticação para testes."""
    with app.app_context():
        # Criar usuário de teste
        user = User(username='test', email='test@example.com')
        user.set_password('password')
        db.session.add(user)
        db.session.commit()
        
        # Gerar token
        token = create_access_token(identity=user.id)
        
        return {'Authorization': f'Bearer {token}'}
        
@pytest.fixture
def sample_profiles(app):
    """Perfis de exemplo para testes."""
    with app.app_context():
        profiles = [
            Profile(username='profile1', followers_count=1000),
            Profile(username='profile2', followers_count=2000),
            Profile(username='profile3', followers_count=3000),
        ]
        
        for profile in profiles:
            db.session.add(profile)
        db.session.commit()
        
        return profiles
```

### Executar Testes

```bash
# Executar todos os testes
pytest

# Executar com cobertura
pytest --cov=app --cov-report=html

# Executar testes específicos
pytest tests/test_profile_service.py

# Executar com verbose
pytest -v

# Executar testes em paralelo
pytest -n auto
```

## Frontend (React)

### Estrutura do Frontend

```
frontend/
├── public/
├── src/
│   ├── components/        # Componentes reutilizáveis
│   ├── pages/            # Páginas da aplicação
│   ├── services/         # Serviços para API
│   ├── hooks/            # Custom hooks
│   ├── utils/            # Utilitários
│   ├── styles/           # Estilos globais
│   └── types/            # Tipos TypeScript
├── package.json
└── tsconfig.json
```

### Exemplo de Componente

```tsx
// src/components/ProfileCard.tsx

import React from 'react';
import { Profile } from '../types/Profile';
import { formatNumber } from '../utils/formatters';

interface ProfileCardProps {
  profile: Profile;
  onClick?: (profile: Profile) => void;
}

export const ProfileCard: React.FC<ProfileCardProps> = ({ profile, onClick }) => {
  const handleClick = () => {
    if (onClick) {
      onClick(profile);
    }
  };

  return (
    <div 
      className="profile-card"
      onClick={handleClick}
      role={onClick ? "button" : undefined}
      tabIndex={onClick ? 0 : undefined}
    >
      <div className="profile-card__header">
        <img 
          src={profile.profile_pic_url} 
          alt={`${profile.username} profile`}
          className="profile-card__avatar"
        />
        <div className="profile-card__info">
          <h3 className="profile-card__username">
            {profile.username}
            {profile.is_verified && (
              <span className="profile-card__verified">✓</span>
            )}
          </h3>
          <p className="profile-card__name">{profile.full_name}</p>
        </div>
      </div>
      
      <div className="profile-card__stats">
        <div className="profile-card__stat">
          <span className="profile-card__stat-value">
            {formatNumber(profile.followers_count)}
          </span>
          <span className="profile-card__stat-label">Seguidores</span>
        </div>
        <div className="profile-card__stat">
          <span className="profile-card__stat-value">
            {formatNumber(profile.following_count)}
          </span>
          <span className="profile-card__stat-label">Seguindo</span>
        </div>
      </div>
      
      {profile.biography && (
        <p className="profile-card__bio">{profile.biography}</p>
      )}
    </div>
  );
};
```

### Serviço de API

```typescript
// src/services/api.ts

import axios, { AxiosInstance, AxiosResponse } from 'axios';
import { Profile, Event, Report } from '../types';

class ApiService {
  private api: AxiosInstance;

  constructor() {
    this.api = axios.create({
      baseURL: process.env.REACT_APP_API_URL || 'http://localhost:5000/api',
      timeout: 10000,
    });

    // Interceptor para adicionar token
    this.api.interceptors.request.use((config) => {
      const token = localStorage.getItem('access_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    });

    // Interceptor para tratar erros
    this.api.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response?.status === 401) {
          localStorage.removeItem('access_token');
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    );
  }

  // Autenticação
  async login(username: string, password: string): Promise<string> {
    const response = await this.api.post('/auth/login', { username, password });
    const { access_token } = response.data;
    localStorage.setItem('access_token', access_token);
    return access_token;
  }

  async logout(): Promise<void> {
    await this.api.post('/auth/logout');
    localStorage.removeItem('access_token');
  }

  // Perfis
  async getProfiles(params?: {
    page?: number;
    per_page?: number;
    search?: string;
    verified?: boolean;
  }): Promise<{ profiles: Profile[]; pagination: any }> {
    const response = await this.api.get('/profiles', { params });
    return response.data;
  }

  async getProfile(id: number): Promise<Profile> {
    const response = await this.api.get(`/profiles/${id}`);
    return response.data;
  }

  async createProfile(data: { username: string; category?: string }): Promise<Profile> {
    const response = await this.api.post('/profiles', data);
    return response.data;
  }

  // Eventos
  async getEvents(params?: {
    page?: number;
    per_page?: number;
    event_type?: string;
    start_date?: string;
    end_date?: string;
  }): Promise<{ events: Event[]; pagination: any }> {
    const response = await this.api.get('/events', { params });
    return response.data;
  }

  // Relatórios
  async getDailyReport(date?: string): Promise<Report> {
    const params = date ? { date } : {};
    const response = await this.api.get('/reports/daily', { params });
    return response.data;
  }

  // Estatísticas
  async getOverviewStats(): Promise<any> {
    const response = await this.api.get('/stats/overview');
    return response.data;
  }
}

export const apiService = new ApiService();
```

## Debugging

### Configuração de Debug

```python
# config/development.py

DEBUG = True
TESTING = False

# Logging detalhado
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'detailed': {
            'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'level': 'DEBUG',
            'formatter': 'detailed',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': 'logs/debug.log',
            'level': 'DEBUG',
            'formatter': 'detailed',
        },
    },
    'loggers': {
        'app': {
            'level': 'DEBUG',
            'handlers': ['console', 'file'],
        },
        'sqlalchemy.engine': {
            'level': 'INFO',  # Para ver queries SQL
            'handlers': ['console'],
        },
    },
}

# Flask Debug Toolbar
DEBUG_TB_ENABLED = True
DEBUG_TB_INTERCEPT_REDIRECTS = False
```

### Debugging com VSCode

```json
// .vscode/launch.json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Flask App",
            "type": "python",
            "request": "launch",
            "program": "${workspaceFolder}/app.py",
            "env": {
                "FLASK_ENV": "development",
                "FLASK_DEBUG": "1"
            },
            "args": ["run", "--host=0.0.0.0", "--port=5000"],
            "jinja": true,
            "console": "integratedTerminal"
        },
        {
            "name": "Celery Worker",
            "type": "python",
            "request": "launch",
            "module": "celery",
            "args": ["-A", "app.celery", "worker", "--loglevel=debug"],
            "console": "integratedTerminal"
        },
        {
            "name": "Python: Current File",
            "type": "python",
            "request": "launch",
            "program": "${file}",
            "console": "integratedTerminal"
        }
    ]
}
```

### Ferramentas de Debug

```python
# Debugging com pdb
import pdb; pdb.set_trace()

# Debugging com ipdb (mais avançado)
import ipdb; ipdb.set_trace()

# Logging para debug
import logging
logger = logging.getLogger(__name__)

def debug_function():
    logger.debug("Iniciando função")
    logger.debug(f"Variável x = {x}")
    logger.debug("Função concluída")
```

## Performance

### Profiling

```python
# app/utils/profiling.py

import cProfile
import pstats
from functools import wraps
import time

def profile_function(func):
    """Decorator para fazer profiling de funções."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        pr = cProfile.Profile()
        pr.enable()
        
        result = func(*args, **kwargs)
        
        pr.disable()
        stats = pstats.Stats(pr)
        stats.sort_stats('cumulative')
        stats.print_stats(10)  # Top 10 funções
        
        return result
    return wrapper

def time_function(func):
    """Decorator para medir tempo de execução."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        
        logger.info(f"{func.__name__} executou em {end_time - start_time:.4f}s")
        return result
    return wrapper

# Uso
@profile_function
@time_function
def funcao_lenta():
    # Código que pode ser lento
    pass
```

### Otimização de Queries

```python
# Evitar N+1 queries
profiles = Profile.query.options(
    joinedload(Profile.followers),
    joinedload(Profile.events)
).all()

# Usar select_related para relacionamentos
profiles = Profile.query.join(Profile.category).all()

# Paginação eficiente
profiles = Profile.query.paginate(
    page=page,
    per_page=per_page,
    error_out=False
)

# Índices no banco
# Adicionar em migrations
op.create_index('idx_profiles_username', 'profiles', ['username'])
op.create_index('idx_events_detected_at', 'events', ['detected_at'])
```

## Contribuição

### Fluxo de Contribuição

1. **Fork** do repositório
2. **Clone** do seu fork
3. **Branch** para feature: `git checkout -b feature/nova-funcionalidade`
4. **Commit** das mudanças: `git commit -m 'Adiciona nova funcionalidade'`
5. **Push** para branch: `git push origin feature/nova-funcionalidade`
6. **Pull Request** para o repositório principal

### Padrões de Commit

```bash
# Tipos de commit
feat: nova funcionalidade
fix: correção de bug
docs: documentação
style: formatação, ponto e vírgula, etc
refactor: refatoração de código
test: adição de testes
chore: tarefas de build, configuração, etc

# Exemplos
git commit -m "feat: adiciona endpoint para busca de perfis"
git commit -m "fix: corrige erro na coleta de seguidores"
git commit -m "docs: atualiza documentação da API"
```

### Code Review

- **Funcionalidade**: O código faz o que deveria fazer?
- **Legibilidade**: O código é fácil de entender?
- **Performance**: Há problemas de performance?
- **Testes**: Há testes adequados?
- **Documentação**: Está bem documentado?
- **Segurança**: Há vulnerabilidades?

---

**Última atualização**: Janeiro 2024  
**Versão**: 1.0.0