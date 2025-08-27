# API Documentation - Gossip Stalker

## Visão Geral

A API do Gossip Stalker fornece acesso programático a todos os dados e funcionalidades do sistema. É uma API RESTful que retorna dados em formato JSON e utiliza autenticação JWT.

### Base URL
```
http://localhost:5000/api
```

### Autenticação

Todos os endpoints (exceto login) requerem autenticação via JWT token no header:

```http
Authorization: Bearer <jwt_token>
```

## Endpoints de Autenticação

### POST /auth/login

Realiza login e retorna token JWT.

**Request:**
```json
{
  "username": "admin",
  "password": "senha123"
}
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "username": "admin",
    "role": "admin"
  }
}
```

### POST /auth/refresh

Renova token JWT.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "expires_in": 3600
}
```

### POST /auth/logout

Invalida token JWT.

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "message": "Successfully logged out"
}
```

## Endpoints de Perfis

### GET /profiles

Lista perfis com paginação e filtros.

**Query Parameters:**
- `page` (int): Página (padrão: 1)
- `per_page` (int): Itens por página (padrão: 20, máx: 100)
- `search` (string): Busca por username ou nome
- `verified` (bool): Filtrar por perfis verificados
- `category` (string): Filtrar por categoria
- `min_followers` (int): Mínimo de seguidores
- `max_followers` (int): Máximo de seguidores
- `sort` (string): Ordenação (followers, username, created_at)
- `order` (string): Direção (asc, desc)

**Response:**
```json
{
  "profiles": [
    {
      "id": 1,
      "username": "exemplo",
      "full_name": "Exemplo da Silva",
      "biography": "Biografia do perfil",
      "followers_count": 1000000,
      "following_count": 500,
      "posts_count": 1200,
      "is_verified": true,
      "is_private": false,
      "profile_pic_url": "https://...",
      "external_url": "https://...",
      "category": "celebrity",
      "created_at": "2024-01-01T00:00:00Z",
      "updated_at": "2024-01-15T12:30:00Z",
      "last_scraped_at": "2024-01-15T10:00:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 10000,
    "pages": 500,
    "has_prev": false,
    "has_next": true,
    "prev_num": null,
    "next_num": 2
  }
}
```

### GET /profiles/{id}

Detalhes de um perfil específico.

**Response:**
```json
{
  "id": 1,
  "username": "exemplo",
  "full_name": "Exemplo da Silva",
  "biography": "Biografia do perfil",
  "followers_count": 1000000,
  "following_count": 500,
  "posts_count": 1200,
  "is_verified": true,
  "is_private": false,
  "profile_pic_url": "https://...",
  "external_url": "https://...",
  "category": "celebrity",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-15T12:30:00Z",
  "last_scraped_at": "2024-01-15T10:00:00Z",
  "stats": {
    "followers_growth_7d": 5000,
    "followers_growth_30d": 25000,
    "following_growth_7d": 10,
    "following_growth_30d": 50,
    "engagement_rate": 3.5,
    "avg_likes": 50000,
    "avg_comments": 2500
  }
}
```

### GET /profiles/{id}/followers

Lista seguidores de um perfil.

**Query Parameters:**
- `page` (int): Página (padrão: 1)
- `per_page` (int): Itens por página (padrão: 20)
- `date` (string): Data específica (YYYY-MM-DD)

**Response:**
```json
{
  "followers": [
    {
      "id": 2,
      "username": "seguidor1",
      "full_name": "Nome do Seguidor",
      "profile_pic_url": "https://...",
      "is_verified": false,
      "followed_at": "2024-01-10T15:30:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 1000000,
    "pages": 50000
  }
}
```

### GET /profiles/{id}/following

Lista perfis seguidos por um perfil.

**Query Parameters:**
- `page` (int): Página (padrão: 1)
- `per_page` (int): Itens por página (padrão: 20)
- `date` (string): Data específica (YYYY-MM-DD)

