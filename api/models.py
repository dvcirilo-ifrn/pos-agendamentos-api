from datetime import datetime, timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    foto = models.ImageField(upload_to="usuarios/", blank=True)


class Organizacao(models.Model):
    nome = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    descricao = models.TextField(blank=True)
    logo = models.ImageField(upload_to="organizacoes/", blank=True)
    dono = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="organizacoes_proprias",
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "organização"
        verbose_name_plural = "organizações"
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Vinculo(models.Model):
    DONO = "dono"
    EQUIPE = "equipe"
    CLIENTE = "cliente"
    PAPEIS = {
        DONO: "Dono",
        EQUIPE: "Equipe",
        CLIENTE: "Cliente",
    }

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="vinculos",
    )
    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name="vinculos",
    )
    papel = models.CharField(max_length=10, choices=PAPEIS, default=CLIENTE)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "vínculo"
        ordering = ["organizacao", "usuario"]
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "organizacao"],
                name="vinculo_unico_por_organizacao",
            )
        ]

    def __str__(self):
        return f"{self.usuario} - {self.organizacao} ({self.papel})"

    @property
    def pode_gerenciar(self):
        return self.papel in [self.DONO, self.EQUIPE]


class Profissional(models.Model):
    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name="profissionais",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="profissionais",
    )
    nome = models.CharField(max_length=100)
    bio = models.TextField(blank=True)
    foto = models.ImageField(upload_to="profissionais/", blank=True)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "profissionais"
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    def tem_conflito(self, inicio, fim):
        return self.agendamentos.filter(
            status__in=Agendamento.STATUS_ATIVOS,
            inicio__lt=fim,
            fim__gt=inicio,
        ).exists()

    def horarios_livres(self, servico, data):
        fuso = timezone.get_current_timezone()
        duracao = timedelta(minutes=servico.duracao_min)
        intervalo = timedelta(minutes=settings.HORARIOS_INTERVALO_MIN)
        agora = timezone.now()

        inicio_do_dia = datetime.combine(data, datetime.min.time(), tzinfo=fuso)
        fim_do_dia = inicio_do_dia + timedelta(days=1)
        ocupados = list(
            self.agendamentos.filter(
                status__in=Agendamento.STATUS_ATIVOS,
                inicio__lt=fim_do_dia,
                fim__gt=inicio_do_dia,
            ).values_list("inicio", "fim")
        )

        horarios = set()
        for disponibilidade in self.disponibilidades.filter(dia_semana=data.weekday()):
            inicio = datetime.combine(data, disponibilidade.hora_inicio, tzinfo=fuso)
            limite = datetime.combine(data, disponibilidade.hora_fim, tzinfo=fuso)
            while inicio + duracao <= limite:
                fim = inicio + duracao
                ocupado = any(o_inicio < fim and o_fim > inicio for o_inicio, o_fim in ocupados)
                if inicio > agora and not ocupado:
                    horarios.add(inicio)
                inicio += intervalo
        return sorted(horarios)


class Servico(models.Model):
    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name="servicos",
    )
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True)
    duracao_min = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    preco = models.DecimalField(max_digits=10, decimal_places=2)
    imagem = models.ImageField(upload_to="servicos/", blank=True)
    profissionais = models.ManyToManyField(
        Profissional,
        blank=True,
        related_name="servicos",
    )
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "serviço"
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Atendido(models.Model):
    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name="atendidos",
    )
    dono = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="atendidos",
    )
    tipo = models.CharField(max_length=50)
    nome = models.CharField(max_length=100)
    atributos = models.JSONField(default=dict, blank=True)
    foto = models.ImageField(upload_to="atendidos/", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return f"{self.nome} ({self.tipo})"


class Disponibilidade(models.Model):
    DIAS_DA_SEMANA = {
        0: "Segunda-feira",
        1: "Terça-feira",
        2: "Quarta-feira",
        3: "Quinta-feira",
        4: "Sexta-feira",
        5: "Sábado",
        6: "Domingo",
    }

    profissional = models.ForeignKey(
        Profissional,
        on_delete=models.CASCADE,
        related_name="disponibilidades",
    )
    dia_semana = models.PositiveSmallIntegerField(choices=DIAS_DA_SEMANA)
    hora_inicio = models.TimeField()
    hora_fim = models.TimeField()
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["profissional", "dia_semana", "hora_inicio"]

    def __str__(self):
        dia = self.DIAS_DA_SEMANA[self.dia_semana]
        return f"{self.profissional} - {dia} {self.hora_inicio:%H:%M}-{self.hora_fim:%H:%M}"


class Agendamento(models.Model):
    SOLICITADO = "solicitado"
    CONFIRMADO = "confirmado"
    CONCLUIDO = "concluido"
    CANCELADO = "cancelado"
    STATUS = {
        SOLICITADO: "Solicitado",
        CONFIRMADO: "Confirmado",
        CONCLUIDO: "Concluído",
        CANCELADO: "Cancelado",
    }
    STATUS_ATIVOS = [SOLICITADO, CONFIRMADO]
    TRANSICOES = {
        SOLICITADO: [CONFIRMADO, CANCELADO],
        CONFIRMADO: [CONCLUIDO, CANCELADO],
        CONCLUIDO: [],
        CANCELADO: [],
    }

    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name="agendamentos",
    )
    servico = models.ForeignKey(
        Servico,
        on_delete=models.PROTECT,
        related_name="agendamentos",
    )
    profissional = models.ForeignKey(
        Profissional,
        on_delete=models.PROTECT,
        related_name="agendamentos",
    )
    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="agendamentos",
    )
    atendido = models.ForeignKey(
        Atendido,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="agendamentos",
    )
    inicio = models.DateTimeField()
    fim = models.DateTimeField()
    status = models.CharField(max_length=10, choices=STATUS, default=SOLICITADO)
    observacoes = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["inicio"]

    def __str__(self):
        return f"{self.servico} com {self.profissional} em {self.inicio:%d/%m/%Y %H:%M}"

    def pode_mudar_para(self, novo_status):
        return novo_status in self.TRANSICOES[self.status]


class Avaliacao(models.Model):
    agendamento = models.OneToOneField(
        Agendamento,
        on_delete=models.CASCADE,
        related_name="avaliacao",
    )
    nota = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comentario = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "avaliação"
        verbose_name_plural = "avaliações"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.agendamento} - nota {self.nota}"
