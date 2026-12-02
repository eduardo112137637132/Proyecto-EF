
import json
import os
import re
from datetime import datetime
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
# ==========================================
# CONFIGURACIÓN
# ==========================================

ARCHIVO = "expedientes.json"
ARCHIVO_CONTADOR = "ultimo_codigo.txt"
ARCHIVO_TEMPORAL = ARCHIVO + ".tmp"

ESTADOS = [
    "Registrado",
    "En revisión",
    "Derivado",
    "Atendido",
    "Archivado"
]

TRANSICIONES_ESTADO = {
    "Registrado": ["En revisión", "Derivado"],
    "En revisión": ["Derivado", "Atendido"],
    "Derivado": ["En revisión"],
    "Atendido": ["Archivado"],
    "Archivado": []
}

AREAS = [
    "Mesa de Partes",
    "Administración",
    "Recursos Humanos",
    "Asesoría Jurídica",
    "Gerencia General",
    "Desarrollo Económico",
    "Tesorería",
    "Contabilidad",
    "Logística",
    "Infraestructura y Obras Públicas"
]

TIPOS_IDENTIDAD = [
    "DNI",
    "Carné de extranjería",
    "Pasaporte",
    "Otro"
]

TIPOS_DOCUMENTO = [
    "Carta",
    "Solicitud",
    "Informe",
    "Oficio",
    "Memorando",
    "Otro"
]

MAX_LONGITUD_NOMBRE = 100
MAX_LONGITUD_ASUNTO = 200
MAX_LONGITUD_COMENTARIO = 500

CAMPOS = [
    "codigo",
    "nombre_completo",
    "tipo_documento_identidad",
    "numero_documento",
    "tipo_documento_presentado",
    "asunto",
    "fecha_recepcion",
    "folios",
    "estado",
    "fecha_actualizacion"
]

expedientes = []


# ==========================================
# 1. VALIDACIONES
# ==========================================

def validar_nombre(texto):
    texto = texto.strip()

    if not texto:
        return False, "El nombre es obligatorio."

    if len(texto) > MAX_LONGITUD_NOMBRE:
        return False, (
            f"El nombre no puede superar "
            f"{MAX_LONGITUD_NOMBRE} caracteres."
        )

    if not any(c.isalpha() for c in texto):
        return False, "El nombre debe contener letras."

    if not all(
        c.isalpha() or c.isspace() or c in ".'-"
        for c in texto
    ):
        return False, "El nombre contiene caracteres no permitidos."

    return True, ""

def validar_asunto(texto):
    texto = texto.strip()

    if not texto:
        return False, "El asunto es obligatorio."

    if len(texto) < 3:
        return False, "El asunto debe tener al menos 3 caracteres."

    if len(texto) > MAX_LONGITUD_ASUNTO:
        return False, (
            f"El asunto no puede superar "
            f"{MAX_LONGITUD_ASUNTO} caracteres."
        )

    if not any(c.isalnum() for c in texto):
        return False, "El asunto debe contener letras o números."

    return True, ""

def validar_comentario(texto):
    if not isinstance(texto, str):
        return False, "El comentario debe ser texto."

    texto = texto.strip()

    if not texto:
        return False, "El comentario es obligatorio."

    if len(texto) > MAX_LONGITUD_COMENTARIO:
        return False, (
            f"El comentario no puede superar "
            f"{MAX_LONGITUD_COMENTARIO} caracteres."
        )

    return True, ""

def validar_numero_documento(numero, tipo):
    numero = numero.strip()

    if not numero:
        return False, "El número de documento es obligatorio."

    if tipo == "DNI":
        if not re.fullmatch(r"\d{8}", numero):
            return False, "El DNI debe tener exactamente 8 números."
    else:
        if not re.fullmatch(r"[A-Za-z0-9-]{6,15}", numero):
            return False, (
                "El número debe tener entre 6 y 15 caracteres "
                "alfanuméricos."
            )

    return True, ""


def validar_folios(valor):
    texto = str(valor).strip()

    if not texto.isdigit():
        return False, "Los folios deben ser números enteros."

    if int(texto) <= 0:
        return False, "Los folios deben ser mayores que cero."

    return True, ""


def validar_fecha(fecha, permitir_futura=False):
    try:
        fecha_objeto = datetime.strptime(
            fecha, "%Y-%m-%d"
        ).date()

        if fecha_objeto.strftime("%Y-%m-%d") != fecha:
            return False, "Use el formato AAAA-MM-DD."

        if not permitir_futura and fecha_objeto > datetime.now().date():
            return False, "No se permiten fechas futuras."

        return True, ""

    except (ValueError, TypeError):
        return False, "Fecha inválida. Use AAAA-MM-DD."


def solicitar_nombre(mensaje):
    while True:
        valor = input(mensaje).strip()
        valido, error = validar_nombre(valor)

        if valido:
            return valor

        print(error)


def solicitar_asunto(mensaje="Asunto del expediente: "):
    while True:
        valor = input(mensaje).strip()
        valido, error = validar_asunto(valor)

        if valido:
            return valor

        print(error)


def solicitar_folios():
    while True:
        valor = input("Cantidad de folios: ").strip()
        valido, error = validar_folios(valor)

        if valido:
            return int(valor)

        print(error)


def solicitar_codigo():
    while True:
        numero = input(
            "Ingresa los 3 números del código (ej. 001): "
        ).strip()

        if re.fullmatch(r"\d{3}", numero):
            return f"EXP-{numero}"

        print("Código inválido. Ingresa exactamente 3 números.")


def seleccionar_opcion(titulo, opciones):
    print(f"\n{titulo}")

    for i, opcion in enumerate(opciones, start=1):
        print(f"{i}. {opcion}")

    while True:
        seleccion = input("Selecciona una opción: ").strip()

        if seleccion.isdigit():
            numero = int(seleccion)

            if 1 <= numero <= len(opciones):
                return opciones[numero - 1]

        print("Opción inválida.")

