# Gossip Stalker 📊

> Sistema avançado de monitoramento e análise de relacionamentos no Instagram

## 📋 Sobre o Projeto

O **Gossip Stalker** é uma aplicação completa para monitoramento e análise de relacionamentos entre perfis do Instagram. O sistema coleta dados dos top 10.000 perfis brasileiros mais seguidos e monitora diariamente as mudanças nos relacionamentos de seguimento, gerando relatórios detalhados e insights valiosos.

### 🎯 Funcionalidades Principais

- **Coleta Automatizada**: Monitoramento contínuo dos top perfis brasileiros
- **Análise de Relacionamentos**: Detecção de follows/unfollows entre perfis
- **Relatórios Diários**: Geração automática de relatórios com insights
- **Interface Web**: Dashboard interativo para visualização de dados
- **Sistema de Alertas**: Notificações por email, Slack, Discord e Teams
- **API RESTful**: Endpoints para integração com outros sistemas
- **Monitoramento de Sistema**: Alertas de saúde e performance

## 🏗️ Arquitetura

```
gossip-stalker/
├── app/
│   ├── api/                    # API RESTful
│   ├── collectors/              # Coletores de dados
│   ├── database/               # Modelos e conexão DB
│   ├── instagram/              # Integração Instagram
│   ├── monitoring/             # Sistema de monitoramento
│   ├── notifications/          # Sistema de notificações
│   ├── reports/               # Geração de relatórios
│   ├── static/                # Arquivos estáticos (CSS/JS)
│   ├── templates/             # Templates HTML
│   ├── utils/                 # Utilitários e helpers
│   └── web/                   # Interface web
├── config/                    # Configurações
├── docs/                      # Documentação
├── scripts/                   # Scripts utilitários
└── tests/                     # Testes automatizados
```

## 🚀 Instalação e Configuração

### Pré-requisitos

- Python 3.9+
- PostgreSQL 12+
- Redis 6+
- Node.js 16+ (para desenvolvimento frontend)

### 1. Clone o Repositório

```bash
git clone https://github.com/seu-usuario/gossip-stalker.git
cd gossip-stalker
```

### 2. Configuração do Ambiente

```bash
# Criar ambiente virtual
python -m venv venv

# Ativar ambiente virtual
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt
```

### 3. Configuração do Banco de Dados

```bash
# Criar banco PostgreSQL
createdb gossip_stalker

# Executar migrações
alembic upgrade head
```

### 4. Configuração do Redis

```bash
# Instalar e iniciar Redis
# Ubuntu/Debian
sudo apt-get install redis-server
sudo systemctl start redis-server

# Windows (via Chocolatey)
choco install redis-64
```

### 5. Configuração da Aplicação

```bash
# Copiar arquivo de configuração
cp config.yaml.example config.yaml

# Editar configurações
nano config.yaml
```

#### Configurações Principais

```yaml
database:
  host: localhost
  port: 5432
  name: gossip_stalker
  username: seu_usuario
  password: sua_senha

redis:
  host: localhost
  port: 6379
  db: 0

instagram:
  username: seu_instagram_user
  password: sua_senha
  session_file: instagram_session.json

web:
  host: 0.0.0.0
  port: 5000
  debug: false
```

### 6. Variáveis de Ambiente

Crie um arquivo `.env` na raiz do projeto:

```env
# Database
DATABASE_URL=postgresql://usuario:senha@localhost:5432/gossip_stalker

# Redis
REDIS_URL=redis://localhost:6379/0

# Instagram
INSTAGRAM_USERNAME=seu_usuario
INSTAGRAM_PASSWORD=sua_senha

# Email (opcional)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=seu_email@gmail.com
SMTP_PASSWORD=sua_senha_app

# Webhooks (opcional)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...

# Segurança
SECRET_KEY=sua_chave_secreta_muito_forte
JWT_SECRET_KEY=sua_chave_jwt_secreta
```

## 🎮 Uso

### Iniciar os Serviços

```bash
# 1. Iniciar worker Celery
celery -A app.celery worker --loglevel=info

# 2. Iniciar scheduler Celery (em outro terminal)
celery -A app.celery beat --loglevel=info

# 3. Iniciar aplicação web (em outro terminal)
python run.py
```

### Acessar a Interface

- **Web Interface**: http://localhost:5000
- **API Documentation**: http://localhost:5000/api/docs
- **Flower (Celery Monitor)**: http://localhost:5555

### Comandos Úteis

```bash
# Coletar dados manualmente
python -m app.collectors.profile_collector

# Gerar relatório manual
python -m app.reports.daily_report

# Executar testes
pytest tests/

# Verificar qualidade do código
flake8 app/
black app/
```

## 📊 Funcionalidades Detalhadas

### Coleta de Dados

- **Perfis Monitorados**: Top 10.000 perfis brasileiros
- **Frequência**: Coleta diária automatizada
- **Dados Coletados**:
  - Informações básicas do perfil
  - Lista de seguidores
  - Lista de seguindo
  - Métricas de engajamento
  - Posts recentes

### Análise de Relacionamentos

