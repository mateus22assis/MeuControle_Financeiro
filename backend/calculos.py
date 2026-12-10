from calendar import monthrange
from datetime import datetime

from backend.excel_manager import (
    lerConfiguracoes,
    lerPercentualReservaNoMes,
    lerCompromissosMensais,
    lerMovimentacoes,
    converterData,
    determinarMesFatura,
    lerAbatimentosFaturas,
    normalizarMesAno
)
from backend.utils import formatarReal, normalizarTexto
from gui import compromissos


# Data a partir da qual as movimentações passam a compor o saldo disponível.
# Compras de cartão anteriores a este marco continuam compondo suas faturas.
INICIO_CONTROLE_SALDO = (2026, 8)


# ==========================
# SOMATÓRIOS
# ==========================

def somarReceitasPorMes(mes, ano):
    """
    Soma todas as movimentações classificadas como receita
    que pertencem ao mês e ano informados.
    """
    movimentacoes = lerMovimentacoes()
    total = 0

    for mov in movimentacoes:
        natureza = str(mov["natureza"]).strip().lower()
        if natureza == "receita" and mov["data"] is not None:
            data_mov = converterData(mov["data"])
            if data_mov.month == mes and data_mov.year == ano:
                valor = mov["valor"]
                if valor is not None:
                    total += valor
    return total

def somarReceitasParaReservaNoMes(mes, ano):
    """
    Soma somente as receitas consideradas renda nova
    no mês informado para o cálculo do valor a guardar.
    """
    movimentacoes = lerMovimentacoes()
    total = 0

    for mov in movimentacoes:
        natureza = normalizarTexto(mov["natureza"])
        categoria = normalizarTexto(mov["categoria"]).lower()

        if natureza == "receita" and categoria in ["salario", "renda extra"] and mov["data"] is not None:
            data_mov = converterData(mov["data"])
            if data_mov.month == mes and data_mov.year == ano:
                valor = mov["valor"]
                if valor is not None:
                    total += valor
    return total

def somarDespesasAVista(mes, ano):
    """
    Soma despesas (meio != credito) de um mês específico.
    """
    movimentacoes = lerMovimentacoes()
    total = 0

    for mov in movimentacoes:
        natureza = str(mov["natureza"]).strip().lower()
        meio = str(mov["meio"]).strip().lower()
        
        if natureza == "despesa" and meio != "credito" and mov["data"] is not None:
            data_mov = converterData(mov["data"])
            if data_mov.month == mes and data_mov.year == ano:
                valor = mov["valor"]
                if valor is not None:
                    total += float(valor)
    return total

def somarFaturaPorMes(mes, ano):
    """
    Soma as despesas de cartão cuja fatura de destino é o mês/ano informado.
    """
    movimentacoes = lerMovimentacoes()
    configuracoes = lerConfiguracoes()
    diaFechamento = configuracoes["diaFechamento"]
    total = 0

    for mov in movimentacoes:
        natureza = str(mov["natureza"]).strip().lower()
        meio = str(mov["meio"]).strip().lower()

        if natureza == "despesa" and meio == "credito" and mov["data"] is not None:
            m_fat, a_fat = determinarMesFatura(mov["data"], diaFechamento)
            if m_fat == mes and a_fat == ano:
                valor = mov["valor"]
                if valor is not None:
                    total += float(valor)
    return total

def somarCompromissosMensais(mes=None, ano=None):

    """
    Soma os valores dos compromissos mensais cadastrados.

    Ignora compromissos sem valor informado.

    Retorna o total dos gastos fixos mensais.
    """

    if mes is None or ano is None:
        hoje = datetime.today()
        mes, ano = hoje.month, hoje.year

    compromissos = lerCompromissosMensais()

    total = 0

    for compromisso in compromissos:

        total += _valorCompromissoNoMes(compromisso, mes, ano)

    return total