def solicitar_comentario(mensaje):
    while True:
        comentario = input(mensaje).strip()
        valido, error = validar_comentario(comentario)

        if valido:
            return comentario

        print(error)
def solicitar_confirmacion(mensaje):
    while True:
        respuesta = input(mensaje).strip().upper()

        if respuesta == "S":
            return True

        if respuesta == "N":
            return False

        print("Respuesta inválida. Ingresa S para Sí o N para No.")
        
def solicitar_identidad():
    tipo = seleccionar_opcion(
        "Tipo de documento de identidad:",
        TIPOS_IDENTIDAD
    )

    while True:
        numero = input("Número de documento: ").strip()
        valido, error = validar_numero_documento(numero, tipo)

        if valido:
            return tipo, numero

        print(error)


# ==========================================
# 2. GENERACIÓN DE CÓDIGOS
# ==========================================

def generar_codigo():
    mayor_registrado = 0

    for expediente in expedientes:
        coincidencia = re.fullmatch(
            r"EXP-(\d{3})",
            expediente.get("codigo", "")
        )

        if coincidencia:
            mayor_registrado = max(
                mayor_registrado,
                int(coincidencia.group(1))
            )

    ultimo_guardado = 0

    if os.path.exists(ARCHIVO_CONTADOR):
        try:
            with open(
                ARCHIVO_CONTADOR, "r", encoding="utf-8"
            ) as archivo:
                contenido = archivo.read().strip()

                if contenido.isdigit():
                    ultimo_guardado = int(contenido)

        except OSError as error:
            print(f"Aviso: no se pudo leer el contador: {error}")

    numero = max(mayor_registrado, ultimo_guardado) + 1

    if numero > 999:
        print("Se alcanzó el límite de 999 expedientes.")
        return None

    try:
        with open(
            ARCHIVO_CONTADOR, "w", encoding="utf-8"
        ) as archivo:
            archivo.write(str(numero))

    except OSError as error:
        print(f"Error al guardar el contador: {error}")
        return None

    return f"EXP-{numero:03d}"


# ==========================================
# 3. BUSCAR EXPEDIENTES
# ==========================================

def buscar_por_codigo(codigo):
    for i, expediente in enumerate(expedientes):
        if expediente.get("codigo") == codigo:
            return i

    return None



def buscar_por_numero_documento(numero):
    encontrados = []

    for i, expediente in enumerate(expedientes):
        if expediente.get("numero_documento") == numero:
            encontrados.append(i)

    return encontrados



# ==========================================
# 4. CARGAR EXPEDIENTES JSON
# ==========================================

def validar_fecha_hora_historial(valor):
    if not isinstance(valor, str):
        return False

    try:
        fecha = datetime.strptime(
            valor, "%Y-%m-%d %H:%M:%S"
        )

        return fecha.strftime("%Y-%m-%d %H:%M:%S") == valor

    except ValueError:
        return False


def validar_historial_estados(historial):
    if not isinstance(historial, list):
        return False

    for movimiento in historial:

        if not isinstance(movimiento, dict):
            return False

        estado_anterior = movimiento.get("estado_anterior")
        estado_nuevo = movimiento.get("estado_nuevo")
        fecha_hora = movimiento.get("fecha_hora")
        comentario = movimiento.get("comentario")

        if (
            not isinstance(estado_anterior, str)
            or estado_anterior not in ESTADOS
            or not isinstance(estado_nuevo, str)
            or estado_nuevo not in ESTADOS
            or estado_nuevo not in TRANSICIONES_ESTADO.get(
                estado_anterior, []
            )
            or not validar_fecha_hora_historial(fecha_hora)
            or not validar_comentario(comentario)[0]
        ):
            return False

    return True


def validar_historial_derivaciones(historial):
    if not isinstance(historial, list):
        return False

    for movimiento in historial:

        if not isinstance(movimiento, dict):
            return False

        area_origen = movimiento.get("area_origen")
        area_destino = movimiento.get("area_destino")
        fecha_hora = movimiento.get("fecha_hora")
        comentario = movimiento.get("comentario")

        if (
            not isinstance(area_origen, str)
            or area_origen not in AREAS
            or not isinstance(area_destino, str)
            or area_destino not in AREAS
            or area_origen == area_destino
            or not validar_fecha_hora_historial(fecha_hora)
            or not validar_comentario(comentario)[0]
        ):
            return False

    return True

def validar_coherencia_historial(expediente):

    historial_estados = expediente.get("historial_estados", [])
    historial_derivaciones = expediente.get(
        "historial_derivaciones", []
    )

    estado_actual = expediente.get("estado")
    area_actual = expediente.get("area_actual")

    fechas_estados = [
        datetime.strptime(m["fecha_hora"], "%Y-%m-%d %H:%M:%S")
        for m in historial_estados
    ]

    if fechas_estados != sorted(fechas_estados):
        return False
    if not historial_estados:
        if estado_actual != "Registrado":
            return False

    if historial_estados:

        if historial_estados[0]["estado_anterior"] != "Registrado":
            return False

        for anterior, siguiente in zip(
            historial_estados, historial_estados[1:]
        ):
            if anterior["estado_nuevo"] != siguiente["estado_anterior"]:
                return False

        if historial_estados[-1]["estado_nuevo"] != estado_actual:
            return False

    fechas_derivaciones = [
        datetime.strptime(m["fecha_hora"], "%Y-%m-%d %H:%M:%S")
        for m in historial_derivaciones
    ]

    if fechas_derivaciones != sorted(fechas_derivaciones):
        return False
    if not historial_derivaciones:
        if area_actual != "Mesa de Partes":
            return False
    if historial_derivaciones:

        if historial_derivaciones[0]["area_origen"] != "Mesa de Partes":
            return False

        for anterior, siguiente in zip(
            historial_derivaciones, historial_derivaciones[1:]
        ):
            if anterior["area_destino"] != siguiente["area_origen"]:
                return False

        if historial_derivaciones[-1]["area_destino"] != area_actual:
            return False

    # Cada cambio al estado Derivado debe tener una derivación correspondiente.
    derivaciones_pendientes = list(historial_derivaciones)

    for movimiento in historial_estados:

        if movimiento["estado_nuevo"] == "Derivado":

            indice = next(
                (
                    i for i, derivacion in enumerate(derivaciones_pendientes)
                    if (
                        derivacion["fecha_hora"] == movimiento["fecha_hora"]
                        and derivacion["comentario"] == movimiento["comentario"]
                    )
                ),
                None
            )

            if indice is None:
                return False

            derivaciones_pendientes.pop(indice)

    # No deben existir derivaciones sin un cambio de estado correspondiente.
    if derivaciones_pendientes:
        return False

    return True

