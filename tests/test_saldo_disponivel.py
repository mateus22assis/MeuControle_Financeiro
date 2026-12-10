from datetime import datetime

import backend.calculos as calculos


def test_saldo_disponivel_carrega_fechamento_setembro_para_outubro(
        monkeypatch):
    """
    Reproduz a virada agosto -> setembro -> outubro sem saldoInicial.

    Agosto fecha em R$ 128,91. Setembro tem fluxo líquido de -R$ 102,72,
    já considerando R$ 300,00 abatidos da fatura de setembro. Logo,
    setembro fecha em R$ 26,19 e outubro deve iniciar com esse valor.
    """
    class DataFixa:
        @classmethod
        def today(cls):
            return datetime(2026, 10, 1)

    monkeypatch.setattr(calculos, "datetime", DataFixa)
    monkeypatch.setattr(calculos, "lerConfiguracoes", lambda: {
        "receitaMensal": 2000.0,
        "percentualReserva": 30.0,
        "limiteCartao": 5000.0,
        "diaFechamento": 3,
        "diaVencimento": 10,
    })
    monkeypatch.setattr(
        calculos,
        "lerPercentualReservaNoMes",
        lambda mes, ano: 30.0,
    )
    monkeypatch.setattr(calculos, "lerMovimentacoes", lambda: [
        {"data": "01/08/2026"},
        {"data": "01/09/2026"},
        {"data": "01/10/2026"},
    ])

    receitas = {
        (8, 2026): 428.91,
        (9, 2026): 3304.22,
        (10, 2026): 2000.00,
    }
    reserva_base = {
        (8, 2026): 0.0,
        (9, 2026): 2000.00,
        (10, 2026): 2000.00,
    }
    faturas = {
        (8, 2026): 0.0,
        (9, 2026): 874.18,
        (10, 2026): 475.49,
    }
    despesas = {
        (8, 2026): 0.0,
        (9, 2026): 1492.98,
        (10, 2026): 0.0,
    }

    monkeypatch.setattr(
        calculos,
        "somarReceitasPorMes",
        lambda mes, ano: receitas.get((mes, ano), 0.0),
    )
    monkeypatch.setattr(
        calculos,
        "somarReceitasParaReservaNoMes",
        lambda mes, ano: reserva_base.get((mes, ano), 0.0),
    )
    monkeypatch.setattr(
        calculos,
        "somarCompromissosPorMes",
        lambda mes, ano: 739.78 if (mes, ano) in {
            (9, 2026), (10, 2026)
        } else 0.0,
    )
    monkeypatch.setattr(calculos, "somarCompromissosMensais", lambda: 739.78)
    monkeypatch.setattr(
        calculos,
        "somarFaturaPorMes",
        lambda mes, ano: faturas.get((mes, ano), 0.0),
    )
    monkeypatch.setattr(
        calculos,
        "somarDespesasAVista",
        lambda mes, ano: despesas.get((mes, ano), 0.0),
    )
    monkeypatch.setattr(
        calculos,
        "lerAbatimentosFaturas",
        lambda: {"09/2026": 300.0},
    )

    assert round(calculos.calcularSaldoFechamentoMes(9, 2026), 2) == 26.19
    assert round(calculos.calcularSaldoInicial(), 2) == 26.19
    assert round(calculos.calcularSaldoDisponivel(), 2) == 210.92


def test_inicio_do_saldo_em_agosto_preserva_faturas_retroativas(
        monkeypatch):
    """
    Março a julho são histórico retroativo do cartão. Eles continuam
    formando as faturas, mas não participam do saldo disponível, cujo
    histórico começa em agosto de 2026.
    """
    configuracoes_reais = calculos.lerConfiguracoes

    def configuracoes_sem_saldo_inicial():
        configuracoes = configuracoes_reais().copy()
        configuracoes.pop("saldoInicial")
        return configuracoes

    monkeypatch.setattr(
        calculos,
        "lerConfiguracoes",
        configuracoes_sem_saldo_inicial,
    )
    monkeypatch.setattr(
        calculos,
        "lerPercentualReservaNoMes",
        lambda mes, ano: 30.0,
    )

    assert calculos.obterInicioControleSaldo() == (2026, 8)

    # Compra de março e compras de julho continuam formando faturas.
    assert round(calculos.somarFaturaPorMes(4, 2026), 2) == 263.69
    assert round(calculos.somarFaturaPorMes(8, 2026), 2) == 472.68

    # Meses retroativos não acumulam compromissos no saldo disponível.
    assert calculos.calcularSaldoFechamentoMes(7, 2026) == 0.0

    assert round(calculos.calcularSaldoFechamentoMes(8, 2026), 2) == 128.87

    class DataAgosto:
        @classmethod
        def today(cls):
            return datetime(2026, 8, 31)

    monkeypatch.setattr(calculos, "datetime", DataAgosto)
    assert calculos.calcularSaldoInicial() == 0.0
    assert round(calculos.calcularSaldoDisponivel(), 2) == 128.87

    class DataSetembro:
        @classmethod
        def today(cls):
            return datetime(2026, 9, 30)

    monkeypatch.setattr(calculos, "datetime", DataSetembro)
    assert round(calculos.calcularSaldoInicial(), 2) == 128.87
    assert round(calculos.calcularSaldoDisponivel(), 2) == 26.15

    class DataOutubro:
        @classmethod
        def today(cls):
            return datetime(2026, 10, 1)

    monkeypatch.setattr(calculos, "datetime", DataOutubro)
    assert round(calculos.calcularSaldoInicial(), 2) == 26.15
