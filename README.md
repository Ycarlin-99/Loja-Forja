# Loja Forja

E-commerce de suplementos alimentares.

- **Backend**: Django + Django REST Framework + MySQL
- **Frontend**: React + Vite (JavaScript)
- **Pagamento**: Mercado Pago (Checkout Pro)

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
├── payments/         → App: pagamento (Mercado Pago)
├── venv/             → Ambiente virtual Python (bibliotecas) - não versionado
├── manage.py         → Comando do Django (runserver, migrate, etc.)
├── requirements.txt  → Lista de bibliotecas do projeto
├── .env              → Senhas e configs - NÃO versionado
└── .env.example      → Modelo do .env (sem senhas) - versionado
```

Cada app (`catalog`, `orders`, `payments`) segue o mesmo padrão do Django:

| Arquivo | O que é |
|---------|---------|
| `models.py` | As tabelas do banco (cada classe = uma tabela no MySQL) |
| `serializers.py` | Traduz os dados entre o banco (Python) e a API (JSON) |
| `views.py` | A lógica de cada endpoint da API |
| `urls.py` | As rotas daquele app (ex: `/api/products/`) |
| `admin.py` | Como o app aparece no painel admin |
| `migrations/` | Histórico de mudanças no banco (versionamento das tabelas) |
| `filters.py` | (só no catalog) regras de busca/filtro de produtos |
| `services.py` | (só no payments) integração com o Mercado Pago |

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

- Python 3.11+
- Node.js 20+ (LTS) e npm
- MySQL 8+ — **opcional**, veja abaixo

## Banco de dados: SQLite ou MySQL

O projeto roda nos dois. Quem decide é a variável `DB_ENGINE` no `backend/.env`:

```ini
DB_ENGINE=sqlite   # atalho para desenvolvimento, não precisa instalar nada
DB_ENGINE=mysql    # padrão quando a variável não existe
```

Com `sqlite`, o banco é um arquivo em `backend/db.sqlite3` e não há servidor para
subir. É o caminho mais curto para ver a loja funcionando.

Com `mysql`, é preciso um servidor rodando e as credenciais preenchidas
(`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`), além do banco criado:

```sql
CREATE DATABASE loja_forja CHARACTER SET utf8mb4;
```

## Backend — setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows (PowerShell: venv\Scripts\Activate.ps1)
pip install -r requirements.txt
```

1. Copie `.env.example` para `.env` e ajuste o que precisar (no mínimo `SECRET_KEY`
   e `DB_ENGINE`).
