from django.contrib import admin

from .models import Beneficiario, Receta


@admin.register(Beneficiario)
class BeneficiarioAdmin(admin.ModelAdmin):
    list_display = ["nombre", "rut", "parentesco", "titular"]
    list_filter = ["parentesco"]
    search_fields = ["nombre", "rut", "titular__username"]


@admin.register(Receta)
class RecetaAdmin(admin.ModelAdmin):
    list_display = ["__str__", "titular", "fecha_emision", "estado", "subida_en"]
    list_filter = ["estado"]
    search_fields = ["titular__username", "beneficiario__nombre", "beneficiario__rut"]
    readonly_fields = ["subida_en"]
