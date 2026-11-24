# Óptica Amaru · Sistema de pedidos de lentes

Aplicación web (mobile-first) para gestionar pedidos, convenios y entregas de lentes de Óptica Amaru.
Proyecto Integrado · INACAP Calama · Equipo: Elizabeth Conde, Guido Cortes y Jorge González.

- **Tecnología:** Python 3.12 o 3.13 · Django 5.2 LTS (patrón MVT) · MariaDB 10.5 o superior (el equipo usa 11.4)
- **Metodología:** Scrumban · tablero en Trello: https://trello.com/b/0xcJCM69/proyecto-integrado
- **Convenciones de código:** ver [CONVENCIONES.md](CONVENCIONES.md) (todo en español)

---

## 1. Requisitos previos

1. **Python 3.12 o 3.13** (al instalar, marcar "Add Python to PATH").
2. **XAMPP** con MariaDB **10.5 o superior** encendido (en phpMyAdmin → "Servidor de base de datos" se ve la versión; el XAMPP original trae 10.4 y hay que actualizarlo).
3. **Git** y **Visual Studio Code**.

> Guarden el proyecto **fuera de OneDrive** (por ejemplo `C:\Proyectos\optica_amaru`). OneDrive sincroniza la carpeta `.git` y el entorno virtual y produce conflictos.

## 2. Instalación (primera vez)

```bash
# 1. Clonar el repositorio
git clone <link-del-repositorio>
cd optica_amaru

# 2. Crear y activar el entorno virtual
python -m venv entorno
entorno\Scripts\activate          # Windows
# source entorno/bin/activate     # Mac o Linux

# 3. Instalar las dependencias
pip install -r requisitos.txt

# 4. Crear el archivo de configuración local
copy .env.ejemplo .env            # Windows (en Mac/Linux: cp .env.ejemplo .env)
```

5. En **phpMyAdmin** crear la base de datos `optica_amaru` con cotejamiento `utf8mb4_general_ci`.
6. Revisar en `.env` el usuario y la clave de MariaDB (en XAMPP suele ser `root` sin clave).

```bash
# 7. Crear las tablas
python manage.py migrate

# 8. Crear un usuario administrador (pide RUT, correo y contraseña)
python manage.py createsuperuser

# 9. Levantar el servidor
python manage.py runserver
```

Abrir http://127.0.0.1:8000/

### Datos de prueba (cuentas, pedidos, garantía y citas de muestra)

1. Con la base ya migrada, importar `optica_amaru_datos_ficticios_2026-11-14.sql` (está junto a `manage.py`)
   en phpMyAdmin: base `optica_amaru` → **Importar**. **Borra** los datos que haya en esas tablas.
