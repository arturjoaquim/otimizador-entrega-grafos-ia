"""Ponto de entrada principal para executar o pipeline completo do Rota Inteligente."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import networkx as nx
import numpy as np
import pandas as pd

from src.agrupamento import ResultadoAgrupamento, agrupar_pedidos_kmeans, avaliar_k_otimo
from src.busca import ResultadoBusca, buscar_a_estrela, buscar_bfs, buscar_dfs
from src.gerador_grafo import (
    DIRETORIO_DADOS_PADRAO,
    DIRETORIO_RAIZ,
    carregar_dados_e_grafo,
    gerar_dados_sinteticos,
    obter_no_loja,
)
from src.roteamento import RotaEntregador, otimizar_rotas_clusters, simular_baseline_manual
from src.visualizacao import (
    plotar_comparativo_rotas,
    plotar_eficiencia_algoritmica,
    plotar_eficiencia_operacional,
    plotar_grafo_cidade,
    plotar_metodo_cotovelo,
    plotar_setorizacao_kmeans,
    plotar_silhueta_por_k,
)


def executar_pipeline(
    num_entregadores: int = 3,
    regerar_dados: bool = True,
    semente: int = 42,
) -> dict:
    """Executa geração de dados, clustering, buscas, roteamento e visualizações."""
    diretorio_docs = DIRETORIO_RAIZ / "docs"
    diretorio_docs.mkdir(parents=True, exist_ok=True)

    if regerar_dados:
        gerar_dados_sinteticos(DIRETORIO_DADOS_PADRAO, semente=semente, num_pedidos=27)

    grafo: nx.DiGraph
    nos_df: pd.DataFrame
    arestas_df: pd.DataFrame
    pedidos_df: pd.DataFrame
    grafo, nos_df, arestas_df, pedidos_df = carregar_dados_e_grafo(DIRETORIO_DADOS_PADRAO)
    no_loja: str = obter_no_loja(grafo)

    print("=== ROTA INTELIGENTE — SABOR EXPRESS ===")
    print(f"Grafo carregado: {len(nos_df)} nós, {len(arestas_df)} arestas dirigidas, {len(pedidos_df)} pedidos.")
    print(f"Loja matriz: {no_loja} ({grafo.nodes[no_loja]['nome']})\n")

    # Camada 1: Clustering (K-Means + Avaliação de k)
    avaliacao_k: List[Dict[str, float]] = avaliar_k_otimo(
        pedidos_df, k_min=1, k_max=7, semente=semente
    )
    resultado_cluster: ResultadoAgrupamento = agrupar_pedidos_kmeans(
        pedidos_df, num_entregadores=num_entregadores, semente=semente
    )
    print(
        f"[Camada 1 - K-Means] k={num_entregadores} | "
        f"Inércia={resultado_cluster.inercia:.2f} | "
        f"Índice de Silhueta={resultado_cluster.indice_silhueta:.3f}"
    )

    # Benchmark de Busca Ponto-a-Ponto: BFS vs DFS vs A* entre dois extremos (N00 -> N35)
    origem_bench, destino_bench = "N00", "N35"
    res_bfs: ResultadoBusca = buscar_bfs(grafo, origem_bench, destino_bench)
    res_dfs: ResultadoBusca = buscar_dfs(grafo, origem_bench, destino_bench)
    res_astar: ResultadoBusca = buscar_a_estrela(
        grafo, origem_bench, destino_bench, peso="tempo_pico_min"
    )
    resultados_busca: List[ResultadoBusca] = [res_bfs, res_dfs, res_astar]

    print(f"\n[Benchmark Busca {origem_bench} -> {destino_bench}]")
    for r in resultados_busca:
        print(
            f"  {r.algoritmo:<4} | Nós expandidos: {r.nos_expandidos:>2} | "
            f"Tempo exec: {r.tempo_execucao_ms:>6.3f} ms | "
            f"Custo rota: {r.custo_tempo_min:>5.2f} min ({r.distancia_km:.2f} km)"
        )

    # Camada 2: Roteamento Otimizado vs. Baseline Manual
    rotas_manuais: List[RotaEntregador] = simular_baseline_manual(
        grafo, no_loja, pedidos_df, num_entregadores=num_entregadores, semente=semente
    )
    rotas_otimizadas: List[RotaEntregador] = otimizar_rotas_clusters(
        grafo, no_loja, resultado_cluster.pedidos_agrupados
    )

    dist_manual = round(sum(r.distancia_total_km for r in rotas_manuais), 2)
    tempo_total_manual = round(sum(r.tempo_total_min for r in rotas_manuais), 2)
    tempo_medio_manual = round(float(np.mean([r.tempo_total_min for r in rotas_manuais])), 2)

    dist_otim = round(sum(r.distancia_total_km for r in rotas_otimizadas), 2)
    tempo_total_otim = round(sum(r.tempo_total_min for r in rotas_otimizadas), 2)
    tempo_medio_otim = round(float(np.mean([r.tempo_total_min for r in rotas_otimizadas])), 2)

    reducao_dist_pct = round(((dist_manual - dist_otim) / dist_manual) * 100.0, 2)
    reducao_tempo_pct = round(((tempo_total_manual - tempo_total_otim) / tempo_total_manual) * 100.0, 2)

    print("\n[Camada 2 - Eficiência Operacional]")
    print(f"  Manual (Atual): {dist_manual:.2f} km totais | {tempo_total_manual:.2f} min totais ({tempo_medio_manual:.2f} min/entregador)")
    print(f"  Otimizado (IA): {dist_otim:.2f} km totais | {tempo_total_otim:.2f} min totais ({tempo_medio_otim:.2f} min/entregador)")
    print(f"  Economia: -{reducao_dist_pct:.1f}% em distância | -{reducao_tempo_pct:.1f}% em tempo total")

    # Geração das visualizações em /docs
    plotar_grafo_cidade(grafo, diretorio_docs / "00_grafo_cidade.png")
    plotar_setorizacao_kmeans(
        resultado_cluster, grafo, no_loja, diretorio_docs / "01_setorizacao_kmeans.png"
    )
    plotar_comparativo_rotas(
        grafo, rotas_manuais, rotas_otimizadas, diretorio_docs / "02_comparativo_rotas.png"
    )
    plotar_eficiencia_operacional(
        rotas_manuais, rotas_otimizadas, diretorio_docs / "03_eficiencia_operacional.png"
    )
    plotar_eficiencia_algoritmica(
        resultados_busca,
        origem_bench,
        destino_bench,
        diretorio_docs / "04_eficiencia_algoritmica.png",
    )
    plotar_metodo_cotovelo(
        avaliacao_k,
        num_entregadores,
        len(pedidos_df),
        diretorio_docs / "05_metodo_cotovelo_kmeans.png",
    )
    plotar_silhueta_por_k(
        avaliacao_k,
        num_entregadores,
        len(pedidos_df),
        diretorio_docs / "06_silhueta_kmeans.png",
    )

    resumo = {
        "grafo": {"nos": len(nos_df), "arestas": len(arestas_df), "pedidos": len(pedidos_df)},
        "clustering": {
            "k": num_entregadores,
            "inercia": round(resultado_cluster.inercia, 3),
            "silhueta": round(resultado_cluster.indice_silhueta, 4),
            "avaliacao_k": avaliacao_k,
        },
        "benchmark_busca": [
            {
                "algoritmo": r.algoritmo,
                "nos_expandidos": r.nos_expandidos,
                "tempo_execucao_ms": round(r.tempo_execucao_ms, 4),
                "custo_tempo_min": round(r.custo_tempo_min, 2),
                "distancia_km": round(r.distancia_km, 2),
            }
            for r in resultados_busca
        ],
        "operacional": {
            "manual": {
                "distancia_total_km": dist_manual,
                "tempo_total_min": tempo_total_manual,
                "tempo_medio_min": tempo_medio_manual,
                "rotas": [
                    {
                        "entregador": r.entregador,
                        "pedidos": r.num_pedidos,
                        "distancia_km": r.distancia_total_km,
                        "tempo_min": r.tempo_total_min,
                    }
                    for r in rotas_manuais
                ],
            },
            "otimizado": {
                "distancia_total_km": dist_otim,
                "tempo_total_min": tempo_total_otim,
                "tempo_medio_min": tempo_medio_otim,
                "rotas": [
                    {
                        "entregador": r.entregador,
                        "pedidos": r.num_pedidos,
                        "distancia_km": r.distancia_total_km,
                        "tempo_min": r.tempo_total_min,
                    }
                    for r in rotas_otimizadas
                ],
            },
            "reducao_distancia_pct": reducao_dist_pct,
            "reducao_tempo_pct": reducao_tempo_pct,
        },
    }

    with open(diretorio_docs / "metricas_resultados.json", "w", encoding="utf-8") as f:
        json.dump(resumo, f, indent=2, ensure_ascii=False)

    print(f"\nGráficos e métricas salvos em: {diretorio_docs}")
    return resumo


if __name__ == "__main__":
    executar_pipeline()
