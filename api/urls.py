from django.urls import path

from . import views

app_name = "api"
urlpatterns = [
    path("auth/cadastro/", views.CadastroView.as_view(), name="cadastro"),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/renovar/", views.RenovarView.as_view(), name="renovar"),
    path("auth/eu/", views.EuView.as_view(), name="eu"),
    path("organizacao/", views.OrganizacaoView.as_view(), name="organizacao"),
    path("profissionais/", views.ProfissionalListView.as_view(), name="profissionais"),
    path("profissionais/<int:pk>/", views.ProfissionalDetailView.as_view(), name="profissional"),
    path("servicos/", views.ServicoListView.as_view(), name="servicos"),
    path("servicos/<int:pk>/", views.ServicoDetailView.as_view(), name="servico"),
    path("disponibilidades/", views.DisponibilidadeListView.as_view(), name="disponibilidades"),
    path("disponibilidades/<int:pk>/", views.DisponibilidadeDetailView.as_view(), name="disponibilidade"),
    path("atendidos/", views.AtendidoListView.as_view(), name="atendidos"),
    path("atendidos/<int:pk>/", views.AtendidoDetailView.as_view(), name="atendido"),
    path("agendamentos/", views.AgendamentoListView.as_view(), name="agendamentos"),
    path("agendamentos/<int:pk>/", views.AgendamentoDetailView.as_view(), name="agendamento"),
    path("agendamentos/<int:pk>/confirmar/", views.ConfirmarAgendamentoView.as_view(), name="confirmar"),
    path("agendamentos/<int:pk>/concluir/", views.ConcluirAgendamentoView.as_view(), name="concluir"),
    path("agendamentos/<int:pk>/cancelar/", views.CancelarAgendamentoView.as_view(), name="cancelar"),
    path("horarios-livres/", views.HorariosLivresView.as_view(), name="horarios-livres"),
    path("avaliacoes/", views.AvaliacaoListView.as_view(), name="avaliacoes"),
]