2. Copiar los PDF de las recetas en `multimedia\recetas\` (8 archivos; no se suben a git).
3. El **mismo día** y **después** del script:

```bash
python manage.py reiniciar_datos_temporales
```

Las fechas de los pedidos se cuentan desde el día en que se importa. Las cuentas (todas con la misma
contraseña de prueba; se entra con el RUT) están al inicio del script: gerente `11.111.111-1`,
trabajador `22.222.222-2`, cliente particular `33.333.333-3`, empresa sin convenio `44.444.444-4`,
cliente con convenio `55.555.555-5` y con convenio por áreas `77.777.777-7`. Los correos son alias
`prueba.amaru+...@gmail.com`, así que ningún aviso llega a terceros.

## 3. Páginas disponibles

| Ruta | Página |
|---|---|
| `/` | Ingreso del cliente (y "Entrar como invitado") |
| `/ingresar/personal/` | Ingreso del personal |
| `/registro/` · `/verificar-correo/` | Crear cuenta y verificar el correo con código |
| `/recuperar-contrasena/` | Recuperar la contraseña con código |
| `/datos-personales/` | Toma de conocimiento Ley N° 21.719 |
| `/cliente/inicio/` · `/cliente/cuenta/` | Inicio y datos de la cuenta del cliente |
| `/trabajador/inicio/` | Panel del trabajador |
| `/gerencia/inicio/` | Panel de gerencia |
| `/catalogo/` · `/catalogo/administrar/` | Catálogo y su administración |
| `/contacto/` · `/contacto/editar/` | Contáctanos y su edición |
| `/receta/` · `/receta/por-revisar/` | Mi receta y recetas por revisar |
| `/pedidos/solicitar/` | Solicitar lentes (3 pasos y firma); empresa: `/pedidos/solicitar/empresa/` |
| `/pedidos/` | Mis pedidos, detalle, pago e imprimir |
| `/pedidos/invitado/` | Modo invitado: pedir sin cuenta o revisar el estado |
| `/pedidos/citas/` | Mis citas y agendar (`/pedidos/citas/nueva/`) |
| `/pedidos/garantia/` | Mis garantías y nuevo reclamo |
| `/pedidos/historial/` · `/pedidos/notificaciones/` | Historial y avisos del cliente |
| `/pedidos/personal/` | Pedidos del personal: detalle, orden de trabajo y retiro |
| `/pedidos/personal/garantias/` | Garantías del personal |
| `/pedidos/personal/citas/` | Agenda; la gerente también `horario/` y `operativos/` |
| `/pedidos/personal/historial/` | Historial de pedidos e informe anual (gerencia) |
| `/lotes/` | Lotes de autorización para las empresas con convenio |
| `/convenios/` | Convenios y sus áreas (gerencia) |
| `/pagos/cuentas/` | Cuentas para transferencia (gerencia) |
| `/personal/cuentas/` | Cuentas del personal (gerencia) |
| `/administracion/` | Panel de administración de Django |

## 4. Estructura del proyecto

```
optica_amaru/
├── configuracion/        Configuración general (settings.py, urls.py)
├── apps/                 Un módulo por área del sistema
│   ├── nucleo/           Plantilla base y redirección según el rol
│   ├── usuarios/         Usuario (RUT y rol), ingreso, registro, códigos y Ley 21.719
│   ├── personal/         Cuentas del personal (solo gerencia)
│   ├── catalogo/         Catálogo de armazones (colores, tallas y stock)
│   ├── contacto/         Sección Contáctanos
│   ├── convenios/        Convenios con empresas y sus áreas
│   ├── recetas/          Recetas, cargas familiares, invitados, citas y operativos
│   ├── pedidos/          Pedidos, firma, garantías, retiro, historial y avisos
│   ├── pagos/            Cuentas para transferencia
│   └── lotes/            Lotes de autorización de descuentos (convenios)
├── plantillas/           HTML (base.html, parciales y una carpeta por módulo)
├── estaticos/            CSS, JavaScript e imágenes del sitio
│   ├── css/              variables.css · base.css · componentes.css · utilidades.css
│   ├── js/               principal · modo_vista · menu_lateral · codigo_verificacion
│   └── imagenes/
├── requisitos.txt        Dependencias
├── .env.ejemplo          Modelo del archivo de configuración local
└── manage.py
```

**Datos temporales:** parte de los pedidos (orden de trabajo, pagos, retiro y lotes) todavía se guarda en
`multimedia/temporal/datos_temporales.json` (`apps/pedidos/temporal.py`), que no se sube a git. El pedido
también se guarda en la base al firmarlo y su estado se copia a la base cada vez que cambia. Cuando todo
esté en modelos, se borran `temporal.py`, `datos_muestra.py` y el comando `reiniciar_datos_temporales`.

## 5. Cómo trabajamos con Git

1. La rama `main` siempre funciona. **Nadie sube cambios directo a `main`.**
2. Antes de empezar: `git checkout main` y `git pull`.
3. Crear una rama por cambio: `git checkout -b Feature/<Nombre>/<fecha>/<descripcion>`
   (ej.: `Feature/EConde/2026-11-24/datos-garantias-citas`).
4. Commits pequeños, en español y en infinitivo: `git commit -m "Agregar formulario de ingreso del cliente"`.
5. Subir la rama (`git push -u origin <nombre-de-la-rama>`) y abrir un *pull request* en GitHub.
6. Otro integrante revisa y aprueba el *pull request* antes de unirlo a `main` (definición de terminado).
7. Al cambiar modelos: `python manage.py makemigrations` y subir también la migración generada.
8. Después de `git pull`: `python manage.py migrate`. Si cambió el script de datos ficticios, volver a
   importarlo y correr `reiniciar_datos_temporales`.

## 6. Pruebas

```bash
python manage.py test
```

Las pruebas usan su propia base y `temporal.datos_de_ejemplo()`, no los datos del script.

## 7. Problemas comunes

- **Error al instalar `mysqlclient`:** usar Python 3.12 o 3.13 (traen instalador listo). Si sigue fallando, instalar "Microsoft C++ Build Tools".
- **`MariaDB 10.5 or later is required`:** el MariaDB de XAMPP es el antiguo (10.4); hay que actualizarlo.
- **`Access denied for user 'root'`:** revisar `BD_USUARIO` y `BD_CLAVE` en `.env`.
- **`Unknown database 'optica_amaru'`:** falta crear la base de datos en phpMyAdmin (paso 5).
- **`#1054 No se reconoce la columna ...` al importar el script:** faltan migraciones; correr `python manage.py migrate` y volver a importar.
- **Cambios de CSS o JS que no se ven:** reiniciar `runserver` y recargar con Ctrl+F5 (y revisar que se subió `VERSION_ESTATICOS`).
