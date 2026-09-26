import django_filters
from django.db.models import ProtectedError
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, DjangoModelPermissions, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView

from .models import (
    Agendamento,
    Atendido,
    Avaliacao,
    Disponibilidade,
    Organizacao,
    Profissional,
    Servico,
)
from .serializers import (
    AgendamentoSerializer,
    AtendidoSerializer,
    AvaliacaoSerializer,
    CadastroSerializer,
    DisponibilidadeSerializer,
    EuSerializer,
    HorariosLivresParametrosSerializer,
    HorariosLivresSerializer,
    LoginSerializer,
    OrganizacaoSerializer,
    ProfissionalSerializer,
    ServicoSerializer,
    TokensSerializer,
)


@extend_schema(
    summary="Cadastrar cliente",
    description=(
        "Cria um usuário **cliente** na organização informada (pelo slug).\n\n"
        "Cada organização tem seus próprios usuários: o mesmo e-mail pode ser cadastrado "
        "em outras organizações, com outra senha."
    ),
    responses={201: CadastroSerializer, 400: OpenApiResponse(description="Dados inválidos.")},
)
class CadastroView(generics.CreateAPIView):
    serializer_class = CadastroSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle, ScopedRateThrottle]
    throttle_scope = "auth"


@extend_schema(
    summary="Login",
    description=(
        "Autentica o usuário **da organização informada** e retorna os tokens JWT.\n\n"
        "Todas as requisições feitas com o token acontecem dentro dessa organização."
    ),
    responses={
        200: TokensSerializer,
        400: OpenApiResponse(description="Organização, e-mail ou senha inválidos."),
    },
)
class LoginView(generics.GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle, ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data)


@extend_schema(
    summary="Renovar token",
    description="Recebe o token `refresh` e retorna um novo `access`.",
)
class RenovarView(TokenRefreshView):
    pass


@extend_schema_view(
    get=extend_schema(
        summary="Usuário logado",
        description=(
            "Dados do usuário logado, sua organização, seus grupos e suas permissões.\n\n"
            "Use `permissoes` para mostrar ou esconder ações no app, ex.: o botão "
            "\"Confirmar\" só para quem tem `api.confirmar_agendamento`."
        ),
    ),
    patch=extend_schema(
        summary="Editar meu perfil",
        description=(
            "Altera o `nome` e a `foto` do usuário logado.\n\n"
            "Para enviar a foto, use `multipart/form-data`."
        ),
    ),
)
class EuView(generics.RetrieveUpdateAPIView):
    serializer_class = EuSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user


@extend_schema_view(
    get=extend_schema(summary="Ver a organização", description="Dados públicos da organização do usuário logado."),
    patch=extend_schema(summary="Editar a organização", description="Apenas o **dono**."),
)
class OrganizacaoView(generics.RetrieveUpdateAPIView):
    queryset = Organizacao.objects.all()
    serializer_class = OrganizacaoSerializer
    permission_classes = [DjangoModelPermissions]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user.organizacao


@extend_schema_view(
    list=extend_schema(
        summary="Listar profissionais",
        description="Clientes veem apenas os profissionais ativos.",
    ),
    create=extend_schema(summary="Criar profissional", description="Apenas **dono** ou **equipe**."),
    retrieve=extend_schema(summary="Ver profissional"),
    update=extend_schema(summary="Editar profissional", description="Apenas **dono** ou **equipe**."),
    partial_update=extend_schema(
        summary="Editar profissional (parcial)", description="Apenas **dono** ou **equipe**."
    ),
    destroy=extend_schema(
        summary="Excluir profissional",
        description=(
            "Apenas **dono** ou **equipe**. Profissionais com agendamentos não podem ser "
            "excluídos: use `ativo: false`."
        ),
    ),
)
class ProfissionalViewSet(viewsets.ModelViewSet):
    queryset = Profissional.objects.all()
    serializer_class = ProfissionalSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["ativo", "servicos"]

    def get_queryset(self):
        profissionais = Profissional.objects.filter(
            organizacao_id=self.request.user.organizacao_id
        )
        if not self.request.user.has_perm("api.change_profissional"):
            profissionais = profissionais.filter(ativo=True)
        return profissionais.prefetch_related("servicos")

    def perform_create(self, serializer):
        serializer.save(organizacao_id=self.request.user.organizacao_id)

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError("Profissional com agendamentos não pode ser excluído. Desative-o.")