def cargar_expedientes():
    global expedientes

    if not os.path.exists(ARCHIVO):
        expedientes = []
        print("No existe un archivo previo. Se creará al guardar.")
        return True

    try:
        with open(ARCHIVO, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)

        if not isinstance(datos, list):
            print("Error: el JSON debe contener una lista.")
            print("No se iniciará el sistema para proteger los datos.")
            return False

        registros_validos = []
        codigos_vistos = set()
        rechazados = 0

        for dato in datos:
            if not isinstance(dato, dict):
                rechazados += 1
                continue
            # Validar los campos obligatorios de tipo texto.
            campos_texto = [
                "codigo",
                "nombre_completo",
                "tipo_documento_identidad",
                "numero_documento",
                "tipo_documento_presentado",
                "asunto",
                "fecha_recepcion"
            ]
            
            if any(
                campo not in dato or not isinstance(dato[campo],str)
                for campo in campos_texto
            ):
                rechazados += 1
                continue
            # Validar campos opcionales de tipo texto.
            campos_opcionales = [
                "estado",
                "fecha_actualizacion",
                "area_actual"
            ]
            
            if any(
                campo in dato and not isinstance(dato[campo],str)
                for campo in campos_opcionales
            ):
                rechazados += 1
                continue
            # Los folios deben ser enteros.
            if "folios" in dato and type(dato["folios"]) is not int:
                rechazados += 1
                continue
            # Los historiales deben ser listas.
            if (
                "historial_estados" in dato
                and not isinstance(dato["historial_estados"], list)
            ):
                rechazados += 1
                continue

            if (
                "historial_derivaciones" in dato
                and not isinstance(dato["historial_derivaciones"], list)
            ):
                rechazados += 1
                continue

            try:
                codigo = str(dato.get("codigo", "")).strip().upper()
                nombre = str(dato.get("nombre_completo", "")).strip()
                tipo_identidad = str(
                    dato.get("tipo_documento_identidad", "")
                ).strip()
                numero_documento = str(
                    dato.get("numero_documento", "")
                ).strip()
                tipo_presentado = str(
                    dato.get("tipo_documento_presentado", "")
                ).strip()
                asunto = str(dato.get("asunto", "")).strip()
                fecha = str(dato.get("fecha_recepcion", "")).strip()
                estado = str(dato.get("estado", "Registrado")).strip()
                fecha_actualizacion = str(
                    dato.get("fecha_actualizacion", fecha)
                ).strip()
                area_actual = str(
                    dato.get("area_actual", "")
                ).strip()
                historial_estados = dato.get(
                    "historial_estados", []
                )
                historial_derivaciones = dato.get(
                    "historial_derivaciones", []
                )
                # Recuperar el área de expedientes antiguos.
                if "area_actual" not in dato:
                    
                    if isinstance(historial_derivaciones, list) and historial_derivaciones:
                        ultima_derivacion = historial_derivaciones[-1]
                        if isinstance(ultima_derivacion, dict):
                            area_actual = str(
                                ultima_derivacion.get("area_destino", "")
                                ).strip()
                        else:
                            area_actual = ""
                    else:
                        area_actual = "Mesa de Partes"

                valido_nombre, _ = validar_nombre(nombre)
                valido_asunto, _ = validar_asunto(asunto)
                valido_fecha, _ = validar_fecha(fecha)
                valido_actualizacion, _ = validar_fecha(
                    fecha_actualizacion
                )
                valido_documento, _ = validar_numero_documento(
                    numero_documento, tipo_identidad
                )
                valido_folios, _ = validar_folios(dato.get("folios", 1))

                if not re.fullmatch(r"EXP-\d{3}", codigo):
                    rechazados += 1
                    continue
                
                if codigo in codigos_vistos:
                    rechazados += 1
                    continue

                if (
                    not valido_nombre
                    or not valido_asunto
                    or not valido_fecha
                    or not valido_actualizacion
                    or not valido_documento
                    or not valido_folios
                    or area_actual not in AREAS
                    or tipo_identidad not in TIPOS_IDENTIDAD
                    or tipo_presentado not in TIPOS_DOCUMENTO
                    or not validar_historial_estados(historial_estados)
                    or not validar_historial_derivaciones(historial_derivaciones)
                    or not validar_coherencia_historial({
                        "estado": estado,
                        "area_actual": area_actual,
                        "historial_estados": historial_estados,
                        "historial_derivaciones": historial_derivaciones
                    })
                ):
                    rechazados += 1
                    continue
                if estado not in ESTADOS:
                    rechazados += 1
                    continue

                registro = {
                    "codigo": codigo,
                    "nombre_completo": nombre,
                    "tipo_documento_identidad": tipo_identidad,
                    "numero_documento": numero_documento,
                    "tipo_documento_presentado": tipo_presentado,
                    "asunto": asunto,
                    "fecha_recepcion": fecha,
                    "folios": int(dato.get("folios", 1)),
                    "estado": estado,
                    "fecha_actualizacion": fecha_actualizacion,
                    "area_actual": area_actual,
                    "historial_estados": historial_estados,
                    "historial_derivaciones": historial_derivaciones
                }

                registros_validos.append(registro)
                codigos_vistos.add(codigo)

            except (ValueError, TypeError, AttributeError):
                rechazados += 1

        if rechazados:
            print(
                f"Error: se encontraron {rechazados} registros "
                "inválidos o duplicados."
            )
            print("No se iniciará el sistema para proteger el archivo.")
            print("Revisa expedientes.json antes de continuar.")
            return False

        expedientes = registros_validos
        print(f"Expedientes cargados: {len(expedientes)}")
        return True

    except (OSError, json.JSONDecodeError, UnicodeError) as error:
        print(f"Error al leer el archivo JSON: {error}")
        print("No se iniciará el sistema para proteger los datos.")
        return False

