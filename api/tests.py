import re
import shutil
import tempfile
from datetime import datetime, time, timedelta
from io import BytesIO

from django.contrib.auth.models import Group, Permission
from django.core.cache import cache
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode
from PIL import Image
from rest_framework.test import APITestCase

from .models import (
    Agendamento,
    Disponibilidade,
    Organizacao,
    Recurso,
    Servico,
    User,
)

MEDIA_TESTE = tempfile.mkdtemp()


def proxima_segunda():
    data = timezone.localdate() + timedelta(days=60)
    return data + timedelta(days=(7 - data.weekday()) % 7)


def horario(data, hora, minuto=0):
    return timezone.make_aware(datetime.combine(data, time(hora, minuto)))


def imagem_png(nome="foto.png"):
    arquivo = BytesIO()
    Image.new("RGB", (8, 8), "red").save(arquivo, "PNG")
    return SimpleUploadedFile(nome, arquivo.getvalue(), content_type="image/png")


def ids(resposta):
    return [item["id"] for item in resposta.data["results"]]


class BaseTestCase(APITestCase):
    fixtures = ["testes"]

    @classmethod
    def setUpTestData(cls):
        cls.organizacao = Organizacao.objects.get(slug="exemplo")
        cls.administrador = User.objects.get(username="exemplo:admin@exemplo.com")
        cls.cliente = User.objects.get(username="exemplo:cliente@exemplo.com")
        cls.ana = Recurso.objects.get(nome="Ana Souza")
        cls.bruno = Recurso.objects.get(nome="Bruno Lima")
        cls.carla = Recurso.objects.get(nome="Carla Dias")
        cls.rapido = Servico.objects.get(nome="Atendimento rápido")
        cls.retorno = Servico.objects.get(nome="Retorno")
        cls.segunda = proxima_segunda()

    def setUp(self):
        cache.clear()

    @staticmethod
    def criar_usuario(organizacao, email, grupo, senha="exemplo123"):
        usuario = User.objects.create_user(
            username=f"{organizacao.slug}:{email}",
            email=email,
            password=senha,
            first_name=email.split("@")[0],
            organizacao=organizacao,
        )
        usuario.groups.add(Group.objects.get(name=grupo))
        return usuario

    def entrar(self, usuario):
        self.client.force_authenticate(user=usuario)

    def agendar(self, inicio, servico=None, recurso=None, **extra):
        dados = {
            "servico": (servico or self.rapido).id,
            "recurso": (recurso or self.ana).id,
            "inicio": inicio.isoformat(),
            **extra,
        }
        return self.client.post("/api/agendamentos/", dados, format="json")

    def criar_agendamento(self, inicio, cliente=None, recurso=None, status=Agendamento.SOLICITADO):
        recurso = recurso or self.ana
        return Agendamento.objects.create(
            organizacao=self.organizacao,
            servico=self.rapido,
            recurso=recurso,
            cliente=cliente or self.cliente,
            inicio=inicio,
            fim=inicio + timedelta(minutes=self.rapido.duracao_min),
            status=status,
        )


class OutraOrganizacaoMixin:
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.outra = Organizacao.objects.create(nome="Outra", slug="outra")
        cls.administrador_outra = BaseTestCase.criar_usuario(cls.outra, "admin@outra.com", "Administrador")
        cls.recurso_outra = Recurso.objects.create(organizacao=cls.outra, nome="Prof Outra")
        cls.servico_outra = Servico.objects.create(
            organizacao=cls.outra, nome="Serviço Outra", duracao_min=30, preco=10
        )
        cls.servico_outra.recursos.add(cls.recurso_outra)


