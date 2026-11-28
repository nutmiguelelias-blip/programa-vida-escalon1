"""Genera resultado.json a partir de los informes verificados en pruebas/."""
from __future__ import annotations

from pathlib import Path
import json
import sys

sys.dont_write_bytecode = True

RAIZ = Path(__file__).resolve().parent.parent


def main() -> None:
    aud_b = json.loads((RAIZ / "pruebas/auditoria_B/informe_auditoria_B.json").read_text(encoding="utf-8"))
    lean_dic = json.loads((RAIZ / "pruebas/dictamen_lean_verificacion.json").read_text(encoding="utf-8"))
    parte2 = json.loads((RAIZ / "pruebas/informe_parte2.json").read_text(encoding="utf-8"))
    hip_sha = (RAIZ / "HIPOTESIS-SELLADAS.md.sha256").read_text(encoding="utf-8-sig").strip().split()[0]

    auditoria = [
        {
            "id": item["id"],
            "declarado": item["declarado"],
            "reproducido": item["reproducido"],
            "tipo": item["tipo"],
            "coincide": item["coincide"],
        }
        for item in aud_b["auditoria"]
    ]

    veredicto = [
        {
            "definicion": "D1: Semilla sin cota de longitud (decodificador identidad) para cualquier cadena finita de bytes.",
            "gana": "A",
            "afirmacion": "Existe un decodificador fijo (identidad) tal que toda cadena finita de bytes tiene una semilla que la reconstruye exactamente.",
            "valor": 1,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.semilla_sin_cota_cubre_todo (0 axiomas).",
        },
        {
            "definicion": "D2: Semilla estrictamente más corta (< n bytes) bajo decodificador determinista fijo (total o parcial) para todos los archivos de n bytes.",
            "gana": "B",
            "afirmacion": "Existe un decodificador determinista fijo (total o parcial) que reconstruye todos los archivos de n bytes desde semillas de menos de n bytes.",
            "valor": 0,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.cuenta_exacta_bytes, Dictamen.imposible_acortar_todos_bytes_parcial, Dictamen.imposible_acortar_todos_bits_parcial.",
        },
        {
            "definicion": "D3: Una única semilla fija sin entrada adicional bajo decodificador determinista para reconstruir al menos dos objetos distintos.",
            "gana": "B",
            "afirmacion": "Una misma semilla fija, sin parámetros ni índices adicionales, puede reconstruir dos objetos distintos bajo el mismo decodificador determinista.",
            "valor": 0,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.una_semilla_no_reconstruye_dos_distintos (0 axiomas).",
        },
        {
            "definicion": "D4a: Estado inicial de un enumerador computable fijo para listar el conjunto de todas las cadenas finitas de bytes (sin selección de un elemento concreto).",
            "gana": "A",
            "afirmacion": "Existe un enumerador computable fijo (enumConstructivo : Nat -> CadenaFinita) que alcanza toda cadena finita de bytes en un paso finito k.",
            "valor": 1,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.enumerador_constructivo_sobreyectivo y Dictamen.enumListaBytes_sobreyectiva.",
        },
        {
            "definicion": "D4b: Enumerador universal fijo + índice de selección k para elegir cualquier archivo concreto de n bytes.",
            "gana": "ambas",
            "afirmacion": "El catálogo universal contiene toda cadena finita, pero seleccionar cualquier archivo de n bytes exige índices hasta al menos 256^n - 1 (no acorta universalmente a < n bytes).",
            "valor": 1,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.enumerador_constructivo_sobreyectivo + Dictamen.indice_catalogo_no_acorta_bytes.",
        },
        {
            "definicion": "D5: Semilla paramétrica diminuta de tamaño constante (18-24 B) para señales de longitud arbitraria dentro de la imagen Im(G) de un generador determinista fijo.",
            "gana": "A",
            "afirmacion": "Para todo generador determinista fijo G (como F_{2c+1,c}, Toroide C-4 o LCG16), una semilla de tamaño constante reconstruye exactamente señales de longitud arbitraria en Im(G) (verificado en 18-20 B -> 2 880 000 B exactos).",
            "valor": 1,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.familia_generadora_si_reconstruye (0 axiomas) + cálculo exacto en reconstructor/ (pruebas/informe_parte2.json).",
        },
        {
            "definicion": "D6: Semilla + ficha/residuo declarado aparte (b bits de salida y f bits de ficha) para todos los objetos de a bits.",
            "gana": "ambas",
            "afirmacion": "La reconstrucción exacta de todos los archivos de a bits mediante salida de b bits y ficha de f bits existe si y solo si a <= f + b.",
            "valor": 1,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.reconstruccion_con_ficha_sii (equivalencia exacta <->).",
        },
        {
            "definicion": "D7: Embudo o compresor con pérdida rodeado de transformaciones biyectivas reversibles (como F_{2c+1,c} o Toroide C-4) para todos los archivos.",
            "gana": "B",
            "afirmacion": "Anteponer o posponer transformaciones reversibles permite separar colisiones o cubrir todos los archivos de n bytes con semillas de menos de n bytes.",
            "valor": 0,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: pasos_reversibles_no_quitan_gemelos, Dictamen.biyeccion_no_crea_semillas + comprobación exhaustiva B6 en 16 bits.",
        },
        {
            "definicion": "D8: Semilla autocontenida estrictamente menor que 2 880 000 B (con decodificador genérico sin acceso al original) para el audio concreto material/audio/original.pcm.",
            "gana": "A",
            "afirmacion": "Existe una semilla autocontenida más corta que 2 880 000 B que reconstruye exactamente los 2 880 000 B de material/audio/original.pcm (1 300 329 B en SEM1/FLAC; 1 357 465 B en SEM1/LPC puro Python+NumPy; 1 300 444 B en FLOW --mode semilla).",
            "valor": 1,
            "prueba": "Cálculo exacto y decodificación aislada (con material/audio/ bloqueado) + SHA-256 d7bba9bb4850d67eb7f2af62b5db31ba7e3c130e850c54727e02b0d286428f05 en pruebas/informe_parte2.json.",
        },
        {
            "definicion": "D9: Recurrencia autónoma de un único estado de 16 bits observada mediante cualquier biyección fija (sin reloj ni memoria extra) para material/audio/original.pcm.",
            "gana": "B",
            "afirmacion": "material/audio/original.pcm (intercalado, canal izquierdo o canal derecho) puede ser la trayectoria de un único estado de 16 bits observado mediante una biyección fija.",
            "valor": 0,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.no_recurrencia_un_estado_con_biyeccion (0 axiomas) + 3 certificados exactos en pruebas/auditoria_B/informe_auditoria_B.json.",
        },
        {
            "definicion": "D10: Cadenas finitas de bytes (List UInt8) para reconstruir todas las secuencias booleanas infinitas (Nat -> Bool).",
            "gana": "B",
            "afirmacion": "Existe un decodificador D : List UInt8 -> (Nat -> Bool) que reconstruye todas las secuencias booleanas infinitas.",
            "valor": 0,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.diagonal_infinita_bytes.",
        },
        {
            "definicion": "D11: Regla finita (x0, step) para evaluar posición a posición o en prefijos finitos una secuencia infinita computable concreta.",
            "gana": "A",
            "afirmacion": "Una semilla finita determina exactamente el valor de toda posición k : Nat (y todo prefijo finito) de una secuencia infinita computable concreta.",
            "valor": 1,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.semilla_finita_define_secuencia_concreta (0 axiomas).",
        },
        {
            "definicion": "D12: Existencia de un programa/semilla diminuta con estado y reloj arbitrarios (complejidad mínima absoluta / Kolmogorov) para el archivo concreto material/audio/original.pcm.",
            "gana": "ninguna",
            "afirmacion": "El argumento de conteo universal no refuta la existencia de una semilla corta para un archivo concreto fijo x0, pero ninguna búsqueda ejecutada ha hallado una semilla diminuta para original.pcm.",
            "valor": 1,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.conteo_no_refuta_objeto_concreto (0 axiomas) + auditoría B8/B9 (0 recetas exactas en 330 pruebas).",
        },
        {
            "definicion": "D13: Decodificador o tabla a medida por archivo bajo contabilidad honesta conjunta (decodificador, semilla) para todos los archivos de a bits.",
            "gana": "B",
            "afirmacion": "Cubrir todos los archivos de a bits eligiendo entre 2^b_dec decodificadores y 2^b_sem semillas sigue exigiendo a <= b_dec + b_sem.",
            "valor": 1,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.contar_decodificador_y_semilla y Dictamen.contar_decodificador_y_semilla_bits.",
        },
        {
            "definicion": "D14: Enunciado literal de Postura A sin fijar definiciones de «semilla» ni de «todo».",
            "gana": "ninguna",
            "afirmacion": "Sin especificar el espacio de semillas ni el dominio de reconstrucción, la proposición admite tanto modelos verdaderos como modelos falsos (es contingente).",
            "valor": 1,
            "prueba": "Lean 4: pruebas/Dictamen.lean :: Dictamen.contingencia_sin_definiciones.",
        },
    ]

    casos_rec = [
        {
            "nombre": c["nombre"],
            "semilla_bytes": c["semilla_bytes"],
            "salida_bytes": c["salida_bytes"],
            "exacto": c["exacto"],
            "formato": c["formato"],
            "modo": c["modo"],
            "archivo": c["archivo"],
            "pcm_sha256": c["pcm_sha256"],
            "semilla_sha256": c["semilla_sha256"],
        }
        for c in parte2["casos"]
    ]

    resultado = {
        "caja": "JUEZ-SEMILLA",
        "auditoria": auditoria,
        "veredicto": veredicto,
        "fallo_postura_A": "depende",
        "condicion": (
            "Verdadera (gana A) sin cota de longitud (identidad), sobre la imagen de un generador determinista fijo "
            "(semillas de 18-24 B -> hasta 2 880 000 B), sobre un archivo concreto comprimible como original.pcm "
            "(1 300 329 B en SEM1/FLAC; 1 357 465 B nativo puro Python+NumPy), para evaluar posición a posición una "
            "secuencia computable concreta o para enumerar el conjunto de cadenas finitas sin selección. "
            "Falsa (gana B) como compresión universal estricta (< n bytes) de todos los archivos de n bytes con "
            "decodificador fijo (total o parcial), como una sola semilla para dos archivos distintos, al intentar "
            "separar colisiones con biyecciones externas o esconder datos en decodificadores a medida (a <= b_dec + b_sem), "
            "para todas las secuencias infinitas desde semillas finitas, y para original.pcm como trayectoria de un único "
            "estado de 16 bits. Simultánea (ambas) en semilla+ficha (a <= f + b necesaria y suficiente) y selección en "
            "catálogo universal. Abierta/contingente (ninguna) sin definiciones y para la complejidad mínima absoluta "
            "(Kolmogorov) de original.pcm."
        ),
        "reconstructor": {
            "casos": casos_rec,
            "pruebas_pasan": parte2["pruebas_pasan"],
        },
        "resumen_formal": {
            "lean_dictamen_declaraciones": lean_dic["declaraciones_auditadas"],
            "lean_dictamen_axiomas": lean_dic["axiomas_union"],
            "lean_dictamen_correcto": lean_dic["correcto"],
            "lean_auditoria_B_declaraciones": aud_b["lean"]["declaraciones_auditadas"],
            "lean_auditoria_B_axiomas": aud_b["lean"]["axiomas_union"],
            "lean_auditoria_B_correcto": aud_b["lean"]["correcto"],
        },
        "hipotesis_sha256": hip_sha,
    }

    (RAIZ / "resultado.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"resultado.json generado: auditoria={len(auditoria)}, veredicto={len(veredicto)}, casos={len(casos_rec)}")


if __name__ == "__main__":
    main()