def somarCompromissosPorMes(mes, ano):
    compromissos = lerCompromissosMensais()
    return sum(
        _valorCompromissoNoMes(compromisso, mes, ano)
        for compromisso in compromissos
    )


def _valorCompromissoNoMes(compromisso, mes, ano):
    periodo = (int(ano), int(mes))
    inicio = normalizarMesAno(compromisso.get("inicioVigencia")) or "08/2026"
    mes_inicio, ano_inicio = map(int, inicio.split("/"))
    if periodo < (ano_inicio, mes_inicio):
        return 0.0

    valor_atual = float(compromisso["valor"] or 0)
    valor_anterior = compromisso["valorAnterior"]
    ultima_alteracao = normalizarMesAno(compromisso["ultimaAlteracao"])
    if ultima_alteracao is None or valor_anterior is None:
        return valor_atual

    mes_alteracao, ano_alteracao = map(int, ultima_alteracao.split("/"))
    if periodo < (ano_alteracao, mes_alteracao):
        return float(valor_anterior)
    return valor_atual


def somarReceitas():
    """
    Soma todas as movimentações classificadas como receita.

    Movimentações sem valor não entram no cálculo.

    Retorna o total de receitas registradas.
    """

    movimentacoes = lerMovimentacoes()

    total = 0

    for mov in movimentacoes:

        natureza = str(mov["natureza"]).strip().lower()

        if natureza == "receita":

            valor = mov["valor"]

            if valor is not None:
                total += valor

    return total

def somarReceitasParaReserva():
    """
    Soma somente as receitas consideradas renda nova
    para o cálculo do valor a guardar.

    Não considera devoluções de empréstimos ou resgates
    de investimentos como base para a reserva.

    Retorna o total de receitas que entram no cálculo da reserva.
    """

    movimentacoes = lerMovimentacoes()

    total = 0

    for mov in movimentacoes:

      natureza = normalizarTexto(mov["natureza"])
      categoria = normalizarTexto(mov["categoria"])

      if(
          natureza == "receita" and categoria in[
              "salario", "renda extra"
          ]
      ):

            valor = mov["valor"]

            if valor is not None:
                total += valor

    return total


def somarDespesas():
    """
    Soma as despesas que pertencem ao mês atual.

    Considera somente movimentações classificadas como despesa
    cuja data pertence ao mês e ano atuais.

    Movimentações sem valor ou sem data não entram no cálculo.

    Retorna o total das despesas do mês atual.
    """

    movimentacoes = lerMovimentacoes()

    hoje = datetime.today()

    total = 0

    for mov in movimentacoes:

        natureza = str(mov["natureza"]).strip().lower()

        if (
            natureza == "despesa"
            and mov["data"] is not None
        ):

            dataMovimentacao = converterData(mov["data"])

            if (
                dataMovimentacao.month == hoje.month
                and dataMovimentacao.year == hoje.year
            ):

                valor = mov["valor"]

                if valor is not None:
                    total += float(valor)

    return total


# ==========================
# CARTÃO DE CRÉDITO
# ==========================

def calcularProximaFatura():
    """
    Calcula o total da próxima fatura do cartão.
    """
    hoje = datetime.today()
    configuracoes = lerConfiguracoes()
    diaFechamento = configuracoes["diaFechamento"]

    # Se hoje é 15/03 e fechamento é 03, a próxima fatura é Abril.
    # Se hoje é 01/03 e fechamento é 03, a próxima fatura é Março.
    mes_fat, ano_fat = determinarMesFatura(hoje, diaFechamento)

    valor_fatura = somarFaturaPorMes(mes_fat, ano_fat)

    abatimentos = lerAbatimentosFaturas()

    chave_fatura = f"{mes_fat:02d}/{ano_fat}"

    valor_abatido = abatimentos.get(chave_fatura, 0.0)

    return max(0, valor_fatura - valor_abatido)
 

