#!/usr/bin/env python3
"""H10: compreensão do pt_abreviado contra o pt_coloquial, no Gemini 3.8 Flash.

Gera respostas aos dois braços da v3 e aplica a checagem automática da
rubrica v0. Chama o modelo: rode só num projeto do AI Studio sem
faturamento. A chave é pedida num prompt oculto; chave exportada é ignorada.

Escolhas fixadas aqui, antes de qualquer resposta (o registro não as fixou):

- Temperatura: nenhuma é enviada. O Google documenta que os modelos 3.6 em
  diante ignoram `temperature`. Os dois braços usam a mesma configuração
  padrão, e o nível de raciocínio fica no padrão do modelo.
- Ordem: para cada repetição, os itens em ordem, com os braços alternando
  qual vai primeiro, para o tempo não favorecer um braço.
- Reprompt: no máximo um, quando o formato não ficou utilizável, como no 04.
- Decisão: o HIPOTESES-v3 admite duas leituras. O enunciado recusa H10 se o
  abreviado tiver nota média maior OU menos reprompts; a frase de decisão
  pede diferença a favor dele nos DOIS. O script calcula as duas. Se
  divergirem, a H10 fica inconclusiva nesta execução.

    python poc/09_compreensao_abreviacoes.py            # pede a chave (oculta), confirma, gera
    python poc/09_compreensao_abreviacoes.py --plano    # mostra as 72 chamadas, sem gerar
"""

from __future__ import annotations

import getpass
import importlib.util
import json
import os
import sys
import time
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTADOS = ROOT / "benchmarks" / "results"
OUT_JSON = RESULTADOS / "poc_v3_compreensao.json"
OUT_MD = RESULTADOS / "poc_v3_compreensao.md"
PARCIAL = RESULTADOS / ".h10_parcial.json"
HIPOTESES = ROOT / "HIPOTESES-v3.md"

MODELO = "gemini-3.8-flash"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent"
BRACOS = ("pt_coloquial", "pt_abreviado")
REPETICOES = 3
PAUSA = 7  # segundos; o limite por minuto do nível gratuito não é publicado
ESPERAS = (30, 60, 120)  # novas tentativas após 429, 500, 503 ou demora
LIMITE_RESPOSTA = 240  # segundos; o modelo raciocina antes de responder


def carregar(nome: str, caminho: Path):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"não foi possível carregar {caminho}")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def plano(ids: list[str]) -> list[tuple[int, str, str]]:
    chamadas = []
    for repeticao in range(REPETICOES):
        for posicao, item_id in enumerate(ids):
            ordem = BRACOS if (posicao + repeticao) % 2 == 0 else BRACOS[::-1]
            chamadas.extend((repeticao, item_id, braco) for braco in ordem)
    return chamadas


def extrair(dados: dict) -> dict:
    candidatos = dados.get("candidates") or []
    if not candidatos:
        bloqueio = (dados.get("promptFeedback") or {}).get("blockReason")
        return {"texto": "", "fim": bloqueio or "sem candidato", "uso": dados.get("usageMetadata") or {}}
    candidato = candidatos[0]
    partes = (candidato.get("content") or {}).get("parts") or []
    texto = "".join(p.get("text", "") for p in partes if not p.get("thought"))
    return {
        "texto": texto,
        "fim": candidato.get("finishReason"),
        "uso": dados.get("usageMetadata") or {},
        "versao": dados.get("modelVersion"),
    }


