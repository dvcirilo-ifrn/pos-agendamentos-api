# Especificação: App da Clínica Odontológica

App de exemplo para os projetos das equipes, sem nenhuma alteração na API.

Os pacientes agendam avaliações, limpezas e tratamentos, para si ou para seus dependentes. O **administrador** da clínica gerencia os dentistas, os serviços, os horários e a agenda.

A documentação completa dos endpoints está no Swagger (`/api/docs/`). Todos os caminhos abaixo começam com `/api`.

## 1. Perfis de usuário

| Perfil | Grupo | O que faz |
|--------|-------|-----------|
| Paciente | `Cliente` | cadastra seus dependentes; agenda, cancela e avalia |
| Administrador | `Administrador` | gerencia o negócio, os dentistas, os serviços e os horários; confirma, conclui e cancela |

O app decide o que mostrar a partir de `permissoes` em `GET /auth/eu/`, e não pelo nome do grupo.

## 2. Como os conceitos da API são usados

| No app | Na API |
|--------|--------|
| Clínica | **organização** |
| Dentista | **recurso** |
| Serviços oferecidos | **serviços** |
| Horários de atendimento de cada dentista | **disponibilidades** |
| Dependente | **atendido** |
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
3. Cadastrar os serviços (`POST /servicos/`), cada um com imagem e os dentistas que o realizam:

| Serviço | Duração | Preço |
|---------|---------|-------|
| Avaliação | 30 min | R$ 0,00 |
| Limpeza | 45 min | R$ 150,00 |
| Restauração | 60 min | R$ 250,00 |
| Clareamento | 90 min | R$ 600,00 |

4. Cadastrar as disponibilidades (`POST /disponibilidades/`), ex.: segunda a sexta das 08:00 às 12:00 e das 13:00 às 18:00, variando por dentista.

## 4. Dependentes

O paciente agenda para si (sem atendido) ou para um **dependente**, cadastrado como atendido com `tipo: "dependente"`.

Os dados ficam em `atributos` (JSON livre). Formato adotado pelo app:

```json
{
  "data_nascimento": "2016-02-14",
  "parentesco": "filha",
  "convenio": "Odonto Y"
}
```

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
| Meus dependentes (lista com fotos) | `GET /atendidos/` |
| Novo / editar dependente | `POST` e `PATCH /atendidos/` (foto em multipart, `atributos` em JSON) |
| Remover dependente | `DELETE /atendidos/{id}/` |
| Agendar | ver o fluxo de agendamento |
| Próximos | `GET /agendamentos/?data_inicio=<hoje>` |
| Histórico | `GET /agendamentos/?status=concluido` e `?status=cancelado` |
| Detalhe | `GET /agendamentos/{id}/`; botões "Cancelar" e "Avaliar" conforme status e permissões |

### Administrador

| Tela | Endpoints |
|------|-----------|
| A confirmar | `GET /agendamentos/?status=solicitado` |
| Agenda do dia | `GET /agendamentos/?data_inicio=<dia>&data_fim=<dia>`, com filtro opcional por dentista (`recurso`) |
| Ficha do dependente | `GET /atendidos/{id}/` |
| Confirmar, concluir e cancelar | `POST /agendamentos/{id}/confirmar/`, `/concluir/` e `/cancelar/` |
| Dados do negócio (nome, descrição, logo) | `PATCH /organizacao/` |
| Dentistas (criar, editar, desativar) | `POST` e `PATCH /recursos/`; "desativar" é `ativo: false` |
| Serviços (criar, editar, desativar, imagem) | `POST` e `PATCH /servicos/` |
| Horários | `GET`, `POST`, `PATCH` e `DELETE /disponibilidades/?recurso=<id>` |

## 6. Fluxos

### Agendar

1. **Para quem?** "Eu" (sem atendido) ou um dependente da lista;
2. **Qual serviço?** `GET /servicos/`, com imagem, duração e preço;
3. **Com quem?** Um dentista específico ou "qualquer um";
4. **Quando?** Escolhe o dia e consulta `GET /horarios-livres/?servico=<id>&data=<dia>` (com `&recurso=<id>` se escolheu alguém). Mostra os horários agrupados por dentista;
5. **Confirmação:** `POST /agendamentos/` com `servico`, `recurso`, `atendido`, `inicio` (um dos horários retornados) e `observacoes` opcional (ex.: "dor ao mastigar do lado esquerdo");
6. Aparece em "Próximos" como **solicitado**.

Se o horário for ocupado antes, a API responde **400** em `inicio`. O app mostra a mensagem e volta à escolha do horário.

### Ciclo de vida

```
solicitado ──(administrador confirma)──> confirmado ──(administrador conclui)──> concluido ──(cliente avalia)
     │                                   │
     └───────────────────────────────────┴──> cancelado (cliente ou administrador cancela)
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
| Menu "Meus dependentes" | `api.add_atendido` |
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
- [ ] Meus dependentes: cadastro com foto e atributos;
- [ ] Agendamento completo usando `horarios-livres`, com e sem dentista escolhido;
- [ ] Próximos e histórico, com paginação;
- [ ] Administrador: a confirmar, agenda do dia, confirmar, concluir e cancelar;
- [ ] Administrador: dados do negócio, dentistas, serviços e horários, com envio de imagens;
- [ ] Avaliação e avaliações no perfil do dentista;
- [ ] Interface guiada por `permissoes`, sem testar o nome do grupo;
- [ ] Tratamento dos erros 400, 401, 403, 404 e 429.
