# Especificação: App da Escola de Natação

App de exemplo que usa **todos os recursos da API**, sem nenhuma alteração nela. Serve como referência de escopo para os projetos das equipes.

A Escola de Natação oferece aulas para adultos e crianças. Alunos adultos agendam aulas para si; responsáveis agendam aulas para os filhos; quem nada e tem filhos faz as duas coisas. O **administrador** da escola gerencia toda a operação: professores, serviços, horários e a agenda.

A documentação completa dos endpoints está no Swagger (`/api/docs/`). Todos os caminhos abaixo começam com `/api`.

Na API, cada professor é um **recurso**: o app mostra "Professor" onde a API diz "recurso".

## 1. Perfis de usuário

| Perfil | Grupo | O que faz |
|--------|-------|-----------|
| Aluno / responsável | `Cliente` | cadastra alunos; agenda, cancela e avalia aulas |
| Administrador | `Administrador` | gerencia a escola, os professores, os serviços e os horários; confirma, conclui e cancela aulas |

O app decide o que mostrar a partir de `permissoes` em `GET /auth/eu/`, e não pelo nome do grupo (ver seção 6).

## 2. Configuração inicial

### No admin (feita pelo professor da disciplina)

1. Criar a organização `escola-de-natacao`;
2. Criar o usuário do administrador no grupo `Administrador` (*username* `escola-de-natacao:email`).

### Pelo app, logado como administrador

1. Enviar o logo e a descrição da escola (`PATCH /organizacao/`, multipart);
2. Cadastrar os professores (`POST /recursos/`) com foto e bio;
3. Cadastrar os serviços (`POST /servicos/`), cada um com imagem e os professores que o oferecem:

| Serviço | Duração | Preço |
|---------|---------|-------|
| Aula experimental | 30 min | R$ 0,00 |
| Aula individual | 45 min | R$ 90,00 |
| Avaliação de nível | 20 min | R$ 40,00 |

4. Cadastrar as disponibilidades de cada professor (`POST /disponibilidades/`), ex.: segunda a sexta das 14:00 às 19:00 e sábado das 08:00 às 12:00, variando por professor.

## 3. Modelo de "aluno"

Todo aluno é um **atendido**, inclusive o próprio usuário. Assim a lista de alunos é uniforme e todos têm os mesmos dados.

- **Titular:** o próprio usuário, com `tipo: "titular"`. Criado automaticamente pelo app quando o usuário escolhe "Eu" pela primeira vez;
- **Dependente:** filho ou outra pessoa, com `tipo: "dependente"`.

Os dados de cada aluno ficam em `atributos` (JSON livre). Formato adotado pelo app:

```json
{
  "data_nascimento": "2018-03-10",
  "nivel": "iniciante",
  "restricoes_saude": "alergia a cloro",
  "contato_emergencia": {"nome": "Maria", "telefone": "84999990000"}
}
```

`nivel` é um de: `iniciante`, `intermediario`, `avancado`.

## 4. Telas

### 4.1 Todos os perfis

| Tela | Endpoints |
|------|-----------|
| Entrada (logo e nome da escola) | `GET /organizacao/` após o login; antes dele, o app usa um logo local |
| Cadastro | `POST /auth/cadastro/` com `organizacao: "escola-de-natacao"` |
| Login | `POST /auth/login/`; guarda `access` e `refresh` |
| Meu perfil (nome e foto) | `GET` e `PATCH /auth/eu/` (foto em multipart) |
| Professores | `GET /recursos/` (foto, bio, serviços) |
| Avaliações de um professor | `GET /avaliacoes/?recurso=<id>` (paginado) |

### 4.2 Aluno / responsável

| Tela | Endpoints |
|------|-----------|
| Meus alunos (lista com fotos) | `GET /atendidos/` |
| Novo aluno / editar aluno | `POST` e `PATCH /atendidos/` (foto em multipart, `atributos` em JSON) |
| Remover aluno | `DELETE /atendidos/{id}/` |
| Agendar aula | ver fluxo 5.2 |
| Próximas aulas | `GET /agendamentos/?data_inicio=<hoje>` |
| Histórico | `GET /agendamentos/?status=concluido` e `?status=cancelado` |
| Detalhe da aula | `GET /agendamentos/{id}/`; botões "Cancelar" e "Avaliar" conforme status e permissões |

### 4.3 Administrador

