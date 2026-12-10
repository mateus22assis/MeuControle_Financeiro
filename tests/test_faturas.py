import ast
from pathlib import Path
from types import SimpleNamespace

import pytest

from gui.faturas import prepararFaturasParaExibicao


@pytest.mark.parametrize(
    ("restante", "abatido", "total"),
    [
        (125.0, 0.0, 125.0),
        (75.0, 50.0, 125.0),
        (0.0, 125.0, 125.0),
    ],
    ids=["sem-abatimento", "abatimento-parcial", "totalmente-abatida"],
)
def test_valores_exibidos_da_fatura(restante, abatido, total):
    referencia = "01/2027"
    resumo = [{
        "fatura": referencia,
        "vencimento": "10/01/2027",
        "valor": restante,
        "status": "Prevista",
    }]

    fatura = prepararFaturasParaExibicao(
        resumo,
        {referencia: abatido},
    )[0]

    assert fatura["total"] == total
    assert fatura["abatido"] == abatido
    assert fatura["restante"] == restante


def test_faturas_ficam_em_ordem_cronologica_ao_mudar_o_ano():
    resumo = [
        {"fatura": "02/2027", "vencimento": "10/02/2027", "valor": 20, "status": "Prevista"},
        {"fatura": "12/2026", "vencimento": "10/12/2026", "valor": 10, "status": "Fechada"},
        {"fatura": "01/2027", "vencimento": "10/01/2027", "valor": 15, "status": "Aberta"},
    ]

    faturas = prepararFaturasParaExibicao(resumo, {})

    assert [fatura["referencia"] for fatura in faturas] == [
        "12/2026", "01/2027", "02/2027"
    ]


def test_menu_registra_a_opcao_faturas():
    caminho_app = Path(__file__).resolve().parents[1] / "gui" / "app.py"
    arvore = ast.parse(caminho_app.read_text(encoding="utf-8"))
    classe_app = next(
        no for no in arvore.body
        if isinstance(no, ast.ClassDef) and no.name == "App"
    )
    inicializador = next(
        no for no in classe_app.body
        if isinstance(no, ast.FunctionDef) and no.name == "__init__"
    )
    menu = next(
        no for no in ast.walk(inicializador)
        if isinstance(no, ast.Call)
        and isinstance(no.func, ast.Name)
        and no.func.id == "MenuLateral"
    )
    comandos = next(
        no for no in ast.walk(menu)
        if isinstance(no, ast.Dict)
        and any(
            isinstance(chave, ast.Constant) and chave.value == "Faturas"
            for chave in no.keys
        )
    )
    indice = next(
        i for i, chave in enumerate(comandos.keys)
        if isinstance(chave, ast.Constant) and chave.value == "Faturas"
    )
    callback = comandos.values[indice]

    assert isinstance(callback, ast.Attribute)
    assert isinstance(callback.value, ast.Name)
    assert callback.value.id == "self"
    assert callback.attr == "mostrar_faturas"


def test_navegacao_abre_a_tela_de_faturas(monkeypatch):
    import gui.app as app_module

    chamadas = []

    class FaturasFalsa:
        def __init__(self, parent):
            chamadas.append(("criar", parent))

        def pack(self, **kwargs):
            chamadas.append(("pack", kwargs))

    monkeypatch.setattr(app_module, "Faturas", FaturasFalsa)
    conteudo = object()
    app = SimpleNamespace(
        frame_conteudo=conteudo,
        limpar_frame_conteudo=lambda: chamadas.append(("limpar",)),
    )

    app_module.App.mostrar_faturas(app)

    assert chamadas == [
        ("limpar",),
        ("criar", conteudo),
        ("pack", {"expand": True, "fill": "both"}),
    ]
