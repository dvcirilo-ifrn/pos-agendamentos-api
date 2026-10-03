from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .forms import RedefinirSenhaForm
from .models import (
    Agendamento,
    Disponibilidade,
    Organizacao,
    Recurso,
    Servico,
)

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
        validators = []

    def validate_email(self, email):
        return email.lower()

    def validate_senha(self, senha):
        validate_password(senha)
        return senha

    def validate(self, dados):
        if User.objects.filter(organizacao=dados["organizacao"], email=dados["email"]).exists():
            raise serializers.ValidationError({"email": "E-mail já cadastrado nesta organização."})
        return dados

    def create(self, dados):
        username = f"{dados['organizacao'].slug}:{dados['email']}"
        usuario = User.objects.create_user(username=username, **dados)
        usuario.groups.add(Group.objects.get(name="Cliente"))
        return usuario


class LoginSerializer(serializers.Serializer):
    organizacao = serializers.SlugField(help_text="Slug da organização.")
    email = serializers.EmailField()
    senha = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, dados):
        usuario = User.objects.filter(
            organizacao__slug=dados["organizacao"], email=dados["email"].lower()
        ).first()
        if usuario is None or not usuario.is_active or not usuario.check_password(dados["senha"]):
            raise serializers.ValidationError("Organização, e-mail ou senha inválidos.")

        refresh = RefreshToken.for_user(usuario)
        return {"refresh": str(refresh), "access": str(refresh.access_token)}


class AlterarSenhaSerializer(serializers.Serializer):
    senha_atual = serializers.CharField(write_only=True, style={"input_type": "password"})
    nova_senha = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate_senha_atual(self, senha):
        if not self.context["request"].user.check_password(senha):
            raise serializers.ValidationError("Senha atual incorreta.")
        return senha

    def validate_nova_senha(self, senha):
        validate_password(senha, self.context["request"].user)
        return senha

    def save(self):
        usuario = self.context["request"].user
        usuario.set_password(self.validated_data["nova_senha"])
        usuario.save()


class RedefinirSenhaSerializer(serializers.Serializer):
    organizacao = serializers.SlugField(help_text="Slug da organização.")
    email = serializers.EmailField()

    def save(self):
        form = RedefinirSenhaForm(self.validated_data)
        if form.is_valid():
            request = self.context["request"]
            form.save(
                request=request,
                use_https=request.is_secure(),
                subject_template_name="api/redefinir_senha_assunto.txt",
                email_template_name="api/redefinir_senha_email.txt",
            )


class TokensSerializer(serializers.Serializer):
    refresh = serializers.CharField(help_text="Token para obter um novo access em /api/auth/renovar/.")
    access = serializers.CharField(help_text="Token para o cabeçalho Authorization: Bearer <access>.")


class EuSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(source="first_name")
    organizacao = OrganizacaoSerializer(read_only=True)
    grupos = serializers.SlugRelatedField(
        source="groups",
        slug_field="name",
        many=True,
        read_only=True,
        help_text='Grupos do usuário, ex.: ["Cliente"].',
    )
    permissoes = serializers.SerializerMethodField(
        help_text='Permissões do usuário, ex.: ["api.add_agendamento", "api.cancelar_agendamento"].'
    )

    class Meta:
        model = User
        fields = ["id", "nome", "email", "foto", "grupos", "permissoes", "organizacao"]
        read_only_fields = ["email"]
        extra_kwargs = {
            "foto": {"allow_null": True, "help_text": AJUDA_IMAGEM},
        }

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_permissoes(self, usuario):
        return sorted(usuario.get_all_permissions())


class RecursoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Recurso
        fields = ["id", "nome", "bio", "foto", "capacidade", "ativo", "servicos"]
        read_only_fields = ["servicos"]
        extra_kwargs = {
            "capacidade": {"help_text": "Quantos agendamentos o recurso atende ao mesmo tempo (padrão: 1)."},
            "foto": {"allow_null": True, "help_text": AJUDA_IMAGEM},
        }


class ServicoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Servico
        fields = ["id", "nome", "descricao", "duracao_min", "preco", "imagem", "recursos", "ativo"]
        extra_kwargs = {
            "imagem": {"allow_null": True, "help_text": AJUDA_IMAGEM},
            "duracao_min": {"help_text": "Duração do serviço, em minutos."},
            "recursos": {"help_text": "IDs dos recursos que realizam este serviço."},
        }

    def validate_recursos(self, recursos):
        organizacao_id = self.context["request"].user.organizacao_id
        for recurso in recursos:
            if recurso.organizacao_id != organizacao_id:
                raise serializers.ValidationError(f"Recurso {recurso.id} não encontrado.")
        return recursos


