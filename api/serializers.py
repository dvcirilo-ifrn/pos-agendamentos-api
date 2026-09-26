from datetime import timedelta

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    Agendamento,
    Atendido,
    Avaliacao,
    Disponibilidade,
    Organizacao,
    Profissional,
    Servico,
    Vinculo,
)
from .permissions import get_vinculo

User = get_user_model()

AJUDA_IMAGEM = "Imagem (JPG, PNG...) enviada como multipart/form-data. Envie vazio ou null para remover."


class OrganizacaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organizacao
        fields = ["id", "nome", "slug", "descricao", "logo"]
        read_only_fields = ["slug"]
        extra_kwargs = {
            "logo": {"allow_null": True, "help_text": AJUDA_IMAGEM},
        }


class CadastroSerializer(serializers.ModelSerializer):
    organizacao = serializers.SlugRelatedField(
        slug_field="slug",
        queryset=Organizacao.objects.all(),
        write_only=True,
        help_text="Slug da organização.",
    )
    nome = serializers.CharField(source="first_name")
    senha = serializers.CharField(source="password", write_only=True)

    class Meta:
        model = User
        fields = ["id", "nome", "email", "senha", "organizacao"]
        extra_kwargs = {"email": {"required": True}}

    def validate_email(self, email):
        email = email.lower()
        if User.objects.filter(username=email).exists():
            raise serializers.ValidationError("E-mail já cadastrado.")
        return email

    def validate_senha(self, senha):
        validate_password(senha)
        return senha

    def create(self, dados):
        organizacao = dados.pop("organizacao")
        usuario = User.objects.create_user(username=dados["email"], **dados)
        Vinculo.objects.create(usuario=usuario, organizacao=organizacao, papel=Vinculo.CLIENTE)
        return usuario


class LoginSerializer(serializers.Serializer):
    organizacao = serializers.SlugField(help_text="Slug da organização.")
    email = serializers.EmailField()
    senha = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, dados):
        usuario = authenticate(username=dados["email"].lower(), password=dados["senha"])
        if usuario is None:
            raise serializers.ValidationError("E-mail ou senha inválidos.")

        vinculo = Vinculo.objects.filter(
            usuario=usuario, organizacao__slug=dados["organizacao"]
        ).first()
        if vinculo is None:
            raise serializers.ValidationError("Você não tem vínculo com esta organização.")

        refresh = RefreshToken.for_user(usuario)
        refresh["organizacao_id"] = vinculo.organizacao_id
        return {"refresh": str(refresh), "access": str(refresh.access_token)}


class TokensSerializer(serializers.Serializer):
    refresh = serializers.CharField(help_text="Token para obter um novo access em /api/auth/renovar/.")
    access = serializers.CharField(help_text="Token para o cabeçalho Authorization: Bearer <access>.")


class EuSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(source="first_name")
    papel = serializers.SerializerMethodField()
    organizacao = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "nome", "email", "foto", "papel", "organizacao"]
        read_only_fields = ["email"]
        extra_kwargs = {
            "foto": {"allow_null": True, "help_text": AJUDA_IMAGEM},
        }

    @extend_schema_field(serializers.ChoiceField(choices=Vinculo.PAPEIS))
    def get_papel(self, usuario):
        return get_vinculo(self.context["request"]).papel

    @extend_schema_field(OrganizacaoSerializer)
    def get_organizacao(self, usuario):
        organizacao = get_vinculo(self.context["request"]).organizacao
        return OrganizacaoSerializer(organizacao, context=self.context).data


class ProfissionalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profissional
        fields = ["id", "nome", "bio", "foto", "ativo", "usuario", "servicos"]
        read_only_fields = ["servicos"]
        extra_kwargs = {
            "foto": {"allow_null": True, "help_text": AJUDA_IMAGEM},
            "usuario": {"help_text": "Usuário da equipe ligado a este profissional (opcional)."},
        }

    def validate_usuario(self, usuario):
        organizacao_id = self.context["request"].auth["organizacao_id"]
        if usuario and not usuario.vinculos.filter(organizacao_id=organizacao_id).exists():
            raise serializers.ValidationError("Usuário não pertence a esta organização.")
        return usuario


class ServicoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Servico
        fields = ["id", "nome", "descricao", "duracao_min", "preco", "imagem", "profissionais", "ativo"]
        extra_kwargs = {
            "imagem": {"allow_null": True, "help_text": AJUDA_IMAGEM},
            "duracao_min": {"help_text": "Duração do serviço, em minutos."},
            "profissionais": {"help_text": "IDs dos profissionais que realizam este serviço."},
        }

    def validate_profissionais(self, profissionais):
        organizacao_id = self.context["request"].auth["organizacao_id"]
        for profissional in profissionais:
            if profissional.organizacao_id != organizacao_id:
                raise serializers.ValidationError(f"Profissional {profissional.id} não encontrado.")
        return profissionais