class AutenticacaoTests(BaseTestCase):
    def login(self, email, senha="exemplo123", organizacao="exemplo"):
        dados = {"organizacao": organizacao, "email": email, "senha": senha}
        return self.client.post("/api/auth/login/", dados, format="json")

    def cadastrar(self, email, senha="umaSenhaForte123", organizacao="exemplo"):
        dados = {"organizacao": organizacao, "nome": "Maria", "email": email, "senha": senha}
        return self.client.post("/api/auth/cadastro/", dados, format="json")

    def test_cadastro_cria_cliente(self):
        resposta = self.cadastrar("Maria@Email.com")
        self.assertEqual(resposta.status_code, 201)
        self.assertNotIn("senha", resposta.data)
        usuario = User.objects.get(id=resposta.data["id"])
        self.assertEqual(usuario.email, "maria@email.com")
        self.assertEqual(usuario.organizacao, self.organizacao)
        self.assertEqual(list(usuario.groups.values_list("name", flat=True)), ["Cliente"])

    def test_cadastro_em_organizacao_inexistente(self):
        resposta = self.cadastrar("maria@email.com", organizacao="nao-existe")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("organizacao", resposta.data)

    def test_cadastro_com_senha_fraca(self):
        resposta = self.cadastrar("maria@email.com", senha="123")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("senha", resposta.data)

    def test_mesmo_email_na_mesma_organizacao(self):
        self.cadastrar("maria@email.com")
        resposta = self.cadastrar("maria@email.com", senha="outraSenhaForte456")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("email", resposta.data)

    def test_mesmo_email_em_outra_organizacao_com_outra_senha(self):
        Organizacao.objects.create(nome="Outra", slug="outra")
        self.assertEqual(self.cadastrar("maria@email.com", senha="senhaDaExemplo1").status_code, 201)
        self.assertEqual(
            self.cadastrar("maria@email.com", senha="senhaDaOutra2", organizacao="outra").status_code, 201
        )
        self.assertEqual(self.login("maria@email.com", "senhaDaExemplo1").status_code, 200)
        self.assertEqual(self.login("maria@email.com", "senhaDaOutra2", "outra").status_code, 200)
        self.assertEqual(self.login("maria@email.com", "senhaDaExemplo1", "outra").status_code, 400)

    def test_login_retorna_tokens_que_funcionam(self):
        resposta = self.login("cliente@exemplo.com")
        self.assertEqual(resposta.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resposta.data['access']}")
        self.assertEqual(self.client.get("/api/auth/eu/").status_code, 200)

    def test_login_com_senha_errada(self):
        self.assertEqual(self.login("cliente@exemplo.com", "errada").status_code, 400)

    def test_login_em_organizacao_inexistente(self):
        self.assertEqual(self.login("cliente@exemplo.com", organizacao="nao-existe").status_code, 400)

    def test_login_em_organizacao_sem_conta(self):
        Organizacao.objects.create(nome="Outra", slug="outra")
        self.assertEqual(self.login("cliente@exemplo.com", organizacao="outra").status_code, 400)

    def test_renovar_token(self):
        refresh = self.login("cliente@exemplo.com").data["refresh"]
        resposta = self.client.post("/api/auth/renovar/", {"refresh": refresh}, format="json")
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("access", resposta.data)

    def test_sem_token(self):
        self.assertEqual(self.client.get("/api/auth/eu/").status_code, 401)
        self.assertEqual(self.client.get("/api/recursos/").status_code, 401)

    def test_limite_de_tentativas_de_login(self):
        for _ in range(10):
            self.assertEqual(self.login("cliente@exemplo.com", "errada").status_code, 400)
        self.assertEqual(self.login("cliente@exemplo.com", "errada").status_code, 429)


