"""Visão tipada do projeto sob teste que o cocotb dá a cada teste."""

from typing import Protocol

from cocotb.handle import LogicObject


class Dut(Protocol):
    """Descreva o projeto sob teste com cada porta como sinal lógico.

    O cocotb entrega um HierarchyObject simples, cujo acesso a atributos
    é tipado como um handle genérico, sem `value`, e que gatilhos como
    RisingEdge não aceitam. Anotar o parâmetro `dut` de um teste com
    este protocolo faz as portas serem lidas, escritas e usadas como
    gatilho do jeito que os sinais que elas são. Uma porta de nome
    fixo é um atributo e a de nome calculado é um índice.
    """

    def __getattr__(self, name: str) -> LogicObject:
        """Retorne a porta chamada `name`.

        Parameters
        ----------
        name : str
            Nome da porta ou do sinal interno.

        Returns
        -------
        LogicObject
            O handle do sinal.
        """
        ...

    def __getitem__(self, name: str) -> LogicObject:
        """Retorne a porta cujo nome é calculado pelo teste.

        Parameters
        ----------
        name : str
            Nome da porta ou do sinal interno.

        Returns
        -------
        LogicObject
            O handle do sinal.
        """
        ...
