"""Módulo de otimização de rotas com múltiplas paradas (Vizinho Mais Próximo + 2-opt)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import networkx as nx
import numpy as np
import pandas as pd

from src.busca import ResultadoBusca, buscar_a_estrela


@dataclass
class RotaEntregador:
    """Representa a rota completa de um entregador (saindo e retornando à loja)."""

    entregador: str
    sequencia_paradas: List[str]
    caminho_completo_nos: List[str]
    tempo_total_min: float
    distancia_total_km: float
    num_pedidos: int


def _precomputar_matriz_a_estrela(
    grafo: nx.DiGraph,
    nos_interesse: List[str],
    peso: str = "tempo_pico_min",
) -> Dict[Tuple[str, str], ResultadoBusca]:
    """Pré-computa os caminhos ótimos via A* entre todos os pares de nós da rota."""
    matriz: Dict[Tuple[str, str], ResultadoBusca] = {}
    nos_unicos = list(dict.fromkeys(nos_interesse))
    for origem in nos_unicos:
        for destino in nos_unicos:
            if origem == destino:
                continue
            matriz[(origem, destino)] = buscar_a_estrela(grafo, origem, destino, peso=peso)
    return matriz


def _custo_sequencia(
    sequencia: List[str],
    matriz: Dict[Tuple[str, str], ResultadoBusca],
) -> Tuple[float, float]:
    """Calcula tempo total (min) e distância total (km) de uma sequência fechada."""
    tempo_total = 0.0
    distancia_total = 0.0
    for u, v in zip(sequencia[:-1], sequencia[1:]):
        if u == v:
            continue
        res = matriz[(u, v)]
        tempo_total += res.custo_tempo_min
        distancia_total += res.distancia_km
    return tempo_total, distancia_total


def _construir_caminho_completo(
    sequencia: List[str],
    matriz: Dict[Tuple[str, str], ResultadoBusca],
) -> List[str]:
    """Concatena os caminhos reais do A* no grafo para toda a sequência de paradas."""
    caminho_completo: List[str] = [sequencia[0]]
    for u, v in zip(sequencia[:-1], sequencia[1:]):
        if u == v:
            continue
        subcaminho = matriz[(u, v)].caminho
        caminho_completo.extend(subcaminho[1:])
    return caminho_completo


def vizinho_mais_proximo(
    no_loja: str,
    nos_entregas: List[str],
    matriz: Dict[Tuple[str, str], ResultadoBusca],
) -> List[str]:
    """Heurística construtiva do Vizinho Mais Próximo iniciando e terminando na loja."""
    nao_visitados = list(nos_entregas)
    sequencia = [no_loja]
    atual = no_loja

    while nao_visitados:
        proximo = min(
            nao_visitados,
            key=lambda candidato: matriz[(atual, candidato)].custo_tempo_min
            if candidato != atual
            else 0.0,
        )
        sequencia.append(proximo)
        nao_visitados.remove(proximo)
        atual = proximo

    sequencia.append(no_loja)
    return sequencia


def refinar_2opt(
    sequencia_inicial: List[str],
    matriz: Dict[Tuple[str, str], ResultadoBusca],
    max_iteracoes: int = 500,
) -> List[str]:
    """Aplica busca local Hill Climbing (movimentos 2-opt) para eliminar cruzamentos."""
    melhor_seq = list(sequencia_inicial)
    melhor_tempo, _ = _custo_sequencia(melhor_seq, matriz)
    n = len(melhor_seq)

    if n <= 4:
        return melhor_seq

    melhorou = True
    iteracao = 0
    while melhorou and iteracao < max_iteracoes:
        melhorou = False
        iteracao += 1
        for i in range(1, n - 2):
            for j in range(i + 1, n - 1):
                nova_seq = melhor_seq[:i] + list(reversed(melhor_seq[i : j + 1])) + melhor_seq[j + 1 :]
                novo_tempo, _ = _custo_sequencia(nova_seq, matriz)
                if novo_tempo + 1e-6 < melhor_tempo:
                    melhor_seq = nova_seq
                    melhor_tempo = novo_tempo
                    melhorou = True
                    break
            if melhorou:
                break

    return melhor_seq


def otimizar_rotas_clusters(
    grafo: nx.DiGraph,
    no_loja: str,
    pedidos_agrupados: pd.DataFrame,
    peso: str = "tempo_pico_min",
) -> List[RotaEntregador]:
    """Otimiza a rota de cada entregador (cluster) usando A* + Vizinho Mais Próximo + 2-opt."""
    rotas: List[RotaEntregador] = []

    for cluster_id, grupo in pedidos_agrupados.groupby("cluster", sort=True):
        nos_entregas: List[str] = grupo["no_id"].tolist()
        nos_interesse: List[str] = [no_loja] + nos_entregas
        matriz: Dict[Tuple[str, str], ResultadoBusca] = _precomputar_matriz_a_estrela(
            grafo, nos_interesse, peso=peso
        )

        seq_inicial: List[str] = vizinho_mais_proximo(no_loja, nos_entregas, matriz)
        seq_otimizada: List[str] = refinar_2opt(seq_inicial, matriz)

        tempo_total, distancia_total = _custo_sequencia(seq_otimizada, matriz)
        caminho_completo: List[str] = _construir_caminho_completo(seq_otimizada, matriz)

        rotas.append(
            RotaEntregador(
                entregador=f"Entregador {int(cluster_id) + 1}",
                sequencia_paradas=seq_otimizada,
                caminho_completo_nos=caminho_completo,
                tempo_total_min=round(tempo_total, 2),
                distancia_total_km=round(distancia_total, 2),
                num_pedidos=len(nos_entregas),
            )
        )

    return rotas


def simular_baseline_manual(
    grafo: nx.DiGraph,
    no_loja: str,
    pedidos_df: pd.DataFrame,
    num_entregadores: int = 3,
    semente: int = 42,
    peso: str = "tempo_pico_min",
) -> List[RotaEntregador]:
    """Simula o método manual atual da Sabor Express (sem clustering e sem TSP).

    Os pedidos são distribuídos por ordem de chegada/aleatória entre os entregadores,
    percorrendo trajetos que cruzam diferentes regiões da cidade.
    """
    rng: np.random.Generator = np.random.default_rng(semente)
    indices: np.ndarray = np.arange(len(pedidos_df))
    rng.shuffle(indices)

    particoes_indices: List[np.ndarray] = np.array_split(indices, num_entregadores)

    rotas_manuais: List[RotaEntregador] = []
    for idx, parte in enumerate(particoes_indices):
        grupo: pd.DataFrame = pedidos_df.iloc[parte]
        nos_entregas: List[str] = grupo["no_id"].tolist()
        nos_interesse: List[str] = [no_loja] + nos_entregas
        matriz: Dict[Tuple[str, str], ResultadoBusca] = _precomputar_matriz_a_estrela(
            grafo, nos_interesse, peso=peso
        )

        sequencia: List[str] = [no_loja] + nos_entregas + [no_loja]
        tempo_total, distancia_total = _custo_sequencia(sequencia, matriz)
        caminho_completo: List[str] = _construir_caminho_completo(sequencia, matriz)

        rotas_manuais.append(
            RotaEntregador(
                entregador=f"Entregador {idx + 1}",
                sequencia_paradas=sequencia,
                caminho_completo_nos=caminho_completo,
                tempo_total_min=round(tempo_total, 2),
                distancia_total_km=round(distancia_total, 2),
                num_pedidos=len(nos_entregas),
            )
        )

    return rotas_manuais