def calcularCapacidadeComprometimento():
    """
    Calcula quanto ainda se pode gastar no cartão para a próxima fatura.
    Fórmula: Renda Prevista - Reserva - Compromissos - Fatura já comprometida.
    """
    configuracoes = lerConfiguracoes()
    renda = configuracoes["receitaMensal"]
    perc_reserva = configuracoes["percentualReserva"]
    
    reserva = renda * (perc_reserva / 100)
    
    # Próxima fatura
    hoje = datetime.today()
    mes_prox, ano_prox = determinarMesFatura(hoje, configuracoes["diaFechamento"])
    gastos_fixos = somarCompromissosPorMes(mes_prox, ano_prox)
    fatura_prox = somarFaturaPorMes(mes_prox, ano_prox)

    abatimentos = lerAbatimentosFaturas()

    nome_fatura = f"{mes_prox:02d}/{ano_prox}"

    valora_abatido = abatimentos.get(nome_fatura, 0.0)

    fatura_em_aberto = (fatura_prox- float(valora_abatido))
    
    capacidade = (renda - reserva - gastos_fixos - fatura_em_aberto)
    return capacidade

def calcularLimiteDisponivel():
    """
    Calcula o limite disponível do cartão de crédito.
    Desconta apenas faturas aberta e futuras.
    """
    configuracoes = lerConfiguracoes()
    limite_total = configuracoes["limiteCartao"]
    diaFechamento = configuracoes["diaFechamento"]
    
    hoje = datetime.today()
    # Fatura aberta (a que ainda recebe compras)
    m_aberta, a_aberta = determinarMesFatura(hoje, diaFechamento)
    
    movimentacoes = lerMovimentacoes()
    abatimentos = lerAbatimentosFaturas()

    comprometido =0
    
    for mov in movimentacoes:
        natureza = str(mov["natureza"]).strip().lower()
        meio = str(mov["meio"]).strip().lower()
        
        if (natureza == "despesa" and meio == "credito" and mov["data"] is not None):
            m_fat, a_fat = determinarMesFatura(mov["data"], diaFechamento)
            # Se a fatura de destino é a aberta ou qualquer futura
            if (a_fat > a_aberta) or (a_fat == a_aberta and m_fat >= m_aberta):
                valor = mov["valor"]
                if valor is not None:
                    comprometido += float(valor)

    abatimento_total = 0

    for fatura, valor_abatido in abatimentos.items():

        mes, ano = map(
            int,
            fatura.split("/")
        )

        if(
            (ano > a_aberta)
            or
            (ano == a_aberta and mes >= m_aberta)
        ):

            abatimento_total += float(valor_abatido)

    comprometido -= abatimento_total

                    
    return limite_total - comprometido


# ==========================
# RESUMO DE FATURAS
# ==========================

