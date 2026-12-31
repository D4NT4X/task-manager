import runpy
import sys

import pytest

import taskmanager.cli as cli


def test_ponto_de_entrada_do_pacote_chama_menu(monkeypatch):
    chamadas = []

    monkeypatch.setattr(cli, "menu", lambda: chamadas.append(True))
    monkeypatch.setattr(sys, "argv", ["taskmanager"])

    with pytest.raises(SystemExit) as saida:
        runpy.run_module("taskmanager.__main__", run_name="__main__")

    assert saida.value.code == 0
    assert chamadas == [True]


def test_ponto_de_entrada_gerar_token(monkeypatch):
    chamadas = []

    monkeypatch.setattr(cli, "gerar_token", lambda: chamadas.append(True))
    monkeypatch.setattr(sys, "argv", ["taskmanager", "gerar-token"])

    with pytest.raises(SystemExit) as saida:
        runpy.run_module("taskmanager.__main__", run_name="__main__")

    assert saida.value.code == 0
    assert chamadas == [True]