class RedefinirSenhaTests(BaseTestCase):
    def pedir(self, email="cliente@exemplo.com", organizacao="exemplo"):
        dados = {"organizacao": organizacao, "email": email}
        return self.client.post("/api/auth/redefinir-senha/", dados, format="json")

    def link_do_email(self):
        return re.search(r"http://testserver(/redefinir-senha/\S+)", mail.outbox[-1].body).group(1)

    def test_envia_email_com_link(self):
        resposta = self.pedir("Cliente@Exemplo.com")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["cliente@exemplo.com"])
        self.assertIn(self.organizacao.nome, mail.outbox[0].subject)
        self.assertIn("/redefinir-senha/", mail.outbox[0].body)

    def test_mesma_resposta_para_email_nao_cadastrado(self):
        cadastrado = self.pedir()
        nao_cadastrado = self.pedir("ninguem@exemplo.com")
        self.assertEqual(nao_cadastrado.status_code, 200)
        self.assertEqual(nao_cadastrado.data, cadastrado.data)
        self.assertEqual(len(mail.outbox), 1)

    def test_usuario_inativo_nao_recebe(self):
        self.cliente.is_active = False
        self.cliente.save()
        self.assertEqual(self.pedir().status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_apenas_a_conta_da_organizacao_informada(self):
        outra = Organizacao.objects.create(nome="Outra", slug="outra")
        conta_outra = self.criar_usuario(outra, "cliente@exemplo.com", "Cliente", senha="senhaDaOutra123")
        self.assertEqual(self.pedir(organizacao="outra").status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        uid = self.link_do_email().split("/")[2]
        self.assertEqual(int(urlsafe_base64_decode(uid)), conta_outra.id)

    def test_fluxo_completo(self):
        self.pedir()
        link = self.link_do_email()
        pagina = self.client.get(link, follow=True)
        self.assertTrue(pagina.context["validlink"])
        nova = "umaSenhaNovaForte789"
        resposta = self.client.post(
            pagina.redirect_chain[-1][0], {"new_password1": nova, "new_password2": nova}
        )
        self.assertRedirects(resposta, "/redefinir-senha/concluido/")
        login = {"organizacao": "exemplo", "email": "cliente@exemplo.com"}
        self.assertEqual(self.client.post("/api/auth/login/", {**login, "senha": nova}, format="json").status_code, 200)
        self.assertEqual(self.client.post("/api/auth/login/", {**login, "senha": "exemplo123"}, format="json").status_code, 400)
        self.assertFalse(self.client.get(link, follow=True).context["validlink"])

    def test_senhas_diferentes_ou_fracas_sao_recusadas(self):
        self.pedir()
        pagina = self.client.get(self.link_do_email(), follow=True)
        url = pagina.redirect_chain[-1][0]
        resposta = self.client.post(url, {"new_password1": "123", "new_password2": "123"})
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.context["form"].errors)
        self.cliente.refresh_from_db()
        self.assertTrue(self.cliente.check_password("exemplo123"))

    def test_link_invalido(self):
        resposta = self.client.get("/redefinir-senha/abc/token-invalido/")
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(resposta.context["validlink"])
        self.assertContains(resposta, "Link inválido")


class AlterarSenhaTests(BaseTestCase):
    def alterar(self, senha_atual="exemplo123", nova_senha="umaSenhaNova456"):
        dados = {"senha_atual": senha_atual, "nova_senha": nova_senha}
        return self.client.post("/api/auth/alterar-senha/", dados, format="json")

    def test_altera_a_senha(self):
        self.entrar(self.cliente)
        self.assertEqual(self.alterar().status_code, 204)
        self.cliente.refresh_from_db()
        self.assertTrue(self.cliente.check_password("umaSenhaNova456"))

    def test_senha_atual_incorreta(self):
        self.entrar(self.cliente)
        resposta = self.alterar(senha_atual="errada")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("senha_atual", resposta.data)
        self.cliente.refresh_from_db()
        self.assertTrue(self.cliente.check_password("exemplo123"))

    def test_nova_senha_invalida(self):
        self.entrar(self.cliente)
        resposta = self.alterar(nova_senha="123")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("nova_senha", resposta.data)

    def test_exige_login(self):
        self.assertEqual(self.alterar().status_code, 401)


class EuTests(BaseTestCase):
    def test_dados_do_usuario_logado(self):
        self.entrar(self.cliente)
        resposta = self.client.get("/api/auth/eu/")
        self.assertEqual(resposta.data["email"], "cliente@exemplo.com")
        self.assertEqual(resposta.data["grupos"], ["Cliente"])
        self.assertEqual(resposta.data["organizacao"]["slug"], "exemplo")
        self.assertIn("api.add_agendamento", resposta.data["permissoes"])
        self.assertNotIn("api.confirmar_agendamento", resposta.data["permissoes"])

    def test_editar_nome(self):
        self.entrar(self.cliente)
        resposta = self.client.patch("/api/auth/eu/", {"nome": "Novo Nome"}, format="json")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["nome"], "Novo Nome")

    def test_email_nao_e_editavel(self):
        self.entrar(self.cliente)
        resposta = self.client.patch("/api/auth/eu/", {"email": "outro@email.com"}, format="json")
        self.assertEqual(resposta.data["email"], "cliente@exemplo.com")

    def test_put_nao_permitido(self):
        self.entrar(self.cliente)
        self.assertEqual(self.client.put("/api/auth/eu/", {"nome": "x"}, format="json").status_code, 405)