def gerarResumoFaturas():
    """
    Gera o resumo das faturas de cartão por mês de referência.

    Compras realizadas no dia do fechamento ou depois
    pertencem à fatura do mês seguinte.

    Retorna uma lista com valores, vencimentos e status das faturas.
    """

    movimentacoes = lerMovimentacoes()

    configuracoes = lerConfiguracoes()

    abatimentos = lerAbatimentosFaturas()

    diaFechamento = configuracoes["diaFechamento"]
    diaVencimento = configuracoes["diaVencimento"]

    hoje = datetime.today()

    # Determina qual é a fatura atualmente aberta.
    mesFaturaAtual, anoFaturaAtual = determinarMesFatura(
        hoje,
        diaFechamento
    )

    faturas = {}

    for movimentacao in movimentacoes:

        natureza = str(
            movimentacao["natureza"]
        ).strip().lower()

        meio = str(
            movimentacao["meio"]
        ).strip().lower()

        if (
            natureza != "despesa"
            or meio != "credito"
            or movimentacao["data"] is None
            or movimentacao["valor"] is None
        ):
            continue

        mesFatura, anoFatura = determinarMesFatura(
            movimentacao["data"],
            diaFechamento
        )

        if mesFatura is None:
            continue

        chaveFatura = (anoFatura, mesFatura)

        if chaveFatura not in faturas:
            faturas[chaveFatura] = 0.0

        faturas[chaveFatura] += float(
            movimentacao["valor"]
        )

    resumoFaturas = []

    for (anoFatura, mesFatura), valor in sorted(
        faturas.items()
    ):

        ultimoDiaMes = monthrange(
            anoFatura,
            mesFatura
        )[1]

        diaVencimentoFatura = min(
            diaVencimento,
            ultimoDiaMes
        )

        if (anoFatura, mesFatura) < (
            anoFaturaAtual,
            mesFaturaAtual
        ):
            status = "Fechada"

        elif (anoFatura, mesFatura) == (
            anoFaturaAtual,
            mesFaturaAtual
        ):
            status = "Aberta"

        else:
            status = "Prevista"

        resumoFaturas.append({

            "fatura":
                f"{mesFatura:02d}/{anoFatura}",

            "vencimento":
                (
                    f"{diaVencimentoFatura:02d}/"
                    f"{mesFatura:02d}/"
                    f"{anoFatura}"
                ),

            "valor":
                round(max(0, valor - abatimentos.get(f"{mesFatura:02d}/{anoFatura}",0.0)), 2),

            "status":
                status
        })

    return resumoFaturas



# ==========================
# RESERVA
# ==========================

def calcularValorGuardar():
    """
    Calcula o valor mensal reservado para economia baseado nas receitas do mês atual.
    """
    hoje = datetime.today()
    receitaParaReserva = somarReceitasParaReservaNoMes(hoje.month, hoje.year)
    percentualReserva = lerPercentualReservaNoMes(hoje.month, hoje.year)

    return receitaParaReserva * (percentualReserva / 100)





# ==========================
# SALDO
# ==========================

def calcularSaldoInicial():
    """Retorna o fechamento do mês anterior como abertura do mês atual."""
    hoje = datetime.today()

    if hoje.month == 1:
        mes_anterior = 12
        ano_anterior = hoje.year - 1
    else:
        mes_anterior = hoje.month - 1
        ano_anterior = hoje.year

    return calcularSaldoFechamentoMes(mes_anterior, ano_anterior)


def obterInicioControleSaldo():
    """Retorna o primeiro período do histórico de saldo disponível."""
    return INICIO_CONTROLE_SALDO


def avancarPeriodo(mes, ano):
    if mes == 12:
        return 1, ano + 1

    return mes + 1, ano


def calcularSaldoFechamentoMes(mes, ano):
    """
    Calcula o saldo no encerramento de um mês a partir do início do
    controle de saldo. O fechamento de cada período é carregado
    automaticamente para o período seguinte.
    """
    primeiro_periodo = obterInicioControleSaldo()

    if (ano, mes) < primeiro_periodo:
        return 0.0

    configuracoes = lerConfiguracoes()
    abatimentos = lerAbatimentosFaturas()
    saldo = 0.0
    ano_atual, mes_atual = primeiro_periodo

    while (ano_atual, mes_atual) <= (ano, mes):
        receitas = somarReceitasPorMes(mes_atual, ano_atual)
        reserva = (
            somarReceitasParaReservaNoMes(mes_atual, ano_atual)
            * (lerPercentualReservaNoMes(mes_atual, ano_atual) / 100)
        )
        compromissos = somarCompromissosPorMes(mes_atual, ano_atual)

        chave_fatura_mes = f"{mes_atual:02d}/{ano_atual}"
        fatura = (
            somarFaturaPorMes(mes_atual, ano_atual)
            - abatimentos.get(chave_fatura_mes, 0.0)
        )
        despesas = somarDespesasAVista(mes_atual, ano_atual)

        ultimo_dia = monthrange(ano_atual, mes_atual)[1]
        data_fechamento = converterData(
            f"{ultimo_dia:02d}/{mes_atual:02d}/{ano_atual}"
        )
        mes_proxima_fatura, ano_proxima_fatura = determinarMesFatura(
            data_fechamento,
            configuracoes["diaFechamento"]
        )
        chave_fatura_proxima = (
            f"{mes_proxima_fatura:02d}/{ano_proxima_fatura}"
        )
        abatimento_proxima_fatura = abatimentos.get(
            chave_fatura_proxima,
            0.0
        )

        saldo += (
            receitas
            - reserva
            - compromissos
            - fatura
            - despesas
            - abatimento_proxima_fatura
        )

        mes_atual, ano_atual = avancarPeriodo(mes_atual, ano_atual)

    return saldo


