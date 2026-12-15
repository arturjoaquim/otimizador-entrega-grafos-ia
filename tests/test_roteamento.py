"""Testes para o módulo de otimização de rotas (Vizinho Mais Próximo + 2-opt)."""

from pathlib import Path

from src.agrupamento import agrupar_pedidos_kmeans
from src.gerador_grafo import carregar_dados_e_grafo, gerar_dados_sinteticos, obter_no_loja
from src.roteamento import (
    _custo_sequencia,
    _precomputar_matriz_a_estrela,
    otimizar_rotas_clusters,
    refinar_2opt,
    simular_baseline_manual,
    vizinho_mais_proximo,
)


def test_2opt_nao_piora_solucao(tmp_path: Path) -> None:
    gerar_dados_sinteticos(tmp_path, semente=42, num_pedidos=27)
    grafo, _, _, pedidos_df = carregar_dados_e_grafo(tmp_path)
    no_loja = obter_no_loja(grafo)

    agrup = agrupar_pedidos_kmeans(pedidos_df, num_entregadores=3, semente=42)
    grupo0 = agrup.pedidos_agrupados[agrup.pedidos_agrupados["cluster"] == 0]
    nos_entregas = grupo0["no_id"].tolist()

    matriz = _precomputar_matriz_a_estrela(grafo, [no_loja] + nos_entregas)
    seq_inicial = vizinho_mais_proximo(no_loja, nos_entregas, matriz)
    seq_refinada = refinar_2opt(seq_inicial, matriz)

    tempo_inicial, _ = _custo_sequencia(seq_inicial, matriz)
    tempo_refinado, _ = _custo_sequencia(seq_refinada, matriz)

    assert tempo_refinado <= tempo_inicial + 1e-6
    assert seq_refinada[0] == no_loja and seq_refinada[-1] == no_loja
    assert sorted(seq_refinada[1:-1]) == sorted(nos_entregas)


def test_otimizacao_supera_baseline_manual(tmp_path: Path) -> None:
    gerar_dados_sinteticos(tmp_path, semente=42, num_pedidos=27)
    grafo, _, _, pedidos_df = carregar_dados_e_grafo(tmp_path)
    no_loja = obter_no_loja(grafo)

    agrup = agrupar_pedidos_kmeans(pedidos_df, num_entregadores=3, semente=42)
    rotas_otimizadas = otimizar_rotas_clusters(grafo, no_loja, agrup.pedidos_agrupados)
    rotas_manuais = simular_baseline_manual(grafo, no_loja, pedidos_df, num_entregadores=3)

    dist_otim = sum(r.distancia_total_km for r in rotas_otimizadas)
    dist_manual = sum(r.distancia_total_km for r in rotas_manuais)
    tempo_otim = sum(r.tempo_total_min for r in rotas_otimizadas)
    tempo_manual = sum(r.tempo_total_min for r in rotas_manuais)

    assert dist_otim < dist_manual
    assert tempo_otim < tempo_manual
    assert sum(r.num_pedidos for r in rotas_otimizadas) == len(pedidos_df)