class DisponibilidadeSerializer(serializers.ModelSerializer):
    dia_semana_nome = serializers.CharField(source="get_dia_semana_display", read_only=True)

    class Meta:
        model = Disponibilidade
        fields = ["id", "profissional", "dia_semana", "dia_semana_nome", "hora_inicio", "hora_fim"]
        extra_kwargs = {
            "dia_semana": {"help_text": "0 = segunda-feira, 1 = terça-feira, ..., 6 = domingo."},
        }

    def validate_profissional(self, profissional):
        if profissional.organizacao_id != self.context["request"].auth["organizacao_id"]:
            raise serializers.ValidationError("Profissional não encontrado.")
        return profissional

    def validate(self, dados):
        hora_inicio = dados.get("hora_inicio", getattr(self.instance, "hora_inicio", None))
        hora_fim = dados.get("hora_fim", getattr(self.instance, "hora_fim", None))
        if hora_fim <= hora_inicio:
            raise serializers.ValidationError({"hora_fim": "Deve ser depois da hora de início."})
        return dados


class AtendidoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Atendido
        fields = ["id", "tipo", "nome", "atributos", "foto", "dono"]
        read_only_fields = ["dono"]
        extra_kwargs = {
            "foto": {"allow_null": True, "help_text": AJUDA_IMAGEM},
            "tipo": {"help_text": 'Texto livre, ex.: "pet", "carro", "filho".'},
            "atributos": {"help_text": 'Dados extras em JSON, ex.: {"especie": "cachorro", "raca": "vira-lata"}.'},
        }


class AgendamentoSerializer(serializers.ModelSerializer):
    servico_nome = serializers.CharField(source="servico.nome", read_only=True)
    profissional_nome = serializers.CharField(source="profissional.nome", read_only=True)
    cliente_nome = serializers.CharField(source="cliente.first_name", read_only=True)
    atendido_nome = serializers.CharField(source="atendido.nome", read_only=True, default=None)

    class Meta:
        model = Agendamento
        fields = [
            "id",
            "servico",
            "servico_nome",
            "profissional",
            "profissional_nome",
            "cliente",
            "cliente_nome",
            "atendido",
            "atendido_nome",
            "inicio",
            "fim",
            "status",
            "observacoes",
            "criado_em",
        ]
        read_only_fields = ["cliente", "status", "criado_em"]
        extra_kwargs = {
            "fim": {
                "required": False,
                "help_text": "Opcional. Se omitido, é calculado pela duração do serviço.",
            },
            "atendido": {"help_text": "Opcional. Quem ou o que será atendido (deve ser seu)."},
        }

    def validate_servico(self, servico):
        if servico.organizacao_id != self.context["request"].auth["organizacao_id"] or not servico.ativo:
            raise serializers.ValidationError("Serviço não encontrado.")
        return servico

    def validate_profissional(self, profissional):
        if profissional.organizacao_id != self.context["request"].auth["organizacao_id"] or not profissional.ativo:
            raise serializers.ValidationError("Profissional não encontrado.")
        return profissional

    def validate_atendido(self, atendido):
        request = self.context["request"]
        if atendido and (atendido.organizacao_id != request.auth["organizacao_id"] or atendido.dono != request.user):
            raise serializers.ValidationError("Atendido não encontrado.")
        return atendido

    def validate(self, dados):
        servico = dados["servico"]
        profissional = dados["profissional"]
        inicio = dados["inicio"]

        if not servico.profissionais.filter(id=profissional.id).exists():
            raise serializers.ValidationError(
                {"profissional": "Este profissional não realiza este serviço."}
            )

        if "fim" not in dados:
            dados["fim"] = inicio + timedelta(minutes=servico.duracao_min)
        if dados["fim"] <= inicio:
            raise serializers.ValidationError({"fim": "Deve ser depois do início."})

        if inicio <= timezone.now():
            raise serializers.ValidationError({"inicio": "Não é possível agendar no passado."})

        if profissional.tem_conflito(inicio, dados["fim"]):
            raise serializers.ValidationError(
                {"inicio": "O profissional já tem um agendamento neste horário."}
            )
        return dados


class AvaliacaoSerializer(serializers.ModelSerializer):
    profissional = serializers.IntegerField(source="agendamento.profissional_id", read_only=True)
    cliente_nome = serializers.CharField(source="agendamento.cliente.first_name", read_only=True)

    class Meta:
        model = Avaliacao
        fields = ["id", "agendamento", "profissional", "nota", "comentario", "cliente_nome", "criado_em"]
        read_only_fields = ["criado_em"]
        extra_kwargs = {
            "nota": {"help_text": "De 1 a 5."},
        }

    def validate_agendamento(self, agendamento):
        request = self.context["request"]
        if agendamento.organizacao_id != request.auth["organizacao_id"] or agendamento.cliente != request.user:
            raise serializers.ValidationError("Agendamento não encontrado.")
        if agendamento.status != Agendamento.CONCLUIDO:
            raise serializers.ValidationError("Só é possível avaliar agendamentos concluídos.")
        return agendamento


class HorariosLivresParametrosSerializer(serializers.Serializer):
    servico = serializers.IntegerField(help_text="ID do serviço.")
    profissional = serializers.IntegerField(
        required=False,
        help_text="ID do profissional. Se omitido, considera todos que realizam o serviço.",
    )
    data = serializers.DateField(help_text="Dia desejado, no formato AAAA-MM-DD.")


class ProfissionalResumoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profissional
        fields = ["id", "nome", "foto"]


class HorariosLivresSerializer(serializers.Serializer):
    profissional = ProfissionalResumoSerializer()
    horarios = serializers.ListField(
        child=serializers.DateTimeField(),
        help_text="Horários de início livres. Envie um deles como `inicio` ao criar o agendamento.",
    )