def gerar_resposta(gerar, segredo: str, mensagens: list[dict], dormir=time.sleep) -> dict:
    conteudos = [
        {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
        for m in mensagens
    ]
    cabecalhos = {"x-goog-api-key": segredo, "content-type": "application/json"}
    for espera in (*ESPERAS, None):
        try:
            return extrair(gerar.post(URL, {"contents": conteudos}, cabecalhos, timeout=LIMITE_RESPOSTA))
        except gerar.ErroAPI as exc:
            if espera is None or exc.codigo not in (429, 500, 503):
                raise
            motivo = f"HTTP {exc.codigo}"
        except (TimeoutError, ConnectionError, urllib.error.URLError) as exc:
            if espera is None:
                raise
            motivo = f"sem resposta ({type(exc).__name__})"
        print(f"    {motivo}; nova tentativa em {espera} s", flush=True)
        dormir(espera)
    raise AssertionError("inalcançável")


def chamar(gerar, checar, segredo: str, item_id: str, braco: str, prompt: str) -> dict:
    mensagens = [{"role": "user", "content": prompt}]
    primeira = gerar_resposta(gerar, segredo, mensagens)
    avaliacao = checar(item_id, primeira["texto"], braco)
    registro = {"primeira": primeira, "avaliacao_primeira": avaliacao, "reprompts": 0}
    if not avaliacao["formato_util"]:
        mensagens += [
            {"role": "assistant", "content": primeira["texto"]},
            {"role": "user", "content": gerar.REPROMPT},
        ]
        segunda = gerar_resposta(gerar, segredo, mensagens)
        registro["segunda"] = segunda
        avaliacao = checar(item_id, segunda["texto"], braco)
        registro["reprompts"] = 1
    registro["avaliacao"] = avaliacao
    return registro


def resumir(chamadas: list[dict]) -> dict:
    resumo = {}
    for braco in BRACOS:
        do_braco = [c for c in chamadas if c["braco"] == braco]
        notas = [c["avaliacao"]["nota"] for c in do_braco if c["avaliacao"]["nota"] is not None]
        resumo[braco] = {
            "chamadas": len(do_braco),
            "nota_media": sum(notas) / len(notas) if notas else None,
            "notas_validas": len(notas),
            "formato_util_sem_reprompt": sum(1 for c in do_braco if c["avaliacao_primeira"]["formato_util"]),
            "reprompts": sum(c["reprompts"] for c in do_braco),
            "alucinacoes": sum(1 for c in do_braco if c["avaliacao"]["alucinacao"]),
        }
    return resumo


def decidir(resumo: dict) -> dict:
    col, abr = resumo["pt_coloquial"], resumo["pt_abreviado"]
    nota_a_favor = (
        abr["nota_media"] is not None and col["nota_media"] is not None and abr["nota_media"] > col["nota_media"]
    )
    reprompt_a_favor = abr["reprompts"] < col["reprompts"]
    enunciado = "recusa H10" if (nota_a_favor or reprompt_a_favor) else "compatível com H10"
    regra = "recusa H10" if (nota_a_favor and reprompt_a_favor) else "compatível com H10"
    return {
        "nota_a_favor_do_abreviado": nota_a_favor,
        "reprompt_a_favor_do_abreviado": reprompt_a_favor,
        "leitura_do_enunciado": enunciado,
        "leitura_da_regra": regra,
        "decisao": enunciado if enunciado == regra else "inconclusiva: as duas leituras do registro divergem",
    }


def gravar_atomico(caminho: Path, dados: dict) -> None:
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporario, caminho)


def num(valor: float | None, casas: int = 2) -> str:
    return "—" if valor is None else f"{valor:.{casas}f}".replace(".", ",")