**Response:**
```json
{
  "following": [
    {
      "id": 3,
      "username": "seguindo1",
      "full_name": "Nome do Seguido",
      "profile_pic_url": "https://...",
      "is_verified": true,
      "followed_at": "2024-01-05T10:15:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 500,
    "pages": 25
  }
}
```

### GET /profiles/{id}/events

Eventos relacionados a um perfil (follows/unfollows).

**Query Parameters:**
- `page` (int): Página (padrão: 1)
- `per_page` (int): Itens por página (padrão: 20)
- `event_type` (string): Tipo de evento (follow, unfollow)
- `start_date` (string): Data inicial (YYYY-MM-DD)
- `end_date` (string): Data final (YYYY-MM-DD)

**Response:**
```json
{
  "events": [
    {
      "id": 1,
      "event_type": "follow",
      "follower_id": 2,
      "followed_id": 1,
      "follower": {
        "username": "seguidor1",
        "full_name": "Nome do Seguidor"
      },
      "followed": {
        "username": "exemplo",
        "full_name": "Exemplo da Silva"
      },
      "detected_at": "2024-01-15T10:30:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 5000,
    "pages": 250
  }
}
```

## Endpoints de Eventos

### GET /events

Lista todos os eventos do sistema.

**Query Parameters:**
- `page` (int): Página (padrão: 1)
- `per_page` (int): Itens por página (padrão: 20)
- `event_type` (string): Tipo de evento (follow, unfollow)
- `start_date` (string): Data inicial (YYYY-MM-DD)
- `end_date` (string): Data final (YYYY-MM-DD)
- `follower_id` (int): ID do seguidor
- `followed_id` (int): ID do seguido

**Response:**
```json
{
  "events": [
    {
      "id": 1,
      "event_type": "follow",
      "follower_id": 2,
      "followed_id": 1,
      "follower": {
        "username": "seguidor1",
        "full_name": "Nome do Seguidor",
        "profile_pic_url": "https://..."
      },
      "followed": {
        "username": "exemplo",
        "full_name": "Exemplo da Silva",
        "profile_pic_url": "https://..."
      },
      "detected_at": "2024-01-15T10:30:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 50000,
    "pages": 2500
  }
}
```

### GET /events/follows

Lista apenas eventos de follow.

### GET /events/unfollows

Lista apenas eventos de unfollow.

### GET /events/stats

Estatísticas de eventos.

**Query Parameters:**
- `start_date` (string): Data inicial (YYYY-MM-DD)
- `end_date` (string): Data final (YYYY-MM-DD)
- `group_by` (string): Agrupamento (day, week, month)

**Response:**
```json
{
  "total_events": 50000,
  "total_follows": 30000,
  "total_unfollows": 20000,
  "period": {
    "start_date": "2024-01-01",
    "end_date": "2024-01-15",
    "days": 15
  },
  "daily_stats": [
    {
      "date": "2024-01-15",
      "follows": 2000,
      "unfollows": 1500,
      "net_change": 500
    }
  ],
  "top_followers": [
    {
      "profile_id": 2,
      "username": "ativo1",
      "follow_count": 50
    }
  ],
  "top_followed": [
    {
      "profile_id": 1,
      "username": "popular1",
      "followed_count": 100
    }
  ]
}
```

## Endpoints de Relatórios

### GET /reports/daily

Relatório diário.

**Query Parameters:**
- `date` (string): Data específica (YYYY-MM-DD, padrão: hoje)

**Response:**
```json
{
  "date": "2024-01-15",
  "summary": {
    "total_events": 3500,
    "total_follows": 2000,
    "total_unfollows": 1500,
    "net_change": 500,
    "active_profiles": 1200,
    "new_profiles": 50
  },
  "top_events": [
    {
      "type": "follow",
      "follower": "usuario1",
      "followed": "celebridade1",
      "impact_score": 95
    }
  ],
  "trends": {
    "most_followed": [
      {
        "profile_id": 1,
        "username": "trending1",
        "new_followers": 5000
      }
    ],
    "most_unfollowed": [
      {
        "profile_id": 2,
        "username": "declining1",
        "lost_followers": 2000
      }
    ]
  },
  "generated_at": "2024-01-15T23:59:59Z"
}
```

