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
    Vinculo,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (("Foto", {"fields": ["foto"]}),)


class VinculoInline(admin.TabularInline):
    model = Vinculo
    extra = 1


@admin.register(Organizacao)
class OrganizacaoAdmin(admin.ModelAdmin):
    list_display = ["nome", "slug", "dono"]
    search_fields = ["nome", "slug"]
    prepopulated_fields = {"slug": ["nome"]}
    inlines = [VinculoInline]


@admin.register(Vinculo)
class VinculoAdmin(admin.ModelAdmin):
    list_display = ["usuario", "organizacao", "papel"]
    list_filter = ["organizacao", "papel"]
    search_fields = ["usuario__email", "usuario__username"]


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
