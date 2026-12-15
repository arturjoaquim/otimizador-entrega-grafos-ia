"""Testes para o módulo de agrupamento de pedidos via K-Means."""

from pathlib import Path

from src.agrupamento import agrupar_pedidos_kmeans, avaliar_k_otimo
from src.gerador_grafo import gerar_dados_sinteticos


def test_agrupamento_kmeans_valido(tmp_path: Path) -> None:
    _, _, pedidos_df = gerar_dados_sinteticos(tmp_path, semente=42, num_pedidos=27)
    resultado = agrupar_pedidos_kmeans(pedidos_df, num_entregadores=3, semente=42)

    assert resultado.num_clusters == 3
    assert len(resultado.centroides) == 3
    assert set(resultado.pedidos_agrupados["cluster"].unique()) == {0, 1, 2}
    assert -1.0 <= resultado.indice_silhueta <= 1.0
    assert resultado.indice_silhueta > 0.2


def test_avaliar_k_otimo(tmp_path: Path) -> None:
    _, _, pedidos_df = gerar_dados_sinteticos(tmp_path, semente=42, num_pedidos=27)
    metricas = avaliar_k_otimo(pedidos_df, k_min=1, k_max=7, semente=42)

    assert len(metricas) == 7
    assert metricas[0]["k"] == 1.0
    assert metricas[0]["silhueta"] == 0.0
    inercias = [m["inercia"] for m in metricas]
    # A inércia deve ser monotonicamente decrescente conforme k aumenta
    assert all(inercias[i] >= inercias[i + 1] for i in range(len(inercias) - 1))
