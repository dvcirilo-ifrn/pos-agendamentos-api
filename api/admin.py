from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    Agendamento,
    Atendido,
    Avaliacao,
    Disponibilidade,
    Organizacao,
    Profissional,
    Servico,
    User,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["username", "email", "first_name", "organizacao", "is_staff"]
    list_filter = ["organizacao", "groups", "is_staff", "is_active"]
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Organização", {"fields": ["organizacao", "foto"]}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Organização", {"fields": ["organizacao", "groups", "email", "first_name"]}),
    )


@admin.register(Organizacao)
class OrganizacaoAdmin(admin.ModelAdmin):
    list_display = ["nome", "slug"]
    search_fields = ["nome", "slug"]
    prepopulated_fields = {"slug": ["nome"]}


@admin.register(Profissional)
class ProfissionalAdmin(admin.ModelAdmin):
    list_display = ["nome", "organizacao", "ativo"]
    list_filter = ["organizacao", "ativo"]
    search_fields = ["nome"]


@admin.register(Servico)
class ServicoAdmin(admin.ModelAdmin):
    list_display = ["nome", "organizacao", "duracao_min", "preco", "ativo"]
    list_filter = ["organizacao", "ativo"]
    search_fields = ["nome"]
    filter_horizontal = ["profissionais"]


@admin.register(Atendido)
class AtendidoAdmin(admin.ModelAdmin):
    list_display = ["nome", "tipo", "dono", "organizacao"]
    list_filter = ["organizacao", "tipo"]
    search_fields = ["nome", "dono__email"]


@admin.register(Disponibilidade)
class DisponibilidadeAdmin(admin.ModelAdmin):
    list_display = ["profissional", "dia_semana", "hora_inicio", "hora_fim"]
    list_filter = ["profissional__organizacao", "dia_semana"]


@admin.register(Agendamento)
class AgendamentoAdmin(admin.ModelAdmin):
    list_display = ["inicio", "servico", "profissional", "cliente", "status"]
    list_filter = ["organizacao", "status", "profissional"]
    search_fields = ["cliente__email", "servico__nome", "profissional__nome"]
    date_hierarchy = "inicio"


@admin.register(Avaliacao)
class AvaliacaoAdmin(admin.ModelAdmin):
    list_display = ["agendamento", "nota", "criado_em"]
    list_filter = ["nota"]
