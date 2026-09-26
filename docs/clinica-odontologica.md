# Especificação: App da Clínica Odontológica

App de exemplo para os projetos das equipes, sem nenhuma alteração na API.

Os pacientes agendam avaliações, limpezas e tratamentos. O **administrador** da clínica gerencia os dentistas, os serviços, os horários e a agenda.

A documentação completa dos endpoints está no Swagger (`/api/docs/`). Todos os caminhos abaixo começam com `/api`.

## 1. Perfis de usuário

| Perfil | Grupo | O que faz |
|--------|-------|-----------|
| Paciente | `Cliente` | agenda, cancela e avalia |
| Administrador | `Administrador` | gerencia o negócio, os dentistas, os serviços e os horários; confirma, conclui e cancela |

O app decide o que mostrar a partir de `permissoes` em `GET /auth/eu/`, e não pelo nome do grupo.

## 2. Como os conceitos da API são usados

| No app | Na API |
|--------|--------|
| Clínica | **organização** |
| Dentista | **recurso** |
| Serviços oferecidos | **serviços** |
| Horários de cada dentista | **disponibilidades** |
| Consulta | **agendamento** |
| Avaliação da consulta | **nota** e **comentário** do agendamento |

O app mostra "Dentista" onde a API diz "recurso".

## 3. Configuração inicial

### No admin (feita pelo professor da disciplina)

1. Criar a organização `clinica-odontologica`;
2. Criar o usuário do administrador no grupo `Administrador` (*username* `clinica-odontologica:email`).

### Pelo app, logado como administrador

1. Enviar o logo e a descrição (`PATCH /organizacao/`, multipart);
2. Cadastrar os dentistas (`POST /recursos/`) com foto, ex.: `{"nome": "Dra. Júlia", "bio": "Clínica geral e ortodontia – CRO 00000"}`;
3. Cadastrar os serviços (`POST /servicos/`), cada um com imagem e os dentistas que o oferecem:

| Serviço | Duração | Preço |
|---------|---------|-------|
| Avaliação | 30 min | R$ 0,00 |
| Limpeza | 45 min | R$ 150,00 |
| Restauração | 60 min | R$ 250,00 |
| Clareamento | 90 min | R$ 600,00 |

4. Cadastrar as disponibilidades (`POST /disponibilidades/`), ex.: segunda a sexta das 08:00 às 12:00 e das 13:00 às 18:00, variando por dentista.

## 4. Regras

- **Vagas:** cada dentista atende até `capacidade` agendamentos ao mesmo tempo (1 por padrão). A API recusa o agendamento quando não há vaga, e `horarios-livres` só mostra horários com vaga;
- **Um de cada vez:** o paciente não pode ter dois agendamentos ativos (`solicitado` ou `confirmado`) em horários que se sobrepõem;
- **Status:** o agendamento começa como `solicitado` e só muda pelas ações `confirmar`, `concluir` e `cancelar`;
- **Consulta para outra pessoa:** para agendar para um dependente (ex.: um filho), o app pede em `observacoes` o nome e a idade dele.

## 5. Telas

### Todos os perfis

| Tela | Endpoints |
|------|-----------|
| Cadastro | `POST /auth/cadastro/` com `organizacao: "clinica-odontologica"` |
| Login | `POST /auth/login/`; guarda `access` e `refresh` |
| Meu perfil (nome e foto) | `GET` e `PATCH /auth/eu/` (foto em multipart) |
| Dentistas | `GET /recursos/` (foto, bio, serviços) |
| Avaliações de um dentista | `GET /avaliacoes/?recurso=<id>` (paginado) |

### Paciente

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
| Agenda do dia | `GET /agendamentos/?data_inicio=<dia>&data_fim=<dia>`, com filtro opcional por dentista (`recurso`) |
| Confirmar, concluir e cancelar | `POST /agendamentos/{id}/confirmar/`, `/concluir/` e `/cancelar/` |
| Dados do negócio (nome, descrição, logo) | `PATCH /organizacao/` |
| Dentistas (criar, editar, capacidade, desativar) | `POST` e `PATCH /recursos/`; "desativar" é `ativo: false` |
| Serviços (criar, editar, desativar, imagem) | `POST` e `PATCH /servicos/` |
| Horários | `GET`, `POST`, `PATCH` e `DELETE /disponibilidades/?recurso=<id>` |

## 6. Fluxos

### Agendar

1. **Qual serviço?** `GET /servicos/`, com imagem, duração e preço;
2. **Com quem?** Um dentista específico ou "qualquer um";
3. **Quando?** Escolhe o dia e consulta `GET /horarios-livres/?servico=<id>&data=<dia>` (com `&recurso=<id>` se escolheu alguém). Mostra os horários agrupados por dentista;
4. **Confirmação:** `POST /agendamentos/` com `servico`, `recurso`, `inicio` (um dos horários retornados) e `observacoes` opcional (ex.: "dor ao mastigar do lado esquerdo");
5. Aparece em "Próximos" como **solicitada**.

Se a vaga acabar antes, a API responde **400** em `inicio`. O app mostra a mensagem e volta à escolha do horário.

### Ciclo de vida

```
solicitado ──(administrador confirma)──> confirmado ──(administrador conclui)──> concluido ──(paciente avalia)
     │                                   │
     └───────────────────────────────────┴──> cancelado (paciente ou administrador cancela)
```

### Avaliar

Em uma consulta `concluido` ainda sem `nota`, o app mostra "Avaliar": uma nota de 1 a 5 e um comentário, enviados com `POST /agendamentos/{id}/avaliar/`. A avaliação aparece no perfil do dentista.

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
- [ ] Agendamento completo usando `horarios-livres`, com e sem dentista escolhido;
- [ ] Próximos e histórico, com paginação;
- [ ] Administrador: a confirmar, agenda do dia, confirmar, concluir e cancelar;
- [ ] Administrador: dados do negócio, dentistas (com capacidade), serviços e horários, com envio de imagens;
- [ ] Avaliação e avaliações no perfil do dentista;
- [ ] Interface guiada por `permissoes`, sem testar o nome do grupo;
- [ ] Tratamento dos erros 400, 401, 403, 404 e 429.