def markdown(rel: dict) -> str:
    r, d = rel["resumo"], rel["decisao"]
    linhas = [
        "# v3 — abreviações e compreensão (H10)",
        "",
        "Gerado por `poc/09_compreensao_abreviacoes.py`. Não edite os números à mão.",
        "",
        "Nota da checagem automática da rubrica v0, sem amostra humana. Doze tarefas escritas para o estudo, três repetições por item e braço. Descritivo: não há valor-p.",
        "",
        f"- Modelo: `{rel['modelo']}`, versão devolvida: {', '.join(rel['versoes']) or 'não informada'}",
        f"- Gerado em: {rel['gerado_em']}",
        f"- Hipóteses v3: `{rel['hipoteses_sha256']}`",
        "- Temperatura: não enviada, porque o modelo a ignora. Mesma configuração nos dois braços.",
        "",
        "## Decisão",
        "",
        f"**{d['decisao']}.**",
        "",
        f"- Leitura do enunciado (recusa se o abreviado tiver nota maior OU menos reprompts): {d['leitura_do_enunciado']}.",
        f"- Leitura da frase de decisão (recusa só se for melhor nos dois): {d['leitura_da_regra']}.",
        "",
        "| Braço | Respostas | Nota média (0–10) | Formato útil sem reprompt | Reprompts | Alucinações |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for braco in BRACOS:
        x = r[braco]
        linhas.append(
            f"| {braco} | {x['chamadas']} | {num(x['nota_media'])} | {x['formato_util_sem_reprompt']} | {x['reprompts']} | {x['alucinacoes']} |"
        )
    linhas += [
        "",
        "## Por item, nota média das três repetições",
        "",
        "| Item | Coloquial | Abreviado |",
        "| --- | ---: | ---: |",
    ]
    for item_id in rel["ids"]:
        celulas = []
        for braco in BRACOS:
            notas = [
                c["avaliacao"]["nota"]
                for c in rel["chamadas"]
                if c["id"] == item_id and c["braco"] == braco and c["avaliacao"]["nota"] is not None
            ]
            celulas.append(num(sum(notas) / len(notas)) if notas else "—")
        linhas.append(f"| {item_id} | {celulas[0]} | {celulas[1]} |")
    linhas += [
        "",
        "As respostas completas, com a avaliação de cada uma, estão em `poc_v3_compreensao.json`.",
        "",
        "## Leitura que este arquivo não autoriza",
        "",
        "- Não autoriza recomendar abreviação, mesmo que a nota empate: a H9 mostrou que ela não economiza token.",
        "- Não mede compreensão humana de quem lê o prompt depois.",
        "- Não transporta o resultado para outro modelo ou para prompts reais.",
        "",
    ]
    return "\n".join(linhas) + "\n"


def parece_chave(texto: str) -> bool:
    return len(texto) >= 20 and " " not in texto


def obter_chave(gerar) -> str:
    """Chave primeiro, oculta: é o primeiro prompt, onde a pessoa cola."""
    if not sys.stdin.isatty():
        raise RuntimeError("rode num terminal: a chave e a confirmação são digitadas")
    segredo = getpass.getpass("Chave da API do Gemini (não aparece, não é salva): ").strip()
    if not segredo:
        raise RuntimeError("chave vazia")
    gerar.validar_segredo(segredo)
    print(
        "Isto gera respostas no Gemini. Use um projeto do AI Studio sem faturamento\n"
        "(coluna Billing Tier com 'Set up billing'). Num projeto com faturamento, há cobrança."
    )
    resposta = input("O projeto está sem faturamento? Digite sim para continuar: ").strip()
    if parece_chave(resposta):
        raise RuntimeError(
            "isso parece uma chave e apareceu na tela: apague-a no AI Studio e crie outra"
        )
    if resposta.lower() != "sim":
        raise RuntimeError("cancelado antes de qualquer chamada")
    return segredo


def main() -> int:
    poc = carregar("poc_tokenizacao", ROOT / "poc" / "01_tokenizacao.py")
    gerar = carregar("gerar_e_avaliar", ROOT / "poc" / "04_gerar_e_avaliar.py")
    abrev = carregar("abreviacoes", ROOT / "poc" / "08_abreviacoes.py")
    checagem = carregar("checagem_v0", ROOT / "evaluation" / "automatico" / "checagem_v0.py")
    conjunto = json.loads(abrev.PARES_V0.read_text(encoding="utf-8"))
    braco_v3, erros = abrev.montar_braco(conjunto, json.loads(abrev.ABREVIACOES.read_text(encoding="utf-8")))
    if erros:
        print("\n".join(erros), file=sys.stderr)
        return 1
    itens = {i["id"]: i for i in conjunto["itens"]}
    textos = {b["id"]: b for b in braco_v3}
    ids = [i["id"] for i in conjunto["itens"]]
    roteiro = plano(ids)
    if "--plano" in sys.argv:
        for repeticao, item_id, braco in roteiro:
            print(repeticao + 1, item_id, braco)
        print(f"{len(roteiro)} chamadas, mais um reprompt quando o formato falhar")
        return 0

    parcial = json.loads(PARCIAL.read_text(encoding="utf-8")) if PARCIAL.exists() else {"chamadas": []}
    feitas = {(c["repeticao"], c["id"], c["braco"]) for c in parcial["chamadas"]}
    if feitas:
        print(f"retomando: {len(feitas)} de {len(roteiro)} já feitas")
    segredo = None
    try:
        segredo = obter_chave(gerar)
        for repeticao, item_id, braco in roteiro:
            if (repeticao, item_id, braco) in feitas:
                continue
            item = itens[item_id]
            prompt = poc.montar_completo(textos[item_id][braco], item["rotulo_pt"], item["fonte_pt"])
            registro = chamar(gerar, checagem.avaliar, segredo, item_id, braco, prompt)
            registro.update({"repeticao": repeticao, "id": item_id, "braco": braco})
            parcial["chamadas"].append(registro)
            gravar_atomico(PARCIAL, parcial)
            nota = registro["avaliacao"]["nota"]
            print(f"  {len(parcial['chamadas'])}/{len(roteiro)} r{repeticao + 1} {item_id} {braco}: nota {nota}, reprompt {registro['reprompts']}", flush=True)
            time.sleep(PAUSA)
    except (KeyboardInterrupt, EOFError):
        print("\ninterrompido; o que já foi feito está salvo e será retomado", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"parado: {gerar.ocultar(str(exc), segredo)}", file=sys.stderr)
        if parcial["chamadas"]:
            print("o que já foi feito está salvo; rode de novo para retomar", file=sys.stderr)
        return 1

    chamadas = parcial["chamadas"]
    resumo = resumir(chamadas)
    relatorio = {
        "versao": "v3",
        "modelo": MODELO,
        "versoes": sorted({c["primeira"].get("versao") for c in chamadas if c["primeira"].get("versao")}),
        "gerado_em": datetime.now(timezone.utc).date().isoformat(),
        "hipoteses_sha256": poc.sha256_arquivo(HIPOTESES),
        "abreviacoes_sha256": poc.sha256_arquivo(abrev.ABREVIACOES),
        "repeticoes": REPETICOES,
        "ids": ids,
        "resumo": resumo,
        "decisao": decidir(resumo),
        "chamadas": chamadas,
    }
    gravar_atomico(OUT_JSON, relatorio)
    OUT_MD.write_text(markdown(relatorio), encoding="utf-8")
    PARCIAL.unlink()
    print(f"H10: {relatorio['decisao']['decisao']}")
    print(f"escreveu {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
