# Guia de Instalação - Gossip Stalker

## Pré-requisitos

### Requisitos do Sistema

- **Sistema Operacional**: Linux (Ubuntu 20.04+), macOS (10.15+), ou Windows 10+
- **Python**: 3.9 ou superior
- **Node.js**: 16.0 ou superior (para interface web)
- **Memória RAM**: Mínimo 4GB, recomendado 8GB+
- **Espaço em Disco**: Mínimo 20GB livres
- **Conexão com Internet**: Estável para coleta de dados

### Dependências Externas

- **PostgreSQL**: 12.0 ou superior
- **Redis**: 6.0 ou superior
- **Git**: Para clonagem do repositório

## Instalação Rápida (Docker)

### 1. Clonar o Repositório

```bash
git clone https://github.com/seu-usuario/gossip-stalker.git
cd gossip-stalker
```

### 2. Configurar Variáveis de Ambiente

```bash
cp .env.example .env
```

Edite o arquivo `.env` com suas configurações:

```env
# Configurações básicas
FLASK_ENV=production
SECRET_KEY=sua_chave_secreta_muito_forte_aqui

# Banco de dados
DATABASE_URL=postgresql://gossip:senha123@db:5432/gossip_stalker

# Redis
REDIS_URL=redis://redis:6379/0

# Instagram (opcional - para coleta avançada)
INSTAGRAM_USERNAME=seu_usuario
INSTAGRAM_PASSWORD=sua_senha

# Notificações
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=seu_email@gmail.com
SMTP_PASSWORD=sua_senha_app

# Slack (opcional)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
```

### 3. Executar com Docker Compose

```bash
# Construir e iniciar todos os serviços
docker-compose up -d

# Verificar status dos containers
docker-compose ps

# Ver logs
docker-compose logs -f
```

### 4. Inicializar Banco de Dados

```bash
# Executar migrações
docker-compose exec web flask db upgrade

# Criar usuário admin
docker-compose exec web python scripts/create_admin.py
```

### 5. Acessar a Aplicação

- **Interface Web**: http://localhost:5000
- **API**: http://localhost:5000/api
- **Documentação**: http://localhost:5000/docs

## Instalação Manual

### 1. Preparar o Ambiente

#### Ubuntu/Debian

```bash
# Atualizar sistema
sudo apt update && sudo apt upgrade -y

# Instalar dependências
sudo apt install -y python3 python3-pip python3-venv nodejs npm postgresql postgresql-contrib redis-server git

# Instalar Docker (opcional)
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

#### macOS

```bash
# Instalar Homebrew (se não tiver)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Instalar dependências
brew install python@3.9 node postgresql redis git

# Iniciar serviços
brew services start postgresql
brew services start redis
```

#### Windows

1. Instalar [Python 3.9+](https://www.python.org/downloads/)
2. Instalar [Node.js 16+](https://nodejs.org/)
3. Instalar [PostgreSQL](https://www.postgresql.org/download/windows/)
4. Instalar [Redis](https://redis.io/download)
5. Instalar [Git](https://git-scm.com/download/win)

### 2. Configurar PostgreSQL

```bash
# Conectar ao PostgreSQL
sudo -u postgres psql

# Criar banco e usuário
CREATE DATABASE gossip_stalker;
CREATE USER gossip WITH PASSWORD 'senha123';
GRANT ALL PRIVILEGES ON DATABASE gossip_stalker TO gossip;
\q
```

### 3. Clonar e Configurar o Projeto

```bash
# Clonar repositório
git clone https://github.com/seu-usuario/gossip-stalker.git
cd gossip-stalker

# Criar ambiente virtual
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# ou
venv\Scripts\activate  # Windows

# Instalar dependências Python
pip install -r requirements.txt

# Instalar dependências Node.js
npm install
```

### 4. Configurar Variáveis de Ambiente

```bash
# Copiar arquivo de exemplo
cp .env.example .env

# Editar configurações
nano .env  # ou seu editor preferido
```

### 5. Inicializar Banco de Dados

```bash
# Executar migrações
flask db upgrade

