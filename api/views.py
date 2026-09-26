import django_filters
from drf_spectacular.utils import OpenApiResponse, extend_schema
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


class CadastroView(generics.CreateAPIView):
    """
    Cria um usuário no grupo **Cliente** da organização informada (pelo slug).

    Cada organização tem seus próprios usuários: o mesmo e-mail pode ser
    cadastrado em outras organizações, com outra senha.
    """

    serializer_class = CadastroSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle, ScopedRateThrottle]
    throttle_scope = "auth"


@extend_schema(
    responses={
        200: TokensSerializer,
        400: OpenApiResponse(description="Organização, e-mail ou senha inválidos."),
    },
)
class LoginView(generics.GenericAPIView):
    """
    Autentica o usuário **da organização informada** e retorna os tokens JWT.

    Todas as requisições feitas com o token acontecem dentro dessa organização.
    """

    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle, ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data)


class RenovarView(TokenRefreshView):
    """Recebe o token `refresh` e retorna um novo `access`."""


class EuView(generics.RetrieveUpdateAPIView):
    """
    Dados do usuário logado: organização, grupos e permissões.

    Use `permissoes` para mostrar ou esconder ações no app, ex.: o botão
    "Confirmar" só para quem tem `api.confirmar_agendamento`.

    O `PATCH` altera o `nome` e a `foto` (envie a foto como `multipart/form-data`).
    """

    serializer_class = EuSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user


class OrganizacaoView(generics.RetrieveUpdateAPIView):
    """
    Dados da organização do usuário logado.

    O `PATCH` exige a permissão `api.change_organizacao` (grupo Dono).
    """

    queryset = Organizacao.objects.all()
    serializer_class = OrganizacaoSerializer
    permission_classes = [DjangoModelPermissions]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user.organizacao


class ProfissionalViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    """
    Quem realiza os atendimentos.

    Criar e editar exige as permissões `api.add_profissional` e
    `api.change_profissional` (grupos Dono e Equipe). Não há exclusão:
    use `ativo: false`. Quem não pode editar vê apenas os profissionais ativos.

    `capacidade` é quantos agendamentos o profissional atende ao mesmo tempo:
    1 para um atendimento individual, ou mais para aulas em grupo, salas e
    laboratórios.
    """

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


class ServicoViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    """
    O que a organização oferece.

    Criar e editar exige as permissões `api.add_servico` e `api.change_servico`
    (grupos Dono e Equipe). Não há exclusão: use `ativo: false`. Quem não pode
    editar vê apenas os serviços ativos.
    """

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


class DisponibilidadeViewSet(viewsets.ModelViewSet):
    """
    Horários semanais de trabalho de cada profissional.

    Alterar exige as permissões `api.add/change/delete_disponibilidade`
    (grupos Dono e Equipe). Filtre por `profissional` e `dia_semana`.
    """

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


class AtendidoViewSet(viewsets.ModelViewSet):
    """
    Quem ou o que é atendido, quando não é o próprio cliente (pet, carro, filho...).

    Alterar exige as permissões `api.add/change/delete_atendido` (grupo Cliente).
    Quem não tem `api.view_atendido` (ex.: clientes) vê apenas os seus.
    """

    queryset = Atendido.objects.all()
    serializer_class = AtendidoSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["tipo"]

    def get_queryset(self):
        atendidos = Atendido.objects.filter(organizacao_id=self.request.user.organizacao_id)
        if not self.request.user.has_perm("api.view_atendido"):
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


class AgendamentoViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    """
    Reservas de horário.

    Criar exige a permissão `api.add_agendamento` (grupo Cliente). O agendamento
    começa como `solicitado`, e o `fim` é calculado pela duração do serviço.

    Regras ao criar:
    - o profissional precisa realizar o serviço;
    - o atendido (opcional) precisa ser do próprio cliente;
    - a mesma pessoa (o cliente ou o atendido) não pode ter dois agendamentos
      ativos (`solicitado` ou `confirmado`) em horários que se sobrepõem;
    - o profissional precisa ter vaga no horário: ele atende até `capacidade`
      agendamentos ativos ao mesmo tempo.

    Use `/api/horarios-livres/` para descobrir os horários disponíveis.
    O status muda apenas pelas ações `confirmar`, `concluir` e `cancelar`.

    Quem não tem `api.view_agendamento` (ex.: clientes) vê apenas os seus.
    Os filtros `data_inicio` e `data_fim` usam o formato AAAA-MM-DD.
    """

    queryset = Agendamento.objects.all()
    serializer_class = AgendamentoSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_class = AgendamentoFilter

    def get_queryset(self):
        agendamentos = Agendamento.objects.filter(
            organizacao_id=self.request.user.organizacao_id
        )
        if not self.request.user.has_perm("api.view_agendamento"):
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
        description="Exige `api.confirmar_agendamento`. Muda de `solicitado` para `confirmado`.",
        request=None,
        responses={200: AgendamentoSerializer, 400: OpenApiResponse(description="Transição de status inválida.")},
    )
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def confirmar(self, request, pk=None):
        return self.mudar_status(Agendamento.CONFIRMADO, "api.confirmar_agendamento")

    @extend_schema(
        summary="Concluir agendamento",
        description="Exige `api.concluir_agendamento`. Muda de `confirmado` para `concluido`.",
        request=None,
        responses={200: AgendamentoSerializer, 400: OpenApiResponse(description="Transição de status inválida.")},
    )
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def concluir(self, request, pk=None):
        return self.mudar_status(Agendamento.CONCLUIDO, "api.concluir_agendamento")

    @extend_schema(
        summary="Cancelar agendamento",
        description=(
            "Exige `api.cancelar_agendamento`. Clientes cancelam os próprios agendamentos. "
            "Só é possível cancelar agendamentos `solicitado` ou `confirmado`."
        ),
        request=None,
        responses={200: AgendamentoSerializer, 400: OpenApiResponse(description="Transição de status inválida.")},
    )
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def cancelar(self, request, pk=None):
        return self.mudar_status(Agendamento.CANCELADO, "api.cancelar_agendamento")

    @extend_schema(
        summary="Avaliar agendamento",
        description=(
            "Exige `api.avaliar_agendamento` (grupo Cliente). Só o cliente do agendamento "
            "avalia, uma única vez, e somente se estiver `concluido`."
        ),
        request=AvaliacaoSerializer,
        responses={200: AvaliacaoSerializer},
    )
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def avaliar(self, request, pk=None):
        if not request.user.has_perm("api.avaliar_agendamento"):
            self.permission_denied(request)
        agendamento = self.get_object()
        if agendamento.cliente != request.user:
            self.permission_denied(request)
        if agendamento.status != Agendamento.CONCLUIDO:
            raise ValidationError("Só é possível avaliar agendamentos concluídos.")
        if agendamento.nota is not None:
            raise ValidationError("Este agendamento já foi avaliado.")
        serializer = AvaliacaoSerializer(agendamento, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class AvaliacaoViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """
    Avaliações dos agendamentos concluídos, visíveis para todos da organização.

    Use `?profissional=<id>` para ver as avaliações de um profissional.
    Para avaliar, use `POST /api/agendamentos/{id}/avaliar/`.
    """

    queryset = Agendamento.objects.all()
    serializer_class = AvaliacaoSerializer
    filterset_fields = ["profissional", "servico", "nota"]

    def get_queryset(self):
        return (
            Agendamento.objects.filter(organizacao_id=self.request.user.organizacao_id)
            .exclude(nota=None)
            .select_related("cliente", "servico", "profissional")
            .order_by("-inicio")
        )


@extend_schema(
    parameters=[HorariosLivresParametrosSerializer],
    responses={200: HorariosLivresSerializer(many=True)},
)
class HorariosLivresView(APIView):
    """
    Horários de início disponíveis em um dia, para um serviço.

    O cálculo usa as disponibilidades do profissional naquele dia da semana,
    a duração do serviço e os agendamentos ativos já existentes. Os horários
    são sugeridos a cada 15 minutos e horários passados não aparecem.

    Sem `profissional`, retorna uma entrada para cada profissional ativo que
    realiza o serviço.
    """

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