# ==========================================
# 5. GUARDAR EXPEDIENTES JSON
# ==========================================

def guardar_expedientes():
    try:
        with open(
            ARCHIVO_TEMPORAL, "w", encoding="utf-8"
        ) as archivo:
            json.dump(
                expedientes,
                archivo,
                ensure_ascii=False,
                indent=4
            )
            archivo.write("\n")

        os.replace(ARCHIVO_TEMPORAL, ARCHIVO)
        return True

    except (OSError, TypeError, ValueError) as error:
        print(f"Error al guardar los expedientes: {error}")

        try:
            if os.path.exists(ARCHIVO_TEMPORAL):
                os.remove(ARCHIVO_TEMPORAL)
        except OSError:
            pass

        return False


# ==========================================
# 6. MOSTRAR EXPEDIENTE
# ==========================================

def mostrar_expediente(i):
    expediente = expedientes[i]

    print("\n" + "=" * 55)
    print(f"Código                    : {expediente['codigo']}")
    print(f"Nombre completo           : {expediente['nombre_completo']}")
    print(
        "Tipo de identidad        : "
        f"{expediente['tipo_documento_identidad']}"
    )
    print(f"Número de documento       : {expediente['numero_documento']}")
    print(
        "Documento presentado     : "
        f"{expediente['tipo_documento_presentado']}"
    )
    print(f"Asunto                    : {expediente['asunto']}")
    print(f"Fecha de recepción        : {expediente['fecha_recepcion']}")
    print(f"Folios                    : {expediente['folios']}")
    print(f"Estado                    : {expediente['estado']}")
    print(
        f"Área responsable          : "
        f"{expediente.get('area_actual', 'No especificada')}"
    )
    print(
        "Última actualización      : "
        f"{expediente['fecha_actualizacion']}"
    )
    print("=" * 55)
    
def obtener_movimientos(expediente):

    movimientos = []

    derivaciones_pendientes = list(
        expediente.get("historial_derivaciones", [])
    )

    for movimiento in expediente.get("historial_estados", []):

        detalle = (
            f"{movimiento['estado_anterior']} -> "
            f"{movimiento['estado_nuevo']}"
        )

        if movimiento["estado_nuevo"] == "Derivado":

            indice = next(
                (
                    i for i, d in enumerate(derivaciones_pendientes)
                    
                   if (
                       d["fecha_hora"] == movimiento["fecha_hora"] 
                       and d["comentario"] == movimiento["comentario"]
                    )
                ),
                None
            )

            if indice is not None:

                derivacion = derivaciones_pendientes.pop(indice)

                detalle += (
                    f" | {derivacion['area_origen']}"
                    f" -> {derivacion['area_destino']}"
                )

        movimientos.append({
            "fecha_hora": movimiento["fecha_hora"],
            "tipo": "CAMBIO DE ESTADO",
            "detalle": detalle,
            "comentario": movimiento["comentario"]
        })

    for movimiento in derivaciones_pendientes:

        movimientos.append({
            "fecha_hora": movimiento["fecha_hora"],
            "tipo": "DERIVACIÓN",
            "detalle": (
                f"{movimiento['area_origen']} -> "
                f"{movimiento['area_destino']}"
            ),
            "comentario": movimiento["comentario"]
        })

    return sorted(
        movimientos,
        key=lambda item: item["fecha_hora"]
    )
    
def mostrar_historial_movimientos(expediente):

    movimientos = obtener_movimientos(expediente)

    print("\n--- HISTORIAL DE MOVIMIENTOS ---")

    if not movimientos:
        print("Este expediente todavía no tiene movimientos.")
        return

    for numero, movimiento in enumerate(movimientos, start=1):

        print(f"\nMovimiento {numero}")
        print(f"Tipo: {movimiento['tipo']}")
        print(f"Fecha: {movimiento['fecha_hora']}")
        print(f"Detalle: {movimiento['detalle']}")
        print(f"Observación: {movimiento['comentario']}")

        print("-" * 45)
        
def consultar_historial():

    print("\n--- CONSULTAR HISTORIAL ---")

    codigo = solicitar_codigo()
    i = buscar_por_codigo(codigo)

    if i is None:
        print("No se encontró el expediente.")
        return

    expediente = expedientes[i]

    print(f"\nExpediente: {expediente['codigo']}")
    print(f"Asunto: {expediente['asunto']}")
    print(f"Estado actual: {expediente['estado']}")

    mostrar_historial_movimientos(expediente)
# ==========================================
# GENERAR PDF DE UN EXPEDIENTE
# ==========================================


