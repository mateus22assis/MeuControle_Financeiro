from datetime import datetime

from openpyxl import Workbook, load_workbook

import backend.calculos as calculos
import backend.excel_manager as excel_manager


def test_historico_percentual_reserva_preserva_vigencia_mensal(
        monkeypatch, tmp_path):
    caminho_planilha = tmp_path / "ControleFinanceiro_2026.xlsx"
    workbook = Workbook()
    aba_configuracoes = workbook.active
    aba_configuracoes.title = "Configuracoes"
    aba_configuracoes.append(["Campo", "Valor"])
    aba_configuracoes.append(["Receita Mensal", 2000.0])
    aba_configuracoes.append(["Percentual Reserva", 30.0])
    aba_configuracoes.append(["limite cartao", 5000.0])
    aba_configuracoes.append(["Dia Fechamento", 3])
    aba_configuracoes.append(["Dia Vencimento", 10])
    workbook.save(caminho_planilha)

    class DataOutubro:
        @classmethod
        def today(cls):
            return datetime(2026, 10, 5)

    monkeypatch.setattr(excel_manager, "CAMINHO_PLANILHA", str(caminho_planilha))
    monkeypatch.setattr(excel_manager, "datetime", DataOutubro)

    # A primeira consulta cria a aba e registra a taxa histórica inicial.
    assert excel_manager.lerPercentualReservaNoMes(8, 2026) == 30.0
    workbook = load_workbook(caminho_planilha, data_only=True)
    assert list(workbook["HistoricoConfiguracoes"].values) == [
        ("Configuração", "Valor", "Data início"),
        ("percentualReserva", 30.0, "08/2026"),
    ]

    excel_manager.salvarPercentualReserva(25.0)

    assert excel_manager.lerPercentualReservaNoMes(8, 2026) == 30.0
    assert excel_manager.lerPercentualReservaNoMes(9, 2026) == 30.0
    assert excel_manager.lerPercentualReservaNoMes(10, 2026) == 25.0

    workbook = load_workbook(caminho_planilha, data_only=True)
    aba_historico = workbook["HistoricoConfiguracoes"]
    assert list(aba_historico.values) == [
        ("Configuração", "Valor", "Data início"),
        ("percentualReserva", 30.0, "08/2026"),
        ("percentualReserva", 25.0, "10/2026"),
    ]

    # Salvar o mesmo valor não deve acrescentar outra linha.
    excel_manager.salvarPercentualReserva(25.0)
    workbook = load_workbook(caminho_planilha, data_only=True)
    assert workbook["HistoricoConfiguracoes"].max_row == 3

    # A meta atual usa a taxa de outubro registrada no histórico.
    monkeypatch.setattr(
        calculos,
        "datetime",
        DataOutubro,
    )
    monkeypatch.setattr(
        calculos,
        "lerPercentualReservaNoMes",
        excel_manager.lerPercentualReservaNoMes,
    )
    monkeypatch.setattr(
        calculos,
        "somarReceitasParaReservaNoMes",
        lambda mes, ano: 2000.0,
    )
    assert calculos.calcularValorGuardar() == 500.0

    monkeypatch.setattr(
        calculos,
        "lerConfiguracoes",
        lambda: {"diaFechamento": 3},
    )
    monkeypatch.setattr(calculos, "somarReceitasPorMes", lambda mes, ano: 1000.0)
    monkeypatch.setattr(
        calculos,
        "somarReceitasParaReservaNoMes",
        lambda mes, ano: 1000.0,
    )
    monkeypatch.setattr(
        calculos,
        "somarCompromissosPorMes",
        lambda mes, ano: 0.0,
    )
    monkeypatch.setattr(calculos, "somarFaturaPorMes", lambda mes, ano: 0.0)
    monkeypatch.setattr(calculos, "somarDespesasAVista", lambda mes, ano: 0.0)
    monkeypatch.setattr(calculos, "lerAbatimentosFaturas", lambda: {})
    monkeypatch.setattr(
        calculos,
        "converterData",
        lambda valor: datetime.strptime(valor, "%d/%m/%Y"),
    )
    monkeypatch.setattr(
        calculos,
        "determinarMesFatura",
        lambda data, dia_fechamento: (
            (data.month % 12) + 1,
            data.year + (1 if data.month == 12 else 0),
        ),
    )
    assert calculos.calcularSaldoFechamentoMes(9, 2026) == 1400.0
    assert calculos.calcularSaldoFechamentoMes(10, 2026) == 2150.0

    # Reverter para 30% em outubro altera outubro, sem mudar meses anteriores.
    excel_manager.salvarPercentualReserva(30.0)
    assert excel_manager.lerPercentualReservaNoMes(8, 2026) == 30.0
    assert excel_manager.lerPercentualReservaNoMes(9, 2026) == 30.0
    assert excel_manager.lerPercentualReservaNoMes(10, 2026) == 30.0
    assert calculos.calcularSaldoFechamentoMes(9, 2026) == 1400.0
    assert calculos.calcularSaldoFechamentoMes(10, 2026) == 2100.0

    workbook = load_workbook(caminho_planilha, data_only=True)
    assert list(workbook["HistoricoConfiguracoes"].values) == [
        ("Configuração", "Valor", "Data início"),
        ("percentualReserva", 30.0, "08/2026"),
        ("percentualReserva", 25.0, "10/2026"),
        ("percentualReserva", 30.0, "10/2026"),
    ]

    class DataNovembro:
        @classmethod
        def today(cls):
            return datetime(2026, 11, 2)

    monkeypatch.setattr(excel_manager, "datetime", DataNovembro)
    excel_manager.salvarPercentualReserva(20.0)
    assert excel_manager.lerPercentualReservaNoMes(8, 2026) == 30.0
    assert excel_manager.lerPercentualReservaNoMes(9, 2026) == 30.0
    assert excel_manager.lerPercentualReservaNoMes(10, 2026) == 30.0
    assert excel_manager.lerPercentualReservaNoMes(11, 2026) == 20.0
