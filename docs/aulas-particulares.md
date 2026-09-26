# Especificação: App de Aulas Particulares

App de exemplo para os projetos das equipes, sem nenhuma alteração na API.

Os responsáveis cadastram os filhos e agendam aulas de reforço com professores. Adultos também podem agendar aulas para si. O **administrador** gerencia os professores, as disciplinas, os horários e a agenda.

A documentação completa dos endpoints está no Swagger (`/api/docs/`). Todos os caminhos abaixo começam com `/api`.

## 1. Perfis de usuário

| Perfil | Grupo | O que faz |
|--------|-------|-----------|
| Responsável / aluno | `Cliente` | cadastra seus alunos; agenda, cancela e avalia |
| Administrador | `Administrador` | gerencia o negócio, os professores, os serviços e os horários; confirma, conclui e cancela |

O app decide o que mostrar a partir de `permissoes` em `GET /auth/eu/`, e não pelo nome do grupo.

## 2. Como os conceitos da API são usados

| No app | Na API |
|--------|--------|
| Escola de reforço | **organização** |
| Professor | **recurso** |
| Serviços oferecidos | **serviços** |
| Horários de atendimento de cada professor | **disponibilidades** |
| Aluno | **atendido** |
| Aula | **agendamento** |
| Avaliação da aula | **nota** e **comentário** do agendamento |

O app mostra "Professor" onde a API diz "recurso".

## 3. Configuração inicial

### No admin (feita pelo professor da disciplina)

1. Criar a organização `aulas-particulares`;
2. Criar o usuário do administrador no grupo `Administrador` (*username* `aulas-particulares:email`).

### Pelo app, logado como administrador

1. Enviar o logo e a descrição (`PATCH /organizacao/`, multipart);
2. Cadastrar os professores (`POST /recursos/`) com foto, ex.: `{"nome": "Prof. Marcos", "bio": "Matemática e física para ensino fundamental e médio"}`;
3. Cadastrar os serviços (`POST /servicos/`), cada um com imagem e os professores que o realizam:

| Serviço | Duração | Preço |
|---------|---------|-------|
| Aula de matemática | 60 min | R$ 80,00 |
| Aula de português | 60 min | R$ 80,00 |
| Aula de inglês | 60 min | R$ 90,00 |

4. Cadastrar as disponibilidades (`POST /disponibilidades/`), ex.: segunda a sexta das 14:00 às 20:00 e sábado das 08:00 às 12:00, variando por professor.

## 4. Alunos

O responsável cadastra cada filho como **atendido**, com `tipo: "filho"`. Um adulto que estuda para si agenda sem atendido.

Os dados ficam em `atributos` (JSON livre). Formato adotado pelo app:

```json
{
  "serie": "7º ano",
  "escola": "Escola Estadual X",
  "dificuldades": "frações e porcentagem"
}
```

## 5. Regras específicas

- **Disciplinas são serviços:** cada professor realiza apenas os serviços das disciplinas que ensina.

## 6. Telas

### Todos os perfis

| Tela | Endpoints |
|------|-----------|
| Cadastro | `POST /auth/cadastro/` com `organizacao: "aulas-particulares"` |
| Login | `POST /auth/login/`; guarda `access` e `refresh` |
| Meu perfil (nome e foto) | `GET` e `PATCH /auth/eu/` (foto em multipart) |
| Professores | `GET /recursos/` (foto, bio, serviços) |
| Avaliações de um professor | `GET /avaliacoes/?recurso=<id>` (paginado) |

### Responsável / aluno

| Tela | Endpoints |
|------|-----------|
| Meus alunos (lista com fotos) | `GET /atendidos/` |
| Novo / editar aluno | `POST` e `PATCH /atendidos/` (foto em multipart, `atributos` em JSON) |
| Remover aluno | `DELETE /atendidos/{id}/` |
| Agendar | ver o fluxo de agendamento |
| Próximos | `GET /agendamentos/?data_inicio=<hoje>` |
| Histórico | `GET /agendamentos/?status=concluido` e `?status=cancelado` |
| Detalhe | `GET /agendamentos/{id}/`; botões "Cancelar" e "Avaliar" conforme status e permissões |

### Administrador

