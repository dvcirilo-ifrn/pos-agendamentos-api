# Especificação: App do Estúdio de Tatuagem

App de exemplo para os projetos das equipes, sem nenhuma alteração na API.

Os clientes agendam orçamentos e sessões com o tatuador escolhido. O **administrador** do estúdio gerencia os tatuadores, os serviços, os horários e a agenda.

A documentação completa dos endpoints está no Swagger (`/api/docs/`). Todos os caminhos abaixo começam com `/api`.

## 1. Perfis de usuário

| Perfil | Grupo | O que faz |
|--------|-------|-----------|
| Cliente | `Cliente` | agenda, cancela e avalia |
| Administrador | `Administrador` | gerencia o negócio, os tatuadores, os serviços e os horários; confirma, conclui e cancela |

O app decide o que mostrar a partir de `permissoes` em `GET /auth/eu/`, e não pelo nome do grupo.

## 2. Como os conceitos da API são usados

| No app | Na API |
|--------|--------|
| Estúdio | **organização** |
| Tatuador | **recurso** |
| Serviços oferecidos | **serviços** |
| Horários de cada tatuador | **disponibilidades** |
| Sessão | **agendamento** |
| Avaliação da sessão | **nota** e **comentário** do agendamento |

O app mostra "Tatuador" onde a API diz "recurso".

## 3. Configuração inicial

### No admin (feita pelo professor da disciplina)

1. Criar a organização `estudio-de-tatuagem`;
2. Criar o usuário do administrador no grupo `Administrador` (*username* `estudio-de-tatuagem:email`).

### Pelo app, logado como administrador

1. Enviar o logo e a descrição (`PATCH /organizacao/`, multipart);
2. Cadastrar os tatuadores (`POST /recursos/`) com foto, ex.: `{"nome": "Léo", "bio": "Fineline e blackwork"}`;
3. Cadastrar os serviços (`POST /servicos/`), cada um com imagem e os tatuadores que o oferecem:

| Serviço | Duração | Preço |
|---------|---------|-------|
| Orçamento | 20 min | R$ 0,00 |
| Sessão pequena (até 1h) | 60 min | R$ 200,00 |
| Sessão média (até 3h) | 180 min | R$ 500,00 |
| Sessão grande (até 6h) | 360 min | R$ 1.000,00 |

4. Cadastrar as disponibilidades (`POST /disponibilidades/`), ex.: terça a sábado das 10:00 às 20:00.

## 4. Regras

- **Vagas:** cada tatuador atende até `capacidade` agendamentos ao mesmo tempo (1 por padrão). A API recusa o agendamento quando não há vaga, e `horarios-livres` só mostra horários com vaga;
- **Um de cada vez:** o cliente não pode ter dois agendamentos ativos (`solicitado` ou `confirmado`) em horários que se sobrepõem;
- **Status:** o agendamento começa como `solicitado` e só muda pelas ações `confirmar`, `concluir` e `cancelar`;
- **Portfólio:** a foto e a bio do tatuador mostram o estilo dele. O app destaca essas informações na escolha do tatuador;
- **Descrição da ideia:** o app pede em `observacoes` a ideia, o local do corpo e o tamanho aproximado.

## 5. Telas

### Todos os perfis

| Tela | Endpoints |
|------|-----------|
| Cadastro | `POST /auth/cadastro/` com `organizacao: "estudio-de-tatuagem"` |
| Login | `POST /auth/login/`; guarda `access` e `refresh` |
| Meu perfil (nome e foto) | `GET` e `PATCH /auth/eu/` (foto em multipart) |
| Tatuadores | `GET /recursos/` (foto, bio, serviços) |
| Avaliações de um tatuador | `GET /avaliacoes/?recurso=<id>` (paginado) |

### Cliente

| Tela | Endpoints |
|------|-----------|
| Agendar | ver o fluxo de agendamento |
| Próximos | `GET /agendamentos/?data_inicio=<hoje>` |
| Histórico | `GET /agendamentos/?status=concluido` e `?status=cancelado` |
| Detalhe | `GET /agendamentos/{id}/`; botões "Cancelar" e "Avaliar" conforme status e permissões |