def generar_pdf_expediente():
    print("\n--- GENERAR PDF DE EXPEDIENTE ---")

    if not expedientes:
        print("No hay expedientes registrados.")
        return

    codigo = solicitar_codigo()
    indice = buscar_por_codigo(codigo)

    if indice is None:
        print("No se encontró el expediente.")
        return

    expediente = expedientes[indice]

    carpeta_pdf = "pdf_expedientes"

    try:
        os.makedirs(carpeta_pdf, exist_ok=True)

        ruta_pdf = os.path.join(carpeta_pdf, f"{codigo}.pdf")

        estilos = getSampleStyleSheet()

        azul = colors.HexColor("#17365D")
        azul_claro = colors.HexColor("#B9CDE0")
        fondo_azul = colors.HexColor("#EEF4FA")
        gris = colors.HexColor("#555555")
        linea = colors.HexColor("#AEBBC8")

        # ENCABEZADO INSTITUCIONAL

        estilo_marca = ParagraphStyle(
            "Marca",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=15,
            textColor=azul
        )

        estilo_submarca = ParagraphStyle(
            "Submarca",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=7,
            leading=9,
            textColor=gris
        )

        estilo_meta = ParagraphStyle(
            "Meta",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11
        )

        estilo_titulo = ParagraphStyle(
            "Titulo",
            parent=estilos["Title"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=17,
            textColor=colors.black,
            alignment=TA_CENTER,
            spaceBefore=7,
            spaceAfter=9
        )

        # ENCABEZADOS DE LAS COLUMNAS

        estilo_encabezado = ParagraphStyle(
            "EncabezadoColumna",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11,
            textColor=azul
        )

        # SUBTITULOS

        estilo_seccion = ParagraphStyle(
           "Seccion",
           parent=estilos["Normal"],
           fontName="Helvetica-Bold",
           fontSize=9,
           leading=13,
           textColor=azul,
           spaceBefore=8,
           spaceAfter=5
        )

        # INFORMACION

        estilo_campo = ParagraphStyle(
            "Campo",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=9.2,
            leading=14,
            spaceAfter=7
        )

        estilo_fecha = ParagraphStyle(
            "FechaMovimiento",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.2,
            leading=11,
            spaceAfter=2
        )

        estilo_seguimiento = ParagraphStyle(
            "Seguimiento",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=azul,
            spaceAfter=2
        )

        estilo_celda = ParagraphStyle(
            "Celda",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=7.8,
            leading=10.5,
            spaceAfter=2
        )

        estilo_pie = ParagraphStyle(
            "Pie",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9,
            textColor=gris,
            alignment=TA_CENTER
        )

        # FUNCIONES AUXILIARES

        def crear_parrafo(texto, estilo=estilo_celda):
            texto = escape(str(texto))
            texto = texto.replace("\n", "<br/>")
            return Paragraph(texto, estilo)

        def crear_campo(etiqueta, valor):
            etiqueta = escape(str(etiqueta))
            valor = escape(str(valor))
            valor = valor.replace("\n", "<br/>")
            
            return Paragraph(
                f"<b>{etiqueta}</b><br/>{valor}",
                estilo_campo
            )
            
        def crear_campo_movimiento(etiqueta, valor):
            etiqueta = escape(str(etiqueta))
            valor = escape(str(valor))

            return Paragraph(
                f"<b>{etiqueta}:</b> {valor}",
                estilo_celda
            )

        contenido = []

        # ENCABEZADO SUPERIOR

        estado_actual = (
            expediente.get("estado") or "No especificado"
        )

        identificacion = Table(
            [
                [crear_parrafo(
                    f"EXPEDIENTE: {codigo}", estilo_meta
                )],
                [crear_parrafo(
                    f"ESTADO ACTUAL: {estado_actual}", estilo_meta
                )]
            ],
            colWidths=[5.3 * cm]
        )

        identificacion.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.6, linea),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3)
        ]))

        encabezado = Table(
            [[
                [
                    crear_parrafo(
                        "MESA DE PARTES DIGITAL",
                        estilo_marca
                    ),
                    crear_parrafo(
                        "SISTEMA DE GESTIÓN DE EXPEDIENTES",
                        estilo_submarca
                    )
                ],
                identificacion
            ]],
            colWidths=[12.3 * cm, 5.3 * cm]
        )

        encabezado.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LINEBELOW", (0, 0), (-1, -1), 0.8, azul)
        ]))

        contenido.append(encabezado)

        contenido.append(
            Paragraph("FICHA DEL EXPEDIENTE", estilo_titulo)
        )

        # COLUMNA IZQUIERDA: DATOS DEL EXPEDIENTE

        items_izquierda = []

        secciones = [
            (
                "DATOS DEL SOLICITANTE",
                [
                    ("Nombre completo", "nombre_completo"),
                    ("Tipo de identidad", "tipo_documento_identidad"),
                    ("Número de documento", "numero_documento")
                ]
            ),
            (
                "DATOS DEL EXPEDIENTE",
                [
                    ("Código", "codigo"),
                    ("Documento presentado", "tipo_documento_presentado"),
                    ("Asunto", "asunto"),
                    ("Fecha de recepción", "fecha_recepcion"),
                    ("Cantidad de folios", "folios")
                ]
            ),
            (
                "INFORMACIÓN ACTUAL",
                [
                    ("Estado actual", "estado"),
                    ("Área responsable", "area_actual"),
                    ("Última actualización", "fecha_actualizacion")
                ]
            )
        ]

        for titulo_seccion, campos in secciones:

            items_izquierda.append(
                crear_parrafo(titulo_seccion, estilo_seccion)
            )

            for etiqueta, clave in campos:

                valor = expediente.get(clave)

                if valor is None or str(valor).strip() == "":
                    valor = "No especificado"

                items_izquierda.append(
                    crear_campo(etiqueta, valor)
                )

       
        # COLUMNA DERECHA: HISTORIAL DE MOVIMIENTOS

        items_derecha = []

        movimientos = obtener_movimientos(expediente)

        if movimientos:

            for movimiento in movimientos:

                fecha_hora = str(
                    movimiento.get(
                        "fecha_hora",
                        "No especificada"
                    )
                ).replace("T", " ")

                # Separar fecha y hora

                partes = fecha_hora.rsplit(" ", 1)

                if len(partes) == 2:
                    fecha, hora = partes
                else:
                    fecha = fecha_hora
                    hora = "Hora no especificada"

                try:
                    fecha = datetime.strptime(
                        fecha, "%Y-%m-%d"
                    ).strftime("%d/%m/%Y")
                except ValueError:
                    pass

                detalle = movimiento.get(
                    "detalle",
                    "No especificado"
                )

                # Compatible con registros antiguos y nuevos

                comentario = (
                    movimiento.get("comentario")
                    or movimiento.get("observacion")
                    or movimiento.get("observación")
                    or "Sin observaciones"
                )

                # FECHA DEL MOVIMIENTO

                fecha_tabla = Table(
                    [[crear_parrafo(fecha, estilo_fecha)]],
                    colWidths=[2.7 * cm]
                )

                fecha_tabla.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1),
                     colors.HexColor("#EEF4FA")),
                    ("BOX", (0, 0), (-1, -1), 0.4, azul_claro),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4)
                ]))

                # DETALLE DEL MOVIMIENTO

                detalle_texto = escape(str(detalle))
                detalle_texto = detalle_texto.replace(
                    " | ", "<br/>"
                )

                caja_detalle = Table(
                    [[Paragraph(
                        f"<b>Movimiento:</b> {detalle_texto}",
                        estilo_celda
                    )]],
                    colWidths=[7.85 * cm]
                )

                caja_detalle.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), fondo_azul),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6)
                ]))

                # RECUADRO INDIVIDUAL DEL SEGUIMIENTO

                tarjeta = Table(
                    [
                        [fecha_tabla],
                        [crear_parrafo(
                            "SEGUIMIENTO",
                            estilo_seguimiento
                        )],
                        [crear_parrafo(
                            hora,
                            estilo_celda
                        )],
                        [caja_detalle],
                        [crear_campo_movimiento(
                            "Observación",
                            comentario
                        )]
                    ],
                    colWidths=[8.4 * cm]
                )

                tarjeta.setStyle(TableStyle([
                    ("BOX", (0, 0), (-1, -1), 0.6, azul_claro),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 1), (0, 1), 7)
                ]))

                items_derecha.append(tarjeta)

                items_derecha.append(
                    Spacer(1, 0.3 * cm)
                )

        else:

            items_derecha.append(
                crear_parrafo(
                    "Este expediente todavía no tiene "
                    "movimientos registrados.",
                    estilo_celda
                )
            )


        # DISTRIBUCIÓN EN DOS COLUMNAS

        filas = [
            [
                crear_parrafo(
                    "INFORMACION GENERAL",
                    estilo_encabezado
                ),
                crear_parrafo(
                    "HISTORIAL DE MOVIMIENTOS",
                    estilo_encabezado
                )
            ],
            [
                items_izquierda,
                items_derecha
            ]
        ]

        tabla_contenido = Table(
            filas,
            colWidths=[8.35 * cm, 9.25 * cm],
            repeatRows=1,
            splitByRow=1,
            splitInRow=1
        )

        tabla_contenido.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),

            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),

            ("LINEBELOW", (0, 0), (-1, 0), 0.7, linea),

            ("LINEBEFORE", (1, 0), (1, -1), 0.6, linea)
        ]))

        contenido.append(tabla_contenido)

        # FECHA DE GENERACIÓN

        fecha_generacion = datetime.now().strftime(
            "%d/%m/%Y %H:%M:%S"
        )
        
        def dibujar_pie(canvas, documento):
            canvas.saveState()
            canvas.setFont("Helvetica", 7.5)
            canvas.setFillColor(gris)
            
            canvas.drawCentredString(
                A4[0] / 2,
                1.0 * cm,
                f"Documento generado el: {fecha_generacion}"
            )
            canvas.restoreState()

    
        # CREAR DOCUMENTO PDF

        documento = SimpleDocTemplate(
            ruta_pdf,
            pagesize=A4,
            rightMargin=1.7 * cm,
            leftMargin=1.7 * cm,
            topMargin=1.5 * cm,
            bottomMargin=1.5 * cm,
            title=f"Expediente {codigo}",
            author="Mesa de Partes Digital"
        )

        documento.build(
            contenido,
            onFirstPage=dibujar_pie,
            onLaterPages=dibujar_pie
        )

        print("\nPDF generado correctamente.")
        print(f"Ubicación: {ruta_pdf}")
        # Abrir automáticamente el PDF generado en Windows.
        try:
            os.startfile(os.path.abspath(ruta_pdf))
        except (OSError, AttributeError) as error:
            print(f"No se pudo abrir el PDF automáticamente: {error}")
            
    except Exception as error:
        print(f"Error al generar el PDF: {error}")

