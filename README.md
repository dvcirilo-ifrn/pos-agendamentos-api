# API Agendamentos

API de exemplo para a disciplina de POS do IFRN-SPP.

Uma única API genérica de agendamentos, usada por várias equipes ao mesmo tempo. Cada equipe recebe uma **organização** e constrói o seu app (React ou React Native) para um tipo de negócio diferente: barbearia, clínica veterinária, consultório, academia, oficina...

## Ideias de clientes

Cada ideia tem uma especificação completa do app (perfis, telas, fluxos e endpoints usados) na pasta `docs/`:

- [Barbearia](docs/barbearia.md): agendamento de cortes e barba com o barbeiro preferido.
- [Clínica Veterinária](docs/clinica-veterinaria.md): consultas e vacinas com o veterinário.
- [Consultório Médico](docs/consultorio-medico.md): marcação de consultas com clínicos e especialistas.
- [Psicologia](docs/psicologia.md): agendamento de sessões de terapia com o psicólogo.
- [Oficina Mecânica](docs/oficina-mecanica.md): revisões e reparos agendados com o mecânico.
- [Salão de Beleza](docs/salao-de-beleza.md): horários para cabelo, manicure e maquiagem.
- [Estúdio de Tatuagem](docs/estudio-de-tatuagem.md): sessões com o tatuador escolhido.
- [Personal Trainer](docs/personal-trainer.md): treinos individuais marcados com o personal.
- [Aulas Particulares](docs/aulas-particulares.md): aulas de reforço com professores.
- [Clínica Odontológica](docs/clinica-odontologica.md): consultas e limpezas com o dentista.
- [Escola de Natação](docs/escola-de-natacao.md): aulas de natação individuais e experimentais.
- [Escola de Música](docs/escola-de-musica.md): aulas individuais com professores, turmas de musicalização infantil e estúdio para ensaio de bandas.
- [Laboratório de Informática](docs/laboratorio-de-informatica.md): reserva de lugares nos computadores do laboratório.

## Documentação

Com o servidor rodando, a documentação interativa (Swagger) fica em:

- **http://localhost:8000/api/docs/**

Lá estão todos os endpoints, os campos, os filtros e as regras de cada um. Clique em **Authorize**, cole o token `access` e teste as requisições direto pelo navegador.

## Rodando