class DisponibilidadeSerializer(serializers.ModelSerializer):
    dia_semana_nome = serializers.CharField(source="get_dia_semana_display", read_only=True)

    class Meta:
        model = Disponibilidade
        fields = ["id", "recurso", "dia_semana", "dia_semana_nome", "hora_inicio", "hora_fim"]
        extra_kwargs = {
            "dia_semana": {"help_text": "0 = segunda-feira, 1 = terça-feira, ..., 6 = domingo."},
        }

    def validate_recurso(self, recurso):
        if recurso.organizacao_id != self.context["request"].user.organizacao_id:
            raise serializers.ValidationError("Recurso não encontrado.")
        return recurso

    def validate(self, dados):
        hora_inicio = dados.get("hora_inicio", getattr(self.instance, "hora_inicio", None))
        hora_fim = dados.get("hora_fim", getattr(self.instance, "hora_fim", None))
        if hora_fim <= hora_inicio:
            raise serializers.ValidationError({"hora_fim": "Deve ser depois da hora de início."})
        return dados


class AgendamentoSerializer(serializers.ModelSerializer):
    servico_nome = serializers.CharField(source="servico.nome", read_only=True)
    recurso_nome = serializers.CharField(source="recurso.nome", read_only=True)
    cliente_nome = serializers.CharField(source="cliente.first_name", read_only=True)

    class Meta:
        model = Agendamento
        fields = [
            "id",
            "servico",
            "servico_nome",
            "recurso",
            "recurso_nome",
            "cliente",
            "cliente_nome",
            "inicio",
            "fim",
            "status",
            "observacoes",
            "nota",
            "comentario",
            "criado_em",
        ]
        read_only_fields = ["cliente", "fim", "status", "nota", "comentario", "criado_em"]
        extra_kwargs = {
            "fim": {"help_text": "Calculado pela duração do serviço."},
        }

    def validate_servico(self, servico):
        if servico.organizacao_id != self.context["request"].user.organizacao_id or not servico.ativo:
            raise serializers.ValidationError("Serviço não encontrado.")
        return servico

    def validate_recurso(self, recurso):
        if recurso.organizacao_id != self.context["request"].user.organizacao_id or not recurso.ativo:
            raise serializers.ValidationError("Recurso não encontrado.")
        return recurso

    def validate(self, dados):
        servico = dados["servico"]
        recurso = dados["recurso"]
        inicio = dados["inicio"]

        if not servico.recursos.filter(id=recurso.id).exists():
            raise serializers.ValidationError(
                {"recurso": "Este recurso não realiza este serviço."}
            )

        dados["fim"] = inicio + timedelta(minutes=servico.duracao_min)

        if inicio <= timezone.now():
            raise serializers.ValidationError({"inicio": "Não é possível agendar no passado."})

        if Agendamento.objects.filter(
            cliente=self.context["request"].user,
            status__in=Agendamento.STATUS_ATIVOS,
            inicio__lt=dados["fim"],
            fim__gt=inicio,
        ).exists():
            raise serializers.ValidationError({"inicio": "Você já tem um agendamento neste horário."})

        if recurso.tem_conflito(inicio, dados["fim"]):
            raise serializers.ValidationError(
                {"inicio": "O recurso não tem vaga neste horário."}
            )
        return dados


class AvaliacaoSerializer(serializers.ModelSerializer):
    cliente_nome = serializers.CharField(source="cliente.first_name", read_only=True)
    servico_nome = serializers.CharField(source="servico.nome", read_only=True)
    recurso_nome = serializers.CharField(source="recurso.nome", read_only=True)

    class Meta:
        model = Agendamento
        fields = [
            "id",
            "nota",
            "comentario",
            "cliente_nome",
            "servico",
            "servico_nome",
            "recurso",
            "recurso_nome",
            "inicio",
        ]
        read_only_fields = ["servico", "recurso", "inicio"]
        extra_kwargs = {
            "nota": {"required": True, "allow_null": False, "help_text": "De 1 a 5."},
        }


class HorariosLivresParametrosSerializer(serializers.Serializer):
    servico = serializers.IntegerField(help_text="ID do serviço.")
    recurso = serializers.IntegerField(
        required=False,
        help_text="ID do recurso. Se omitido, considera todos que realizam o serviço.",
    )
    data = serializers.DateField(help_text="Dia desejado, no formato AAAA-MM-DD.")


class RecursoResumoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Recurso
        fields = ["id", "nome", "foto"]


class HorariosLivresSerializer(serializers.Serializer):
    recurso = RecursoResumoSerializer()
    horarios = serializers.ListField(
        child=serializers.DateTimeField(),
        help_text="Horários de início livres. Envie um deles como `inicio` ao criar o agendamento.",
    )
