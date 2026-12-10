from datetime import datetime

from openpyxl import Workbook, load_workbook

import backend.calculos as calculos
import backend.excel_manager as excel_manager


def test_migracao_vigencia_preserva_historico_e_aplica_academia_em_janeiro(
        monkeypatch, tmp_path):
    caminho = tmp_path / "ControleFinanceiro_2026.xlsx"
    workbook = Workbook()
    aba = workbook.active
    aba.title = "CompromissosMensais"
    aba.append(["Descricao", "Valor", "ultima alteraçao", "valor anterior"])
    aba.append(["faculdade", 670.78, datetime(2026, 9, 1), 642.26])
    aba.append(["telefone vivo", 69, None, None])
    aba.append(["Academia", 100, None, None])
    workbook.save(caminho)
    monkeypatch.setattr(excel_manager, "CAMINHO_PLANILHA", str(caminho))

    compromissos = excel_manager.lerCompromissosMensais()

    assert [item["inicioVigencia"] for item in compromissos] == [
        "08/2026", "08/2026", "01/2027"
    ]
    assert compromissos[0]["valorAnterior"] == 642.26
    assert compromissos[0]["ultimaAlteracao"] == datetime(2026, 9, 1)

    workbook = load_workbook(caminho, data_only=True)
    aba = workbook["CompromissosMensais"]
    assert [aba.cell(1, coluna).value for coluna in range(1, 6)] == [
        "Descricao", "Valor", "ultima alteraçao", "valor anterior",
        "inicio_vigencia",
    ]
    assert [aba.cell(2, coluna).value for coluna in range(1, 5)] == [
        "faculdade", 670.78, datetime(2026, 9, 1), 642.26
    ]


def test_vigencia_e_historico_de_valor_sao_respeitados_por_mes(monkeypatch):
    monkeypatch.setattr(calculos, "lerCompromissosMensais", lambda: [
        {
            "valor": 100.0,
            "valorAnterior": None,
            "ultimaAlteracao": None,
            "inicioVigencia": "01/2027",
        },
        {
            "valor": 670.78,
            "valorAnterior": 642.26,
            "ultimaAlteracao": "09/2026",
            "inicioVigencia": "08/2026",
        },
    ])

    assert calculos.somarCompromissosPorMes(7, 2026) == 0.0
    assert calculos.somarCompromissosPorMes(8, 2026) == 642.26
    assert calculos.somarCompromissosPorMes(12, 2026) == 670.78
    assert calculos.somarCompromissosPorMes(1, 2027) == 770.78
    assert calculos.somarCompromissosMensais(12, 2026) == 670.78
    assert calculos.somarCompromissosMensais(1, 2027) == 770.78


def test_capacidade_considera_compromissos_no_mes_da_proxima_fatura(monkeypatch):
    class DataDezembro:
        @classmethod
        def today(cls):
            return datetime(2026, 12, 10)

    monkeypatch.setattr(calculos, "datetime", DataDezembro)
    monkeypatch.setattr(calculos, "lerConfiguracoes", lambda: {
        "receitaMensal": 1000.0,
        "percentualReserva": 30.0,
        "diaFechamento": 3,
    })
    monkeypatch.setattr(
        calculos,
        "determinarMesFatura",
        lambda data, dia: (1, 2027),
    )
    monkeypatch.setattr(calculos, "somarFaturaPorMes", lambda mes, ano: 0.0)
    monkeypatch.setattr(calculos, "lerAbatimentosFaturas", lambda: {})
    monkeypatch.setattr(calculos, "lerCompromissosMensais", lambda: [{
        "valor": 100.0,
        "valorAnterior": None,
        "ultimaAlteracao": None,
        "inicioVigencia": "01/2027",
    }])

    assert calculos.calcularCapacidadeComprometimento() == 600.0


def test_novo_compromisso_grava_vigencia_sem_mover_colunas_existentes(
        monkeypatch, tmp_path):
    caminho = tmp_path / "ControleFinanceiro_2026.xlsx"
    workbook = Workbook()
    aba = workbook.active
    aba.title = "CompromissosMensais"
    aba.append(["Descricao", "Valor", "ultima alteraçao", "valor anterior"])
    aba.append(["faculdade", 670.78, "09/2026", 642.26])
    workbook.save(caminho)
    monkeypatch.setattr(excel_manager, "CAMINHO_PLANILHA", str(caminho))

    excel_manager.adicionarCompromissoMensal("Academia", 100, "01/2027")

    workbook = load_workbook(caminho, data_only=True)
    aba = workbook["CompromissosMensais"]
    assert [aba.cell(1, coluna).value for coluna in range(1, 6)] == [
        "Descricao", "Valor", "ultima alteraçao", "valor anterior",
        "inicio_vigencia",
    ]
    assert [aba.cell(2, coluna).value for coluna in range(1, 5)] == [
        "faculdade", 670.78, "09/2026", 642.26
    ]
    assert aba.cell(3, 5).value == "01/2027"
