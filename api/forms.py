from django import forms
from django.contrib.auth.forms import PasswordResetForm


class RedefinirSenhaForm(PasswordResetForm):
    organizacao = forms.SlugField()

    def get_users(self, email):
        slug = self.cleaned_data["organizacao"]
        for usuario in super().get_users(email):
            if usuario.organizacao and usuario.organizacao.slug == slug:
                yield usuario
