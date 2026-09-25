import django_filters
from django.db.models import ProtectedError
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView

from .models import (
    Agendamento,
    Atendido,
    Avaliacao,
    Disponibilidade,
    Profissional,
    Servico,
    Vinculo,
)
from .permissions import (
    ClienteOuSomenteLeitura,
    DonoOuEquipe,
    DonoOuEquipeOuSomenteLeitura,
    DonoOuSomenteLeitura,
    MembroDaOrganizacao,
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
    description="Cria um usuário e o vincula como **cliente** à organização informada (pelo slug).",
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
        "Autentica o usuário **em uma organização** e retorna os tokens JWT.\n\n"
        "O token `access` carrega o `organizacao_id`: todas as requisições feitas com ele "
        "acontecem dentro dessa organização. Falha se o usuário não tiver vínculo com ela."
    ),
    responses={
        200: TokensSerializer,
        400: OpenApiResponse(description="E-mail/senha inválidos ou sem vínculo com a organização."),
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
    description="Recebe o token `refresh` e retorna um novo `access` (da mesma organização).",
)
class RenovarView(TokenRefreshView):
    pass


@extend_schema(
    summary="Usuário logado",
    description="Dados do usuário logado, seu papel e a organização do token.",
    responses=EuSerializer,
)
class EuView(APIView):
    def get(self, request):
        dados = {
            "id": request.user.id,
            "first_name": request.user.first_name,
            "email": request.user.email,
            "papel": request.vinculo.papel,
            "organizacao": request.organizacao,
        }
        return Response(EuSerializer(dados).data)


@extend_schema_view(
    get=extend_schema(summary="Ver a organização", description="Dados públicos da organização do token."),
    patch=extend_schema(summary="Editar a organização", description="Apenas o **dono**."),
)
class OrganizacaoView(generics.RetrieveUpdateAPIView):
    serializer_class = OrganizacaoSerializer
    permission_classes = [MembroDaOrganizacao, DonoOuSomenteLeitura]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.organizacao


@extend_schema_view(
    get=extend_schema(
        summary="Listar profissionais",
        description="Clientes veem apenas os profissionais ativos.",
    ),
    post=extend_schema(summary="Criar profissional", description="Apenas **dono** ou **equipe**."),
)
class ProfissionalListView(generics.ListCreateAPIView):
    queryset = Profissional.objects.none()
    serializer_class = ProfissionalSerializer
    permission_classes = [MembroDaOrganizacao, DonoOuEquipeOuSomenteLeitura]
    filterset_fields = ["ativo", "servicos"]

    def get_queryset(self):
        profissionais = Profissional.objects.filter(organizacao=self.request.organizacao)
        if not self.request.vinculo.pode_gerenciar:
            profissionais = profissionais.filter(ativo=True)
        return profissionais.prefetch_related("servicos")

    def perform_create(self, serializer):
        serializer.save(organizacao=self.request.organizacao)


@extend_schema_view(
    get=extend_schema(summary="Ver profissional"),
    put=extend_schema(summary="Editar profissional", description="Apenas **dono** ou **equipe**."),
    patch=extend_schema(summary="Editar profissional (parcial)", description="Apenas **dono** ou **equipe**."),
    delete=extend_schema(
        summary="Excluir profissional",
        description=(
            "Apenas **dono** ou **equipe**. Profissionais com agendamentos não podem ser "
            "excluídos: use `ativo: false`."
        ),
    ),
)
class ProfissionalDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ProfissionalSerializer
    permission_classes = [MembroDaOrganizacao, DonoOuEquipeOuSomenteLeitura]

    def get_queryset(self):
        profissionais = Profissional.objects.filter(organizacao=self.request.organizacao)
        if not self.request.vinculo.pode_gerenciar:
            profissionais = profissionais.filter(ativo=True)
        return profissionais

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError("Profissional com agendamentos não pode ser excluído. Desative-o.")


@extend_schema_view(
    get=extend_schema(summary="Listar serviços", description="Clientes veem apenas os serviços ativos."),
    post=extend_schema(summary="Criar serviço", description="Apenas **dono** ou **equipe**."),
)
class ServicoListView(generics.ListCreateAPIView):
    queryset = Servico.objects.none()
    serializer_class = ServicoSerializer
    permission_classes = [MembroDaOrganizacao, DonoOuEquipeOuSomenteLeitura]
    filterset_fields = ["ativo", "profissionais"]

    def get_queryset(self):
        servicos = Servico.objects.filter(organizacao=self.request.organizacao)
        if not self.request.vinculo.pode_gerenciar:
            servicos = servicos.filter(ativo=True)
        return servicos.prefetch_related("profissionais")

    def perform_create(self, serializer):
        serializer.save(organizacao=self.request.organizacao)