- Clone o repositório;
- Instale as dependências com o [uv](https://docs.astral.sh/uv/):
    - `uv sync`
- Copie o arquivo de exemplo de variáveis de ambiente:
    - `cp .env.example .env`
- Crie o banco de dados:
    - `uv run python manage.py migrate`
- Carregue os dados de exemplo (opcional):
    - `uv run python manage.py loaddata escola-de-musica`
- Crie um *superuser* para acessar o admin:
    - `uv run python manage.py createsuperuser`
- Rode o servidor:
    - `uv run python manage.py runserver`
- Rode os testes (opcional):
    - `uv run python manage.py test`

### Dados de exemplo

A *fixture* `escola-de-musica` cria a **Escola de Música** (slug **`escola-de-musica`**), o app da [especificação](docs/escola-de-musica.md):

- **Recursos:** 3 professores (violão, piano e canto, capacidade 1), a sala de musicalização (capacidade 8) e o estúdio de ensaio (capacidade 1);
- **Serviços:** aula experimental (com qualquer professor), aulas de violão, piano e canto, musicalização infantil e ensaio de banda;
- **Disponibilidades** de cada recurso e **agendamentos** em todos os status, com avaliações e uma turma de musicalização já com alunos.

Todos os usuários têm a senha `musica123`:

| E-mail | Nome | Grupo |
|--------|------|-------|
| `helena@escolademusica.example` | Helena Martins | Administrador |
| `lucas@escolademusica.example` | Lucas Pereira | Cliente |
| `maria@escolademusica.example` | Maria Oliveira | Cliente |
| `joao@escolademusica.example` | João Costa | Cliente |

### Criando a organização de uma equipe

Pelo admin (http://localhost:8000/admin/):

1. Em **Organizações**, crie a organização (nome e slug);
2. Em **Usuários**, crie o usuário do administrador com:
    - *username* no formato `slug:email` (ex.: `escola-de-musica:helena@escolademusica.example`);
    - a organização, o grupo `Administrador` e o e-mail;
3. Passe o slug e o login do administrador para a equipe. O resto (recursos, serviços, disponibilidades) o administrador cadastra pela própria API.

## Como funciona

### Organização (tenant)

Toda organização tem um **slug** público, por exemplo `escola-de-musica`. O app de cada equipe usa sempre o mesmo slug no cadastro e no login.

Não há chave secreta de API: ela poderia ser extraída de dentro de um app mobile.

Cada organização tem **seus próprios usuários**. Uma pessoa cadastrada na barbearia não existe na clínica veterinária: o mesmo e-mail pode ser cadastrado nas duas, com senhas diferentes, e uma conta não sabe da outra. Para o usuário final, cada app é um sistema independente.

### Recursos

Um **recurso** é quem ou o que atende os agendamentos: uma pessoa (barbeiro, médico, professor...) ou um espaço/equipamento (sala, laboratório, quadra...). Cada app mostra o nome adequado ao seu negócio.

A `capacidade` do recurso diz quantos agendamentos ele atende ao mesmo tempo: 1 por padrão, ou mais para aulas em grupo, salas e laboratórios.

### Grupos e permissões

Cada usuário pertence a uma organização e está em um **grupo**. São os grupos e permissões padrão do Django, gerenciados no admin:

| Grupo | Pode |
|-------|------|
| `Administrador` | editar os dados da organização; gerenciar recursos, serviços e disponibilidades; ver todos os agendamentos; confirmar, concluir e cancelar agendamentos |
| `Cliente` | criar e cancelar seus agendamentos; avaliar agendamentos concluídos |

Os grupos são criados por uma *migration*. No admin é possível mudar as permissões de um grupo ou criar novos (ex.: "Recepção", só com `confirmar_agendamento`), sem mudar o código. Os grupos valem para todas as organizações.

`GET /api/auth/eu/` retorna os `grupos` e as `permissoes` do usuário logado. Use as permissões para mostrar só os botões permitidos (ex.: "Confirmar" apenas se `permissoes` incluir `api.confirmar_agendamento`).

### Autenticação

1. **Cadastro** (`POST /api/auth/cadastro/`): cria o usuário no grupo `Cliente` da organização;
2. **Login** (`POST /api/auth/login/`): procura o usuário pelo slug da organização e pelo e-mail, confere a senha e retorna os tokens `access` e `refresh`;
3. Em todas as outras requisições, envie o cabeçalho `Authorization: Bearer <access>`;
4. O `access` expira em 30 minutos. Use o `refresh` em `POST /api/auth/renovar/` para obter um novo;
5. **Esqueci minha senha** (`POST /api/auth/redefinir-senha/`): envia por e-mail um link para criar uma nova senha. O link abre uma página da própria API, vale por 1 hora e só pode ser usado uma vez. Depois, o usuário volta ao app e faz login;
6. **Alterar a senha** (`POST /api/auth/alterar-senha/`): o usuário logado troca a senha informando a atual e a nova.

A API **nunca** confia em uma organização enviada pelo cliente depois do login: tudo o que você lista ou cria pertence à organização do usuário logado. Um usuário da organização A não consegue ver nem usar nada da organização B.

### Status do agendamento

```
solicitado ──> confirmado ──> concluido
     │              │
     └──────────────┴──> cancelado
```

- O cliente cria o agendamento (`solicitado`);
- O administrador confirma (`/confirmar/`) e depois conclui (`/concluir/`);
- O cliente ou o administrador podem cancelar (`/cancelar/`) enquanto não estiver concluído;
- O status **não** muda por `PATCH`, apenas por essas ações;
- Só agendamentos `concluido` podem ser avaliados.

## Exemplos com fetch

Os exemplos usam a Escola de Música da *fixture* e funcionam tanto no React quanto no React Native.

```js
const API = "http://localhost:8000/api";
```

No React Native, `localhost` é o próprio celular/emulador: use o IP do computador na rede (ex.: `http://192.168.0.10:8000/api`) e inclua esse IP em `ALLOWED_HOSTS` no `.env`.

### Cadastro

```js
const resposta = await fetch(`${API}/auth/cadastro/`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    organizacao: "escola-de-musica",
    nome: "Beatriz",
    email: "beatriz@email.com",
    senha: "umaSenhaForte123",
  }),
});
const dados = await resposta.json();

if (!resposta.ok) {
  console.log(dados); // ex.: { email: ["E-mail já cadastrado nesta organização."] }
}
```

### Login

```js
const resposta = await fetch(`${API}/auth/login/`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    organizacao: "escola-de-musica",
    email: "lucas@escolademusica.example",
    senha: "musica123",
  }),
});
const { access, refresh } = await resposta.json();
```

Guarde os dois tokens (ex.: `localStorage` no React, `expo-secure-store` no React Native).

### Requisições autenticadas

Envie o `access` no cabeçalho `Authorization`:

```js
const resposta = await fetch(`${API}/auth/eu/`, {
  headers: { Authorization: `Bearer ${access}` },
});
const eu = await resposta.json(); // { id, nome, email, foto, grupos, permissoes, organizacao }
```

```js
const resposta = await fetch(`${API}/servicos/`, {
  headers: { Authorization: `Bearer ${access}` },
});
const { count, results } = await resposta.json();
```

### Consultar horários livres

```js
const parametros = new URLSearchParams({ servico: 1, data: "2026-10-07" });
const resposta = await fetch(`${API}/horarios-livres/?${parametros}`, {
  headers: { Authorization: `Bearer ${access}` },
});
const horariosLivres = await resposta.json();
```

Resposta para a aula experimental (serviço 1) em uma quarta-feira: um item por professor que dá a aula, mesmo sem horários naquele dia:

```json
[
  {
    "recurso": {"id": 1, "nome": "Prof. Ana Souza", "foto": null},
    "horarios": ["2026-10-07T14:00:00-03:00", "2026-10-07T14:15:00-03:00", "..."]
  },
  {
    "recurso": {"id": 2, "nome": "Prof. Bruno Lima", "foto": null},
    "horarios": []
  },
  {
    "recurso": {"id": 3, "nome": "Prof. Carla Dias", "foto": null},
    "horarios": ["2026-10-07T08:00:00-03:00", "2026-10-07T08:15:00-03:00", "..."]
  }
]
```

### Criar um agendamento

Use um dos `horarios` como `inicio`. O `fim` é calculado pela duração do serviço.

```js
const resposta = await fetch(`${API}/agendamentos/`, {
  method: "POST",
  headers: {
    Authorization: `Bearer ${access}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    servico: 1,
    recurso: 1,
    inicio: "2026-10-07T14:00:00-03:00",
    observacoes: "Nunca toquei um instrumento.",
  }),
});
const agendamento = await resposta.json();
```

### Listar agendamentos com filtros

```js
const parametros = new URLSearchParams({
  status: "solicitado",
  data_inicio: "2026-10-01",
  data_fim: "2026-10-31",
});
const resposta = await fetch(`${API}/agendamentos/?${parametros}`, {
  headers: { Authorization: `Bearer ${access}` },
});
```

A lista vem do mais antigo para o mais recente. Para o histórico, use `ordering: "-inicio"` (mais recentes primeiro).

### Confirmar, concluir e cancelar

As ações são `POST` sem corpo. Confirmar e concluir são só para o administrador:

```js
await fetch(`${API}/agendamentos/${id}/confirmar/`, {
  method: "POST",
  headers: { Authorization: `Bearer ${access}` },
});
```

Troque `confirmar` por `concluir` ou `cancelar` conforme a ação.

### Avaliar

O cliente avalia o próprio agendamento, depois de `concluido`, uma única vez:

```js
await fetch(`${API}/agendamentos/${id}/avaliar/`, {
  method: "POST",
  headers: {
    Authorization: `Bearer ${access}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({ nota: 5, comentario: "Excelente!" }),
});
```

As avaliações ficam em `GET /avaliacoes/`, visíveis para todos da organização. Use `?recurso=<id>` para ver as de um recurso.

### Enviar uma imagem

A organização (`logo`), os recursos (`foto`), os serviços (`imagem`) e o próprio usuário (`foto`, em `/auth/eu/`) podem ter imagem. O envio é feito com `FormData` (`multipart/form-data`) no `POST` ou `PATCH` do recurso:

```js
const formulario = new FormData();
formulario.append("foto", arquivo); // ex.: event.target.files[0] de um <input type="file">

const resposta = await fetch(`${API}/auth/eu/`, {
  method: "PATCH",
  headers: { Authorization: `Bearer ${access}` },
  body: formulario,
});
const eu = await resposta.json(); // eu.foto é a URL completa da imagem
```

Não defina o `Content-Type` manualmente: o navegador monta o cabeçalho `multipart/form-data` com o *boundary* correto. No React Native, o arquivo é um objeto `{ uri, name, type }` (ex.: vindo do `expo-image-picker`).

Para remover a imagem, envie o campo vazio no `FormData` ou `null` em JSON: `{"foto": null}`.

### Esqueci minha senha

```js
await fetch(`${API}/auth/redefinir-senha/`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ organizacao: "escola-de-musica", email: "lucas@escolademusica.example" }),
});
```

A resposta é sempre a mesma, mesmo que o e-mail não esteja cadastrado. O app mostra: "Se o e-mail estiver cadastrado, você receberá um link para criar uma nova senha".

### Alterar a senha

O usuário logado informa a senha atual e a nova:

```js
const resposta = await fetch(`${API}/auth/alterar-senha/`, {
  method: "POST",
  headers: {
    Authorization: `Bearer ${access}`,
    "Content-Type": "application/json",
  },
  body: JSON.stringify({ senha_atual: "musica123", nova_senha: "umaSenhaNova456" }),
});

if (resposta.status === 204) {
  // senha alterada
} else {
  console.log(await resposta.json()); // ex.: { senha_atual: ["Senha atual incorreta."] }
}
```

A nova senha passa pelas mesmas regras do cadastro. Peça a confirmação da nova senha no próprio app: a API recebe só uma vez.

### Renovar o token

Quando uma requisição retornar **401**, peça um novo `access` e tente de novo:

```js
const resposta = await fetch(`${API}/auth/renovar/`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ refresh }),
});

if (resposta.ok) {
  const { access: novoAccess } = await resposta.json();
} else {
  // refresh também expirou: mande o usuário para a tela de login
}
```

## Paginação e erros

- As listas são paginadas em 20 itens: `{"count", "next", "previous", "results"}`. Use `?page=2`;
- **400**: erro de validação. Os erros de campo vêm como `{"inicio": ["O recurso não tem vaga neste horário."]}`; os gerais vêm em `detail` (ex.: transição de status inválida), em `non_field_errors` (ex.: login inválido) ou em uma lista (ex.: `["Este agendamento já foi avaliado."]`);
- **401**: token ausente, inválido ou expirado;
- **403**: você não tem permissão para a ação;
- **404**: o objeto não existe na sua organização;
- **429**: muitas requisições em pouco tempo.

## Produção

Com `DEBUG=False` a API usa PostgreSQL, configurado pelas variáveis `DB_*` do `.env`.

O deploy usa Docker:

- `Dockerfile` e `entrypoint.sh`: imagem com Gunicorn, que aplica as migrações e o `collectstatic` ao iniciar;
- `compose.yaml`: serviços `db` (PostgreSQL), `redis` (cache do limite de requisições) e `web` (a API). O Gunicorn escuta em um *socket* (`SOCKET_DIR/agendamentos.sock`) para ser usado por um proxy reverso (ex.: nginx);
- `.github/workflows/main.yml`: a cada *push* no *branch* `main`, roda os testes e, se passarem, gera a imagem no GitHub Container Registry e faz o deploy por SSH, se os *secrets* do servidor estiverem configurados.

### E-mail

A redefinição de senha envia e-mails por SMTP, configurado pelas variáveis `EMAIL_*` e `DEFAULT_FROM_EMAIL` do `.env`. Serviços como Mailjet ou Brevo têm planos gratuitos suficientes. Sem `EMAIL_HOST`, os e-mails aparecem no terminal do `runserver`, o que basta para desenvolver.

### Servidor

No servidor, crie o `.env` a partir do `.env.example` com `DEBUG=False` e rode:

- `docker compose up -d`

As imagens enviadas ficam em `SERVER_MEDIA_ROOT` e os arquivos estáticos (admin) em `SERVER_STATIC_ROOT`. Em produção, quem serve esses arquivos é o nginx:

```nginx
client_max_body_size 5M;

location /static/ {
    alias /caminho/para/staticfiles/;
}

location /media/ {
    alias /caminho/para/media/;
}
```
