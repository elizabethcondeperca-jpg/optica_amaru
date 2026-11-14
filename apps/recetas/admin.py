from django.contrib import admin

from .models import Beneficiario


@admin.register(Beneficiario)
class BeneficiarioAdmin(admin.ModelAdmin):
    list_display = ["nombre", "rut", "parentesco", "titular"]
    list_filter = ["parentesco"]
    search_fields = ["nombre", "rut", "titular__username"]
