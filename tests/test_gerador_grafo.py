"""Testes para geração e carregamento do grafo urbano sintético."""

from pathlib import Path
import networkx as nx

from src.gerador_grafo import carregar_dados_e_grafo, gerar_dados_sinteticos, obter_no_loja


def test_geracao_dados_sinteticos(tmp_path: Path) -> None:
    nos_df, arestas_df, pedidos_df = gerar_dados_sinteticos(
        diretorio_dados=tmp_path, semente=42, num_pedidos=27
    )

    assert len(nos_df) == 36
    assert len(pedidos_df) == 27
    assert (tmp_path / "nos.csv").exists()
    assert (tmp_path / "arestas.csv").exists()
    assert (tmp_path / "pedidos.csv").exists()

    # Garante que os pesos no horário de pico são maiores ou iguais ao horário normal
    assert (arestas_df["tempo_pico_min"] >= arestas_df["tempo_normal_min"]).all()
    assert (arestas_df["distancia_km"] > 0).all()

    grafo, _, _, _ = carregar_dados_e_grafo(tmp_path)
    assert nx.is_strongly_connected(grafo)
    no_loja = obter_no_loja(grafo)
    assert no_loja not in set(pedidos_df["no_id"])