def calcularSaldoDisponivel():

    """
    Calcula o saldo disponível no mês atual.

    Considera:
    - saldo inicial;
    - receitas do mês;
    - valor a guardar;
    - compromissos mensais;
    - fatura que vence no mês;
    - despesas à vista;
    - abatimentos realizados na próxima fatura.
    """

    hoje = datetime.today()
    configuracoes = lerConfiguracoes()

    saldo_inicial = calcularSaldoInicial()

    receitas_mes = somarReceitasPorMes(
        hoje.month,
        hoje.year
    )

    reserva_mes = calcularValorGuardar()

    gastos_fixos = somarCompromissosPorMes(
        hoje.month,
        hoje.year
    )

    # Fatura que vence no mês atual
    fatura_mes = somarFaturaPorMes(
        hoje.month,
        hoje.year
    )

    # Abatimento já realizado na fatura do mês atual
    abatimentos = lerAbatimentosFaturas()

    chave_fatura_mes = f"{hoje.month:02d}/{hoje.year}"

    valor_abatido_fatura_mes = abatimentos.get(
        chave_fatura_mes,
        0.0
    )

    fatura_mes -= valor_abatido_fatura_mes

    # Despesas à vista do mês atual (PIX, Débito, etc.)
    despesas_vista = somarDespesasAVista(
        hoje.month,
        hoje.year
    )

    # Abatimento realizado na próxima fatura
    mes_proxima_fatura, ano_proxima_fatura = determinarMesFatura(
        hoje,
        configuracoes["diaFechamento"]
    )

    chave_fatura_proxima = (
        f"{mes_proxima_fatura:02d}/{ano_proxima_fatura}"
    )

    valor_abatido_proxima_fatura = abatimentos.get(
        chave_fatura_proxima,
        0.0
    )

    return (
        saldo_inicial
        + receitas_mes
        - reserva_mes
        - gastos_fixos
        - fatura_mes
        - despesas_vista
        - valor_abatido_proxima_fatura
    )


# ==========================
# RESUMO
# ==========================

def mostrarResumo():
    """
    Reúne os principais indicadores financeiros.
    """
    hoje = datetime.today()
    configuracoes = lerConfiguracoes()
    receitas_mes = somarReceitasPorMes(hoje.month, hoje.year)
    receita_para_reserva = somarReceitasParaReservaNoMes(
        hoje.month,
        hoje.year
    )
    saidas_reais = somarDespesasAVista(hoje.month, hoje.year)
    
    return {
        "receitaTotal": receitas_mes,
        "receitaParaReserva": receita_para_reserva,
        "entradasMes": receitas_mes,
        "saidasReaisMes": saidas_reais,
        "gastosFixos": somarCompromissosMensais(),
        "valorGuardar": calcularValorGuardar(),
        "saldoDisponivel": calcularSaldoDisponivel(),
        "faturaProximoMes": calcularProximaFatura(),
        "capacidadeComprometimento": calcularCapacidadeComprometimento(),
        "limiteTotal": configuracoes["limiteCartao"],
        "limiteDisponivel": calcularLimiteDisponivel()
    }