@extend_schema_view(
    get=extend_schema(summary="Ver serviço"),
    put=extend_schema(summary="Editar serviço", description="Apenas **dono** ou **equipe**."),
    patch=extend_schema(summary="Editar serviço (parcial)", description="Apenas **dono** ou **equipe**."),
    delete=extend_schema(
        summary="Excluir serviço",
        description=(
            "Apenas **dono** ou **equipe**. Serviços com agendamentos não podem ser "
            "excluídos: use `ativo: false`."
        ),
    ),
)
class ServicoDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ServicoSerializer
    permission_classes = [MembroDaOrganizacao, DonoOuEquipeOuSomenteLeitura]

    def get_queryset(self):
        servicos = Servico.objects.filter(organizacao=self.request.organizacao)
        if not self.request.vinculo.pode_gerenciar:
            servicos = servicos.filter(ativo=True)
        return servicos

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError("Serviço com agendamentos não pode ser excluído. Desative-o.")


@extend_schema_view(
    get=extend_schema(
        summary="Listar disponibilidades",
        description="Horários semanais de trabalho. Filtre por `profissional` e `dia_semana`.",
    ),
    post=extend_schema(summary="Criar disponibilidade", description="Apenas **dono** ou **equipe**."),
)
class DisponibilidadeListView(generics.ListCreateAPIView):
    queryset = Disponibilidade.objects.none()
    serializer_class = DisponibilidadeSerializer
    permission_classes = [MembroDaOrganizacao, DonoOuEquipeOuSomenteLeitura]
    filterset_fields = ["profissional", "dia_semana"]

    def get_queryset(self):
        disponibilidades = Disponibilidade.objects.filter(
            profissional__organizacao=self.request.organizacao
        )
        if not self.request.vinculo.pode_gerenciar:
            disponibilidades = disponibilidades.filter(profissional__ativo=True)
        return disponibilidades


@extend_schema_view(
    get=extend_schema(summary="Ver disponibilidade"),
    put=extend_schema(summary="Editar disponibilidade", description="Apenas **dono** ou **equipe**."),
    patch=extend_schema(summary="Editar disponibilidade (parcial)", description="Apenas **dono** ou **equipe**."),
    delete=extend_schema(summary="Excluir disponibilidade", description="Apenas **dono** ou **equipe**."),
)
class DisponibilidadeDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = DisponibilidadeSerializer
    permission_classes = [MembroDaOrganizacao, DonoOuEquipeOuSomenteLeitura]

    def get_queryset(self):
        disponibilidades = Disponibilidade.objects.filter(
            profissional__organizacao=self.request.organizacao
        )
        if not self.request.vinculo.pode_gerenciar:
            disponibilidades = disponibilidades.filter(profissional__ativo=True)
        return disponibilidades


@extend_schema_view(
    get=extend_schema(
        summary="Listar atendidos",
        description="Clientes veem apenas os seus. Dono e equipe veem todos da organização.",
    ),
    post=extend_schema(summary="Criar atendido", description="Apenas **clientes**."),
)
class AtendidoListView(generics.ListCreateAPIView):
    queryset = Atendido.objects.none()
    serializer_class = AtendidoSerializer
    permission_classes = [MembroDaOrganizacao, ClienteOuSomenteLeitura]
    filterset_fields = ["tipo"]

    def get_queryset(self):
        atendidos = Atendido.objects.filter(organizacao=self.request.organizacao)
        if self.request.vinculo.papel == Vinculo.CLIENTE:
            atendidos = atendidos.filter(dono=self.request.user)
        return atendidos

    def perform_create(self, serializer):
        serializer.save(organizacao=self.request.organizacao, dono=self.request.user)


@extend_schema_view(
    get=extend_schema(summary="Ver atendido"),
    put=extend_schema(summary="Editar atendido", description="Apenas o cliente dono do atendido."),
    patch=extend_schema(summary="Editar atendido (parcial)", description="Apenas o cliente dono do atendido."),
    delete=extend_schema(summary="Excluir atendido", description="Apenas o cliente dono do atendido."),
)
class AtendidoDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AtendidoSerializer
    permission_classes = [MembroDaOrganizacao, ClienteOuSomenteLeitura]

    def get_queryset(self):
        atendidos = Atendido.objects.filter(organizacao=self.request.organizacao)
        if self.request.vinculo.papel == Vinculo.CLIENTE:
            atendidos = atendidos.filter(dono=self.request.user)
        return atendidos


class AgendamentoFilter(django_filters.FilterSet):
    data_inicio = django_filters.DateFilter(field_name="inicio", lookup_expr="date__gte")
    data_fim = django_filters.DateFilter(field_name="inicio", lookup_expr="date__lte")

    class Meta:
        model = Agendamento
        fields = ["status", "profissional", "servico", "atendido", "data_inicio", "data_fim"]


