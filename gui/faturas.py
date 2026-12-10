import customtkinter as ctk

from backend.calculos import gerarResumoFaturas
from backend.excel_manager import lerAbatimentosFaturas
from backend.utils import formatarReal
from gui.tema import (
    CARD,
    BORDA,
    FUNDO_PRINCIPAL,
    TEXTO_PRINCIPAL,
    TEXTO_SECUNDARIO,
)


def prepararFaturasParaExibicao(resumo_faturas, abatimentos):
    """Combina o resumo calculado com os abatimentos registrados na planilha."""
    faturas = []

    for fatura in resumo_faturas:
        referencia = fatura["fatura"]
        mes, ano = map(int, referencia.split("/"))
        restante = float(fatura["valor"] or 0)
        abatido = float(abatimentos.get(referencia, 0) or 0)
        faturas.append({
            "referencia": referencia,
            "vencimento": fatura["vencimento"],
            "total": restante + abatido,
            "abatido": abatido,
            "restante": restante,
            "status": fatura["status"],
            "periodo": (ano, mes),
        })

    return sorted(faturas, key=lambda item: item["periodo"])


class Faturas(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=FUNDO_PRINCIPAL)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.titulo = ctk.CTkLabel(
            self,
            text="Faturas",
            font=("Arial", 24, "bold"),
            text_color=TEXTO_PRINCIPAL,
        )
        self.titulo.grid(row=0, column=0, padx=20, pady=20, sticky="w")

        self.frame_lista = ctk.CTkScrollableFrame(
            self,
            fg_color=CARD,
            corner_radius=12,
            border_width=1,
            border_color=BORDA,
        )
        self.frame_lista.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=20,
            pady=(0, 20),
        )

        pesos_colunas = (1.0, 1.2, 1.2, 1.1, 1.2, 0.9)
        for coluna, peso in enumerate(pesos_colunas):
            self.frame_lista.grid_columnconfigure(coluna, weight=int(peso * 10))

        self.mostrar_faturas()

    def mostrar_faturas(self):
        resumo = gerarResumoFaturas()
        abatimentos = lerAbatimentosFaturas()
        faturas = prepararFaturasParaExibicao(resumo, abatimentos)

        cabecalhos = (
            "Referência",
            "Vencimento",
            "Valor total",
            "Abatido/pago",
            "Saldo restante",
            "Status",
        )
        for coluna, texto in enumerate(cabecalhos):
            ctk.CTkLabel(
                self.frame_lista,
                text=texto,
                font=("Arial", 13, "bold"),
                text_color=TEXTO_SECUNDARIO,
                anchor="w",
            ).grid(
                row=0,
                column=coluna,
                padx=12,
                pady=(12, 8),
                sticky="ew",
            )

        if not faturas:
            ctk.CTkLabel(
                self.frame_lista,
                text="Nenhuma fatura encontrada.",
                text_color=TEXTO_SECUNDARIO,
            ).grid(
                row=1,
                column=0,
                columnspan=len(cabecalhos),
                padx=12,
                pady=20,
                sticky="w",
            )
            return

        for indice, fatura in enumerate(faturas, start=1):
            valores = (
                fatura["referencia"],
                fatura["vencimento"],
                formatarReal(fatura["total"]),
                formatarReal(fatura["abatido"]),
                formatarReal(fatura["restante"]),
                fatura["status"],
            )
            for coluna, valor in enumerate(valores):
                ctk.CTkLabel(
                    self.frame_lista,
                    text=valor,
                    text_color=TEXTO_PRINCIPAL,
                    anchor="w",
                ).grid(
                    row=indice,
                    column=coluna,
                    padx=12,
                    pady=8,
                    sticky="ew",
                )