# ==========================================
# 7. REGISTRAR EXPEDIENTE
# ==========================================

def registrar_expediente():
    print("\n--- REGISTRAR EXPEDIENTE ---")

    nombre = solicitar_nombre("Nombre completo del remitente: ")
    tipo_identidad, numero_documento = solicitar_identidad()

    tipo_presentado = seleccionar_opcion(
        "Tipo de documento presentado:",
        TIPOS_DOCUMENTO
    )

    asunto = solicitar_asunto()
    cantidad_folios = solicitar_folios()

    fecha = datetime.now().strftime("%Y-%m-%d")
    codigo = generar_codigo()

    if codigo is None:
        print("No se pudo generar el código.")
        return

    nuevo = {
        "codigo": codigo,
        "nombre_completo": nombre,
        "tipo_documento_identidad": tipo_identidad,
        "numero_documento": numero_documento,
        "tipo_documento_presentado": tipo_presentado,
        "asunto": asunto,
        "fecha_recepcion": fecha,
        "folios": cantidad_folios,
        "estado": "Registrado",
        "fecha_actualizacion": fecha,
        "area_actual": "Mesa de Partes",
        "historial_estados": [],
        "historial_derivaciones": []
    }

    expedientes.append(nuevo)

    if guardar_expedientes():
        print("\nExpediente registrado correctamente.")
        mostrar_expediente(len(expedientes) - 1)
    else:
        expedientes.pop()
        print("El registro se revirtió porque falló el guardado.")


