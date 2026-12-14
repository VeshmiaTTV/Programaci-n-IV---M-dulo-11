#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gestor de artículos de presupuesto (CLI)
========================================
Permite registrar, buscar, editar, eliminar y listar artículos.
Los datos se guardan en un archivo JSON (articulos.json) junto al script.

Uso:
    python app.py
"""

import json
import os
import tempfile

# Archivo de datos, ubicado en la misma carpeta que este script
ARCHIVO_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "articulos.json")


# ---------------------------------------------------------------------------
# Persistencia (lectura / escritura del archivo JSON)
# ---------------------------------------------------------------------------

def cargar_articulos():
    """Carga la lista de artículos desde el archivo JSON.
    Si el archivo no existe o está dañado, devuelve una lista vacía."""
    if not os.path.exists(ARCHIVO_DATOS):
        return []
    try:
        with open(ARCHIVO_DATOS, "r", encoding="utf-8") as f:
            datos = json.load(f)
        return datos if isinstance(datos, list) else []
    except (json.JSONDecodeError, OSError) as e:
        print(f"⚠️  No se pudo leer el archivo de datos ({e}). Se inicia con lista vacía.")
        return []


def guardar_articulos(articulos):
    """Guarda la lista de artículos en el archivo JSON.
    Escribe primero en un archivo temporal y luego lo reemplaza, para
    evitar que el archivo quede corrupto si el programa se interrumpe."""
    try:
        carpeta = os.path.dirname(ARCHIVO_DATOS)
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=carpeta,
                                         delete=False, suffix=".tmp") as tmp:
            json.dump(articulos, tmp, ensure_ascii=False, indent=2)
            ruta_tmp = tmp.name
        os.replace(ruta_tmp, ARCHIVO_DATOS)
        return True
    except OSError as e:
        print(f"❌ Error al guardar los datos: {e}")
        return False


def siguiente_id(articulos):
    """Devuelve un nuevo identificador único (máximo existente + 1)."""
    return max((a["id"] for a in articulos), default=0) + 1


# ---------------------------------------------------------------------------
# Validación de entradas
# ---------------------------------------------------------------------------

def pedir_texto(mensaje, obligatorio=True, actual=None):
    """Solicita un texto al usuario.
    - obligatorio: no permite dejarlo vacío.
    - actual: si se indica (modo edición), Enter conserva el valor actual."""
    while True:
        sufijo = f" [{actual}]" if actual is not None else ""
        valor = input(f"{mensaje}{sufijo}: ").strip()
        if valor:
            return valor
        if actual is not None:
            return actual
        if not obligatorio:
            return ""
        print("⚠️  Este campo no puede estar vacío.")


def pedir_numero(mensaje, tipo=float, minimo=0, actual=None):
    """Solicita un número (int o float) mayor o igual a 'minimo'.
    En modo edición (actual != None), Enter conserva el valor actual."""
    while True:
        sufijo = f" [{actual}]" if actual is not None else ""
        texto = input(f"{mensaje}{sufijo}: ").strip().replace(",", ".")
        if not texto:
            if actual is not None:
                return actual
            print("⚠️  Este campo no puede estar vacío.")
            continue
        try:
            numero = tipo(texto)
        except ValueError:
            nombre = "entero" if tipo is int else "numérico"
            print(f"⚠️  Ingrese un valor {nombre} válido.")
            continue
        if numero < minimo:
            print(f"⚠️  El valor debe ser mayor o igual a {minimo}.")
            continue
        return numero


def pedir_confirmacion(mensaje):
    """Pregunta sí/no y devuelve True si el usuario responde afirmativamente."""
    return input(f"{mensaje} (s/n): ").strip().lower() in ("s", "si", "sí", "y", "yes")


# ---------------------------------------------------------------------------
# Presentación
# ---------------------------------------------------------------------------

def mostrar_tabla(articulos):
    """Muestra los artículos en una tabla alineada, con subtotales y total."""
    if not articulos:
        print("\n📭 No hay artículos para mostrar.")
        return

    cols = ["ID", "Nombre", "Categoría", "Cant.", "P. Unit.", "Subtotal", "Descripción"]
    filas = []
    for a in articulos:
        subtotal = a["cantidad"] * a["precio"]
        filas.append([
            str(a["id"]), a["nombre"], a["categoria"], str(a["cantidad"]),
            f"{a['precio']:,.2f}", f"{subtotal:,.2f}", a["descripcion"],
        ])

    # Ancho de cada columna = el texto más largo (limitado a 30 caracteres)
    anchos = [min(30, max(len(cols[i]), *(len(f[i]) for f in filas))) for i in range(len(cols))]

    def recortar(texto, ancho):
        return texto if len(texto) <= ancho else texto[:ancho - 1] + "…"

    def linea(valores):
        celdas = []
        for i, v in enumerate(valores):
            v = recortar(v, anchos[i])
            # Números alineados a la derecha (columnas 0, 3, 4, 5); texto a la izquierda
            celdas.append(v.rjust(anchos[i]) if i in (0, 3, 4, 5) else v.ljust(anchos[i]))
        return " | ".join(celdas)

    separador = "-+-".join("-" * a for a in anchos)
    print()
    print(linea(cols))
    print(separador)
    for f in filas:
        print(linea(f))
    print(separador)
    total = sum(a["cantidad"] * a["precio"] for a in articulos)
    print(f"Artículos: {len(articulos)}   |   Total del presupuesto: {total:,.2f}")


# ---------------------------------------------------------------------------
# Operaciones principales
# ---------------------------------------------------------------------------

def registrar_articulo(articulos):
    """Opción 1: registra un nuevo artículo."""
    print("\n=== Registrar nuevo artículo ===")
    nombre = pedir_texto("Nombre")

    # Evita duplicados exactos de nombre (sin distinguir mayúsculas)
    if any(a["nombre"].lower() == nombre.lower() for a in articulos):
        print("⚠️  Ya existe un artículo con ese nombre.")
        if not pedir_confirmacion("¿Desea registrarlo de todos modos?"):
            print("Operación cancelada.")
            return

    articulo = {
        "id": siguiente_id(articulos),
        "nombre": nombre,
        "categoria": pedir_texto("Categoría"),
        "cantidad": pedir_numero("Cantidad", tipo=int, minimo=0),
        "precio": pedir_numero("Precio unitario", tipo=float, minimo=0),
        "descripcion": pedir_texto("Descripción (opcional)", obligatorio=False),
    }
    articulos.append(articulo)
    if guardar_articulos(articulos):
        print(f"✅ Artículo registrado con ID {articulo['id']}.")


def buscar_articulos(articulos, termino, campo):
    """Devuelve los artículos cuyo 'campo' (nombre/categoria) contiene 'termino'."""
    termino = termino.lower()
    return [a for a in articulos if termino in a[campo].lower()]


def menu_buscar(articulos):
    """Opción 2: busca artículos por nombre o categoría."""
    print("\n=== Buscar artículos ===")
    print("1. Por nombre")
    print("2. Por categoría")
    opcion = input("Elija una opción: ").strip()
    if opcion not in ("1", "2"):
        print("⚠️  Opción no válida.")
        return
    campo = "nombre" if opcion == "1" else "categoria"
    termino = pedir_texto(f"Texto a buscar en {campo}")
    resultados = buscar_articulos(articulos, termino, campo)
    if resultados:
        print(f"\n🔎 {len(resultados)} resultado(s) encontrado(s):")
    mostrar_tabla(resultados) if resultados else print("\n🔎 Sin resultados.")


def seleccionar_articulo(articulos):
    """Pide un ID o nombre y devuelve el artículo correspondiente (o None).
    Si hay varias coincidencias por nombre, pide que se elija por ID."""
    if not articulos:
        print("\n📭 No hay artículos registrados.")
        return None

    entrada = pedir_texto("ID o nombre del artículo")

    # 1) Intento por ID exacto
    if entrada.isdigit():
        for a in articulos:
            if a["id"] == int(entrada):
                return a

    # 2) Intento por nombre (coincidencia exacta primero, luego parcial)
    exactos = [a for a in articulos if a["nombre"].lower() == entrada.lower()]
    candidatos = exactos or buscar_articulos(articulos, entrada, "nombre")

    if not candidatos:
        print("❌ No se encontró ningún artículo con ese ID o nombre.")
        return None
    if len(candidatos) == 1:
        return candidatos[0]

    print("\n⚠️  Hay varias coincidencias. Use el ID para elegir uno:")
    mostrar_tabla(candidatos)
    return seleccionar_por_id(candidatos)


def seleccionar_por_id(candidatos):
    """Pide un ID dentro de una lista de candidatos."""
    id_elegido = pedir_numero("ID del artículo", tipo=int, minimo=1)
    for a in candidatos:
        if a["id"] == id_elegido:
            return a
    print("❌ Ese ID no está entre las coincidencias.")
    return None


def editar_articulo(articulos):
    """Opción 3: edita los campos de un artículo existente."""
    print("\n=== Editar artículo ===")
    articulo = seleccionar_articulo(articulos)
    if not articulo:
        return

    print("\nArtículo seleccionado:")
    mostrar_tabla([articulo])
    print("\nPresione Enter para conservar el valor actual de cada campo.")

    articulo["nombre"] = pedir_texto("Nombre", actual=articulo["nombre"])
    articulo["categoria"] = pedir_texto("Categoría", actual=articulo["categoria"])
    articulo["cantidad"] = pedir_numero("Cantidad", tipo=int, minimo=0, actual=articulo["cantidad"])
    articulo["precio"] = pedir_numero("Precio unitario", tipo=float, minimo=0, actual=articulo["precio"])
    articulo["descripcion"] = pedir_texto("Descripción", obligatorio=False,
                                          actual=articulo["descripcion"] or "")
    if guardar_articulos(articulos):
        print("✅ Artículo actualizado correctamente.")


def eliminar_articulo(articulos):
    """Opción 4: elimina un artículo por ID o nombre, con confirmación."""
    print("\n=== Eliminar artículo ===")
    articulo = seleccionar_articulo(articulos)
    if not articulo:
        return

    mostrar_tabla([articulo])
    if pedir_confirmacion("¿Seguro que desea eliminar este artículo?"):
        articulos.remove(articulo)
        if guardar_articulos(articulos):
            print("🗑️  Artículo eliminado.")
    else:
        print("Operación cancelada.")


def listar_articulos(articulos):
    """Opción 5: lista todos los artículos."""
    print("\n=== Lista de artículos ===")
    mostrar_tabla(sorted(articulos, key=lambda a: a["id"]))


# ---------------------------------------------------------------------------
# Menú principal
# ---------------------------------------------------------------------------

MENU = """
╔══════════════════════════════════════╗
║   GESTOR DE ARTÍCULOS · PRESUPUESTO  ║
╚══════════════════════════════════════╝
  1. Registrar artículo
  2. Buscar artículos
  3. Editar artículo
  4. Eliminar artículo
  5. Listar todos los artículos
  0. Salir
"""


def main():
    """Bucle principal del programa."""
    articulos = cargar_articulos()
    acciones = {
        "1": registrar_articulo,
        "2": menu_buscar,
        "3": editar_articulo,
        "4": eliminar_articulo,
        "5": listar_articulos,
    }

    while True:
        print(MENU)
        opcion = input("Seleccione una opción: ").strip()
        if opcion == "0":
            print("👋 ¡Hasta pronto!")
            break
        accion = acciones.get(opcion)
        if accion is None:
            print("⚠️  Opción no válida. Intente de nuevo.")
            continue
        accion(articulos)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C o fin de entrada: salir de forma ordenada
        print("\n👋 Programa finalizado.")
