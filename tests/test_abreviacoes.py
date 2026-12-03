"""Testa o braço abreviado da v3 sem contar tokens."""

from __future__ import annotations

import json
import re

from conftest import ROOT, carregar

abrev = carregar(ROOT / "poc" / "08_abreviacoes.py", "abreviacoes_v3")
DADOS = json.loads((ROOT / "benchmarks" / "datasets" / "abreviacoes_v3.json").read_text(encoding="utf-8"))
MAPA = DADOS["mapa"]


def test_palavra_inteira_e_maiuscula():
    texto, trocas = abrev.abreviar("Você queria que você resumisse, por favor.", MAPA, [])
    assert texto == "Vc queria q vc resumisse, pfv."
    assert trocas == ["Você→Vc", "que→q", "você→vc", "por favor→pfv"]


def test_nao_mexe_dentro_de_palavra():
    texto, _ = abrev.abreviar("Parabéns ao quero-quero, não importa.", MAPA, [])
    assert texto == "Parabéns ao quero-quero, n importa."


def test_marcador_fica_intacto():
    texto, trocas = abrev.abreviar(
        "Se faltar dado, responda exatamente: não informado. Não explique.",
        MAPA,
        ["não informado"],
    )
    assert "não informado" in texto
    assert texto.endswith("N explique.")
    assert trocas == ["Não→N"]


def test_marcador_com_palavra_do_mapa_no_meio_fica_intacto():
    texto, _ = abrev.abreviar("Use apenas o que diz: vou para casa.", MAPA, ["o que diz: vou para"])
    assert "o que diz: vou para" in texto


def test_braco_real_preserva_marcadores():
    conjunto = json.loads((ROOT / "benchmarks" / "datasets" / "pares_v0.json").read_text(encoding="utf-8"))
    braco, erros = abrev.montar_braco(conjunto, DADOS)
    assert erros == []
    assert len(braco) == 12
    assert all(b["pt_abreviado"] != b["pt_coloquial"] for b in braco if b["trocas"])


def test_mapa_do_json_igual_ao_registro():
    texto = (ROOT / "HIPOTESES-v3.md").read_text(encoding="utf-8")
    tabela = {}
    for completa, abreviada in re.findall(r"^\| ([^|]+?) \| ([^|]+?) \|$", texto, re.M):
        if completa in ("Forma completa", "---"):
            continue
        for forma in completa.split(", "):
            tabela[forma] = abreviada
    assert {m["completa"]: m["abreviada"] for m in MAPA} == tabela


def test_decisao_usa_limiar_registrado():
    assert abrev.decidir(0.02) == "recusa H9 neste conjunto"
    assert abrev.decidir(0.0199) == "compatível com H9 neste conjunto"
    assert abrev.decidir(-0.01) == "compatível com H9 neste conjunto"
