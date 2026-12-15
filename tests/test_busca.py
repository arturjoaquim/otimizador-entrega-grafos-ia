"""Testes para os algoritmos de busca manual (A*, BFS, DFS)."""

from pathlib import Path
import networkx as nx
import pytest

from src.busca import (
    buscar_a_estrela,
    buscar_bfs,
    buscar_dfs,
    calcular_heuristica,
)
from src.gerador_grafo import carregar_dados_e_grafo, gerar_dados_sinteticos


def test_a_estrela_otimo_comparado_com_networkx(tmp_path: Path) -> None:
    gerar_dados_sinteticos(tmp_path, semente=42, num_pedidos=27)
    grafo, _, _, _ = carregar_dados_e_grafo(tmp_path)

    pares = [("N00", "N35"), ("N14", "N05"), ("N30", "N04"), ("N14", "N14")]
    for origem, destino in pares:
        res_astar = buscar_a_estrela(grafo, origem, destino, peso="tempo_pico_min")
        custo_ref = nx.shortest_path_length(grafo, origem, destino, weight="tempo_pico_min")

        assert res_astar.encontrado
        assert res_astar.caminho[0] == origem
        assert res_astar.caminho[-1] == destino
        assert res_astar.custo_tempo_min == pytest.approx(custo_ref, rel=1e-4)


def test_heuristica_euclidiana_admissivel(tmp_path: Path) -> None:
    gerar_dados_sinteticos(tmp_path, semente=42, num_pedidos=27)
    grafo, _, _, _ = carregar_dados_e_grafo(tmp_path)

    for destino in ["N35", "N05", "N14"]:
        for no in grafo.nodes():
            h = calcular_heuristica(grafo, no, destino, peso="tempo_pico_min")
            custo_real = nx.shortest_path_length(grafo, no, destino, weight="tempo_pico_min")
            assert h <= custo_real + 1e-6


def test_bfs_e_dfs_encontram_caminhos_validos(tmp_path: Path) -> None:
    gerar_dados_sinteticos(tmp_path, semente=42, num_pedidos=27)
    grafo, _, _, _ = carregar_dados_e_grafo(tmp_path)

    res_bfs = buscar_bfs(grafo, "N00", "N35")
    res_dfs = buscar_dfs(grafo, "N00", "N35")
    res_astar = buscar_a_estrela(grafo, "N00", "N35")

    assert res_bfs.encontrado and res_bfs.caminho[0] == "N00" and res_bfs.caminho[-1] == "N35"
    assert res_dfs.encontrado and res_dfs.caminho[0] == "N00" and res_dfs.caminho[-1] == "N35"
    assert res_astar.custo_tempo_min <= res_bfs.custo_tempo_min + 1e-6
    assert res_astar.custo_tempo_min <= res_dfs.custo_tempo_min + 1e-6
