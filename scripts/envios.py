"""Tarifas de envío del calendario en Shopify, escalonadas por cantidad, para que la
tienda nunca cobre menos envío del que cobra Printful (MAT-90).

Printful cobra por pedido «primer calendario + X por cada calendario adicional».
Shopify solo permite una tarifa fija por pedido, así que se crea un tramo por
cantidad (1, 2, … MAX_CALENDARIOS) usando el peso: cada calendario pesa lo mismo,
y el peso total del pedido dice cuántos hay. Pedidos con más calendarios no
encuentran tarifa y el checkout no los deja pasar (mejor no vender que perder).

Uso (requiere `shopify store auth` con permisos de envíos):
    python scripts/envios.py verificar
    python scripts/envios.py aplicar      # reescribe las tarifas del perfil de Printful
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TIENDA = "81nvqe-w1.myshopify.com"
MAX_CALENDARIOS = 10
NOMBRE_TARIFA = "Envío estándar"

# printful.com/shipping, tabla «Wall Calendar», consultada el 7 dic 2026.
# Clave: nombre de la zona que Printful creó en Shopify. Valor: (primer calendario, cada adicional).
TARIFAS_PRINTFUL: dict[str, tuple[float, float]] = {
    "US Zone": (8.79, 3.00),
    "Europe Zone": (16.09, 3.00),
    "GB Zone": (20.79, 12.50),
    "EFTA Zone": (31.19, 15.50),
    "CA Zone": (19.69, 9.50),
    "Australia & New Zealand Zone": (29.09, 20.50),
    "JP Zone": (24.89, 19.50),
    "BR Zone": (35.29, 20.50),
    "Worldwide Zone": (35.29, 20.50),
}


# Printful añade 0.40 USD a cada pedido con destino EE. UU. del 15 oct 2026 al 17 ene 2027
# (printful.com/shipping). Se deja incluido: después de esa fecha solo sobran 40 centavos.
RECARGO_POR_PEDIDO = {"US Zone": 0.40}


def costo_printful(zona: str, cantidad: int) -> float:
    primero, adicional = TARIFAS_PRINTFUL[zona]
    return round(primero + adicional * (cantidad - 1) + RECARGO_POR_PEDIDO.get(zona, 0.0), 2)


def tramos(peso_unitario: float, maximo: int = MAX_CALENDARIOS) -> list[tuple[int, float, float]]:
    """(cantidad, peso mínimo, peso máximo) en la misma unidad que el peso unitario.

    Cada tramo abarca ±30 % de un calendario alrededor de su peso exacto, así no se
    solapan y un redondeo de Shopify no deja un pedido sin tarifa.
    """
    if peso_unitario <= 0:
        raise ValueError("El calendario no tiene peso en Shopify: sin peso no se puede contar cuántos hay.")
    margen = peso_unitario * 0.3
    return [
        (n, round(n * peso_unitario - margen, 4), round(n * peso_unitario + margen, 4)) for n in range(1, maximo + 1)
    ]


def tarifa_aplicable(metodos: list[dict], peso: float) -> float | None:
    """Precio más barato entre las tarifas activas cuyas condiciones de peso cumple `peso`.

    Shopify ofrece al cliente todas las que apliquen; el cliente elige la más barata,
    así que esa es la que cuenta para no perder dinero.
    """
    precios = []
    for m in metodos:
        if not m.get("active", True):
            continue
        ok = True
        for c in m.get("condiciones", []):
            if c["campo"] == "TOTAL_WEIGHT":
                if c["operador"] == "GREATER_THAN_OR_EQUAL_TO" and not peso >= c["valor"] - 1e-9:
                    ok = False
                if c["operador"] == "LESS_THAN_OR_EQUAL_TO" and not peso <= c["valor"] + 1e-9:
                    ok = False
            else:
                # Una condición de precio puede volverse falsa con descuentos: no se cuenta como segura.
                ok = False
        if ok:
            precios.append(m["precio"])
    return min(precios) if precios else None


def verificar_zona(zona: str, metodos: list[dict], peso_unitario: float, maximo: int = MAX_CALENDARIOS) -> list[str]:
    problemas = []
    for n in range(1, maximo + 1):
        cobra = tarifa_aplicable(metodos, n * peso_unitario)
        costo = costo_printful(zona, n)
        if cobra is None:
            problemas.append(f"{zona}: {n} calendario(s) sin tarifa (el checkout no deja comprar)")
        elif cobra + 1e-9 < costo:
            problemas.append(f"{zona}: {n} calendario(s) cobra {cobra:.2f} y Printful cobra {costo:.2f}")
    return problemas


def metodos_nuevos(zona: str, peso_unitario: float, unidad: str, maximo: int = MAX_CALENDARIOS) -> list[dict]:
    salida = []
    for n, minimo, maximo_peso in tramos(peso_unitario, maximo):
        salida.append(
            {
                "name": NOMBRE_TARIFA,
                "description": "Impreso bajo pedido y enviado por Printful desde EE. UU.",
                "active": True,
                "rateDefinition": {"price": {"amount": f"{costo_printful(zona, n):.2f}", "currencyCode": "USD"}},
                "weightConditionsToCreate": [
                    {"criteria": {"value": minimo, "unit": unidad}, "operator": "GREATER_THAN_OR_EQUAL_TO"},
                    {"criteria": {"value": maximo_peso, "unit": unidad}, "operator": "LESS_THAN_OR_EQUAL_TO"},
                ],
            }
        )
    return salida


# --- Shopify (vía Shopify CLI) -------------------------------------------------

CONSULTA_PERFILES = """
{
  productVariants(first: 20) { nodes { inventoryItem { measurement { weight { value unit } } } } }
  deliveryProfiles(first: 10) { nodes { id name } }
}
"""

CONSULTA_PERFIL = """
query($id: ID!) {
  deliveryProfile(id: $id) { id name
    profileLocationGroups { locationGroup { id }
      locationGroupZones(first: 15) { nodes { zone { id name }
        methodDefinitions(first: 15) { nodes { id name active
          rateProvider { ... on DeliveryRateDefinition { price { amount } } }
          methodConditions { field operator conditionCriteria { ... on Weight { value unit } } } } } } } } }
}
"""

MUTACION = """
mutation($id: ID!, $profile: DeliveryProfileInput!) {
  deliveryProfileUpdate(id: $id, profile: $profile) { profile { id } userErrors { field message } }
}
"""


def shopify(query: str, variables: dict | None = None, mutar: bool = False) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        q, v, out = Path(tmp, "q.graphql"), Path(tmp, "v.json"), Path(tmp, "out.json")
        q.write_text(query)
        cmd = ["shopify", "store", "execute", "--store", TIENDA, "--query-file", str(q), "--output-file", str(out)]
        if variables is not None:
            v.write_text(json.dumps(variables))
            cmd += ["--variable-file", str(v)]
        if mutar:
            cmd.append("--allow-mutations")
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():
            sys.exit(f"Shopify CLI falló:\n{r.stdout}\n{r.stderr}")
        return json.loads(out.read_text())


def perfil_printful(datos: dict) -> dict:
    for p in datos["deliveryProfiles"]["nodes"]:
        if p["name"].startswith("Printful"):
            return shopify(CONSULTA_PERFIL, {"id": p["id"]})["deliveryProfile"]
    sys.exit("No hay perfil de envío de Printful en Shopify.")


def peso_calendario(datos: dict) -> tuple[float, str]:
    pesos = {
        (v["inventoryItem"]["measurement"]["weight"]["value"], v["inventoryItem"]["measurement"]["weight"]["unit"])
        for v in datos["productVariants"]["nodes"]
    }
    if len(pesos) != 1:
        sys.exit(f"Se esperaba un solo peso de calendario y hay: {pesos}. Revisar antes de seguir.")
    return pesos.pop()


def metodos_de_zona(zona_nodo: dict) -> list[dict]:
    salida = []
    for m in zona_nodo["methodDefinitions"]["nodes"]:
        salida.append(
            {
                "id": m["id"],
                "active": m["active"],
                "precio": float(m["rateProvider"]["price"]["amount"]),
                "condiciones": [
                    {"campo": c["field"], "operador": c["operator"], "valor": c["conditionCriteria"].get("value")}
                    for c in m["methodConditions"]
                ],
            }
        )
    return salida


def cmd_verificar() -> int:
    datos = shopify(CONSULTA_PERFILES)
    peso, unidad = peso_calendario(datos)
    perfil = perfil_printful(datos)
    problemas = []
    for grupo in perfil["profileLocationGroups"]:
        for z in grupo["locationGroupZones"]["nodes"]:
            nombre = z["zone"]["name"]
            if nombre not in TARIFAS_PRINTFUL:
                problemas.append(f"Zona sin tarifa de Printful conocida: {nombre}")
                continue
            problemas += verificar_zona(nombre, metodos_de_zona(z), peso)
    print(f"Peso del calendario en Shopify: {peso} {unidad}")
    if problemas:
        print("✘ Problemas:\n  " + "\n  ".join(problemas))
        return 1
    print(f"✔ Ninguna zona cobra menos que Printful de 1 a {MAX_CALENDARIOS} calendarios.")
    return 0


def cmd_aplicar() -> int:
    datos = shopify(CONSULTA_PERFILES)
    peso, unidad = peso_calendario(datos)
    perfil = perfil_printful(datos)
    borrar, grupos = [], []
    for grupo in perfil["profileLocationGroups"]:
        zonas = []
        for z in grupo["locationGroupZones"]["nodes"]:
            nombre = z["zone"]["name"]
            if nombre not in TARIFAS_PRINTFUL:
                sys.exit(f"Zona desconocida «{nombre}»: añadir su tarifa a TARIFAS_PRINTFUL antes de aplicar.")
            borrar += [m["id"].split("?")[0] for m in z["methodDefinitions"]["nodes"]]
            zonas.append({"id": z["zone"]["id"], "methodDefinitionsToCreate": metodos_nuevos(nombre, peso, unidad)})
        grupos.append({"id": grupo["locationGroup"]["id"], "zonesToUpdate": zonas})
    variables = {
        "id": perfil["id"],
        "profile": {"methodDefinitionsToDelete": sorted(set(borrar)), "locationGroupsToUpdate": grupos},
    }
    r = shopify(MUTACION, variables, mutar=True)["deliveryProfileUpdate"]
    if r["userErrors"]:
        print(json.dumps(r["userErrors"], indent=2, ensure_ascii=False))
        return 1
    print("✔ Tarifas reescritas. Verificando…")
    return cmd_verificar()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("accion", choices=["verificar", "aplicar"])
    args = parser.parse_args()
    sys.exit(cmd_verificar() if args.accion == "verificar" else cmd_aplicar())


if __name__ == "__main__":
    main()
