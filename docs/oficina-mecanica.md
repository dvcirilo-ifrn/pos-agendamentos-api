# Especificação: App da Oficina Mecânica

App de exemplo para os projetos das equipes, sem nenhuma alteração na API.

Os clientes cadastram seus veículos e agendam revisões e reparos. O **administrador** da oficina gerencia os mecânicos, os serviços, os horários e a agenda.

A documentação completa dos endpoints está no Swagger (`/api/docs/`). Todos os caminhos abaixo começam com `/api`.

## 1. Perfis de usuário

| Perfil | Grupo | O que faz |
|--------|-------|-----------|
| Cliente | `Cliente` | cadastra seus veículos; agenda, cancela e avalia |
| Administrador | `Administrador` | gerencia o negócio, os mecânicos, os serviços e os horários; confirma, conclui e cancela |

O app decide o que mostrar a partir de `permissoes` em `GET /auth/eu/`, e não pelo nome do grupo.

## 2. Como os conceitos da API são usados

| No app | Na API |
|--------|--------|
| Oficina | **organização** |
| Mecânico | **recurso** |
| Serviços oferecidos | **serviços** |
| Horários de atendimento de cada mecânico | **disponibilidades** |
| Veículo | **atendido** |
| Serviço agendado | **agendamento** |
| Avaliação do serviço agendado | **nota** e **comentário** do agendamento |

O app mostra "Mecânico" onde a API diz "recurso".

## 3. Configuração inicial

### No admin (feita pelo professor da disciplina)

1. Criar a organização `oficina-mecanica`;
2. Criar o usuário do administrador no grupo `Administrador` (*username* `oficina-mecanica:email`).

### Pelo app, logado como administrador

1. Enviar o logo e a descrição (`PATCH /organizacao/`, multipart);
2. Cadastrar os mecânicos (`POST /recursos/`) com foto, ex.: `{"nome": "Roberto", "bio": "Motor e suspensão"}`;
3. Cadastrar os serviços (`POST /servicos/`), cada um com imagem e os mecânicos que o realizam:

| Serviço | Duração | Preço |
|---------|---------|-------|
| Diagnóstico | 45 min | R$ 100,00 |
| Troca de óleo | 30 min | R$ 120,00 |
| Alinhamento e balanceamento | 60 min | R$ 150,00 |
| Revisão completa | 120 min | R$ 300,00 |

4. Cadastrar as disponibilidades (`POST /disponibilidades/`), ex.: segunda a sexta das 08:00 às 12:00 e das 13:00 às 18:00.

## 4. Veículos

Cada veículo é um **atendido** do cliente, com `tipo: "carro"` ou `tipo: "moto"` e foto.

Os dados ficam em `atributos` (JSON livre). Formato adotado pelo app:

```json
{
  "placa": "ABC1D23",
  "marca": "Fiat",
  "modelo": "Argo",
  "ano": 2020,
  "quilometragem": 45000
}
```

Todo serviço agendado é para um veículo: o app exige o campo `atendido` ao agendar.

## 5. Telas

### Todos os perfis

| Tela | Endpoints |
|------|-----------|
| Cadastro | `POST /auth/cadastro/` com `organizacao: "oficina-mecanica"` |
| Login | `POST /auth/login/`; guarda `access` e `refresh` |
| Meu perfil (nome e foto) | `GET` e `PATCH /auth/eu/` (foto em multipart) |
| Mecânicos | `GET /recursos/` (foto, bio, serviços) |
| Avaliações de um mecânico | `GET /avaliacoes/?recurso=<id>` (paginado) |

### Cliente

