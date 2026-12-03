"""Testa a H10 sem rede: plano, leitura da resposta, novas tentativas e decisão."""

from __future__ import annotations

import collections

import pytest
from conftest import ROOT, carregar

pytest.importorskip("tiktoken")
h10 = carregar(ROOT / "poc" / "09_compreensao_abreviacoes.py", "compreensao_h10")
gerar = carregar(ROOT / "poc" / "04_gerar_e_avaliar.py", "gerar_para_h10")
IDS = [f"item{i}" for i in range(12)]


def test_plano_tem_72_chamadas_e_ordem_equilibrada():
    roteiro = h10.plano(IDS)
    assert len(roteiro) == 72
    assert len(set(roteiro)) == 72
    primeiros = collections.Counter(roteiro[i][2] for i in range(0, 72, 2))
    assert primeiros["pt_coloquial"] == primeiros["pt_abreviado"] == 18


def test_extrai_texto_de_varias_partes_sem_pensamento():
    dados = {
        "candidates": [
            {
                "content": {"parts": [{"text": "rascunho", "thought": True}, {"text": "a"}, {"text": "b"}]},
                "finishReason": "STOP",
            }
        ],
        "usageMetadata": {"promptTokenCount": 9},
        "modelVersion": "gemini-3.8-flash-001",
    }
    saida = h10.extrair(dados)
    assert saida["texto"] == "ab"
    assert saida["fim"] == "STOP"
    assert saida["versao"] == "gemini-3.8-flash-001"


def test_resposta_bloqueada_vira_texto_vazio():
    saida = h10.extrair({"promptFeedback": {"blockReason": "SAFETY"}})
    assert saida == {"texto": "", "fim": "SAFETY", "uso": {}}


def test_nova_tentativa_so_para_limite_e_falha_do_servidor(monkeypatch):
    respostas = iter([gerar.ErroAPI(429, "limite"), gerar.ErroAPI(503, "ocupado"), {"candidates": []}])

    def post(*args, **kwargs):
        r = next(respostas)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(gerar, "post", post)
    esperas = []
    saida = h10.gerar_resposta(gerar, "k", [{"role": "user", "content": "oi"}], esperas.append)
    assert esperas == [30, 60]
    assert saida["texto"] == ""

    monkeypatch.setattr(gerar, "post", lambda *a, **k: (_ for _ in ()).throw(gerar.ErroAPI(400, "ruim")))
    with pytest.raises(gerar.ErroAPI):
        h10.gerar_resposta(gerar, "k", [{"role": "user", "content": "oi"}], esperas.append)


def test_desiste_depois_das_esperas(monkeypatch):
    monkeypatch.setattr(gerar, "post", lambda *a, **k: (_ for _ in ()).throw(gerar.ErroAPI(429, "limite")))
    esperas = []
    with pytest.raises(gerar.ErroAPI):
        h10.gerar_resposta(gerar, "k", [{"role": "user", "content": "oi"}], esperas.append)
    assert esperas == list(h10.ESPERAS)


def test_reprompt_quando_formato_falha(monkeypatch):
    enviados = []

    def post(url, payload, headers, timeout=None):
        enviados.append(payload["contents"])
        texto = "sem formato" if len(enviados) == 1 else "ok"
        return {"candidates": [{"content": {"parts": [{"text": texto}]}}]}

    monkeypatch.setattr(gerar, "post", post)
    checar = lambda i, texto, b: {"formato_util": texto == "ok", "nota": 10 if texto == "ok" else 2, "alucinacao": False}  # noqa: E731
    registro = h10.chamar(gerar, checar, "k", "x", "pt_abreviado", "pedido")
    assert registro["reprompts"] == 1
    assert registro["avaliacao_primeira"]["nota"] == 2
    assert registro["avaliacao"]["nota"] == 10
    assert [p["role"] for p in enviados[1]] == ["user", "model", "user"]
    assert enviados[1][2]["parts"][0]["text"] == gerar.REPROMPT


def resumo(nota_c, nota_a, rep_c, rep_a):
    return {
        "pt_coloquial": {"nota_media": nota_c, "reprompts": rep_c},
        "pt_abreviado": {"nota_media": nota_a, "reprompts": rep_a},
    }


@pytest.mark.parametrize(
    ("valores", "decisao"),
    [
        ((8.0, 7.0, 3, 5), "compatível com H10"),
        ((8.0, 8.0, 3, 3), "compatível com H10"),
        ((7.0, 8.0, 5, 3), "recusa H10"),
        ((7.0, 8.0, 3, 3), "inconclusiva: as duas leituras do registro divergem"),
        ((8.0, 7.0, 5, 3), "inconclusiva: as duas leituras do registro divergem"),
    ],
)
def test_decisao_com_as_duas_leituras(valores, decisao):
    assert h10.decidir(resumo(*valores))["decisao"] == decisao


def test_resumo_conta_formato_sem_reprompt_e_alucinacao():
    def chamada(braco, nota, util, rep, aluc):
        return {
            "braco": braco,
            "reprompts": rep,
            "avaliacao_primeira": {"formato_util": util},
            "avaliacao": {"nota": nota, "alucinacao": aluc},
        }

    r = h10.resumir(
        [chamada("pt_coloquial", 10, True, 0, False), chamada("pt_coloquial", 6, False, 1, True), chamada("pt_abreviado", None, False, 1, False)]
    )
    assert r["pt_coloquial"] == {
        "chamadas": 2,
        "nota_media": 8.0,
        "notas_validas": 2,
        "formato_util_sem_reprompt": 1,
        "reprompts": 1,
        "alucinacoes": 1,
    }
    assert r["pt_abreviado"]["nota_media"] is None


def test_reconhece_chave_colada_na_confirmacao():
    assert h10.parece_chave("AQ." + "x" * 40)
    assert h10.parece_chave("AIza" + "y" * 35)
    assert not h10.parece_chave("sim")
    assert not h10.parece_chave("não sei")


def test_nova_tentativa_quando_a_resposta_demora(monkeypatch):
    tentativas = []

    def post(url, payload, headers, timeout):
        tentativas.append(timeout)
        if len(tentativas) == 1:
            raise TimeoutError("The read operation timed out")
        return {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}

    monkeypatch.setattr(gerar, "post", post)
    esperas = []
    saida = h10.gerar_resposta(gerar, "k", [{"role": "user", "content": "oi"}], esperas.append)
    assert saida["texto"] == "ok"
    assert esperas == [30]
    assert tentativas == [h10.LIMITE_RESPOSTA, h10.LIMITE_RESPOSTA]
