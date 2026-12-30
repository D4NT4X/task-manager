
import runpy

import taskmanager.cli as cli


def test_ponto_de_entrada_do_pacote_chama_menu(monkeypatch):
    chamadas = []

    monkeypatch.setattr(cli, "menu", lambda: chamadas.append(True))

    runpy.run_module("taskmanager.__main__", run_name="__main__")

    assert chamadas == [True]
 