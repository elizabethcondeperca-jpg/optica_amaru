"""Pedido de lentes y su historial (HU09, HU10, HU11, HU14, HU15, HU24).

Un pedido nace al firmar el presupuesto. Guarda una copia de los montos y
de las líneas del presupuesto tal como el cliente los aceptó: si después
cambia el precio del catálogo o el descuento del convenio, el pedido no cambia.

Qué está en la base de datos y qué no (24-11-2026):
    - Pedido, LineaPedido e HistorialPedido: se guardan al firmar el
      presupuesto (views.guardar_pedido). El historial de la gerente (HU29) y
      las garantías los leen de aquí.
    - ContadorPedido: reparte los números OA-0001, OA-0002... sin repetir.
    - Garantia, HistorialGarantia y ArchivoGarantia (HU17, HU38): las usa
      views_garantia.py.
    - Las demás pantallas de pedidos todavía leen temporal.py, que solo copia
      aquí el estado de cada pedido (temporal.copiar_estados).

PENDIENTE (backend · Jorge): que las vistas de temporal.py lean y guarden
en estos modelos, y agregar OrdenTrabajo, Pago, Lote y Retiro.
"""

from django.conf import settings
from django.db import models, transaction
from django.db.models import Q

from . import opciones


class Pedido(models.Model):
    """Solicitud de lentes de un cliente con cuenta o de un invitado."""

    # Estados de RF11. "rechazado" = la empresa no autorizó el descuento.
    ESTADOS = [
        ("recibido", "Recibido"),
        ("por_autorizar", "Por autorizar"),
        ("en_laboratorio", "En laboratorio"),
        ("listo", "Listo para retiro"),
        ("retirado", "Retirado"),
        ("rechazado", "No autorizado"),
        ("cancelado", "Cancelado"),
    ]
    METODOS_FIRMA = [
        ("dibujo", "Firma dibujada"),
        ("codigo", "Código por correo"),
        ("casilla", "Casilla de aceptación"),      # pedido grupal de una empresa sin convenio
    ]
    CRISTALES = [(c["valor"], c["nombre"]) for c in opciones.CRISTALES]
    # Los mismos tipos que filtra el historial de la gerente (HU29)
    TIPOS_CLIENTE = [
        ("particular", "Particular"),
        ("convenio", "Convenio"),
        ("empresa", "Empresa sin convenio"),
        ("invitado", "Sin cuenta (invitado)"),
    ]

    # Quién pide: un cliente con cuenta o un invitado, uno de los dos.
    # PROTECT: el registro se conserva al menos un año (RNF9).
    cliente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
                                related_name="pedidos")
    invitado = models.ForeignKey("recetas.ClienteInvitado", on_delete=models.PROTECT, null=True, blank=True,
                                 related_name="pedidos")
    # Se guarda al firmar: el tipo de la cuenta puede cambiar después
    tipo_cliente = models.CharField("tipo de cliente", max_length=10, choices=TIPOS_CLIENTE)
    # Vacío si los lentes son para el titular (HU08)
    beneficiario = models.ForeignKey("recetas.Beneficiario", on_delete=models.PROTECT, null=True, blank=True,
                                     related_name="pedidos")
    receta = models.ForeignKey("recetas.Receta", on_delete=models.PROTECT, null=True, blank=True,
                               related_name="pedidos")

    # Lo que eligió (HU09). Vacíos en el pedido grupal de una empresa sin convenio:
    # ahí cada trabajador es una línea del presupuesto.
    variante = models.ForeignKey("catalogo.ArmazonVariante", on_delete=models.PROTECT, null=True, blank=True,
                                 related_name="pedidos", verbose_name="armazón")
    cristal = models.CharField(max_length=12, choices=CRISTALES, blank=True)
    plazo = models.CharField("plazo de entrega", max_length=30, help_text="Según el tipo de cristal (RF13).")

    # Montos en pesos al firmar (HU14, HU15)
    total = models.PositiveIntegerField("total (CLP)")
    convenio = models.ForeignKey("convenios.Convenio", on_delete=models.PROTECT, null=True, blank=True,
                                 related_name="pedidos")
    area = models.CharField("área del sindicato", max_length=60, blank=True)          # HU43
    descuento_texto = models.CharField("descuento", max_length=80, blank=True)       # "50 %" o "$30.000"
    cubre = models.PositiveIntegerField("cubre la empresa (CLP)", default=0)
    cuotas = models.PositiveSmallIntegerField(default=0, help_text="0 si no hay descuento por planilla.")
    mes_inicio = models.CharField("mes del primer descuento", max_length=20, blank=True)   # "Diciembre 2026"

    estado = models.CharField(max_length=15, choices=ESTADOS, default="recibido")

    # Aceptación del presupuesto (HU24): método, fecha, hora y usuario
    metodo_firma = models.CharField("método de firma", max_length=7, choices=METODOS_FIRMA)
    firma_archivo = models.CharField(max_length=40, blank=True, editable=False,
                                     help_text="PNG en privado/firmas/ (archivos_firma.py).")
    codigo_firma = models.ForeignKey("usuarios.CodigoVerificacion", on_delete=models.SET_NULL, null=True, blank=True,
                                     editable=False, related_name="+")
    presupuesto_huella = models.CharField(max_length=64, blank=True, editable=False)
    aceptado_en = models.DateTimeField("aceptado el", auto_now_add=True)

    boleta = models.CharField(max_length=30, blank=True)
    notas = models.TextField(blank=True)

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(cliente__isnull=False, invitado__isnull=True) | Q(cliente__isnull=True, invitado__isnull=False),
                name="pedido_de_cliente_o_invitado",
            ),
            models.CheckConstraint(condition=Q(cubre__lte=models.F("total")), name="pedido_cubre_hasta_el_total"),
        ]

    @property
    def numero(self):
        """OA-0009 para el pedido 9."""
        return f"OA-{self.pk:04d}"

    @property
    def paga(self):
        """Lo que paga el cliente: el total menos lo que cubre la empresa."""
        return self.total - self.cubre

    @property
    def valor_cuota(self):
        """Valor de cada cuota, redondeado hacia arriba (0 si no hay cuotas)."""
        return -(-self.paga // self.cuotas) if self.cuotas else 0

    def comprador(self):
        """El Usuario o el ClienteInvitado que hizo el pedido."""
        return self.cliente or self.invitado

    def registrar(self, texto, responsable, estado=""):
        """Agrega una línea al historial: qué pasó, cuándo y quién (RF11)."""
        return self.historial.create(texto=texto, responsable=responsable, estado=estado)

    @transaction.atomic
    def cambiar_estado(self, estado, texto, responsable):
        """Cambia el estado y lo deja en el historial (HU11)."""
        self.estado = estado
        self.save(update_fields=["estado"])
        return self.registrar(texto, responsable, estado)

    def __str__(self):
        return f"{self.numero if self.pk else 'Pedido nuevo'} · {self.comprador()}"


class LineaPedido(models.Model):
    """Una línea del presupuesto aceptado: armazón, cristal, tratamiento o,
    en el pedido grupal, los lentes de un trabajador."""

    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="lineas")
    descripcion = models.CharField("descripción", max_length=200)
    monto = models.PositiveIntegerField("monto (CLP)")

    class Meta:
        ordering = ["id"]
        verbose_name = "línea del pedido"
        verbose_name_plural = "líneas del pedido"

    def __str__(self):
        return f"{self.descripcion}: {opciones.pesos(self.monto)}"