| Tela | Endpoints |
|------|-----------|
| A confirmar | `GET /agendamentos/?status=solicitado` |
| Agenda do dia | `GET /agendamentos/?data_inicio=<dia>&data_fim=<dia>`, com filtro opcional por professor (`recurso`) |
| Ficha do aluno | `GET /atendidos/{id}/` |
| Confirmar, concluir e cancelar | `POST /agendamentos/{id}/confirmar/`, `/concluir/` e `/cancelar/` |
| Dados do negócio (nome, descrição, logo) | `PATCH /organizacao/` |
| Professores (criar, editar, desativar) | `POST` e `PATCH /recursos/`; "desativar" é `ativo: false` |
| Serviços (criar, editar, desativar, imagem) | `POST` e `PATCH /servicos/` |
| Horários | `GET`, `POST`, `PATCH` e `DELETE /disponibilidades/?recurso=<id>` |

## 7. Fluxos

### Agendar

1. **Para quem?** "Eu" (sem atendido) ou um aluno da lista;
2. **Qual serviço?** `GET /servicos/`, com imagem, duração e preço;
3. **Com quem?** Um professor específico ou "qualquer um";
4. **Quando?** Escolhe o dia e consulta `GET /horarios-livres/?servico=<id>&data=<dia>` (com `&recurso=<id>` se escolheu alguém). Mostra os horários agrupados por professor;
5. **Confirmação:** `POST /agendamentos/` com `servico`, `recurso`, `atendido`, `inicio` (um dos horários retornados) e `observacoes` opcional (ex.: "prova de frações na sexta");
6. Aparece em "Próximos" como **solicitado**.

Se o horário for ocupado antes, a API responde **400** em `inicio`. O app mostra a mensagem e volta à escolha do horário.

### Ciclo de vida

```
solicitado ──(administrador confirma)──> confirmado ──(administrador conclui)──> concluido ──(cliente avalia)
     │                                   │
     └───────────────────────────────────┴──> cancelado (cliente ou administrador cancela)
```

### Avaliar

Em uma aula `concluido` ainda sem `nota`, o app mostra "Avaliar": uma nota de 1 a 5 e um comentário, enviados com `POST /agendamentos/{id}/avaliar/`. A avaliação aparece no perfil do professor.

## 8. Regras de interface por permissão

| Elemento | Aparece se `permissoes` contém |
|----------|--------------------------------|
| Botão "Confirmar" | `api.confirmar_agendamento` e status `solicitado` |
| Botão "Concluir" | `api.concluir_agendamento` e status `confirmado` |
| Botão "Cancelar" | `api.cancelar_agendamento` e status `solicitado` ou `confirmado` |
| Botão "Avaliar" | `api.avaliar_agendamento`, status `concluido` e `nota` vazia |
| Menu "Meus alunos" | `api.add_atendido` |
| Menu "Agendar" | `api.add_agendamento` |
| Menu "Administração" | `api.change_organizacao` |

Mesmo com os botões escondidos, a API recusa a ação com **403**. Esconder é só para a interface ficar mais clara.

## 9. Tratamento de erros

| Resposta | O app faz |
|----------|-----------|
| **400** | Mostra as mensagens de cada campo ao lado do campo (`{"campo": ["mensagem"]}`) |
| **401** | Tenta `POST /auth/renovar/` com o `refresh`. Se falhar, volta para o login |
| **403** | Mostra "Você não tem permissão para esta ação" |
| **404** | Mostra "Não encontrado" e volta para a lista |
| **429** | Mostra "Muitas tentativas, aguarde um minuto" |

## 10. Critérios de aceitação

- [ ] Cadastro, login, renovação automática do token e logout;
- [ ] Logo do negócio e foto do usuário;
- [ ] Meus alunos: cadastro com foto e atributos;
- [ ] Agendamento completo usando `horarios-livres`, com e sem professor escolhido;
- [ ] Próximos e histórico, com paginação;
- [ ] Administrador: a confirmar, agenda do dia, confirmar, concluir e cancelar;
- [ ] Administrador: dados do negócio, professores, serviços e horários, com envio de imagens;
- [ ] Avaliação e avaliações no perfil do professor;
- [ ] Interface guiada por `permissoes`, sem testar o nome do grupo;
- [ ] Tratamento dos erros 400, 401, 403, 404 e 429.