2. Rode as migrations, crie um superusuário e popule o catálogo:
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py seed_catalog         # categorias, marcas, produtos e variações
   python manage.py seed_product_images  # ilustrações geradas com Pillow
   python manage.py seed_product_info    # rótulo, tabela nutricional e destaques
   python manage.py seed_reviews         # avaliações de exemplo (opcional)
   ```
   `seed_product_images` desenha um pote/frasco por variação, com a cor puxando
   para o sabor. São imagens de desenvolvimento: `backend/media/` não vai para o
   Git. Use `--force` para refazer as que já existem.

   > **`seed_product_info` gera dados ILUSTRATIVOS.** São valores típicos por
   > *tipo* de suplemento, não os números reais dos produtos das marcas citadas.
   > Substitua pelos dados do rótulo — no admin ou editando o comando — antes de
   > usar a loja para valer. Tabela nutricional inventada informa errado quem
   > compra.

   > **`seed_reviews` cria avaliações INVENTADAS**, de usuários de teste
   > (`*.demo`). Apague com `python manage.py seed_reviews --limpar` antes de
   > publicar: avaliação falsa é propaganda enganosa, não dado de teste.
3. Suba o servidor:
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

## Testes

```bash
cd backend && python manage.py test     # 117 testes
cd frontend && npm test                 # 40 testes
```

O backend cobre o que dói quando quebra em silêncio: estoque saindo errado,
pedido de uma conta aparecendo para outra, endereço do histórico mudando
sozinho, preço promocional ignorado na ordenação, a soma das parcelas não
fechando com o total, e agregações (avaliações, vendas) corrompendo o preço
mínimo por multiplicação de linhas no SQL.

O frontend cobre os componentes que decidem o que a pessoa vê: card de produto,
bloco de preço, estrelas, paginação, barra de frete e o limite de erro.

## Painel do lojista

Cadastrar, editar e tirar produtos de circulação é tudo no admin do Django, em
http://localhost:8000/admin/, já em português.

O formulário de produto abre com as **variações** à mostra e o resto recolhido
(rótulo, destaques, tabela nutricional, imagens). Preço e estoque moram na
variação — sem ela o produto não tem o que vender, então é esse bloco que
precisa estar na frente. Os outros abrem em um clique.

| Tarefa | Onde |
|--------|------|
| Mudar preço ou repor estoque | *Variações* — edita direto na lista, sem abrir formulário |
| Ver o que está acabando | *Produtos* → filtro **Por situação do estoque** |
| Cadastrar um irmão de produto que já existe | abrir o produto → **Salvar como novo**, ou a ação **Duplicar** |
| Tirar da loja | ação **Desativar** |
| Responder dúvidas | *Perguntas* — abre nas pendentes |

**Duplicar** copia variações, destaques e tabela nutricional. A cópia nasce
**desativada, com estoque zerado e sem imagens**: cópia pela metade não pode
cair na vitrine, e as unidades na prateleira são do produto original, não da
cópia.

**Produto já vendido não tem botão de remover.** O banco também barra
(`OrderItem.variant` é `PROTECT`), mas barrar só lá entrega uma tela de erro
técnica depois de a pessoa já ter confirmado. O caminho para um produto que
saiu de linha é desativar: apagar reescreveria o pedido de quem comprou. Na
remoção em massa, o painel apaga o que pode e diz quais ficaram de pé e por
quê.

### Tudo em português

O painel não tem uma palavra em inglês. Cada modelo tem `verbose_name` e cada
campo tem rótulo, e cada app tem `verbose_name` no `apps.py` — sem isso o
Django cai no nome do módulo e a seção vira `CATALOG`, em caixa alta.

Os rótulos dizem o que o campo é na loja, não como ele se chama no banco:
`shipping_recipient` é **Quem recebe**, `raw_response` é **Resposta técnica do
provedor**. Em `OrderItem`, `product_name` é **Produto (nome na compra)** — o
nome foi congelado no fechamento do pedido, e sem o rótulo dizer isso parece
que editar ali renomeia o produto no catálogo.

No pedido, **Soma dos produtos**, **Frete** e **Total cobrado** são somente
leitura. Os três são calculados no fechamento, e o total não é recalculado ao
editar as parcelas: deixar os dois primeiros editáveis prometia um acerto que
não acontece e deixaria a tela mostrando uma conta que não fecha com o que foi
cobrado de verdade.

## Preço à vista e parcelamento

Loja brasileira não anuncia um número: anuncia três. O preço cheio riscado, o
**preço à vista** (Pix ou boleto, com desconto) e o **parcelado sem juros**. A
conta fica em `backend/core/precos.py` e vale para a vitrine, a página do
produto e o carrinho — calculada em dois lugares, divergiria no dia em que o
percentual mudasse.

Duas regras que mudam o resultado e por isso têm teste:

- **Parcela mínima.** "6x de R$ 4,98" não é oferta. Abaixo de
  `INSTALLMENTS_MIN_VALUE` o número de parcelas cai sozinho.
- **A sobra vai na primeira.** R$ 199,90 em 6x dá 33,3166... Arredondar a
  parcela para cima cobraria R$ 199,92 de quem viu R$ 199,90. A parcela
  recorrente é truncada e a diferença entra na primeira, então a soma fecha no
  centavo.

> **`PIX_DISCOUNT_PERCENT`, `INSTALLMENTS_MAX` e `INSTALLMENTS_MIN_VALUE` são
> valores de exemplo**, como os do frete. Desconto no Pix sai da margem e
> parcelamento sem juros é pago em taxa ao adquirente. Ajuste no `.env` antes
> de usar para valer. `PIX_DISCOUNT_PERCENT=0` desliga o preço à vista e
> `INSTALLMENTS_MAX=1` desliga o parcelamento — a loja segue funcionando.

Cada variação também mostra **quanto custa a dose** (`R$ 4,00/dose`). É o
número que faz o pote de 1,8 kg parecer o que ele é: mais caro no total e mais
barato por dose. Sem ele, comparar tamanhos exige calculadora e o mais barato
na etiqueta sempre ganha.

## Selos da vitrine

Três selos sobre a foto, todos calculados — nenhum é um campo que alguém marca
na mão e esquece ligado:

| Selo | De onde vem |
|------|-------------|
| `-18%` | desconto da variação anunciada |
| `Lançamento` | produto criado nos últimos 45 dias |
| `Últimas unidades` | estoque entre 1 e 5 — nunca em produto esgotado |

A ordenação **Mais vendidos** sai do histórico de pedidos não cancelados, por
subconsulta (mesma lição das avaliações, abaixo).

## Perguntas e respostas

Separadas das avaliações de propósito: avaliação é de quem já comprou e fala do
passado; pergunta é de quem ainda não comprou e travou numa dúvida que a página
não respondeu. Na mesma lista, as duas se atrapalham.

**Só aparece no site depois de respondida.** Pergunta pendurada sem resposta na
página do produto não é transparência: é dúvida plantada na vitrine, e quem lê
vai embora com ela. As pendentes ficam no admin, em *Catalog → Perguntas*, que
abre ordenado pelas que esperam resposta.

A resposta nunca vem do corpo do POST — se viesse, qualquer pessoa publicaria
uma resposta assinada como se fosse da loja.

## Avaliações

Uma avaliação por pessoa por produto, com nota de 1 a 5 e comentário. Quem já
tem um pedido não cancelado com aquele produto ganha o selo **compra
verificada**, gravado no momento do envio — cancelar o pedido depois não apaga
o fato de ter comprado.

A média e a contagem chegam ao produto por **subconsulta**, não por mais um
`annotate`. Agregar avaliações e variações na mesma query multiplicaria as
linhas (2 variações × 3 avaliações = 6) e estragaria em silêncio tanto a
contagem quanto o preço mínimo. Há um teste cobrindo exatamente isso.

## Produtos com variações

`Product` é o guarda-chuva ("Whey Protein Concentrado"). Quem carrega sabor,
peso, preço, promoção e estoque é `ProductVariant`. Produto sem opção de sabor
também tem uma variação, só que única — assim a loja não precisa de dois
caminhos no código.

O carrinho e o pedido apontam para a **variação**, não para o produto. O
`OrderItem` guarda uma cópia do nome e do rótulo da variação: renomear um
produto não reescreve o histórico de quem já comprou.

## Informações do produto

Além da descrição, cada produto guarda o que vem no rótulo: **modo de uso**,
**ingredientes**, **alérgicos**, **advertências**, **conservação**, o **grupo
populacional indicado**, a **porção** e a **tabela nutricional**. Na página do
produto isso vira abas, e só aparece a aba que tem conteúdo.

Alérgicos é campo próprio, fora do bloco de advertências: é a linha que alguém
procura com pressa, e às vezes com risco real. Diluída na quarta frase de um
parágrafo, ninguém lê.

Há também os **destaques** ("por que este produto"): título curto e uma frase,
cadastrados no admin. Cumprem papel diferente da descrição — a descrição é o
texto que se lê depois de se interessar; os destaques são o que se varre em
três segundos para decidir se vale ler.

A tabela fica no `Product`, não na variação: sabores do mesmo produto variam
pouco e lojas publicam uma tabela só. Cada linha é um `NutritionFact` com
nutriente, quantidade e %VD — tudo texto, porque a unidade muda de linha para
linha (`24 g`, `120 mg`, `350 kcal`) e o rótulo usa `**` para valor diário não
estabelecido.

Preenchendo `serving_grams`, a loja calcula sozinha quantas doses cada tamanho
rende — é o que deixa comparar o pote de 900 g com o de 1,8 kg.

## Assistente de IA

O chat da loja usa a API da Anthropic. A chave fica **só no servidor**
(`ANTHROPIC_API_KEY` no `.env`): se fosse para o frontend, o Vite a empacotaria
em texto puro no bundle público.

Sem a chave o site funciona normalmente e só o chat responde que não está
configurado. O assistente busca no catálogo por ferramenta, em vez de responder
de memória, e consulta pedidos apenas da conta autenticada.

## Frete

`backend/orders/shipping.py` implementa a regra mais simples possível: valor
fixo, grátis acima de um subtotal. **Os valores em `SHIPPING_FLAT_RATE` e
`SHIPPING_FREE_ABOVE` são exemplos** — ajuste no `.env` antes de usar para
valer. Não há integração com transportadora.

## Principais endpoints da API

| Método | Endpoint                              | Descrição                         |
|--------|----------------------------------------|------------------------------------|
| GET    | `/api/products/`                       | Lista produtos (filtros: `category`, `brand`, `product_type`, `flavor`, `in_stock`, `min_price`, `max_price`, `search`, `ordering`, `page`, `page_size`). `ordering` aceita `effective_price`, `created_at`, `name` e `sales_count` |
| GET    | `/api/products/{slug}/`                | Detalhe do produto, com suas variações |
| GET    | `/api/categories/`, `/api/brands/`     | Listas de categorias e marcas      |
| GET/POST | `/api/products/{slug}/avaliacoes/`   | Avaliações do produto              |
| GET/POST | `/api/products/{slug}/perguntas/`    | Perguntas (GET traz só as respondidas) |
| POST   | `/api/auth/register/`                  | Cadastro de cliente (aceita `cpf`) |
| POST   | `/api/auth/login/`                     | Login (retorna token)              |
| GET    | `/api/cart/`                           | Carrinho, com subtotal, frete e total |
| POST   | `/api/cart/items/`                     | Adicionar item (`variant_id`)      |
| PATCH/DELETE | `/api/cart/items/{id}/`          | Atualizar/remover item do carrinho |
| GET/POST | `/api/addresses/`                    | Endereços do cliente               |
| GET/POST | `/api/orders/`                       | Listar/criar pedidos               |
| POST   | `/api/orders/{id}/cancelar/`           | Cancela e devolve o estoque        |
| POST   | `/api/payments/orders/{id}/preference/`| Cria preferência de pagamento (Mercado Pago) |
| POST   | `/api/payments/webhook/`               | Webhook de confirmação de pagamento |
| POST   | `/api/assistant/chat/`                 | Uma rodada de conversa com o assistente |

Listagens paginadas respondem com `count`, `total_pages`, `current_page`,
`page_size`, `next`, `previous` e `results`.

O carrinho guarda a **variação** (`variant_id`), não o produto: é ela que tem
preço e estoque próprios.

Autenticação via token: enviar header `Authorization: Token <token>` obtido no login.

## Modelagem do banco de dados

Ver [docs/DER.md](docs/DER.md) para o diagrama entidade-relacionamento.
