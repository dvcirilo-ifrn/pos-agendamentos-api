from rest_framework import permissions

from .models import Vinculo


def get_vinculo(request):
    if not request.user or not request.user.is_authenticated:
        return None
    return (
        Vinculo.objects.select_related("organizacao")
        .filter(usuario=request.user, organizacao_id=request.auth.get("organizacao_id"))
        .first()
    )


class MembroDaOrganizacao(permissions.BasePermission):
    message = "Você não tem vínculo com a organização deste token."

    def has_permission(self, request, view):
        return get_vinculo(request) is not None


class DonoOuSomenteLeitura(permissions.BasePermission):
    message = "Apenas o dono da organização pode fazer isso."

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        vinculo = get_vinculo(request)
        return vinculo is not None and vinculo.papel == Vinculo.DONO


class DonoOuEquipe(permissions.BasePermission):
    message = "Apenas o dono ou a equipe da organização podem fazer isso."

    def has_permission(self, request, view):
        vinculo = get_vinculo(request)
        return vinculo is not None and vinculo.pode_gerenciar


class DonoOuEquipeOuSomenteLeitura(permissions.BasePermission):
    message = "Apenas o dono ou a equipe da organização podem fazer isso."

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        vinculo = get_vinculo(request)
        return vinculo is not None and vinculo.pode_gerenciar


class ClienteOuSomenteLeitura(permissions.BasePermission):
    message = "Apenas clientes podem fazer isso."

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        vinculo = get_vinculo(request)
        return vinculo is not None and vinculo.papel == Vinculo.CLIENTE