class HistorialPedido(models.Model):
    """Cada cambio del pedido con fecha, hora y responsable (HU10, HU11)."""

    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="historial")
    # Estado al que pasó, o un hito sin cambio de estado ("firmado", "lote"); vacío si es solo una nota
    estado = models.CharField(max_length=15, blank=True)
    texto = models.CharField(max_length=200)
    fecha = models.DateTimeField(auto_now_add=True)
    # Nombre y no ForeignKey: puede ser un invitado o "Sistema", y debe seguir
    # leyéndose aunque la cuenta se borre.
    responsable = models.CharField(max_length=150)

    class Meta:
        ordering = ["fecha", "id"]
        verbose_name = "historial del pedido"
        verbose_name_plural = "historial de los pedidos"

    def __str__(self):
        return f"{self.pedido.numero} · {self.texto}"

class ContadorPedido(models.Model):
    """Coordina la asignación consecutiva de números de pedido."""

    ultimo_numero = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"Último número de pedido: {self.ultimo_numero}"

class Garantia(models.Model):
    """Reclamo de garantía de un pedido ya retirado (HU17, HU38).

    Su número es G-0001, G-0002... (sale del id). "activa" en False la oculta
    sin borrarla. Lo que pasa con ella queda en HistorialGarantia.
    """

    TIPOS = [
        ("garantia", "Garantía"),
        ("reclamo", "Reclamo"),
    ]

    ESTADOS = [
        ("recibida", "Recibida"),
        ("en_revision", "En revisión"),
        ("en_laboratorio", "En laboratorio"),
        ("resuelta", "Resuelta"),
        ("rechazada", "Sin garantía"),
    ]

    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.PROTECT,
        related_name="garantias",
    )
    tipo = models.CharField(max_length=15, choices=TIPOS, default="garantia")
    motivo = models.CharField(max_length=60)
    detalle = models.TextField()
    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default="recibida",
    )
    laboratorio = models.CharField(max_length=100, blank=True)
    accion = models.CharField(max_length=80, blank=True)
    respuesta = models.TextField(blank=True)
    creada = models.DateTimeField(auto_now_add=True)
    activa = models.BooleanField(default=True)

    @property
    def numero(self):
        return f"G-{self.pk:04d}" if self.pk else "Garantía nueva"

    def __str__(self):
        return f"{self.numero} · {self.pedido.numero}"


class HistorialGarantia(models.Model):
    """Cada paso de la garantía: estado, texto, fecha y quién lo hizo."""

    garantia = models.ForeignKey(
        Garantia,
        on_delete=models.PROTECT,
        related_name="historial",
    )
    estado = models.CharField(max_length=20, blank=True)
    texto = models.CharField(max_length=200)
    fecha = models.DateTimeField(auto_now_add=True)
    responsable = models.CharField(max_length=150)

    class Meta:
        ordering = ["fecha", "id"]

    def __str__(self):
        return f"{self.garantia.numero} · {self.texto}"


class ArchivoGarantia(models.Model):
    """Foto que sube el cliente con su reclamo (JPG o PNG, en multimedia/garantias/)."""

    garantia = models.ForeignKey(
        Garantia,
        on_delete=models.PROTECT,
        related_name="archivos",
    )
    archivo = models.FileField(upload_to="garantias/")
    tipo_archivo = models.CharField(max_length=20)
    tamano = models.PositiveIntegerField()
    fecha_carga = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Archivo de {self.garantia.numero}"