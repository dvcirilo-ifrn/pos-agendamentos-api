from rest_framework import permissions

from .models import Vinculo


class MembroDaOrganizacao(permissions.BasePermission):
    message = "Você não tem vínculo com a organização deste token."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        vinculo = (
            Vinculo.objects.select_related("organizacao")
            .filter(usuario=request.user, organizacao_id=request.auth.get("organizacao_id"))
            .first()
        )
        if vinculo is None:
            return False

        request.vinculo = vinculo
        request.organizacao = vinculo.organizacao
        return True


class DonoOuSomenteLeitura(permissions.BasePermission):
    message = "Apenas o dono da organização pode fazer isso."

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.vinculo.papel == Vinculo.DONO


class DonoOuEquipe(permissions.BasePermission):
    message = "Apenas o dono ou a equipe da organização podem fazer isso."

    def has_permission(self, request, view):
        return request.vinculo.pode_gerenciar


class DonoOuEquipeOuSomenteLeitura(permissions.BasePermission):
    message = "Apenas o dono ou a equipe da organização podem fazer isso."

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.vinculo.pode_gerenciar


class ClienteOuSomenteLeitura(permissions.BasePermission):
    message = "Apenas clientes podem fazer isso."

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.vinculo.papel == Vinculo.CLIENTE
