# Especificação: App do Consultório de Psicologia

App de exemplo para os projetos das equipes, sem nenhuma alteração na API.

Os pacientes agendam sessões de terapia com o psicólogo. O **administrador** do consultório gerencia os psicólogos, os serviços, os horários e a agenda.

A documentação completa dos endpoints está no Swagger (`/api/docs/`). Todos os caminhos abaixo começam com `/api`.

## 1. Perfis de usuário

| Perfil | Grupo | O que faz |
|--------|-------|-----------|
| Paciente | `Cliente` | agenda e cancela |
| Administrador | `Administrador` | gerencia o negócio, os psicólogos, os serviços e os horários; confirma, conclui e cancela |

O app decide o que mostrar a partir de `permissoes` em `GET /auth/eu/`, e não pelo nome do grupo.

## 2. Como os conceitos da API são usados

| No app | Na API |
|--------|--------|
| Consultório | **organização** |
| Psicólogo | **recurso** |
| Serviços oferecidos | **serviços** |
| Horários de cada psicólogo | **disponibilidades** |
| Sessão | **agendamento** |

O app mostra "Psicólogo" onde a API diz "recurso".

Avaliações não são usadas.

## 3. Configuração inicial

### No admin (feita pelo professor da disciplina)

1. Criar a organização `psicologia`;
2. Criar o usuário do administrador no grupo `Administrador` (*username* `psicologia:email`).

### Pelo app, logado como administrador

1. Enviar o logo e a descrição (`PATCH /organizacao/`, multipart);
2. Cadastrar os psicólogos (`POST /recursos/`) com foto, ex.: `{"nome": "Dra. Paula", "bio": "Terapia cognitivo-comportamental – CRP 00/0000"}`;
3. Cadastrar os serviços (`POST /servicos/`), cada um com imagem e os psicólogos que o oferecem:

| Serviço | Duração | Preço |
|---------|---------|-------|
| Primeira conversa | 30 min | R$ 0,00 |
| Sessão individual | 50 min | R$ 150,00 |
| Sessão de casal | 80 min | R$ 250,00 |

4. Cadastrar as disponibilidades (`POST /disponibilidades/`), ex.: segunda a sexta das 09:00 às 12:00 e das 14:00 às 20:00, variando por psicólogo.

## 4. Regras

- **Vagas:** cada psicólogo atende até `capacidade` agendamentos ao mesmo tempo (1 por padrão). A API recusa o agendamento quando não há vaga, e `horarios-livres` só mostra horários com vaga;
- **Um de cada vez:** o paciente não pode ter dois agendamentos ativos (`solicitado` ou `confirmado`) em horários que se sobrepõem;
- **Status:** o agendamento começa como `solicitado` e só muda pelas ações `confirmar`, `concluir` e `cancelar`;
- **Privacidade:** o app não pede nem guarda informações clínicas. O campo `observacoes` serve só para recados de agenda, e o app avisa isso ao paciente;
- **Sem avaliações:** notas públicas não combinam com atendimento psicológico, então o app não usa avaliações.

## 5. Telas

### Todos os perfis

| Tela | Endpoints |
|------|-----------|
| Cadastro | `POST /auth/cadastro/` com `organizacao: "psicologia"` |
| Login | `POST /auth/login/`; guarda `access` e `refresh` |
| Meu perfil (nome e foto) | `GET` e `PATCH /auth/eu/` (foto em multipart) |
| Psicólogos | `GET /recursos/` (foto, bio, serviços) |

### Paciente

| Tela | Endpoints |
|------|-----------|
| Agendar | ver o fluxo de agendamento |
| Próximos | `GET /agendamentos/?data_inicio=<hoje>` |
| Histórico | `GET /agendamentos/?status=concluido` e `?status=cancelado` |
| Detalhe | `GET /agendamentos/{id}/`; botões "Cancelar" conforme status e permissões |

### Administrador

| Tela | Endpoints |
|------|-----------|
| A confirmar | `GET /agendamentos/?status=solicitado` |
| Agenda do dia | `GET /agendamentos/?data_inicio=<dia>&data_fim=<dia>`, com filtro opcional por psicólogo (`recurso`) |
| Confirmar, concluir e cancelar | `POST /agendamentos/{id}/confirmar/`, `/concluir/` e `/cancelar/` |
| Dados do negócio (nome, descrição, logo) | `PATCH /organizacao/` |
| Psicólogos (criar, editar, capacidade, desativar) | `POST` e `PATCH /recursos/`; "desativar" é `ativo: false` |
| Serviços (criar, editar, desativar, imagem) | `POST` e `PATCH /servicos/` |
| Horários | `GET`, `POST`, `PATCH` e `DELETE /disponibilidades/?recurso=<id>` |

## 6. Fluxos

### Agendar

1. **Qual serviço?** `GET /servicos/`, com imagem, duração e preço;
2. **Com quem?** Um psicólogo específico ou "qualquer um";
3. **Quando?** Escolhe o dia e consulta `GET /horarios-livres/?servico=<id>&data=<dia>` (com `&recurso=<id>` se escolheu alguém). Mostra os horários agrupados por psicólogo;
4. **Confirmação:** `POST /agendamentos/` com `servico`, `recurso`, `inicio` (um dos horários retornados) e `observacoes` opcional (ex.: "prefiro sessões no fim da tarde");
5. Aparece em "Próximos" como **solicitada**.

Se a vaga acabar antes, a API responde **400** em `inicio`. O app mostra a mensagem e volta à escolha do horário.

### Ciclo de vida

```
solicitado ──(administrador confirma)──> confirmado ──(administrador conclui)──> concluido
     │                                   │
     └───────────────────────────────────┴──> cancelado (paciente ou administrador cancela)
```

## 7. Regras de interface por permissão

| Elemento | Aparece se `permissoes` contém |
|----------|--------------------------------|
| Botão "Confirmar" | `api.confirmar_agendamento` e status `solicitado` |
| Botão "Concluir" | `api.concluir_agendamento` e status `confirmado` |
| Botão "Cancelar" | `api.cancelar_agendamento` e status `solicitado` ou `confirmado` |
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
- [ ] Agendamento completo usando `horarios-livres`, com e sem psicólogo escolhido;
- [ ] Próximos e histórico, com paginação;
- [ ] Administrador: a confirmar, agenda do dia, confirmar, concluir e cancelar;
- [ ] Administrador: dados do negócio, psicólogos (com capacidade), serviços e horários, com envio de imagens;
- [ ] Interface guiada por `permissoes`, sem testar o nome do grupo;
- [ ] Tratamento dos erros 400, 401, 403, 404 e 429.
