# Especificação: App do Consultório de Psicologia

App de exemplo para os projetos das equipes, sem nenhuma alteração na API.

Os pacientes agendam sessões de terapia com o psicólogo. O **dono** do consultório gerencia os psicólogos, os serviços, os horários e a agenda.

A documentação completa dos endpoints está no Swagger (`/api/docs/`). Todos os caminhos abaixo começam com `/api`.

## 1. Perfis de usuário

| Perfil | Grupo | O que faz |
|--------|-------|-----------|
| Paciente | `Cliente` | agenda e cancela |
| Dono do consultório | `Dono` | gerencia o negócio, os psicólogos, os serviços e os horários; confirma, conclui e cancela |

O app decide o que mostrar a partir de `permissoes` em `GET /auth/eu/`, e não pelo nome do grupo.

## 2. Como os conceitos da API são usados

| No app | Na API |
|--------|--------|
| Consultório | **organização** |
| Psicólogo | **profissional** |
| Serviços oferecidos | **serviços** |
| Horários de atendimento de cada psicólogo | **disponibilidades** |
| Sessão | **agendamento** |

O app mostra "Psicólogo" onde a API diz "profissional".

Não são usados: atendidos (o paciente agenda sempre para si) e avaliações.

## 3. Configuração inicial

### No admin (feita pelo professor da disciplina)

1. Criar a organização `psicologia`;
2. Criar o usuário do dono no grupo `Dono` (*username* `psicologia:email`).

### Pelo app, logado como dono

1. Enviar o logo e a descrição (`PATCH /organizacao/`, multipart);
2. Cadastrar os psicólogos (`POST /profissionais/`) com foto, ex.: `{"nome": "Dra. Paula", "bio": "Terapia cognitivo-comportamental – CRP 00/0000"}`;
3. Cadastrar os serviços (`POST /servicos/`), cada um com imagem e os psicólogos que o realizam:

| Serviço | Duração | Preço |
|---------|---------|-------|
| Primeira conversa | 30 min | R$ 0,00 |
| Sessão individual | 50 min | R$ 150,00 |
| Sessão de casal | 80 min | R$ 250,00 |

4. Cadastrar as disponibilidades (`POST /disponibilidades/`), ex.: segunda a sexta das 09:00 às 12:00 e das 14:00 às 20:00, variando por psicólogo.

## 4. Regras específicas

- **Privacidade:** o app não pede nem guarda informações clínicas. O campo `observacoes` serve só para recados de agenda, e o app avisa isso ao paciente;
- **Sem avaliações:** notas públicas não combinam com atendimento psicológico, então o app não usa avaliações.

## 5. Telas

### Todos os perfis

| Tela | Endpoints |
|------|-----------|
| Cadastro | `POST /auth/cadastro/` com `organizacao: "psicologia"` |
| Login | `POST /auth/login/`; guarda `access` e `refresh` |
| Meu perfil (nome e foto) | `GET` e `PATCH /auth/eu/` (foto em multipart) |
| Psicólogos | `GET /profissionais/` (foto, bio, serviços) |

### Paciente

| Tela | Endpoints |
|------|-----------|
| Agendar | ver o fluxo de agendamento |
| Próximos | `GET /agendamentos/?data_inicio=<hoje>` |
| Histórico | `GET /agendamentos/?status=concluido` e `?status=cancelado` |
| Detalhe | `GET /agendamentos/{id}/`; botões "Cancelar" conforme status e permissões |

### Dono

| Tela | Endpoints |
|------|-----------|
| A confirmar | `GET /agendamentos/?status=solicitado` |
| Agenda do dia | `GET /agendamentos/?data_inicio=<dia>&data_fim=<dia>`, com filtro opcional por psicólogo (`profissional`) |
| Confirmar, concluir e cancelar | `POST /agendamentos/{id}/confirmar/`, `/concluir/` e `/cancelar/` |
| Dados do negócio (nome, descrição, logo) | `PATCH /organizacao/` |
| Psicólogos (criar, editar, desativar) | `POST` e `PATCH /profissionais/`; "desativar" é `ativo: false` |
| Serviços (criar, editar, desativar, imagem) | `POST` e `PATCH /servicos/` |
| Horários | `GET`, `POST`, `PATCH` e `DELETE /disponibilidades/?profissional=<id>` |

## 6. Fluxos

### Agendar

1. **Qual serviço?** `GET /servicos/`, com imagem, duração e preço;
2. **Com quem?** Um psicólogo específico ou "qualquer um";
3. **Quando?** Escolhe o dia e consulta `GET /horarios-livres/?servico=<id>&data=<dia>` (com `&profissional=<id>` se escolheu alguém). Mostra os horários agrupados por psicólogo;
4. **Confirmação:** `POST /agendamentos/` com `servico`, `profissional`, `inicio` (um dos horários retornados) e `observacoes` opcional (ex.: "prefiro sessões no fim da tarde");
5. Aparece em "Próximos" como **solicitado**.

Se o horário for ocupado antes, a API responde **400** em `inicio`. O app mostra a mensagem e volta à escolha do horário.

### Ciclo de vida

```
solicitado ──(dono confirma)──> confirmado ──(dono conclui)──> concluido
     │                              │
     └──(cliente ou dono cancela)───┴──> cancelado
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
- [ ] Dono: a confirmar, agenda do dia, confirmar, concluir e cancelar;
- [ ] Dono: dados do negócio, psicólogos, serviços e horários, com envio de imagens;
- [ ] Interface guiada por `permissoes`, sem testar o nome do grupo;
- [ ] Tratamento dos erros 400, 401, 403, 404 e 429.