### GET /reports/weekly

Relatório semanal.

**Query Parameters:**
- `week` (string): Semana específica (YYYY-WW)
- `year` (int): Ano (padrão: ano atual)

### GET /reports/monthly

Relatório mensal.

**Query Parameters:**
- `month` (int): Mês (1-12)
- `year` (int): Ano (padrão: ano atual)

### POST /reports/custom

Gera relatório customizado.

**Request:**
```json
{
  "start_date": "2024-01-01",
  "end_date": "2024-01-15",
  "profiles": [1, 2, 3],
  "event_types": ["follow", "unfollow"],
  "include_stats": true,
  "include_trends": true,
  "format": "json"
}
```

## Endpoints de Estatísticas

### GET /stats/overview

Visão geral das estatísticas.

**Response:**
```json
{
  "total_profiles": 10000,
  "verified_profiles": 2500,
  "total_events": 1000000,
  "events_last_24h": 3500,
  "events_last_7d": 25000,
  "events_last_30d": 100000,
  "avg_events_per_day": 3333,
  "top_categories": [
    {
      "category": "celebrity",
      "count": 3000
    }
  ],
  "system_health": {
    "status": "healthy",
    "last_collection": "2024-01-15T10:00:00Z",
    "next_collection": "2024-01-16T10:00:00Z"
  }
}
```

### GET /stats/trends

Tendências e análises.

**Query Parameters:**
- `period` (string): Período (7d, 30d, 90d)
- `metric` (string): Métrica (followers, engagement, activity)

**Response:**
```json
{
  "period": "30d",
  "trends": {
    "growing_profiles": [
      {
        "profile_id": 1,
        "username": "crescendo1",
        "growth_rate": 15.5,
        "new_followers": 50000
      }
    ],
    "declining_profiles": [
      {
        "profile_id": 2,
        "username": "declinando1",
        "decline_rate": -5.2,
        "lost_followers": 10000
      }
    ],
    "most_active": [
      {
        "profile_id": 3,
        "username": "ativo1",
        "activity_score": 95,
        "events_count": 500
      }
    ]
  },
  "insights": [
    {
      "type": "trend",
      "title": "Crescimento acelerado em celebridades",
      "description": "Perfis de celebridades tiveram crescimento 20% maior que a média",
      "confidence": 0.85
    }
  ]
}
```

### GET /stats/top-profiles

Top perfis por diferentes métricas.

**Query Parameters:**
- `metric` (string): Métrica (followers, growth, engagement, activity)
- `period` (string): Período (7d, 30d, 90d, all)
- `limit` (int): Limite de resultados (padrão: 50)
- `category` (string): Filtrar por categoria

**Response:**
```json
{
  "metric": "followers",
  "period": "all",
  "profiles": [
    {
      "rank": 1,
      "profile_id": 1,
      "username": "maior_perfil",
      "full_name": "Maior Perfil do Brasil",
      "followers_count": 50000000,
      "metric_value": 50000000,
      "change_from_previous": 100000
    }
  ],
  "generated_at": "2024-01-15T12:00:00Z"
}
```

## Endpoints de Sistema

### GET /health

