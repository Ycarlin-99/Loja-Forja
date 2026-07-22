# Loja Forja

E-commerce de suplementos alimentares.

- **Backend**: Django + Django REST Framework + MySQL
- **Frontend**: React + Vite (JavaScript)
- **Pagamento**: combinado manualmente após o pedido (sem gateway de pagamento online)

## Execução rápida (Windows)

Os 3 componentes (MySQL, backend e frontend) precisam estar rodando juntos. O script na raiz sobe tudo de uma vez, cada um em sua janela, e abre a loja no navegador:

```powershell
powershell -ExecutionPolicy Bypass -File .\iniciar-loja.ps1
```

- Loja (cliente): http://localhost:5173
- API: http://localhost:8000/api/
- Painel admin (lojista): http://localhost:8000/admin/

Para parar, feche as três janelas. Passo a passo manual e setup inicial estão nas seções abaixo.

## Estrutura do projeto

```
Loja-Forja/
├── backend/          → API em Django - o "cérebro" (regras, banco, admin)
├── frontend/         → Site em React - o que o cliente vê
├── docs/             → Documentação (diagrama do banco - DER)
├── .claude/          → Config do Claude Code (launch.json dos servidores)
├── README.md         → Este manual
├── iniciar-loja.ps1  → Script que liga MySQL + backend + frontend
└── .gitignore        → O que NÃO vai pro Git (senhas, venv, node_modules)
```

### backend/ (Django)

```
backend/
├── core/             → Configuração central do projeto
│   ├── settings.py   → Configurações (banco, apps, CORS, segurança)
│   ├── urls.py       → Rotas principais (liga /api/ e /admin/)
│   └── wsgi.py/asgi.py → Pontos de entrada do servidor
├── catalog/          → App: produtos, categorias, marcas
├── orders/           → App: clientes, carrinho, pedidos
├── venv/             → Ambiente virtual Python (bibliotecas) - não versionado
├── manage.py         → Comando do Django (runserver, migrate, etc.)
├── requirements.txt  → Lista de bibliotecas do projeto
├── .env              → Senhas e configs - NÃO versionado
└── .env.example      → Modelo do .env (sem senhas) - versionado
```

Cada app (`catalog`, `orders`) segue o mesmo padrão do Django:

| Arquivo | O que é |
|---------|---------|
| `models.py` | As tabelas do banco (cada classe = uma tabela no MySQL) |
| `serializers.py` | Traduz os dados entre o banco (Python) e a API (JSON) |
| `views.py` | A lógica de cada endpoint da API |
| `urls.py` | As rotas daquele app (ex: `/api/products/`) |
| `admin.py` | Como o app aparece no painel admin |
| `migrations/` | Histórico de mudanças no banco (versionamento das tabelas) |
| `filters.py` | (só no catalog) regras de busca/filtro de produtos |

### frontend/ (React + Vite)

```
frontend/
├── src/
│   ├── pages/        → As telas (uma por rota): ProductList, ProductDetail,
│   │                   Cart, Checkout, CheckoutStatus, Login, Register
│   ├── components/   → Peças reutilizáveis (Layout, ProductCard)
│   ├── api/          → Funções que chamam o backend (client, products,
│   │                   cart, orders, auth)
│   ├── context/      → Estado global (AuthContext = quem está logado,
│   │                   CartContext = o que está no carrinho)
│   ├── assets/       → Imagens usadas no código
│   ├── App.jsx       → Define todas as rotas do site
│   ├── main.jsx      → Ponto de partida da aplicação
│   └── *.css         → Estilos
├── public/           → Arquivos servidos direto (favicon, ícones)
├── node_modules/     → Bibliotecas instaladas - não versionado
├── index.html        → Página HTML base
├── package.json      → Bibliotecas + comandos (scripts)
├── vite.config.js    → Configuração do Vite
└── .env              → Endereço da API (VITE_API_URL) - não versionado
```

Fluxo: `main.jsx` → `App.jsx` (rotas) → cada rota abre uma `page/` → que usa `components/` e chama o backend via `api/`.

## Pré-requisitos

- Python 3.12+ (obrigatório — o projeto usa Django 6.0, que exige Python 3.12 ou superior)
- Node.js 20+ (LTS) e npm
- MySQL 8+ (servidor rodando localmente)

## MySQL — iniciar o servidor (Windows)

O MySQL foi instalado via `winget` sem o assistente de configuração (que exige privilégios de administrador), então ele **não roda como serviço do Windows** — precisa ser iniciado manualmente a cada reinício da máquina:

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe" --defaults-file="C:\ProgramData\MySQL\MySQL Server 8.4\my.ini"
```

Deixe essa janela aberta enquanto for usar o banco (ou rode em background). As credenciais locais (usuário `root`, banco `loja_forja` e a senha) já estão configuradas no arquivo `backend/.env` — que **não é versionado**. Use `backend/.env.example` como referência da estrutura.

Se quiser transformar em serviço do Windows (inicia sozinho no boot), abra o PowerShell **como administrador** e rode:
```powershell
& "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe" --install MySQL84 --defaults-file="C:\ProgramData\MySQL\MySQL Server 8.4\my.ini"
Start-Service MySQL84
```

## Backend — setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows (PowerShell: venv\Scripts\Activate.ps1)
pip install -r requirements.txt
```

1. Copie `.env.example` para `.env` e preencha `DB_NAME`, `DB_USER`, `DB_PASSWORD` com as credenciais do seu MySQL.
2. Crie o banco de dados no MySQL:
   ```sql
   CREATE DATABASE loja_forja CHARACTER SET utf8mb4;
   ```
3. Rode as migrations e crie um superusuário:
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py seed_catalog   # popula categorias/marcas/produtos de exemplo
   ```
4. Suba o servidor:
   ```bash
   python manage.py runserver
   ```
   - API: http://localhost:8000/api/
   - Admin: http://localhost:8000/admin/

## Frontend — setup

```bash
cd frontend
npm install
npm run dev
```
- App: http://localhost:5173

## Principais endpoints da API

| Método | Endpoint                              | Descrição                         |
|--------|----------------------------------------|------------------------------------|
| GET    | `/api/products/`                       | Lista produtos (filtros: `category`, `brand`, `product_type`, `min_price`, `max_price`, `search`, `ordering`) |
| GET    | `/api/products/{slug}/`                | Detalhe do produto                 |
| GET    | `/api/categories/`, `/api/brands/`     | Listas de categorias e marcas      |
| POST   | `/api/auth/register/`                  | Cadastro de cliente                |
| POST   | `/api/auth/login/`                     | Login (retorna token)              |
| GET    | `/api/cart/`                           | Carrinho do usuário autenticado    |
| POST   | `/api/cart/items/`                     | Adicionar item ao carrinho         |
| PATCH/DELETE | `/api/cart/items/{id}/`          | Atualizar/remover item do carrinho |
| GET/POST | `/api/addresses/`                    | Endereços do cliente               |
| GET/POST | `/api/orders/`                       | Listar/criar pedidos               |

Autenticação via token: enviar header `Authorization: Token <token>` obtido no login.

## Testes automatizados

O backend tem testes cobrindo o catálogo (listagem, filtros, busca, detalhe) e os pedidos (cadastro, carrinho, criação de pedido com baixa de estoque). Para rodar:

```bash
cd backend
python manage.py test
```

## Modelagem do banco de dados

Ver [docs/DER.md](docs/DER.md) para o diagrama entidade-relacionamento.