def agendamentos_visiveis(request):
    agendamentos = Agendamento.objects.filter(organizacao=request.organizacao)
    if request.vinculo.papel == Vinculo.CLIENTE:
        agendamentos = agendamentos.filter(cliente=request.user)
    return agendamentos.select_related("servico", "profissional", "cliente", "atendido")


@extend_schema_view(
    get=extend_schema(
        summary="Listar agendamentos",
        description=(
            "Clientes veem apenas os seus. Dono e equipe veem todos da organização.\n\n"
            "Filtros de data (`data_inicio`, `data_fim`) usam o formato AAAA-MM-DD e "
            "consideram o dia de início do agendamento."
        ),
    ),
    post=extend_schema(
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
)
class AgendamentoListView(generics.ListCreateAPIView):
    queryset = Agendamento.objects.none()
    serializer_class = AgendamentoSerializer
    permission_classes = [MembroDaOrganizacao, ClienteOuSomenteLeitura]
    filterset_class = AgendamentoFilter

    def get_queryset(self):
        return agendamentos_visiveis(self.request)

    def perform_create(self, serializer):
        serializer.save(organizacao=self.request.organizacao, cliente=self.request.user)


@extend_schema(summary="Ver agendamento")
class AgendamentoDetailView(generics.RetrieveAPIView):
    serializer_class = AgendamentoSerializer

    def get_queryset(self):
        return agendamentos_visiveis(self.request)


def mudar_status(agendamento, novo_status):
    if not agendamento.pode_mudar_para(novo_status):
        return Response(
            {"detail": f"Não é possível mudar de '{agendamento.status}' para '{novo_status}'."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    agendamento.status = novo_status
    agendamento.save()
    return Response(AgendamentoSerializer(agendamento).data)


@extend_schema(
    summary="Confirmar agendamento",
    description="Apenas **dono** ou **equipe**. Muda o status de `solicitado` para `confirmado`.",
    request=None,
    responses={200: AgendamentoSerializer, 400: OpenApiResponse(description="Transição de status inválida.")},
)
class ConfirmarAgendamentoView(generics.GenericAPIView):
    serializer_class = AgendamentoSerializer
    permission_classes = [MembroDaOrganizacao, DonoOuEquipe]

    def get_queryset(self):
        return agendamentos_visiveis(self.request)

    def post(self, request, pk):
        return mudar_status(self.get_object(), Agendamento.CONFIRMADO)


@extend_schema(
    summary="Concluir agendamento",
    description="Apenas **dono** ou **equipe**. Muda o status de `confirmado` para `concluido`.",
    request=None,
    responses={200: AgendamentoSerializer, 400: OpenApiResponse(description="Transição de status inválida.")},
)
class ConcluirAgendamentoView(generics.GenericAPIView):
    serializer_class = AgendamentoSerializer
    permission_classes = [MembroDaOrganizacao, DonoOuEquipe]

    def get_queryset(self):
        return agendamentos_visiveis(self.request)

    def post(self, request, pk):
        return mudar_status(self.get_object(), Agendamento.CONCLUIDO)


@extend_schema(
    summary="Cancelar agendamento",
    description=(
        "Clientes cancelam os próprios agendamentos; dono e equipe cancelam qualquer um. "
        "Só é possível cancelar agendamentos `solicitado` ou `confirmado`."
    ),
    request=None,
    responses={200: AgendamentoSerializer, 400: OpenApiResponse(description="Transição de status inválida.")},
)
class CancelarAgendamentoView(generics.GenericAPIView):
    serializer_class = AgendamentoSerializer

    def get_queryset(self):
        return agendamentos_visiveis(self.request)

    def post(self, request, pk):
        return mudar_status(self.get_object(), Agendamento.CANCELADO)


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
            organizacao=request.organizacao, ativo=True, id=dados["servico"]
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
        return Response(HorariosLivresSerializer(resultado, many=True).data)


class AvaliacaoFilter(django_filters.FilterSet):
    profissional = django_filters.NumberFilter(field_name="agendamento__profissional")

    class Meta:
        model = Avaliacao
        fields = ["profissional", "nota"]


@extend_schema_view(
    get=extend_schema(
        summary="Listar avaliações",
        description="Use `?profissional=<id>` para ver as avaliações de um profissional.",
    ),
    post=extend_schema(
        summary="Avaliar agendamento",
        description="Apenas o **cliente** do agendamento, e somente se ele estiver `concluido`. Uma avaliação por agendamento.",
    ),
)
class AvaliacaoListView(generics.ListCreateAPIView):
    queryset = Avaliacao.objects.none()
    serializer_class = AvaliacaoSerializer
    permission_classes = [MembroDaOrganizacao, ClienteOuSomenteLeitura]
    filterset_class = AvaliacaoFilter

    def get_queryset(self):
        return Avaliacao.objects.filter(
            agendamento__organizacao=self.request.organizacao
        ).select_related("agendamento__cliente")