Status de saúde do sistema.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T12:00:00Z",
  "version": "1.0.0",
  "components": {
    "database": {
      "status": "healthy",
      "response_time": 0.05
    },
    "redis": {
      "status": "healthy",
      "response_time": 0.01
    },
    "celery": {
      "status": "healthy",
      "active_workers": 4,
      "pending_tasks": 10
    },
    "instagram_api": {
      "status": "healthy",
      "rate_limit_remaining": 4500,
      "rate_limit_reset": "2024-01-15T13:00:00Z"
    }
  },
  "metrics": {
    "cpu_usage": 45.2,
    "memory_usage": 68.5,
    "disk_usage": 35.8
  }
}
```

### GET /metrics

Métricas detalhadas de performance.

**Response:**
```json
{
  "system": {
    "cpu_usage": 45.2,
    "memory_usage": 68.5,
    "disk_usage": 35.8,
    "load_average": [1.2, 1.5, 1.8],
    "uptime": 86400
  },
  "application": {
    "requests_per_second": 25.5,
    "avg_response_time": 0.15,
    "error_rate": 0.02,
    "active_connections": 150
  },
  "database": {
    "connections": 20,
    "queries_per_second": 100,
    "avg_query_time": 0.05,
    "slow_queries": 2
  },
  "celery": {
    "active_workers": 4,
    "pending_tasks": 10,
    "completed_tasks_24h": 5000,
    "failed_tasks_24h": 25
  }
}
```

### GET /config

Configuração atual do sistema (apenas admin).

**Response:**
```json
{
  "collection": {
    "enabled": true,
    "interval_hours": 24,
    "max_profiles": 10000
  },
  "notifications": {
    "email_enabled": true,
    "slack_enabled": true,
    "discord_enabled": false
  },
  "rate_limits": {
    "api_requests_per_minute": 1000,
    "instagram_requests_per_hour": 200
  }
}
```

## Códigos de Status HTTP

- `200 OK`: Requisição bem-sucedida
- `201 Created`: Recurso criado com sucesso
- `400 Bad Request`: Dados inválidos na requisição
- `401 Unauthorized`: Token de autenticação inválido ou ausente
- `403 Forbidden`: Acesso negado (permissões insuficientes)
- `404 Not Found`: Recurso não encontrado
- `422 Unprocessable Entity`: Dados válidos mas não processáveis
- `429 Too Many Requests`: Rate limit excedido
- `500 Internal Server Error`: Erro interno do servidor
- `503 Service Unavailable`: Serviço temporariamente indisponível

## Tratamento de Erros

Todos os erros retornam um objeto JSON padronizado:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Dados de entrada inválidos",
    "details": {
      "field": "username",
      "issue": "Campo obrigatório"
    },
    "timestamp": "2024-01-15T12:00:00Z",
    "request_id": "req_123456789"
  }
}
```

## Rate Limiting

A API implementa rate limiting para proteger contra abuso:

- **Usuários autenticados**: 1000 requests/minuto
- **Endpoints de relatórios**: 100 requests/minuto
- **Endpoints de estatísticas**: 200 requests/minuto

Headers de rate limit incluídos nas respostas:

```http
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1642248000
```

## Paginação

Todos os endpoints que retornam listas implementam paginação:

**Query Parameters:**
- `page`: Número da página (padrão: 1)
- `per_page`: Itens por página (padrão: 20, máximo: 100)

**Response:**
```json
{
  "data": [...],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 1000,
    "pages": 50,
    "has_prev": false,
    "has_next": true,
    "prev_num": null,
    "next_num": 2
  }
}
```

## Filtros e Ordenação

Muitos endpoints suportam filtros e ordenação:

**Filtros comuns:**
- `search`: Busca textual
- `start_date` / `end_date`: Filtro por período
- `category`: Filtro por categoria
- `verified`: Filtro por verificação

**Ordenação:**
- `sort`: Campo para ordenação
- `order`: Direção (asc, desc)

## Webhooks

A API pode enviar webhooks para notificar sobre eventos importantes:

**Configuração:**
```json
{
  "url": "https://seu-site.com/webhook",
  "events": ["profile.updated", "report.generated"],
  "secret": "sua_chave_secreta"
}
```

**Payload do webhook:**
```json
{
  "event": "profile.updated",
  "data": {
    "profile_id": 1,
    "username": "exemplo",
    "changes": {
      "followers_count": {
        "old": 1000000,
        "new": 1001000
      }
    }
  },
  "timestamp": "2024-01-15T12:00:00Z",
  "signature": "sha256=..."
}
```