@extend_schema_view(
    list=extend_schema(summary="Listar serviços", description="Clientes veem apenas os serviços ativos."),
    create=extend_schema(summary="Criar serviço", description="Apenas **dono** ou **equipe**."),
    retrieve=extend_schema(summary="Ver serviço"),
    update=extend_schema(summary="Editar serviço", description="Apenas **dono** ou **equipe**."),
    partial_update=extend_schema(
        summary="Editar serviço (parcial)", description="Apenas **dono** ou **equipe**."
    ),
    destroy=extend_schema(
        summary="Excluir serviço",
        description=(
            "Apenas **dono** ou **equipe**. Serviços com agendamentos não podem ser "
            "excluídos: use `ativo: false`."
        ),
    ),
)
class ServicoViewSet(viewsets.ModelViewSet):
    queryset = Servico.objects.all()
    serializer_class = ServicoSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["ativo", "profissionais"]

    def get_queryset(self):
        servicos = Servico.objects.filter(organizacao_id=self.request.user.organizacao_id)
        if not self.request.user.has_perm("api.change_servico"):
            servicos = servicos.filter(ativo=True)
        return servicos.prefetch_related("profissionais")

    def perform_create(self, serializer):
        serializer.save(organizacao_id=self.request.user.organizacao_id)

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError("Serviço com agendamentos não pode ser excluído. Desative-o.")


@extend_schema_view(
    list=extend_schema(
        summary="Listar disponibilidades",
        description="Horários semanais de trabalho. Filtre por `profissional` e `dia_semana`.",
    ),
    create=extend_schema(summary="Criar disponibilidade", description="Apenas **dono** ou **equipe**."),
    retrieve=extend_schema(summary="Ver disponibilidade"),
    update=extend_schema(summary="Editar disponibilidade", description="Apenas **dono** ou **equipe**."),
    partial_update=extend_schema(
        summary="Editar disponibilidade (parcial)", description="Apenas **dono** ou **equipe**."
    ),
    destroy=extend_schema(summary="Excluir disponibilidade", description="Apenas **dono** ou **equipe**."),
)
class DisponibilidadeViewSet(viewsets.ModelViewSet):
    queryset = Disponibilidade.objects.all()
    serializer_class = DisponibilidadeSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["profissional", "dia_semana"]

    def get_queryset(self):
        disponibilidades = Disponibilidade.objects.filter(
            profissional__organizacao_id=self.request.user.organizacao_id
        )
        if not self.request.user.has_perm("api.change_disponibilidade"):
            disponibilidades = disponibilidades.filter(profissional__ativo=True)
        return disponibilidades


@extend_schema_view(
    list=extend_schema(
        summary="Listar atendidos",
        description="Clientes veem apenas os seus. Dono e equipe veem todos da organização.",
    ),
    create=extend_schema(summary="Criar atendido", description="Apenas **clientes**."),
    retrieve=extend_schema(summary="Ver atendido"),
    update=extend_schema(summary="Editar atendido", description="Apenas o cliente dono do atendido."),
    partial_update=extend_schema(
        summary="Editar atendido (parcial)", description="Apenas o cliente dono do atendido."
    ),
    destroy=extend_schema(summary="Excluir atendido", description="Apenas o cliente dono do atendido."),
)
class AtendidoViewSet(viewsets.ModelViewSet):
    queryset = Atendido.objects.all()
    serializer_class = AtendidoSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["tipo"]

    def get_queryset(self):
        atendidos = Atendido.objects.filter(organizacao_id=self.request.user.organizacao_id)
        if not self.request.user.has_perm("api.ver_todos_atendidos"):
            atendidos = atendidos.filter(dono=self.request.user)
        return atendidos

    def perform_create(self, serializer):
        serializer.save(organizacao_id=self.request.user.organizacao_id, dono=self.request.user)


class AgendamentoFilter(django_filters.FilterSet):
    data_inicio = django_filters.DateFilter(field_name="inicio", lookup_expr="date__gte")
    data_fim = django_filters.DateFilter(field_name="inicio", lookup_expr="date__lte")

    class Meta:
        model = Agendamento
        fields = ["status", "profissional", "servico", "atendido", "data_inicio", "data_fim"]