- **Detecção de Mudanças**: Algoritmos para identificar follows/unfollows
- **Análise de Tendências**: Padrões de comportamento
- **Métricas Avançadas**: Taxa de crescimento, engajamento, etc.
- **Correlações**: Relacionamentos entre perfis influentes

### Relatórios

- **Relatório Diário**: Resumo das atividades do dia
- **Relatório Semanal**: Análise de tendências semanais
- **Relatório Mensal**: Insights mensais e comparativos
- **Relatórios Personalizados**: Filtros por período, perfil, etc.

### Sistema de Notificações

- **Email**: Relatórios e alertas por email
- **Slack**: Integração com canais Slack
- **Discord**: Notificações em servidores Discord
- **Microsoft Teams**: Alertas corporativos
- **Webhooks**: Integração personalizada

## 🔧 API

### Endpoints Principais

```http
# Perfis
GET /api/profiles                 # Listar perfis
GET /api/profiles/{id}           # Detalhes do perfil
GET /api/profiles/{id}/followers # Seguidores
GET /api/profiles/{id}/following # Seguindo

# Eventos
GET /api/events                  # Listar eventos
GET /api/events/follows          # Eventos de follow
GET /api/events/unfollows        # Eventos de unfollow

# Relatórios
GET /api/reports/daily           # Relatório diário
GET /api/reports/weekly          # Relatório semanal
GET /api/reports/monthly         # Relatório mensal

# Estatísticas
GET /api/stats/overview          # Visão geral
GET /api/stats/trends            # Tendências
GET /api/stats/top-profiles      # Top perfis

# Sistema
GET /api/health                  # Status do sistema
GET /api/metrics                 # Métricas de performance
```

### Autenticação

```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "admin",
  "password": "senha"
}
```

### Exemplo de Uso

```python
import requests

# Login
response = requests.post('http://localhost:5000/api/auth/login', json={
    'username': 'admin',
    'password': 'senha'
})
token = response.json()['access_token']

# Headers com autenticação
headers = {'Authorization': f'Bearer {token}'}

# Buscar perfis
profiles = requests.get('http://localhost:5000/api/profiles', headers=headers)
print(profiles.json())
```

## 🔒 Segurança

### Medidas Implementadas

- **Autenticação JWT**: Tokens seguros para API
- **Rate Limiting**: Proteção contra abuso
- **Validação de Dados**: Sanitização de inputs
- **Logs de Auditoria**: Rastreamento de ações
- **Criptografia**: Senhas e dados sensíveis
- **CORS**: Configuração adequada para web

### Boas Práticas

- Use HTTPS em produção
- Configure firewall adequadamente
- Mantenha dependências atualizadas
- Monitore logs de segurança
- Faça backups regulares

## 📈 Monitoramento

### Métricas Coletadas

- **Sistema**: CPU, memória, disco
- **Aplicação**: Requests/s, tempo de resposta
- **Banco de Dados**: Conexões, queries lentas
- **Celery**: Tasks executadas, falhas
- **Instagram API**: Rate limits, erros

### Alertas Configurados

- **Críticos**: Sistema fora do ar, DB inacessível
- **Warnings**: Alto uso de recursos, rate limits
- **Info**: Relatórios gerados, coletas concluídas

## 🧪 Testes

```bash
# Executar todos os testes
pytest

# Testes com cobertura
pytest --cov=app

# Testes específicos
pytest tests/test_collectors.py
pytest tests/test_api.py

# Testes de integração
pytest tests/integration/
```

## 🚀 Deploy

### Docker

```bash
# Build da imagem
docker build -t gossip-stalker .

# Executar com docker-compose
docker-compose up -d
```

### Produção

```bash
# Usar Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"

# Com supervisor
sudo supervisorctl start gossip-stalker
```

## 🤝 Contribuição

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

### Padrões de Código

- Use Black para formatação
- Siga PEP 8
- Escreva testes para novas funcionalidades
- Documente APIs e funções complexas
- Use type hints quando possível

## 📝 Changelog

### v1.0.0 (2024-01-XX)

- ✨ Sistema completo de coleta de dados
- ✨ Interface web responsiva
- ✨ API RESTful completa
- ✨ Sistema de notificações multi-canal
- ✨ Monitoramento e alertas
- ✨ Relatórios automatizados

## 📄 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## ⚠️ Disclaimer

Este projeto é apenas para fins educacionais e de pesquisa. Certifique-se de respeitar os termos de uso do Instagram e as leis de privacidade aplicáveis. O uso inadequado desta ferramenta pode resultar em violação dos termos de serviço do Instagram.

## 📞 Suporte

- **Issues**: [GitHub Issues](https://github.com/seu-usuario/gossip-stalker/issues)
- **Documentação**: [Wiki](https://github.com/seu-usuario/gossip-stalker/wiki)
- **Email**: suporte@gossipstalker.com

## 🙏 Agradecimentos

- [Instaloader](https://instaloader.github.io/) - Biblioteca para Instagram
- [Flask](https://flask.palletsprojects.com/) - Framework web
- [Celery](https://docs.celeryproject.org/) - Task queue
- [SQLAlchemy](https://www.sqlalchemy.org/) - ORM
- [Chart.js](https://www.chartjs.org/) - Gráficos interativos

---

**Desenvolvido com ❤️ para a comunidade brasileira de análise de dados sociais**