## SDKs e Bibliotecas

### Python

```python
from gossip_stalker_client import GossipStalkerAPI

# Inicializar cliente
api = GossipStalkerAPI(
    base_url="http://localhost:5000/api",
    username="admin",
    password="senha"
)

# Buscar perfis
profiles = api.profiles.list(search="exemplo")

# Obter eventos
events = api.events.list(event_type="follow", limit=100)

# Gerar relatório
report = api.reports.daily(date="2024-01-15")
```

### JavaScript

```javascript
import { GossipStalkerAPI } from 'gossip-stalker-js';

// Inicializar cliente
const api = new GossipStalkerAPI({
  baseURL: 'http://localhost:5000/api',
  username: 'admin',
  password: 'senha'
});

// Buscar perfis
const profiles = await api.profiles.list({ search: 'exemplo' });

// Obter eventos
const events = await api.events.list({ eventType: 'follow', limit: 100 });

// Gerar relatório
const report = await api.reports.daily({ date: '2024-01-15' });
```

## Exemplos de Uso

### Monitorar crescimento de um perfil

```python
import requests
from datetime import datetime, timedelta

# Configurar autenticação
headers = {'Authorization': 'Bearer YOUR_TOKEN'}
base_url = 'http://localhost:5000/api'

# Obter dados do perfil
profile_id = 1
response = requests.get(f'{base_url}/profiles/{profile_id}', headers=headers)
profile = response.json()

print(f"Perfil: {profile['username']}")
print(f"Seguidores: {profile['followers_count']:,}")

# Obter eventos dos últimos 7 dias
start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
response = requests.get(
    f'{base_url}/profiles/{profile_id}/events',
    params={'start_date': start_date, 'event_type': 'follow'},
    headers=headers
)
events = response.json()

print(f"Novos seguidores (7 dias): {len(events['events'])}")
```

### Análise de tendências

```python
# Obter top perfis em crescimento
response = requests.get(
    f'{base_url}/stats/top-profiles',
    params={'metric': 'growth', 'period': '30d', 'limit': 10},
    headers=headers
)
top_growing = response.json()

print("Top 10 perfis em crescimento (30 dias):")
for i, profile in enumerate(top_growing['profiles'], 1):
    print(f"{i}. {profile['username']}: +{profile['metric_value']:,} seguidores")
```

### Gerar relatório personalizado

```python
# Criar relatório customizado
report_data = {
    'start_date': '2024-01-01',
    'end_date': '2024-01-15',
    'profiles': [1, 2, 3, 4, 5],  # Top 5 perfis
    'event_types': ['follow', 'unfollow'],
    'include_stats': True,
    'include_trends': True,
    'format': 'json'
}

response = requests.post(
    f'{base_url}/reports/custom',
    json=report_data,
    headers=headers
)
report = response.json()

print(f"Relatório gerado para {len(report_data['profiles'])} perfis")
print(f"Total de eventos: {report['summary']['total_events']}")
```

## Limitações e Considerações

1. **Rate Limits**: Respeite os limites de taxa para evitar bloqueios
2. **Dados em Tempo Real**: Os dados são atualizados diariamente, não em tempo real
3. **Privacidade**: Apenas dados públicos são coletados e disponibilizados
4. **Termos de Uso**: Certifique-se de estar em conformidade com os termos do Instagram
5. **Performance**: Use filtros e paginação para consultas grandes
6. **Cache**: Alguns endpoints implementam cache para melhor performance

## Suporte

Para dúvidas sobre a API:

- **Documentação**: Esta documentação e exemplos
- **Issues**: GitHub Issues para bugs e solicitações
- **Email**: api-support@gossipstalker.com
- **Discord**: Canal #api-support no servidor Discord

---

**Última atualização**: Janeiro 2024  
**Versão da API**: v1.0.0