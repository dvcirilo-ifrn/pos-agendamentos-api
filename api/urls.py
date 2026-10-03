from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("recursos", views.RecursoViewSet)
router.register("servicos", views.ServicoViewSet)
router.register("disponibilidades", views.DisponibilidadeViewSet)
router.register("agendamentos", views.AgendamentoViewSet)
router.register("avaliacoes", views.AvaliacaoViewSet, basename="avaliacao")

app_name = "api"
urlpatterns = [
    path("auth/cadastro/", views.CadastroView.as_view(), name="cadastro"),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/renovar/", views.RenovarView.as_view(), name="renovar"),
    path("auth/redefinir-senha/", views.RedefinirSenhaView.as_view(), name="redefinir-senha"),
    path("auth/alterar-senha/", views.AlterarSenhaView.as_view(), name="alterar-senha"),
    path("auth/eu/", views.EuView.as_view(), name="eu"),
    path("organizacao/", views.OrganizacaoView.as_view(), name="organizacao"),
    path("horarios-livres/", views.HorariosLivresView.as_view(), name="horarios-livres"),
    path("", include(router.urls)),
]