# ==========================================
# 8. BUSCAR POR CÓDIGO
# ==========================================

def opcion_buscar_codigo():
    print("\n--- BUSCAR POR CÓDIGO ---")

    codigo = solicitar_codigo()
    indice = buscar_por_codigo(codigo)

    if indice is None:
        print("No se encontró el expediente.")
        return

    mostrar_expediente(indice)


# ==========================================
# 9. BUSCAR POR NÚMERO DE DOCUMENTO
# ==========================================


def buscar_por_documento():
    print("\n--- BUSCAR POR NÚMERO DE DOCUMENTO ---")

    numero = input("Número de documento: ").strip()
    indices = buscar_por_numero_documento(numero)

    if not indices:
        print("No se encontró ningún expediente con ese documento.")
        return

    for indice in indices:
        mostrar_expediente(indice)

    print(f"Total de expedientes encontrados: {len(indices)}")


# ==========================================
# 10. BUSCAR POR NOMBRE
# ==========================================

def buscar_por_nombre():
    print("\n--- BUSCAR POR NOMBRE ---")

    nombre = input("Nombre o parte del nombre: ").strip().casefold()

    if not nombre:
        print("Debes ingresar un nombre.")
        return

    encontrados = 0

    for i, expediente in enumerate(expedientes):
        if nombre in expediente["nombre_completo"].casefold():
            mostrar_expediente(i)
            encontrados += 1

    print(f"Total encontrados: {encontrados}")


# ==========================================
# 11. MOSTRAR TODOS
# ==========================================

def mostrar_todos():
    print("\n--- TODOS LOS EXPEDIENTES ---")

    if not expedientes:
        print("No hay expedientes registrados.")
        return

    for i in range(len(expedientes)):
        mostrar_expediente(i)

    print(f"Total de expedientes: {len(expedientes)}")
    

# ==========================================
# ORDENAR EXPEDIENTES
# ==========================================

def mostrar_ordenados():
    print("\n--- ORDENAR EXPEDIENTES ---")

    if not expedientes:
        print("No hay expedientes registrados.")
        return

    print("1. Ordenar por código")
    print("2. Ordenar por fecha de recepción")

    opcion = input("Selecciona una opción: ").strip()

    if opcion == "1":
        ordenados = sorted(
            expedientes,
            key=lambda e: e["codigo"]
        )
    elif opcion == "2":
        ordenados = sorted(
            expedientes,
            key=lambda e: e["fecha_recepcion"]
        )
    else:
        print("Opción inválida.")
        return

    for expediente in ordenados:
        print("-" * 55)
        print(f"Código: {expediente['codigo']}")
        print(f"Nombre: {expediente['nombre_completo']}")
        print(f"Asunto: {expediente['asunto']}")
        print(f"Fecha de recepción: {expediente['fecha_recepcion']}")
        print(f"Estado: {expediente['estado']}")

    print("-" * 55)
    print(f"Total de expedientes: {len(ordenados)}")



# ==========================================
# 12. ACTUALIZAR EXPEDIENTE
# ==========================================

def actualizar_expediente():
    print("\n--- ACTUALIZAR EXPEDIENTE ---")

    codigo = solicitar_codigo()
    i = buscar_por_codigo(codigo)

    if i is None:
        print("No se encontró el expediente.")
        return

    original = expedientes[i]
    mostrar_expediente(i)
    # Bloquear modificaciones de expedientes archivados.
    if original["estado"] == "Archivado":
        print("\nNo se puede modificar un expediente archivado.")
        return

    print("\nDeja vacío un campo para conservar el valor actual.")

    nuevo = original.copy()

    nombre = input("Nuevo nombre completo: ").strip()

    if nombre:
        valido, error = validar_nombre(nombre)

        if not valido:
            print(error)
            return

        nuevo["nombre_completo"] = nombre
        
    if solicitar_confirmacion(
        "¿Cambiar tipo o número de identidad? (S/N): "
    ):
        tipo, numero = solicitar_identidad()

        nuevo["tipo_documento_identidad"] = tipo
        nuevo["numero_documento"] = numero

    if solicitar_confirmacion(
        "¿Cambiar tipo de documento presentado? (S/N): "
    ):
        nuevo["tipo_documento_presentado"] = seleccionar_opcion(
            "Tipo de documento presentado:",
            TIPOS_DOCUMENTO
        )

    asunto = input("Nuevo asunto: ").strip()

    if asunto:
        valido, error = validar_asunto(asunto)

        if not valido:
            print(error)
            return

        nuevo["asunto"] = asunto

    cantidad = input("Nueva cantidad de folios: ").strip()

    if cantidad:
        valido, error = validar_folios(cantidad)

        if not valido:
            print(error)
            return

        nuevo["folios"] = int(cantidad)

    if nuevo == original:
        print("No se realizaron cambios.")
        return

    nuevo["fecha_actualizacion"] = datetime.now().strftime("%Y-%m-%d")
    expedientes[i] = nuevo

    # La fecha de recepción original se conserva.
    if guardar_expedientes():
        print("Expediente actualizado correctamente.")
        mostrar_expediente(i)
    else:
        expedientes[i] = original
        print("Los cambios se revirtieron porque falló el guardado.")





# ==========================================
# 13. CAMBIAR ESTADO
# ==========================================