class IsolamentoTests(OutraOrganizacaoMixin, BaseTestCase):
    def test_lista_apenas_da_propria_organizacao(self):
        self.entrar(self.administrador_outra)
        self.assertEqual(ids(self.client.get("/api/recursos/")), [self.recurso_outra.id])
        self.assertEqual(ids(self.client.get("/api/servicos/")), [self.servico_outra.id])
        self.assertEqual(ids(self.client.get("/api/agendamentos/")), [])

    def test_detalhe_de_outra_organizacao_retorna_404(self):
        agendamento = Agendamento.objects.first()
        self.entrar(self.administrador_outra)
        self.assertEqual(self.client.get(f"/api/recursos/{self.ana.id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/servicos/{self.rapido.id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/agendamentos/{agendamento.id}/").status_code, 404)
        self.assertEqual(self.client.post(f"/api/agendamentos/{agendamento.id}/confirmar/").status_code, 404)

    def test_organizacao_e_a_do_usuario(self):
        self.entrar(self.administrador_outra)
        self.assertEqual(self.client.get("/api/organizacao/").data["slug"], "outra")

    def test_agendamento_nao_referencia_outra_organizacao(self):
        self.entrar(self.cliente)
        resposta = self.agendar(
            horario(self.segunda, 9), servico=self.servico_outra, recurso=self.recurso_outra
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("servico", resposta.data)
        self.assertIn("recurso", resposta.data)

    def test_servico_nao_referencia_recurso_de_outra_organizacao(self):
        self.entrar(self.administrador)
        dados = {"nome": "X", "duracao_min": 30, "preco": "10.00", "recursos": [self.recurso_outra.id]}
        resposta = self.client.post("/api/servicos/", dados, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("recursos", resposta.data)

    def test_disponibilidade_nao_referencia_recurso_de_outra_organizacao(self):
        self.entrar(self.administrador)
        dados = {"recurso": self.recurso_outra.id, "dia_semana": 0, "hora_inicio": "08:00", "hora_fim": "12:00"}
        resposta = self.client.post("/api/disponibilidades/", dados, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("recurso", resposta.data)

    def test_criacao_usa_organizacao_do_usuario(self):
        self.entrar(self.administrador_outra)
        resposta = self.client.post("/api/recursos/", {"nome": "Novo"}, format="json")
        self.assertEqual(Recurso.objects.get(id=resposta.data["id"]).organizacao, self.outra)

    def test_horarios_livres_de_servico_de_outra_organizacao(self):
        self.entrar(self.cliente)
        resposta = self.client.get("/api/horarios-livres/", {"servico": self.servico_outra.id, "data": self.segunda})
        self.assertEqual(resposta.status_code, 400)


class PermissoesTests(BaseTestCase):
    def test_catalogo_so_administrador_altera(self):
        self.entrar(self.cliente)
        self.assertEqual(self.client.post("/api/recursos/", {"nome": "X"}, format="json").status_code, 403)
        self.assertEqual(self.client.patch(f"/api/servicos/{self.rapido.id}/", {"preco": "1.00"}, format="json").status_code, 403)
        self.entrar(self.administrador)
        self.assertEqual(self.client.post("/api/recursos/", {"nome": "X"}, format="json").status_code, 201)
        self.assertEqual(self.client.patch(f"/api/servicos/{self.rapido.id}/", {"preco": "1.00"}, format="json").status_code, 200)

    def test_so_administrador_edita_organizacao(self):
        self.entrar(self.cliente)
        self.assertEqual(self.client.patch("/api/organizacao/", {"descricao": "x"}, format="json").status_code, 403)
        self.entrar(self.administrador)
        self.assertEqual(self.client.patch("/api/organizacao/", {"descricao": "x"}, format="json").status_code, 200)

    def test_todos_os_membros_leem_a_organizacao(self):
        self.entrar(self.cliente)
        self.assertEqual(self.client.get("/api/organizacao/").status_code, 200)

    def test_so_clientes_criam_agendamentos(self):
        self.entrar(self.administrador)
        self.assertEqual(self.agendar(horario(self.segunda, 9)).status_code, 403)

    def test_cliente_ve_apenas_ativos(self):
        self.carla.ativo = False
        self.carla.save()
        self.entrar(self.cliente)
        self.assertNotIn(self.carla.id, ids(self.client.get("/api/recursos/")))
        self.assertEqual(self.client.get(f"/api/recursos/{self.carla.id}/").status_code, 404)
        self.entrar(self.administrador)
        self.assertIn(self.carla.id, ids(self.client.get("/api/recursos/")))

    def test_cliente_ve_apenas_os_seus(self):
        outro = self.criar_usuario(self.organizacao, "outro@exemplo.com", "Cliente")
        agendamento = self.criar_agendamento(horario(self.segunda, 9), cliente=outro)
        self.entrar(self.cliente)
        self.assertNotIn(agendamento.id, ids(self.client.get("/api/agendamentos/")))
        self.assertEqual(self.client.post(f"/api/agendamentos/{agendamento.id}/cancelar/").status_code, 404)
        self.entrar(self.administrador)
        self.assertIn(agendamento.id, ids(self.client.get("/api/agendamentos/")))

    def test_novo_grupo_criado_no_admin(self):
        recepcao = Group.objects.create(name="Recepção")
        recepcao.permissions.add(
            Permission.objects.get(codename="confirmar_agendamento"),
            Permission.objects.get(codename="view_agendamento"),
        )
        recepcionista = self.criar_usuario(self.organizacao, "recepcao@exemplo.com", "Recepção")
        agendamento = self.criar_agendamento(horario(self.segunda, 9))
        self.entrar(recepcionista)
        self.assertEqual(self.client.post(f"/api/agendamentos/{agendamento.id}/confirmar/").status_code, 200)
        self.assertEqual(self.client.post(f"/api/agendamentos/{agendamento.id}/concluir/").status_code, 403)
        self.assertEqual(self.client.post("/api/recursos/", {"nome": "X"}, format="json").status_code, 403)

    def test_recursos_e_servicos_nao_sao_excluidos(self):
        self.entrar(self.administrador)
        self.assertIn(self.client.delete(f"/api/recursos/{self.carla.id}/").status_code, [403, 405])
        self.assertIn(self.client.delete(f"/api/servicos/{self.retorno.id}/").status_code, [403, 405])
        self.assertTrue(Recurso.objects.filter(id=self.carla.id).exists())
        self.assertTrue(Servico.objects.filter(id=self.retorno.id).exists())


class AgendamentoTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.entrar(self.cliente)

    def test_cria_solicitado_e_calcula_fim(self):
        resposta = self.agendar(horario(self.segunda, 9))
        self.assertEqual(resposta.status_code, 201)
        agendamento = Agendamento.objects.get(id=resposta.data["id"])
        self.assertEqual(agendamento.status, Agendamento.SOLICITADO)
        self.assertEqual(agendamento.cliente, self.cliente)
        self.assertEqual(agendamento.organizacao, self.organizacao)
        self.assertEqual(agendamento.fim, horario(self.segunda, 9, 30))

    def test_sobreposicao(self):
        self.criar_agendamento(horario(self.segunda, 9))
        resposta = self.agendar(horario(self.segunda, 9, 15))
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("inicio", resposta.data)

    def test_status_enviado_e_ignorado(self):
        resposta = self.agendar(horario(self.segunda, 9), status="confirmado")
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.data["status"], "solicitado")
        self.assertEqual(Agendamento.objects.get(id=resposta.data["id"]).status, Agendamento.SOLICITADO)

    def test_fim_enviado_e_ignorado(self):
        inicio = horario(self.segunda, 9)
        resposta = self.agendar(inicio, fim=(inicio + timedelta(hours=3)).isoformat())
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(Agendamento.objects.get(id=resposta.data["id"]).fim, horario(self.segunda, 9, 30))

    def test_horarios_encostados_nao_se_sobrepoem(self):
        self.criar_agendamento(horario(self.segunda, 9))
        self.assertEqual(self.agendar(horario(self.segunda, 9, 30)).status_code, 201)
        self.assertEqual(self.agendar(horario(self.segunda, 8, 30)).status_code, 201)

    def test_outro_cliente_com_outro_recurso_no_mesmo_horario(self):
        outro = self.criar_usuario(self.organizacao, "outro@exemplo.com", "Cliente")
        self.criar_agendamento(horario(self.segunda, 9), cliente=outro)
        self.assertEqual(self.agendar(horario(self.segunda, 9), recurso=self.bruno).status_code, 201)

    def test_cliente_nao_tem_dois_agendamentos_ao_mesmo_tempo(self):
        self.criar_agendamento(horario(self.segunda, 9))
        resposta = self.agendar(horario(self.segunda, 9, 15), recurso=self.bruno)
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("inicio", resposta.data)

    def test_agendamento_cancelado_do_cliente_nao_bloqueia(self):
        self.criar_agendamento(horario(self.segunda, 9), status=Agendamento.CANCELADO)
        self.assertEqual(self.agendar(horario(self.segunda, 9), recurso=self.bruno).status_code, 201)

    def test_agendamento_cancelado_nao_bloqueia(self):
        self.criar_agendamento(horario(self.segunda, 9), status=Agendamento.CANCELADO)
        self.assertEqual(self.agendar(horario(self.segunda, 9)).status_code, 201)

    def test_recurso_precisa_realizar_o_servico(self):
        resposta = self.agendar(horario(self.segunda, 9), servico=self.retorno, recurso=self.ana)
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("recurso", resposta.data)

    def test_nao_agenda_no_passado(self):
        resposta = self.agendar(timezone.now() - timedelta(days=1))
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("inicio", resposta.data)

    def test_status_nao_muda_por_patch(self):
        agendamento = self.criar_agendamento(horario(self.segunda, 9))
        for usuario in [self.cliente, self.administrador]:
            self.entrar(usuario)
            resposta = self.client.patch(f"/api/agendamentos/{agendamento.id}/", {"status": "concluido"}, format="json")
            self.assertIn(resposta.status_code, [403, 405])
        agendamento.refresh_from_db()
        self.assertEqual(agendamento.status, Agendamento.SOLICITADO)

    def test_filtros(self):
        agendamento = self.criar_agendamento(horario(self.segunda, 9))
        resposta = self.client.get("/api/agendamentos/", {"data_inicio": self.segunda, "data_fim": self.segunda})
        self.assertEqual(ids(resposta), [agendamento.id])
        resposta = self.client.get("/api/agendamentos/", {"status": "cancelado"})
        self.assertTrue(all(item["status"] == "cancelado" for item in resposta.data["results"]))
        resposta = self.client.get("/api/agendamentos/", {"recurso": self.bruno.id, "data_inicio": self.segunda})
        self.assertEqual(ids(resposta), [])

    def test_ordenacao(self):
        primeiro = self.criar_agendamento(horario(self.segunda, 9))
        segundo = self.criar_agendamento(horario(self.segunda, 10))
        resposta = self.client.get("/api/agendamentos/", {"data_inicio": self.segunda})
        self.assertEqual(ids(resposta), [primeiro.id, segundo.id])
        resposta = self.client.get("/api/agendamentos/", {"data_inicio": self.segunda, "ordering": "-inicio"})
        self.assertEqual(ids(resposta), [segundo.id, primeiro.id])


class CapacidadeTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.ana.capacidade = 2
        self.ana.save()
        self.outro = self.criar_usuario(self.organizacao, "outro@exemplo.com", "Cliente")
        self.terceiro = self.criar_usuario(self.organizacao, "terceiro@exemplo.com", "Cliente")

    def horarios_da_ana(self):
        self.entrar(self.cliente)
        resposta = self.client.get(
            "/api/horarios-livres/", {"servico": self.rapido.id, "data": self.segunda, "recurso": self.ana.id}
        )
        return [timezone.localtime(datetime.fromisoformat(h)).strftime("%H:%M") for h in resposta.data[0]["horarios"]]

    def test_aceita_ate_a_capacidade(self):
        self.criar_agendamento(horario(self.segunda, 9), cliente=self.outro)
        self.entrar(self.cliente)
        self.assertEqual(self.agendar(horario(self.segunda, 9)).status_code, 201)
        self.entrar(self.terceiro)
        resposta = self.agendar(horario(self.segunda, 9))
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("inicio", resposta.data)

    def test_horarios_livres_considera_a_capacidade(self):
        self.criar_agendamento(horario(self.segunda, 9), cliente=self.outro)
        self.assertIn("09:00", self.horarios_da_ana())
        self.criar_agendamento(horario(self.segunda, 9), cliente=self.terceiro)
        self.assertNotIn("09:00", self.horarios_da_ana())
        self.assertNotIn("08:45", self.horarios_da_ana())
        self.assertIn("09:30", self.horarios_da_ana())

    def test_conta_apenas_quem_esta_ao_mesmo_tempo(self):
        self.criar_agendamento(horario(self.segunda, 9), cliente=self.outro)
        self.criar_agendamento(horario(self.segunda, 9, 30), cliente=self.terceiro)
        self.entrar(self.cliente)
        self.assertEqual(self.agendar(horario(self.segunda, 9, 15)).status_code, 201)
        self.assertNotIn("09:15", self.horarios_da_ana())

    def test_capacidade_editavel_pelo_dono(self):
        self.entrar(self.administrador)
        resposta = self.client.patch(f"/api/recursos/{self.bruno.id}/", {"capacidade": 30}, format="json")
        self.assertEqual(resposta.data["capacidade"], 30)
        resposta = self.client.patch(f"/api/recursos/{self.bruno.id}/", {"capacidade": 0}, format="json")
        self.assertEqual(resposta.status_code, 400)


class StatusTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.agendamento = self.criar_agendamento(horario(self.segunda, 9))

    def acao(self, usuario, nome):
        self.entrar(usuario)
        return self.client.post(f"/api/agendamentos/{self.agendamento.id}/{nome}/")

    def test_fluxo_completo(self):
        self.assertEqual(self.acao(self.administrador, "confirmar").data["status"], "confirmado")
        self.assertEqual(self.acao(self.administrador, "concluir").data["status"], "concluido")

    def test_nao_conclui_sem_confirmar(self):
        self.assertEqual(self.acao(self.administrador, "concluir").status_code, 400)

    def test_nao_cancela_concluido(self):
        self.acao(self.administrador, "confirmar")
        self.acao(self.administrador, "concluir")
        self.assertEqual(self.acao(self.administrador, "cancelar").status_code, 400)

    def test_nao_confirma_cancelado(self):
        self.acao(self.cliente, "cancelar")
        self.assertEqual(self.acao(self.administrador, "confirmar").status_code, 400)

    def test_cliente_cancela_o_proprio(self):
        self.assertEqual(self.acao(self.cliente, "cancelar").data["status"], "cancelado")

    def test_administrador_cancela_confirmado(self):
        self.acao(self.administrador, "confirmar")
        self.assertEqual(self.acao(self.administrador, "cancelar").data["status"], "cancelado")

    def test_cliente_nao_confirma_nem_conclui(self):
        self.assertEqual(self.acao(self.cliente, "confirmar").status_code, 403)
        self.assertEqual(self.acao(self.cliente, "concluir").status_code, 403)


class AvaliacaoTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.agendamento = self.criar_agendamento(horario(self.segunda, 9), status=Agendamento.CONCLUIDO)

    def avaliar(self, agendamento, nota=5):
        dados = {"nota": nota, "comentario": "Ótimo"}
        return self.client.post(f"/api/agendamentos/{agendamento.id}/avaliar/", dados, format="json")

    def test_avalia_concluido(self):
        self.entrar(self.cliente)
        resposta = self.avaliar(self.agendamento)
        self.assertEqual(resposta.status_code, 200)
        self.agendamento.refresh_from_db()
        self.assertEqual(self.agendamento.nota, 5)
        self.assertEqual(self.agendamento.comentario, "Ótimo")

    def test_nao_avalia_nao_concluido(self):
        pendente = self.criar_agendamento(horario(self.segunda, 10))
        self.entrar(self.cliente)
        self.assertEqual(self.avaliar(pendente).status_code, 400)

    def test_uma_avaliacao_por_agendamento(self):
        self.entrar(self.cliente)
        self.avaliar(self.agendamento)
        self.assertEqual(self.avaliar(self.agendamento, nota=1).status_code, 400)
        self.agendamento.refresh_from_db()
        self.assertEqual(self.agendamento.nota, 5)

    def test_nota_entre_1_e_5(self):
        self.entrar(self.cliente)
        self.assertEqual(self.avaliar(self.agendamento, nota=6).status_code, 400)
        self.assertEqual(self.avaliar(self.agendamento, nota=0).status_code, 400)

    def test_nota_obrigatoria(self):
        self.entrar(self.cliente)
        resposta = self.client.post(f"/api/agendamentos/{self.agendamento.id}/avaliar/", {}, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("nota", resposta.data)

    def test_nao_avalia_agendamento_de_outro_cliente(self):
        outro = self.criar_usuario(self.organizacao, "outro@exemplo.com", "Cliente")
        self.entrar(outro)
        self.assertEqual(self.avaliar(self.agendamento).status_code, 404)

    def test_administrador_nao_avalia(self):
        self.entrar(self.administrador)
        self.assertEqual(self.avaliar(self.agendamento).status_code, 403)

    def test_nota_nao_muda_por_criacao(self):
        self.entrar(self.cliente)
        resposta = self.agendar(horario(self.segunda, 11), nota=5)
        self.assertIsNone(Agendamento.objects.get(id=resposta.data["id"]).nota)

    def test_lista_avaliacoes_por_recurso(self):
        self.agendamento.nota = 4
        self.agendamento.save()
        outro = self.criar_usuario(self.organizacao, "outro@exemplo.com", "Cliente")
        self.entrar(outro)
        resposta = self.client.get("/api/avaliacoes/", {"recurso": self.ana.id})
        self.assertEqual(resposta.status_code, 200)
        self.assertIn(self.agendamento.id, ids(resposta))
        self.assertEqual(resposta.data["results"][0]["recurso_nome"], "Ana Souza")
        self.assertNotIn(self.agendamento.id, ids(self.client.get("/api/avaliacoes/", {"recurso": self.bruno.id})))

    def test_lista_apenas_agendamentos_avaliados(self):
        self.entrar(self.cliente)
        self.assertNotIn(self.agendamento.id, ids(self.client.get("/api/avaliacoes/")))

    def test_avaliacoes_sao_somente_leitura(self):
        self.entrar(self.cliente)
        self.assertEqual(self.client.post("/api/avaliacoes/", {"nota": 5}, format="json").status_code, 405)

    def test_avaliacoes_de_outra_organizacao_nao_aparecem(self):
        self.agendamento.nota = 4
        self.agendamento.save()
        outra = Organizacao.objects.create(nome="Outra", slug="outra")
        self.entrar(self.criar_usuario(outra, "admin@outra.com", "Administrador"))
        self.assertEqual(ids(self.client.get("/api/avaliacoes/")), [])


class HorariosLivresTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.entrar(self.cliente)

    def consultar(self, data, servico=None, recurso=None):
        parametros = {"servico": (servico or self.rapido).id, "data": data}
        if recurso:
            parametros["recurso"] = recurso.id
        return self.client.get("/api/horarios-livres/", parametros)

    def horarios_da(self, resposta, recurso):
        for item in resposta.data:
            if item["recurso"]["id"] == recurso.id:
                return [timezone.localtime(datetime.fromisoformat(h)).strftime("%H:%M") for h in item["horarios"]]
        return None

    def test_calcula_pela_disponibilidade_e_duracao(self):
        horarios = self.horarios_da(self.consultar(self.segunda, recurso=self.ana), self.ana)
        self.assertEqual(len(horarios), 34)
        self.assertEqual(horarios[0], "08:00")
        self.assertIn("11:30", horarios)
        self.assertNotIn("11:45", horarios)
        self.assertNotIn("12:00", horarios)
        self.assertIn("13:00", horarios)
        self.assertEqual(horarios[-1], "17:30")

    def test_desconta_agendamentos_ativos(self):
        self.criar_agendamento(horario(self.segunda, 9))
        self.criar_agendamento(horario(self.segunda, 14), status=Agendamento.CANCELADO)
        horarios = self.horarios_da(self.consultar(self.segunda, recurso=self.ana), self.ana)
        self.assertEqual(len(horarios), 31)
        for ocupado in ["08:45", "09:00", "09:15"]:
            self.assertNotIn(ocupado, horarios)
        self.assertIn("08:30", horarios)
        self.assertIn("09:30", horarios)
        self.assertIn("14:00", horarios)

    def test_sem_recurso_retorna_todos_que_realizam_o_servico(self):
        resposta = self.consultar(self.segunda, servico=self.retorno)
        nomes = sorted(item["recurso"]["nome"] for item in resposta.data)
        self.assertEqual(nomes, ["Bruno Lima", "Carla Dias"])

    def test_ignora_recurso_inativo(self):
        self.carla.ativo = False
        self.carla.save()
        resposta = self.consultar(self.segunda, servico=self.retorno)
        self.assertEqual([item["recurso"]["nome"] for item in resposta.data], ["Bruno Lima"])

    def test_fim_de_semana_sem_disponibilidade(self):
        domingo = self.segunda - timedelta(days=1)
        self.assertEqual(self.horarios_da(self.consultar(domingo, recurso=self.ana), self.ana), [])

    def test_dia_no_passado_sem_horarios(self):
        passado = self.segunda - timedelta(weeks=52 * 3)
        self.assertEqual(self.horarios_da(self.consultar(passado, recurso=self.ana), self.ana), [])

    def test_disponibilidade_extra_no_sabado(self):
        sabado = self.segunda + timedelta(days=5)
        Disponibilidade.objects.create(recurso=self.ana, dia_semana=5, hora_inicio=time(8), hora_fim=time(9))
        horarios = self.horarios_da(self.consultar(sabado, recurso=self.ana), self.ana)
        self.assertEqual(horarios, ["08:00", "08:15", "08:30"])

    def test_parametros_obrigatorios(self):
        resposta = self.client.get("/api/horarios-livres/")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("servico", resposta.data)
        self.assertIn("data", resposta.data)


@override_settings(MEDIA_ROOT=MEDIA_TESTE)
class ImagensTests(BaseTestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_TESTE, ignore_errors=True)
        super().tearDownClass()

    def test_envia_foto_do_recurso(self):
        self.entrar(self.administrador)
        resposta = self.client.patch(f"/api/recursos/{self.ana.id}/", {"foto": imagem_png()}, format="multipart")
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.data["foto"].startswith("http://testserver/media/recursos/"))
        self.ana.refresh_from_db()
        self.assertTrue(self.ana.foto.storage.exists(self.ana.foto.name))

    def test_remove_imagem_com_null_ou_vazio(self):
        self.entrar(self.administrador)
        url = f"/api/recursos/{self.ana.id}/"
        self.client.patch(url, {"foto": imagem_png()}, format="multipart")
        self.assertIsNone(self.client.patch(url, {"foto": None}, format="json").data["foto"])
        self.client.patch(url, {"foto": imagem_png()}, format="multipart")
        self.assertIsNone(self.client.patch(url, {"foto": ""}, format="multipart").data["foto"])

    def test_rejeita_arquivo_que_nao_e_imagem(self):
        self.entrar(self.administrador)
        arquivo = SimpleUploadedFile("falso.png", b"nao sou uma imagem", content_type="image/png")
        resposta = self.client.patch(f"/api/recursos/{self.ana.id}/", {"foto": arquivo}, format="multipart")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("foto", resposta.data)

    def test_cria_servico_com_imagem(self):
        self.entrar(self.administrador)
        dados = {"nome": "Com imagem", "duracao_min": 30, "preco": "10.00", "imagem": imagem_png(), "recursos": [self.ana.id]}
        resposta = self.client.post("/api/servicos/", dados, format="multipart")
        self.assertEqual(resposta.status_code, 201)
        self.assertIn("/media/servicos/", resposta.data["imagem"])
        self.assertEqual(resposta.data["recursos"], [self.ana.id])

    def test_logo_so_pelo_dono(self):
        self.entrar(self.cliente)
        self.assertEqual(self.client.patch("/api/organizacao/", {"logo": imagem_png()}, format="multipart").status_code, 403)
        self.entrar(self.administrador)
        resposta = self.client.patch("/api/organizacao/", {"logo": imagem_png()}, format="multipart")
        self.assertIn("/media/organizacoes/", resposta.data["logo"])

    def test_foto_do_usuario(self):
        self.organizacao.logo = imagem_png()
        self.organizacao.save()
        self.entrar(self.cliente)
        resposta = self.client.patch("/api/auth/eu/", {"foto": imagem_png()}, format="multipart")
        self.assertIn("/media/usuarios/", resposta.data["foto"])
        self.assertTrue(resposta.data["organizacao"]["logo"].startswith("http://testserver/media/organizacoes/"))

    def test_horarios_livres_traz_foto_do_recurso(self):
        self.ana.foto = imagem_png()
        self.ana.save()
        self.entrar(self.cliente)
        resposta = self.client.get("/api/horarios-livres/", {"servico": self.rapido.id, "data": self.segunda, "recurso": self.ana.id})
        self.assertTrue(resposta.data[0]["recurso"]["foto"].startswith("http://testserver/media/"))


class DocumentacaoTests(APITestCase):
    def test_swagger_e_schema(self):
        self.assertEqual(self.client.get("/api/docs/").status_code, 200)
        self.assertEqual(self.client.get("/api/schema/").status_code, 200)

    def test_raiz_redireciona_para_documentacao(self):
        self.assertRedirects(self.client.get("/"), "/api/docs/", fetch_redirect_response=False)

    def test_api_responde_json_no_navegador(self):
        resposta = self.client.get("/api/servicos/", HTTP_ACCEPT="text/html,application/xhtml+xml,*/*;q=0.8")
        self.assertEqual(resposta.status_code, 401)
        self.assertEqual(resposta["Content-Type"], "application/json")