| Tela | Endpoints |
|------|-----------|
| Meus veículos (lista com fotos) | `GET /atendidos/` |
| Novo / editar veículo | `POST` e `PATCH /atendidos/` (foto em multipart, `atributos` em JSON) |
| Remover veículo | `DELETE /atendidos/{id}/` |
| Agendar | ver o fluxo de agendamento |
| Próximos | `GET /agendamentos/?data_inicio=<hoje>` |
| Histórico | `GET /agendamentos/?status=concluido` e `?status=cancelado` |
| Detalhe | `GET /agendamentos/{id}/`; botões "Cancelar" e "Avaliar" conforme status e permissões |

### Administrador

| Tela | Endpoints |
|------|-----------|
| A confirmar | `GET /agendamentos/?status=solicitado` |
| Agenda do dia | `GET /agendamentos/?data_inicio=<dia>&data_fim=<dia>`, com filtro opcional por mecânico (`recurso`) |
| Ficha do veículo | `GET /atendidos/{id}/` |
| Confirmar, concluir e cancelar | `POST /agendamentos/{id}/confirmar/`, `/concluir/` e `/cancelar/` |
| Dados do negócio (nome, descrição, logo) | `PATCH /organizacao/` |
| Mecânicos (criar, editar, desativar) | `POST` e `PATCH /recursos/`; "desativar" é `ativo: false` |
| Serviços (criar, editar, desativar, imagem) | `POST` e `PATCH /servicos/` |
| Horários | `GET`, `POST`, `PATCH` e `DELETE /disponibilidades/?recurso=<id>` |

## 6. Fluxos

### Agendar

1. **Para qual veículo?** Escolhe da lista, ou cadastra um novo;
2. **Qual serviço?** `GET /servicos/`, com imagem, duração e preço;
3. **Com quem?** Um mecânico específico ou "qualquer um";
4. **Quando?** Escolhe o dia e consulta `GET /horarios-livres/?servico=<id>&data=<dia>` (com `&recurso=<id>` se escolheu alguém). Mostra os horários agrupados por mecânico;
5. **Confirmação:** `POST /agendamentos/` com `servico`, `recurso`, `atendido`, `inicio` (um dos horários retornados) e `observacoes` opcional (ex.: "barulho na suspensão dianteira");
6. Aparece em "Próximos" como **solicitado**.

Se o horário for ocupado antes, a API responde **400** em `inicio`. O app mostra a mensagem e volta à escolha do horário.

### Ciclo de vida

```
solicitado ──(administrador confirma)──> confirmado ──(administrador conclui)──> concluido ──(cliente avalia)
     │                                   │
     └───────────────────────────────────┴──> cancelado (cliente ou administrador cancela)
```

### Avaliar

Em um serviço agendado `concluido` ainda sem `nota`, o app mostra "Avaliar": uma nota de 1 a 5 e um comentário, enviados com `POST /agendamentos/{id}/avaliar/`. A avaliação aparece no perfil do mecânico.

## 7. Regras de interface por permissão

| Elemento | Aparece se `permissoes` contém |
|----------|--------------------------------|
| Botão "Confirmar" | `api.confirmar_agendamento` e status `solicitado` |
| Botão "Concluir" | `api.concluir_agendamento` e status `confirmado` |
| Botão "Cancelar" | `api.cancelar_agendamento` e status `solicitado` ou `confirmado` |
| Botão "Avaliar" | `api.avaliar_agendamento`, status `concluido` e `nota` vazia |
| Menu "Meus veículos" | `api.add_atendido` |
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
- [ ] Meus veículos: cadastro com foto e atributos;
- [ ] Agendamento completo usando `horarios-livres`, com e sem mecânico escolhido;
- [ ] Próximos e histórico, com paginação;
- [ ] Administrador: a confirmar, agenda do dia, confirmar, concluir e cancelar;
- [ ] Administrador: dados do negócio, mecânicos, serviços e horários, com envio de imagens;
- [ ] Avaliação e avaliações no perfil do mecânico;
- [ ] Interface guiada por `permissoes`, sem testar o nome do grupo;
- [ ] Tratamento dos erros 400, 401, 403, 404 e 429.