def cambiar_estado():
    print("\n--- CAMBIAR ESTADO DEL EXPEDIENTE ---")

    codigo = solicitar_codigo()
    i = buscar_por_codigo(codigo)

    if i is None:
        print("No se encontró el expediente.")
        return

    expediente = expedientes[i]
    mostrar_expediente(i)

    estado_actual = expediente["estado"]

    estados_disponibles = TRANSICIONES_ESTADO.get(
        estado_actual, []
    )

    if not estados_disponibles:
        print("El expediente ya no admite más cambios.")
        return

    print(f"\nEstado actual: {estado_actual}")

    nuevo_estado = seleccionar_opcion(
        "Selecciona el nuevo estado:",
        estados_disponibles
    )

    area_destino = None
    area_origen = expediente.get(
        "area_actual", "No especificada"
    )

    if nuevo_estado == "Derivado":

        destinos = [
            area for area in AREAS
            if area != area_origen
        ]

        area_destino = seleccionar_opcion(
            "Selecciona el área responsable:",
            destinos
        )

    comentario = solicitar_comentario(
        "Comentario sobre el cambio de estado: "
    )
    
    if not solicitar_confirmacion(
        "\n¿Desea confirmar el cambio? (S/N): " 
    ):
        print("Cambio de estado cancelado.")
        return

    original = expediente.copy()
    nuevo = expediente.copy()

    nuevo["historial_estados"] = list(
        expediente.get("historial_estados", [])
    )

    nuevo["historial_derivaciones"] = list(
        expediente.get("historial_derivaciones", [])
    )

    fecha_hora = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    nuevo["estado"] = nuevo_estado
    nuevo["fecha_actualizacion"] = fecha_hora[:10]

    nuevo["historial_estados"].append({
        "estado_anterior": estado_actual,
        "estado_nuevo": nuevo_estado,
        "fecha_hora": fecha_hora,
        "comentario": comentario
    })

    if nuevo_estado == "Derivado":

        nuevo["historial_derivaciones"].append({
            "area_origen": area_origen,
            "area_destino": area_destino,
            "fecha_hora": fecha_hora,
            "comentario": comentario
        })

        nuevo["area_actual"] = area_destino

    expedientes[i] = nuevo

    if guardar_expedientes():
        print("\nEstado actualizado correctamente.")
        mostrar_expediente(i)

    else:
        expedientes[i] = original
        print("El cambio se revirtió porque falló el guardado.")

# ==========================================
# 14. CONSULTAR POR ESTADO
# ==========================================

def consultar_por_estado():
    print("\n--- CONSULTAR POR ESTADO ---")

    estado_buscado = seleccionar_opcion(
        "Selecciona el estado:",
        ESTADOS
    )

    encontrados = 0

    for i, expediente in enumerate(expedientes):
        if expediente["estado"] == estado_buscado:
            mostrar_expediente(i)
            encontrados += 1

    print(f"Total encontrados: {encontrados}")


# ==========================================
# 15. ESTADÍSTICAS
# ==========================================

def mostrar_estadisticas():
    print("\n--- REPORTE Y ESTADÍSTICAS ---")

    total = len(expedientes)

    if total == 0:
        print("No hay expedientes registrados.")
        return

    total_folios = sum(
        expediente["folios"] for expediente in expedientes
    )

    print(f"Total de expedientes: {total}")
    print(f"Total de folios: {total_folios}")
    print(f"Promedio de folios: {total_folios / total:.2f}")

    print("\nExpedientes por estado:")

    for estado in ESTADOS:
        cantidad = sum(
            1 for expediente in expedientes
            if expediente["estado"] == estado
        )
        print(f"- {estado}: {cantidad}")

    pendientes = sum(
        1 for expediente in expedientes
        if expediente["estado"] in [
            "Registrado",
            "En revisión",
            "Derivado"
        ]
    )

    print(f"\nPendientes de atención: {pendientes}")

    fechas_validas = [
        expediente["fecha_recepcion"]
        for expediente in expedientes
    ]

    print(f"Fecha de recepción más antigua: {min(fechas_validas)}")


# ==========================================
# 16. MENÚ PRINCIPAL
# ==========================================

def mostrar_menu():
    print("""
=======================================================
                MESA DE PARTES DIGITAL
=======================================================
 1. Registrar expediente
 2. Buscar por código
 3. Buscar por número de documento
 4. Buscar por nombre
 5. Mostrar todos los expedientes
 6. Actualizar expediente
 7. Cambiar estado
 8. Consultar por estado
 9. Reporte y estadísticas
10. Ordenar expedientes
11. Consultar historial de movimientos
12. Generar PDF de expediente
13. Salir
=======================================================
""")


# ==========================================
# 17. PROGRAMA PRINCIPAL
# ==========================================

def main():
    print("=" * 55)
    print("             MESA DE PARTES DIGITAL")
    print("=" * 55)
    if not cargar_expedientes():
        print("Sistema cerrado para proteger los datos existentes.")
        return

    opciones = {
        "1": registrar_expediente,
        "2": opcion_buscar_codigo,
        "3": buscar_por_documento,
        "4": buscar_por_nombre,
        "5": mostrar_todos,
        "6": actualizar_expediente,
        "7": cambiar_estado,
        "8": consultar_por_estado,
        "9": mostrar_estadisticas,
       "10": mostrar_ordenados,
       "11": consultar_historial,
       "12": generar_pdf_expediente
    }

    while True:
        mostrar_menu()
        opcion = input("Selecciona una opción: ").strip()

        if opcion == "13":
            if guardar_expedientes():
                print("Datos guardados correctamente.")
                print("Sistema cerrado.")
                break

            print("No se pudo guardar. El sistema permanecerá abierto.")

        elif opcion in opciones:
            opciones[opcion]()

        else:
            print("Opción inválida. Selecciona del 1 al 12.")


if __name__ == "__main__":
    main()
