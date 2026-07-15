# Loja Forja

E-commerce de suplementos alimentares.

- **Backend**: Django + Django REST Framework + MySQL
- **Frontend**: React + Vite (JavaScript)
- **Pagamento**: Mercado Pago (Checkout Pro)

## Estrutura do projeto

```
Loja-Forja/
├── backend/    # API Django (produtos, pedidos, pagamentos, admin)
└── frontend/   # Aplicação React (catálogo, carrinho, checkout)
```

## Pré-requisitos

- Python 3.11+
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
| POST   | `/api/payments/orders/{id}/preference/`| Cria preferência de pagamento (Mercado Pago) |
| POST   | `/api/payments/webhook/`               | Webhook de confirmação de pagamento |

Autenticação via token: enviar header `Authorization: Token <token>` obtido no login.

## Modelagem do banco de dados

Ver [docs/DER.md](docs/DER.md) para o diagrama entidade-relacionamento.
