#!/usr/bin/env python3
"""H9: abreviação de palavras comuns contra o pt_coloquial, e léxico de abreviações.

Não chama API. Não decide H10. Não altera HIPOTESES-v3.md.
O mapa e o léxico vêm de benchmarks/datasets/abreviacoes_v3.json.

    python poc/08_abreviacoes.py            # conta e grava o resultado
    python poc/08_abreviacoes.py --checar   # só mostra e valida o braço, sem contar
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARES_V0 = ROOT / "benchmarks" / "datasets" / "pares_v0.json"
ABREVIACOES = ROOT / "benchmarks" / "datasets" / "abreviacoes_v3.json"
HIPOTESES = ROOT / "HIPOTESES-v3.md"
OUT_JSON = ROOT / "benchmarks" / "results" / "poc_v3_abreviacoes.json"
OUT_MD = ROOT / "benchmarks" / "results" / "poc_v3_abreviacoes.md"

PRIMARIO = "gpt-4o"  # o200k_base, no catálogo de poc/02
LIMIAR_REDUCAO = 0.02


def carregar(nome: str, arquivo: str):
    caminho = ROOT / "poc" / arquivo
    spec = importlib.util.spec_from_file_location(nome, caminho)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"não foi possível carregar {caminho}")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def nfc(texto: str) -> str:
    return unicodedata.normalize("NFC", texto)


def padrao_do_mapa(mapa: list[dict]) -> re.Pattern:
    # Mais longa primeiro: "por favor" antes de qualquer palavra isolada.
    formas = sorted({nfc(m["completa"]) for m in mapa}, key=len, reverse=True)
    corpo = "|".join(re.escape(f) for f in formas)
    return re.compile(rf"(?<!\w)({corpo})(?!\w)", re.IGNORECASE)


def trechos_protegidos(texto: str, marcadores: list[str]) -> list[tuple[int, int]]:
    trechos = []
    for marcador in marcadores:
        marcador = nfc(marcador)
        inicio = texto.find(marcador)
        while inicio >= 0:
            trechos.append((inicio, inicio + len(marcador)))
            inicio = texto.find(marcador, inicio + 1)
    return trechos


def abreviar(texto: str, mapa: list[dict], marcadores: list[str]) -> tuple[str, list[str]]:
    """Aplica o mapa por palavra inteira, fora dos marcadores. Devolve texto e trocas."""
    texto = nfc(texto)
    destino = {nfc(m["completa"]).lower(): m["abreviada"] for m in mapa}
    protegidos = trechos_protegidos(texto, marcadores)
    partes: list[str] = []
    trocas: list[str] = []
    fim_anterior = 0
    for achado in padrao_do_mapa(mapa).finditer(texto):
        inicio, fim = achado.span()
        if any(inicio < p_fim and fim > p_inicio for p_inicio, p_fim in protegidos):
            continue
        original = achado.group(1)
        novo = destino[original.lower()]
        if original[0].isupper():
            novo = novo[0].upper() + novo[1:]
        partes.append(texto[fim_anterior:inicio])
        partes.append(novo)
        trocas.append(f"{original}→{novo}")
        fim_anterior = fim
    partes.append(texto[fim_anterior:])
    return "".join(partes), trocas


def montar_braco(conjunto: dict, abreviacoes: dict) -> tuple[list[dict], list[str]]:
    erros: list[str] = []
    itens = []
    for item in conjunto["itens"]:
        coloquial = nfc(item["instrucao"]["pt_coloquial"])
        abreviado, trocas = abreviar(coloquial, abreviacoes["mapa"], item["marcadores_pt"])
        for marcador in item["marcadores_pt"]:
            marcador = nfc(marcador)
            if marcador in coloquial and marcador not in abreviado:
                erros.append(f"{item['id']}: marcador {marcador!r} sumiu do pt_abreviado")
        itens.append(
            {
                "id": item["id"],
                "pt_coloquial": coloquial,
                "pt_abreviado": abreviado,
                "trocas": trocas,
            }
        )
    return itens, erros


def medir(poc, conjunto: dict, braco: list[dict], contar) -> dict:
    por_id = {linha["id"]: linha for linha in braco}
    soma = {b: {"instrucao": 0, "completo": 0, "caracteres": 0} for b in ("pt_coloquial", "pt_abreviado")}
    itens = []
    for item in conjunto["itens"]:
        linha = {"id": item["id"]}
        for nome in ("pt_coloquial", "pt_abreviado"):
            instrucao = por_id[item["id"]][nome]
            completo = poc.montar_completo(instrucao, item["rotulo_pt"], item["fonte_pt"])
            medida = {"instrucao": contar(instrucao), "completo": contar(completo), "caracteres": len(completo)}
            linha[nome] = medida
            for chave in soma[nome]:
                soma[nome][chave] += medida[chave]
        itens.append(linha)
    col, abr = soma["pt_coloquial"], soma["pt_abreviado"]
    return {
        "somas": soma,
        "reducao_completo": 1 - abr["completo"] / col["completo"],
        "reducao_instrucao": 1 - abr["instrucao"] / col["instrucao"],
        "reducao_caracteres": 1 - abr["caracteres"] / col["caracteres"],
        "itens": itens,
    }


def medir_lexico(lexico: list[dict], contar, pecas=None) -> list[dict]:
    linhas = []
    for par in lexico:
        linha = {"completa": par["completa"], "abreviada": par["abreviada"]}
        for forma in ("completa", "abreviada"):
            texto = nfc(par[forma])
            linha[forma + "_isolada"] = contar(texto)
            linha[forma + "_com_espaco"] = contar(" " + texto)
            if pecas:
                linha[forma + "_pecas"] = pecas(" " + texto)
        linhas.append(linha)
    return linhas


def decidir(reducao: float) -> str:
    if reducao >= LIMIAR_REDUCAO:
        return "recusa H9 neste conjunto"
    return "compatível com H9 neste conjunto"


def pct(valor: float | None) -> str:
    return "—" if valor is None else f"{valor * 100:.1f}".replace(".", ",") + "%"


def markdown(relatorio: dict) -> str:
    primario = next(m for m in relatorio["tokenizadores"] if m["id"] == PRIMARIO)
    medidos = [m for m in relatorio["tokenizadores"] if m["status"] == "medido"]
    p = primario["medicao"]
    linhas = [
        "# v3 — abreviações e tokens",
        "",
        "Gerado por `poc/08_abreviacoes.py`. Não edite os números à mão.",
        "",
        "Doze textos escritos para o estudo. Descreve este conjunto; não estima prompts reais e não mede compreensão (H10).",
        "",
        f"- Hipóteses v3: `{relatorio['hipoteses_sha256']}`",
        f"- Mapa e léxico: `{relatorio['abreviacoes_sha256']}`",
        f"- Dataset v0: `{relatorio['dataset_sha256']}`",
        "- Encoding da decisão: `o200k_base`",
        "",
        "## Decisão",
        "",
        f"H9, prompt completo, redução do `pt_abreviado` frente ao `pt_coloquial`: {pct(p['reducao_completo'])}. {relatorio['decisao_h9']}.",
        "",
        f"Limiar registrado: redução de {pct(LIMIAR_REDUCAO)} ou mais recusa H9. Na instrução isolada, que não decide, a redução foi {pct(p['reducao_instrucao'])}. Os caracteres do prompt completo caíram {pct(p['reducao_caracteres'])}.",
        "",
        "## Por tokenizador",
        "",
        "Só `o200k_base` decide. Redução positiva quer dizer que o abreviado gastou menos.",
        "",
        "| Tokenizador | Coloquial | Abreviado | Redução, completo | Redução, instrução |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for m in relatorio["tokenizadores"]:
        if m["status"] != "medido":
            linhas.append(f"| {m['rotulo']} | — | — | não medido | {m['erro']} |")
            continue
        s = m["medicao"]["somas"]
        linhas.append(
            f"| {m['rotulo']} | {s['pt_coloquial']['completo']} | {s['pt_abreviado']['completo']} | "
            f"{pct(m['medicao']['reducao_completo'])} | {pct(m['medicao']['reducao_instrucao'])} |"
        )
    linhas += [
        "",
        "O `countTokens` do Gemini, previsto no registro, não foi medido nesta execução.",
        "",
        "## Por item, `o200k_base`, prompt completo",
        "",
        "| Item | Trocas | Coloquial | Abreviado | Diferença |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    trocas = {b["id"]: b["trocas"] for b in relatorio["braco"]}
    for it in p["itens"]:
        c, a = it["pt_coloquial"]["completo"], it["pt_abreviado"]["completo"]
        linhas.append(f"| {it['id']} | {len(trocas[it['id']])} | {c} | {a} | {a - c:+d} |")
    linhas += [
        "",
        "## Léxico",
        "",
        "Tokens de cada forma no meio da frase, com o espaço que a precede. As peças são do `o200k_base`, separadas por `·`. As demais colunas são a diferença abreviada − completa em cada tokenizador: negativo quer dizer que a abreviação gastou menos.",
        "",
        "| Completa | Abreviada | o200k completa | o200k abreviada | "
        + " | ".join(m["rotulo"] for m in medidos if m["id"] != PRIMARIO)
        + " |",
        "| --- | --- | --- | --- | " + " | ".join("---:" for m in medidos if m["id"] != PRIMARIO) + " |",
    ]
    lex = {m["id"]: m["lexico"] for m in medidos}
    for i, par in enumerate(lex[PRIMARIO]):
        dif = [
            f"{lex[m['id']][i]['abreviada_com_espaco'] - lex[m['id']][i]['completa_com_espaco']:+d}"
            for m in medidos
            if m["id"] != PRIMARIO
        ]
        linhas.append(
            f"| {par['completa']} | {par['abreviada']} | {' · '.join(par['completa_pecas'])} ({par['completa_com_espaco']}) | "
            f"{' · '.join(par['abreviada_pecas'])} ({par['abreviada_com_espaco']}) | " + " | ".join(dif) + " |"
        )
    linhas += [
        "",
        "## O braço abreviado",
        "",
        "Cada instrução `pt_coloquial` com o mapa aplicado. Os marcadores de critério ficam intactos.",
        "",
    ]
    for b in relatorio["braco"]:
        linhas += [f"**{b['id']}** ({len(b['trocas'])} trocas): {b['pt_abreviado']}", ""]
    linhas += [
        "## Leitura que este arquivo não autoriza",
        "",
        "- Não autoriza recomendar abreviação. A compreensão é a H10 e não foi medida.",
        "- Não autoriza transportar a redução para outro corpus, outro tokenizador ou prompts longos, em que a instrução pesa menos.",
        "- Não mede quem lê o prompt depois, no time.",
        "",
    ]
    return "\n".join(linhas) + "\n"


def main() -> int:
    poc = carregar("poc_tokenizacao", "01_tokenizacao.py")
    modelos = carregar("benchmark_modelos", "02_benchmark_modelos.py")
    conjunto = json.loads(PARES_V0.read_text(encoding="utf-8"))
    abreviacoes = json.loads(ABREVIACOES.read_text(encoding="utf-8"))
    braco, erros = montar_braco(conjunto, abreviacoes)
    sem_troca = [b["id"] for b in braco if not b["trocas"]]
    if erros:
        for erro in erros:
            print(erro, file=sys.stderr)
        return 1
    if "--checar" in sys.argv:
        for b in braco:
            print(f"{b['id']}: {len(b['trocas'])} trocas {b['trocas']}\n  {b['pt_abreviado']}\n")
        print(f"braço ok ({len(braco)} itens; sem troca: {sem_troca or 'nenhum'})")
        return 0

    catalogo = json.loads(modelos.CATALOGO.read_text(encoding="utf-8"))
    tokenizadores = []
    for modelo in catalogo["modelos"]:
        if modelo["backend"] == "nao-publicado":
            continue
        registro = {"id": modelo["id"], "rotulo": modelo["rotulo"]}
        try:
            contar = modelos.contador_de(modelo)
            pecas = None
            if modelo["backend"] == "tiktoken":
                import tiktoken

                cod = tiktoken.get_encoding(modelo["ref"])
                pecas = lambda t, cod=cod: [  # noqa: E731
                    cod.decode_single_token_bytes(i).decode("utf-8", errors="replace")
                    for i in cod.encode(t, disallowed_special=())
                ]
            registro["medicao"] = medir(poc, conjunto, braco, contar)
            registro["lexico"] = medir_lexico(abreviacoes["lexico"], contar, pecas)
            registro["status"] = "medido"
            print(f"{modelo['id']}: redução completo {registro['medicao']['reducao_completo']:.4f}", flush=True)
        except Exception as exc:
            registro["status"] = "nao-medido"
            registro["erro"] = f"falha ao carregar ({type(exc).__name__})"
            print(f"{modelo['id']}: não medido: {exc}", flush=True)
        tokenizadores.append(registro)

    primario = next(m for m in tokenizadores if m["id"] == PRIMARIO)
    if primario["status"] != "medido":
        print("o200k_base não foi medido; nada gravado", file=sys.stderr)
        return 1
    relatorio = {
        "versao": "v3",
        "hipoteses_sha256": poc.sha256_arquivo(HIPOTESES),
        "abreviacoes_sha256": poc.sha256_arquivo(ABREVIACOES),
        "dataset_sha256": poc.sha256_arquivo(PARES_V0),
        "limiar_reducao": LIMIAR_REDUCAO,
        "decisao_h9": decidir(primario["medicao"]["reducao_completo"]),
        "sem_troca": sem_troca,
        "braco": braco,
        "tokenizadores": tokenizadores,
    }
    OUT_JSON.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(markdown(relatorio), encoding="utf-8")
    print(f"H9: {relatorio['decisao_h9']} ({primario['medicao']['reducao_completo']:.4f})")
    print(f"escreveu {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