### Administrador

| Tela | Endpoints |
|------|-----------|
| A confirmar | `GET /agendamentos/?status=solicitado` |
| Agenda do dia | `GET /agendamentos/?data_inicio=<dia>&data_fim=<dia>`, com filtro opcional por tatuador (`recurso`) |
| Confirmar, concluir e cancelar | `POST /agendamentos/{id}/confirmar/`, `/concluir/` e `/cancelar/` |
| Dados do negócio (nome, descrição, logo) | `PATCH /organizacao/` |
| Tatuadores (criar, editar, capacidade, desativar) | `POST` e `PATCH /recursos/`; "desativar" é `ativo: false` |
| Serviços (criar, editar, desativar, imagem) | `POST` e `PATCH /servicos/` |
| Horários | `GET`, `POST`, `PATCH` e `DELETE /disponibilidades/?recurso=<id>` |

## 6. Fluxos

### Agendar

1. **Qual serviço?** `GET /servicos/`, com imagem, duração e preço;
2. **Com quem?** Um tatuador específico ou "qualquer um";
3. **Quando?** Escolhe o dia e consulta `GET /horarios-livres/?servico=<id>&data=<dia>` (com `&recurso=<id>` se escolheu alguém). Mostra os horários agrupados por tatuador;
4. **Confirmação:** `POST /agendamentos/` com `servico`, `recurso`, `inicio` (um dos horários retornados) e `observacoes` opcional (ex.: "rosa fineline no antebraço, 10 cm");
5. Aparece em "Próximos" como **solicitada**.

Se a vaga acabar antes, a API responde **400** em `inicio`. O app mostra a mensagem e volta à escolha do horário.

### Ciclo de vida

```
solicitado ──(administrador confirma)──> confirmado ──(administrador conclui)──> concluido ──(cliente avalia)
     │                                   │
     └───────────────────────────────────┴──> cancelado (cliente ou administrador cancela)
```

### Avaliar

Em uma sessão `concluido` ainda sem `nota`, o app mostra "Avaliar": uma nota de 1 a 5 e um comentário, enviados com `POST /agendamentos/{id}/avaliar/`. A avaliação aparece no perfil do tatuador.

## 7. Regras de interface por permissão

| Elemento | Aparece se `permissoes` contém |
|----------|--------------------------------|
| Botão "Confirmar" | `api.confirmar_agendamento` e status `solicitado` |
| Botão "Concluir" | `api.concluir_agendamento` e status `confirmado` |
| Botão "Cancelar" | `api.cancelar_agendamento` e status `solicitado` ou `confirmado` |
| Botão "Avaliar" | `api.avaliar_agendamento`, status `concluido` e `nota` vazia |
| Menu "Agendar" | `api.add_agendamento` |
| Menu "Administração" | `api.change_organizacao` |

Mesmo com os botões escondidos, a API recusa a ação com **403**. Esconder é só para a interface ficar mais clara.

## 8. Tratamento de erros

| Resposta | O app faz |
|----------|-----------|
| **400** | Mostra as mensagens de cada campo ao lado do campo (`{"campo": ["mensagem"]}`) |
| **401** | Tenta `POST /auth/renovar/` com o `refresh`. Se falhar, volta para o login |
| **403** | Mostra "Você não tem permissão para esta ação" |
| **404** | Mostra "Não encontrado" e volta para a lista |
| **429** | Mostra "Muitas tentativas, aguarde um minuto" |

## 9. Critérios de aceitação

- [ ] Cadastro, login, renovação automática do token e logout;
- [ ] Logo do negócio e foto do usuário;
- [ ] Agendamento completo usando `horarios-livres`, com e sem tatuador escolhido;
- [ ] Próximos e histórico, com paginação;
- [ ] Administrador: a confirmar, agenda do dia, confirmar, concluir e cancelar;
- [ ] Administrador: dados do negócio, tatuadores (com capacidade), serviços e horários, com envio de imagens;
- [ ] Avaliação e avaliações no perfil do tatuador;
- [ ] Interface guiada por `permissoes`, sem testar o nome do grupo;
- [ ] Tratamento dos erros 400, 401, 403, 404 e 429.