| Tela | Endpoints |
|------|-----------|
| Aulas a confirmar | `GET /agendamentos/?status=solicitado` |
| Agenda do dia | `GET /agendamentos/?data_inicio=<dia>&data_fim=<dia>`, com filtro opcional por professor (`recurso`) |
| Ficha do aluno | `GET /atendidos/{id}/` (restrições de saúde e contato de emergência) |
| Confirmar, concluir e cancelar aulas | `POST /agendamentos/{id}/confirmar/`, `/concluir/` e `/cancelar/` |
| Dados da escola (nome, descrição, logo) | `PATCH /organizacao/` |
| Professores (criar, editar, desativar) | `POST` e `PATCH /recursos/`; "desativar" é `ativo: false` |
| Serviços (criar, editar, desativar, imagem) | `POST` e `PATCH /servicos/` |
| Horários dos professores | `GET`, `POST`, `PATCH` e `DELETE /disponibilidades/?recurso=<id>` |

## 5. Fluxos

### 5.1 Primeiro acesso do aluno

1. Cadastro e login;
2. A tela "Meus alunos" está vazia e oferece "Sou eu quem vai nadar" (cria o titular) e "Adicionar dependente".

### 5.2 Agendar uma aula

1. **Para quem?** Escolhe um aluno da lista. A opção "Eu" usa o titular, criando-o se ainda não existir;
2. **Qual aula?** `GET /servicos/`, com imagem, duração e preço;
3. **Com quem?** Um professor específico ou "qualquer professor";
4. **Quando?** Escolhe o dia e consulta `GET /horarios-livres/?servico=<id>&data=<dia>` (com `&recurso=<id>` se escolheu um professor). Mostra os horários agrupados por professor;
5. **Confirmação:** `POST /agendamentos/` com `servico`, `recurso`, `atendido`, `inicio` (um dos horários retornados) e `observacoes` opcional (ex.: "primeira aula, tem medo de água");
6. A aula aparece em "Próximas aulas" como **solicitada**.

Se outra pessoa reservar o mesmo horário antes, a API responde **400** em `inicio`. O app mostra a mensagem e volta ao passo 4.

### 5.3 Ciclo de vida da aula

```
solicitado ──(administrador confirma)──> confirmado ──(administrador conclui)──> concluido ──(aluno avalia)
     │                                   │
     └───────────────────────────────────┴──> cancelado (aluno ou administrador cancela)
```

### 5.4 Avaliar

Em uma aula `concluido` ainda sem `nota`, o app mostra "Avaliar": uma nota de 1 a 5 e um comentário, enviados com `POST /agendamentos/{id}/avaliar/`. A avaliação aparece no perfil do professor.

## 6. Regras de interface por permissão

| Elemento | Aparece se `permissoes` contém |
|----------|--------------------------------|
| Botão "Confirmar" | `api.confirmar_agendamento` e status `solicitado` |
| Botão "Concluir" | `api.concluir_agendamento` e status `confirmado` |
| Botão "Cancelar" | `api.cancelar_agendamento` e status `solicitado` ou `confirmado` |
| Botão "Avaliar" | `api.avaliar_agendamento`, status `concluido` e `nota` vazia |
| Menu "Meus alunos" / "Agendar" | `api.add_atendido` / `api.add_agendamento` |
| Menu "Administração" | `api.change_organizacao` |

Mesmo com os botões escondidos, a API recusa a ação com **403**. Esconder é só para a interface ficar mais clara.

## 7. Tratamento de erros

| Resposta | O app faz |
|----------|-----------|
| **400** | Mostra as mensagens de cada campo ao lado do campo (`{"campo": ["mensagem"]}`) |
| **401** | Tenta `POST /auth/renovar/` com o `refresh`. Se falhar, volta para o login |
| **403** | Mostra "Você não tem permissão para esta ação" |
| **404** | Mostra "Não encontrado" e volta para a lista |
| **429** | Mostra "Muitas tentativas, aguarde um minuto" |

## 8. Critérios de aceitação

- [ ] Cadastro, login, renovação automática do token e logout;
- [ ] Logo da escola e foto do usuário;
- [ ] Alunos: titular e dependentes, com foto e atributos;
- [ ] Agendamento completo usando `horarios-livres`, com e sem professor escolhido;
- [ ] Próximas aulas e histórico, com paginação;
- [ ] Administrador: aulas a confirmar, agenda do dia, confirmar, concluir e cancelar;
- [ ] Administrador: dados da escola, professores, serviços e horários, com envio de imagens;
- [ ] Avaliação de aulas e avaliações no perfil do professor;
- [ ] Interface guiada por `permissoes`, sem testar o nome do grupo;
- [ ] Tratamento dos erros 400, 401, 403, 404 e 429.

## 9. Desafios extras (para discussão)

A API não tem recursos para estas situações. São bons temas para discutir como ela poderia evoluir:

- **Aulas semanais recorrentes:** hoje cada aula é agendada separadamente;
- **Aulas em grupo:** um professor só pode ter um agendamento por horário;
- **Raias ou piscinas como recurso:** limitar quantas aulas acontecem ao mesmo tempo na escola;
- **Lembretes:** avisar o aluno um dia antes da aula.
