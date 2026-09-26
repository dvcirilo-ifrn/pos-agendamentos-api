# Especificação: App do Laboratório de Informática

App de exemplo para reservar lugares em um laboratório de informática, sem nenhuma alteração na API.

Os alunos reservam horários para usar os computadores do laboratório. Cada horário tem um número limitado de lugares: a quantidade de computadores. O **coordenador** do laboratório (usuário do grupo `Administrador`) gerencia os horários e as reservas.

A documentação completa dos endpoints está no Swagger (`/api/docs/`). Todos os caminhos abaixo começam com `/api`.

## 1. Perfis de usuário

| Perfil | Grupo | O que faz |
|--------|-------|-----------|
| Aluno | `Cliente` | reserva e cancela horários no laboratório |
| Coordenador | `Administrador` | gerencia o laboratório, os horários de funcionamento e as reservas |

O app decide o que mostrar a partir de `permissoes` em `GET /auth/eu/`, e não pelo nome do grupo.

## 2. Como os conceitos da API são usados

| No laboratório | Na API |
|----------------|--------|
| Laboratório | um **recurso** com `capacidade` igual ao número de computadores |
| Tempo de uso (1 hora, 2 horas) | **serviços** |
| Horário de funcionamento | **disponibilidades** do laboratório |
| Reserva | **agendamento** |

O app mostra "Laboratório" onde a API diz "recurso". Atendidos e avaliações não são usados.

## 3. Configuração inicial

### No admin (feita pelo professor da disciplina)

1. Criar a organização `laboratorio-de-informatica`;
2. Criar o usuário do coordenador no grupo `Administrador` (*username* `laboratorio-de-informatica:email`).

### Pelo app, logado como coordenador

1. Enviar o logo e a descrição (`PATCH /organizacao/`, multipart);
2. Cadastrar o laboratório (`POST /recursos/`), ex.: `{"nome": "Laboratório 1", "capacidade": 30, "bio": "30 computadores com Linux"}`, com foto;
3. Cadastrar os serviços (`POST /servicos/`), com o laboratório em `profissionais`:

| Serviço | Duração |
|---------|---------|
| Uso por 1 hora | 60 min |
| Uso por 2 horas | 120 min |

4. Cadastrar o horário de funcionamento (`POST /disponibilidades/`), ex.: segunda a sexta das 08:00 às 12:00 e das 13:00 às 18:00.

## 4. Regras

- **Lugares:** o laboratório aceita até `capacidade` reservas ativas (`solicitado` ou `confirmado`) ao mesmo tempo. A API recusa a reserva quando não há lugar;
- **Um lugar por aluno:** o aluno não pode ter duas reservas ativas em horários que se sobrepõem. A API recusa com **400** em `inicio`;
- **Blocos de horário:** as reservas começam sempre na hora cheia (08:00, 09:00...). A API sugere horários a cada 15 minutos; o app mostra apenas os de hora cheia.

## 5. Telas

### 5.1 Todos os perfis

| Tela | Endpoints |
|------|-----------|
| Cadastro | `POST /auth/cadastro/` com `organizacao: "laboratorio-de-informatica"` |
| Login | `POST /auth/login/`; guarda `access` e `refresh` |
| Meu perfil (nome e foto) | `GET` e `PATCH /auth/eu/` (foto em multipart) |

### 5.2 Aluno

| Tela | Endpoints |
|------|-----------|
| Reservar | ver fluxo 6.1 |
| Minhas reservas | `GET /agendamentos/?data_inicio=<hoje>` |
| Histórico | `GET /agendamentos/?status=concluido` e `?status=cancelado` |
| Cancelar reserva | `POST /agendamentos/{id}/cancelar/` |

### 5.3 Coordenador

| Tela | Endpoints |
|------|-----------|
| Reservas a confirmar | `GET /agendamentos/?status=solicitado` |
| Ocupação do dia | `GET /agendamentos/?data_inicio=<dia>&data_fim=<dia>`; o app agrupa por horário e mostra "ocupados / capacidade" |
| Confirmar, concluir e cancelar reservas | `POST /agendamentos/{id}/confirmar/`, `/concluir/` e `/cancelar/` |
| Laboratório (nome, foto, capacidade, desativar) | `PATCH /recursos/{id}/` |
| Serviços | `POST` e `PATCH /servicos/` |
| Horário de funcionamento | `GET`, `POST`, `PATCH` e `DELETE /disponibilidades/` |

## 6. Fluxos

### 6.1 Reservar

1. **Quanto tempo?** Escolhe o serviço (`GET /servicos/`);
2. **Quando?** Escolhe o dia e consulta `GET /horarios-livres/?servico=<id>&data=<dia>`. O app mostra os horários de hora cheia que vieram na resposta: são os que ainda têm lugar;
3. **Confirmação:** `POST /agendamentos/` com `servico`, `recurso` (o laboratório) e `inicio`;
4. A reserva aparece em "Minhas reservas" como **solicitada**.

Se os lugares acabarem antes da confirmação, a API responde **400** em `inicio`. O app mostra a mensagem e volta ao passo 2.

### 6.2 Ciclo de vida da reserva

```
solicitado ──(coordenador confirma)──> confirmado ──(coordenador conclui)──> concluido
     │                                     │
     └──(aluno ou coordenador cancela)─────┴──> cancelado
```

O coordenador cancela as reservas de quem não compareceu.

## 7. Regras de interface por permissão

| Elemento | Aparece se `permissoes` contém |
|----------|--------------------------------|
| Botão "Confirmar" | `api.confirmar_agendamento` e status `solicitado` |
| Botão "Concluir" | `api.concluir_agendamento` e status `confirmado` |
| Botão "Cancelar" | `api.cancelar_agendamento` e status `solicitado` ou `confirmado` |
| Menu "Reservar" | `api.add_agendamento` |
| Menu "Administração" | `api.change_organizacao` |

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
- [ ] Reserva usando `horarios-livres`, mostrando só horários de hora cheia com lugar;
- [ ] Minhas reservas, histórico e cancelamento;
- [ ] Coordenador: reservas a confirmar, ocupação do dia, confirmar, concluir e cancelar;
- [ ] Coordenador: laboratório (com capacidade), serviços e horário de funcionamento;
- [ ] Interface guiada por `permissoes`, sem testar o nome do grupo;
- [ ] Tratamento dos erros 400, 401, 403, 404 e 429.