@extend_schema_view(
    list=extend_schema(
        summary="Listar agendamentos",
        description=(
            "Clientes veem apenas os seus. Dono e equipe veem todos da organização.\n\n"
            "Filtros de data (`data_inicio`, `data_fim`) usam o formato AAAA-MM-DD e "
            "consideram o dia de início do agendamento."
        ),
    ),
    create=extend_schema(
        summary="Criar agendamento",
        description=(
            "Apenas **clientes**. O agendamento é criado com status `solicitado`.\n\n"
            "Regras:\n"
            "- o profissional precisa realizar o serviço;\n"
            "- o atendido (opcional) precisa ser do próprio cliente;\n"
            "- `fim` é calculado pela duração do serviço se não for enviado;\n"
            "- o horário não pode coincidir com outro agendamento ativo "
            "(`solicitado` ou `confirmado`) do profissional.\n\n"
            "Dica: use `/api/horarios-livres/` para descobrir os horários disponíveis."
        ),
    ),
    retrieve=extend_schema(summary="Ver agendamento"),
)
class AgendamentoViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Agendamento.objects.all()
    serializer_class = AgendamentoSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_class = AgendamentoFilter

    def get_queryset(self):
        agendamentos = Agendamento.objects.filter(
            organizacao_id=self.request.user.organizacao_id
        )
        if not self.request.user.has_perm("api.ver_todos_agendamentos"):
            agendamentos = agendamentos.filter(cliente=self.request.user)
        return agendamentos.select_related("servico", "profissional", "cliente", "atendido")

    def perform_create(self, serializer):
        serializer.save(
            organizacao_id=self.request.user.organizacao_id, cliente=self.request.user
        )

    def mudar_status(self, novo_status, permissao):
        if not self.request.user.has_perm(permissao):
            self.permission_denied(self.request)
        agendamento = self.get_object()
        if not agendamento.pode_mudar_para(novo_status):
            return Response(
                {"detail": f"Não é possível mudar de '{agendamento.status}' para '{novo_status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        agendamento.status = novo_status
        agendamento.save()
        return Response(self.get_serializer(agendamento).data)

    @extend_schema(
        summary="Confirmar agendamento",
        description="Apenas **dono** ou **equipe**. Muda o status de `solicitado` para `confirmado`.",
        request=None,
        responses={200: AgendamentoSerializer, 400: OpenApiResponse(description="Transição de status inválida.")},
    )
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def confirmar(self, request, pk=None):
        return self.mudar_status(Agendamento.CONFIRMADO, "api.confirmar_agendamento")

    @extend_schema(
        summary="Concluir agendamento",
        description="Apenas **dono** ou **equipe**. Muda o status de `confirmado` para `concluido`.",
        request=None,
        responses={200: AgendamentoSerializer, 400: OpenApiResponse(description="Transição de status inválida.")},
    )
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def concluir(self, request, pk=None):
        return self.mudar_status(Agendamento.CONCLUIDO, "api.concluir_agendamento")

    @extend_schema(
        summary="Cancelar agendamento",
        description=(
            "Clientes cancelam os próprios agendamentos; dono e equipe cancelam qualquer um. "
            "Só é possível cancelar agendamentos `solicitado` ou `confirmado`."
        ),
        request=None,
        responses={200: AgendamentoSerializer, 400: OpenApiResponse(description="Transição de status inválida.")},
    )
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def cancelar(self, request, pk=None):
        return self.mudar_status(Agendamento.CANCELADO, "api.cancelar_agendamento")


@extend_schema(
    summary="Horários livres",
    description=(
        "Retorna os horários de início disponíveis em um dia, para um serviço.\n\n"
        "O cálculo usa as disponibilidades do profissional naquele dia da semana, "
        "a duração do serviço e os agendamentos ativos já existentes. Os horários "
        "são sugeridos a cada 15 minutos e horários passados não aparecem.\n\n"
        "Sem `profissional`, retorna uma entrada para cada profissional ativo que realiza o serviço."
    ),
    parameters=[HorariosLivresParametrosSerializer],
    responses={200: HorariosLivresSerializer(many=True)},
)
class HorariosLivresView(APIView):
    def get(self, request):
        parametros = HorariosLivresParametrosSerializer(data=request.query_params)
        parametros.is_valid(raise_exception=True)
        dados = parametros.validated_data

        servico = Servico.objects.filter(
            organizacao_id=request.user.organizacao_id, ativo=True, id=dados["servico"]
        ).first()
        if servico is None:
            raise ValidationError({"servico": "Serviço não encontrado."})

        profissionais = servico.profissionais.filter(ativo=True)
        if "profissional" in dados:
            profissionais = profissionais.filter(id=dados["profissional"])

        resultado = [
            {
                "profissional": profissional,
                "horarios": profissional.horarios_livres(servico, dados["data"]),
            }
            for profissional in profissionais
        ]
        serializer = HorariosLivresSerializer(resultado, many=True, context={"request": request})
        return Response(serializer.data)


class AvaliacaoFilter(django_filters.FilterSet):
    profissional = django_filters.NumberFilter(field_name="agendamento__profissional")

    class Meta:
        model = Avaliacao
        fields = ["profissional", "nota"]


@extend_schema_view(
    list=extend_schema(
        summary="Listar avaliações",
        description="Use `?profissional=<id>` para ver as avaliações de um profissional.",
    ),
    create=extend_schema(
        summary="Avaliar agendamento",
        description="Apenas o **cliente** do agendamento, e somente se ele estiver `concluido`. Uma avaliação por agendamento.",
    ),
)
class AvaliacaoViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = Avaliacao.objects.all()
    serializer_class = AvaliacaoSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_class = AvaliacaoFilter

    def get_queryset(self):
        return Avaliacao.objects.filter(
            agendamento__organizacao_id=self.request.user.organizacao_id
        ).select_related("agendamento__cliente")