# Criar usuário admin
python scripts/create_admin.py

# Carregar dados iniciais (opcional)
python scripts/load_sample_data.py
```

### 6. Construir Interface Web

```bash
# Construir assets
npm run build

# Para desenvolvimento
npm run dev
```

### 7. Iniciar Serviços

#### Terminal 1 - Aplicação Web
```bash
source venv/bin/activate
flask run --host=0.0.0.0 --port=5000
```

#### Terminal 2 - Worker Celery
```bash
source venv/bin/activate
celery -A app.celery worker --loglevel=info
```

#### Terminal 3 - Scheduler Celery
```bash
source venv/bin/activate
celery -A app.celery beat --loglevel=info
```

#### Terminal 4 - Monitor Celery (opcional)
```bash
source venv/bin/activate
celery -A app.celery flower
```

## Configuração Avançada

### Configuração de Produção

#### 1. Nginx (Proxy Reverso)

```nginx
# /etc/nginx/sites-available/gossip-stalker
server {
    listen 80;
    server_name seu-dominio.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    location /static {
        alias /path/to/gossip-stalker/app/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

```bash
# Ativar site
sudo ln -s /etc/nginx/sites-available/gossip-stalker /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

#### 2. SSL com Let's Encrypt

```bash
# Instalar Certbot
sudo apt install certbot python3-certbot-nginx

# Obter certificado
sudo certbot --nginx -d seu-dominio.com

# Renovação automática
sudo crontab -e
# Adicionar: 0 12 * * * /usr/bin/certbot renew --quiet
```

#### 3. Systemd Services

**Aplicação Web** (`/etc/systemd/system/gossip-stalker-web.service`):

```ini
[Unit]
Description=Gossip Stalker Web Application
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=gossip
Group=gossip
WorkingDirectory=/opt/gossip-stalker
Environment=PATH=/opt/gossip-stalker/venv/bin
ExecStart=/opt/gossip-stalker/venv/bin/gunicorn --bind 127.0.0.1:5000 --workers 4 app:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Worker Celery** (`/etc/systemd/system/gossip-stalker-worker.service`):

```ini
[Unit]
Description=Gossip Stalker Celery Worker
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=gossip
Group=gossip
WorkingDirectory=/opt/gossip-stalker
Environment=PATH=/opt/gossip-stalker/venv/bin
ExecStart=/opt/gossip-stalker/venv/bin/celery -A app.celery worker --loglevel=info
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Scheduler Celery** (`/etc/systemd/system/gossip-stalker-beat.service`):

```ini
[Unit]
Description=Gossip Stalker Celery Beat
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=gossip
Group=gossip
WorkingDirectory=/opt/gossip-stalker
Environment=PATH=/opt/gossip-stalker/venv/bin
ExecStart=/opt/gossip-stalker/venv/bin/celery -A app.celery beat --loglevel=info
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Ativar e iniciar serviços
sudo systemctl enable gossip-stalker-web gossip-stalker-worker gossip-stalker-beat
sudo systemctl start gossip-stalker-web gossip-stalker-worker gossip-stalker-beat

# Verificar status
sudo systemctl status gossip-stalker-web
```

### Configuração de Monitoramento

#### 1. Prometheus + Grafana

```yaml
# docker-compose.monitoring.yml
version: '3.8'

services:
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    volumes:
      - grafana_data:/var/lib/grafana
      - ./monitoring/grafana/dashboards:/etc/grafana/provisioning/dashboards
      - ./monitoring/grafana/datasources:/etc/grafana/provisioning/datasources
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin123

volumes:
  prometheus_data:
  grafana_data:
```

#### 2. Logs Centralizados (ELK Stack)

```yaml
# docker-compose.logging.yml
version: '3.8'

services:
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:7.15.0
    environment:
      - discovery.type=single-node
      - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    ports:
      - "9200:9200"
    volumes:
      - elasticsearch_data:/usr/share/elasticsearch/data

  kibana:
    image: docker.elastic.co/kibana/kibana:7.15.0
    ports:
      - "5601:5601"
    environment:
      - ELASTICSEARCH_HOSTS=http://elasticsearch:9200
    depends_on:
      - elasticsearch

  logstash:
    image: docker.elastic.co/logstash/logstash:7.15.0
    volumes:
      - ./monitoring/logstash/pipeline:/usr/share/logstash/pipeline
    ports:
      - "5044:5044"
    depends_on:
      - elasticsearch

volumes:
  elasticsearch_data:
```

### Backup e Recuperação

#### 1. Backup Automático do Banco

```bash
#!/bin/bash
# scripts/backup_database.sh

DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="/opt/backups/gossip-stalker"
DB_NAME="gossip_stalker"
DB_USER="gossip"

# Criar diretório se não existir
mkdir -p $BACKUP_DIR

# Fazer backup
pg_dump -h localhost -U $DB_USER -d $DB_NAME | gzip > $BACKUP_DIR/backup_$DATE.sql.gz

# Manter apenas últimos 30 backups
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +30 -delete

echo "Backup concluído: backup_$DATE.sql.gz"
```

```bash
# Adicionar ao crontab
crontab -e
# Adicionar: 0 2 * * * /opt/gossip-stalker/scripts/backup_database.sh
```

#### 2. Restauração do Banco

```bash
#!/bin/bash
# scripts/restore_database.sh

BACKUP_FILE=$1
DB_NAME="gossip_stalker"
DB_USER="gossip"

if [ -z "$BACKUP_FILE" ]; then
    echo "Uso: $0 <arquivo_backup.sql.gz>"
    exit 1
fi

# Parar aplicação
sudo systemctl stop gossip-stalker-web gossip-stalker-worker gossip-stalker-beat

# Restaurar banco
gunzip -c $BACKUP_FILE | psql -h localhost -U $DB_USER -d $DB_NAME

# Reiniciar aplicação
sudo systemctl start gossip-stalker-web gossip-stalker-worker gossip-stalker-beat

echo "Restauração concluída"
```

## Otimização de Performance

### 1. Configuração do PostgreSQL

```sql
-- postgresql.conf
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1
effective_io_concurrency = 200

-- Índices importantes
CREATE INDEX CONCURRENTLY idx_profiles_username ON profiles(username);
CREATE INDEX CONCURRENTLY idx_profiles_followers ON profiles(followers_count DESC);
CREATE INDEX CONCURRENTLY idx_events_detected_at ON events(detected_at DESC);
CREATE INDEX CONCURRENTLY idx_events_follower_followed ON events(follower_id, followed_id);
```

### 2. Configuração do Redis

```conf
# redis.conf
maxmemory 512mb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000
```

### 3. Configuração do Gunicorn

```python
# gunicorn.conf.py
bind = "127.0.0.1:5000"
workers = 4
worker_class = "gevent"
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 100
preload_app = True
timeout = 30
keepalive = 2
```

## Segurança

### 1. Firewall

```bash
# UFW (Ubuntu)
sudo ufw enable
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 80
sudo ufw allow 443
```

### 2. Fail2Ban

```ini
# /etc/fail2ban/jail.local
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[nginx-http-auth]
enabled = true
filter = nginx-http-auth
logpath = /var/log/nginx/error.log

[nginx-limit-req]
enabled = true
filter = nginx-limit-req
logpath = /var/log/nginx/error.log
```

### 3. Configurações de Segurança

```python
# config/security.py
SECURITY_SETTINGS = {
    'SESSION_COOKIE_SECURE': True,
    'SESSION_COOKIE_HTTPONLY': True,
    'SESSION_COOKIE_SAMESITE': 'Lax',
    'PERMANENT_SESSION_LIFETIME': 3600,
    'WTF_CSRF_ENABLED': True,
    'WTF_CSRF_TIME_LIMIT': 3600,
    'BCRYPT_LOG_ROUNDS': 12,
    'PASSWORD_MIN_LENGTH': 8,
    'LOGIN_ATTEMPTS_LIMIT': 5,
    'LOGIN_ATTEMPTS_TIMEOUT': 300
}
```

## Troubleshooting

### Problemas Comuns

#### 1. Erro de Conexão com Banco

```bash
# Verificar se PostgreSQL está rodando
sudo systemctl status postgresql

# Verificar conectividade
psql -h localhost -U gossip -d gossip_stalker

# Verificar logs
sudo tail -f /var/log/postgresql/postgresql-*.log
```

#### 2. Erro de Conexão com Redis

```bash
# Verificar se Redis está rodando
sudo systemctl status redis

# Testar conexão
redis-cli ping

# Verificar logs
sudo tail -f /var/log/redis/redis-server.log
```

#### 3. Workers Celery não Funcionam

```bash
# Verificar status dos workers
celery -A app.celery inspect active

# Verificar logs
sudo journalctl -u gossip-stalker-worker -f

# Reiniciar workers
sudo systemctl restart gossip-stalker-worker
```

#### 4. Alto Uso de Memória

```bash
# Monitorar uso de memória
htop
free -h

# Verificar processos Python
ps aux | grep python

# Ajustar configurações do Gunicorn
# Reduzir número de workers ou usar worker_class="sync"
```

#### 5. Coleta de Dados Lenta

```bash
# Verificar rate limits do Instagram
# Ajustar configurações em config.yaml:
instagram:
  rate_limit:
    requests_per_hour: 100  # Reduzir se necessário
    delay_between_requests: 5  # Aumentar delay

# Verificar logs de coleta
tail -f logs/data_collection.log
```

### Logs Importantes

```bash
# Logs da aplicação
tail -f logs/app.log

# Logs do Celery
tail -f logs/celery.log

# Logs do sistema
sudo journalctl -u gossip-stalker-web -f

# Logs do Nginx
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

### Comandos Úteis

```bash
# Verificar status de todos os serviços
sudo systemctl status gossip-stalker-*

# Reiniciar todos os serviços
sudo systemctl restart gossip-stalker-*

# Verificar uso de recursos
htop
iotop
netstat -tulpn

# Limpar cache do Redis
redis-cli FLUSHALL

# Verificar tamanho do banco
psql -U gossip -d gossip_stalker -c "\l+"

# Verificar tabelas maiores
psql -U gossip -d gossip_stalker -c "\dt+"
```

## Atualizações

### Processo de Atualização

```bash
#!/bin/bash
# scripts/update.sh

echo "Iniciando atualização..."

# Fazer backup
./scripts/backup_database.sh

# Parar serviços
sudo systemctl stop gossip-stalker-*

# Atualizar código
git pull origin main

# Atualizar dependências
source venv/bin/activate
pip install -r requirements.txt
npm install

# Executar migrações
flask db upgrade

# Construir assets
npm run build

# Reiniciar serviços
sudo systemctl start gossip-stalker-*

# Verificar status
sudo systemctl status gossip-stalker-*

echo "Atualização concluída!"
```

### Rollback

```bash
#!/bin/bash
# scripts/rollback.sh

VERSION=$1

if [ -z "$VERSION" ]; then
    echo "Uso: $0 <versao_git>"
    exit 1
fi

echo "Fazendo rollback para versão $VERSION..."

# Parar serviços
sudo systemctl stop gossip-stalker-*

# Voltar para versão anterior
git checkout $VERSION

# Restaurar dependências
source venv/bin/activate
pip install -r requirements.txt
npm install
npm run build

# Reiniciar serviços
sudo systemctl start gossip-stalker-*

echo "Rollback concluído!"
```

## Suporte

Para problemas de instalação:

1. **Documentação**: Consulte esta documentação primeiro
2. **Issues**: Abra uma issue no GitHub com detalhes do erro
3. **Logs**: Sempre inclua logs relevantes
4. **Ambiente**: Especifique SO, versões do Python, etc.
5. **Discord**: Canal #installation-help

---

**Última atualização**: Janeiro 2024  
**Versão**: 1.0.0