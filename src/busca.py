"""Módulo de algoritmos de busca em grafos implementados manualmente (A*, BFS, DFS)."""

from __future__ import annotations

import heapq
import math
import time
from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

import networkx as nx

INFINITO: float = float("inf")


@dataclass
class ResultadoBusca:
    """Resultado padronizado de uma execução de busca ponto-a-ponto no grafo."""

    algoritmo: str
    encontrado: bool
    caminho: List[str]
    custo_tempo_min: float
    distancia_km: float
    nos_expandidos: int
    tempo_execucao_ms: float


def _calcular_velocidade_maxima_km_min(grafo: nx.DiGraph, peso: str) -> float:
    """Calcula a maior taxa (km / unidade de peso) do grafo para manter h(n) admissível."""
    if peso == "distancia_km":
        return 1.0

    vel_max = 0.0
    for _, _, dados in grafo.edges(data=True):
        custo = float(dados[peso])
        dist = float(dados["distancia_km"])
        if custo > 0:
            vel_max = max(vel_max, dist / custo)
    return vel_max if vel_max > 0 else 1.0


def calcular_heuristica(
    grafo: nx.DiGraph,
    no_atual: str,
    no_destino: str,
    peso: str = "tempo_pico_min",
    tipo_heuristica: str = "euclidiana",
    velocidade_max_km_min: Optional[float] = None,
) -> float:
    """Calcula a estimativa heurística admissível h(n) entre dois nós do grafo."""
    x1, y1 = grafo.nodes[no_atual]["x"], grafo.nodes[no_atual]["y"]
    x2, y2 = grafo.nodes[no_destino]["x"], grafo.nodes[no_destino]["y"]

    if tipo_heuristica == "manhattan":
        dist_reta = abs(x2 - x1) + abs(y2 - y1)
    else:
        dist_reta = math.hypot(x2 - x1, y2 - y1)

    if peso == "distancia_km":
        return dist_reta

    vel_max = (
        velocidade_max_km_min
        if velocidade_max_km_min is not None
        else _calcular_velocidade_maxima_km_min(grafo, peso)
    )
    return dist_reta / vel_max


def _reconstruir_caminho(
    predecessores: Dict[str, Optional[str]],
    destino: str,
) -> List[str]:
    """Reconstrói a sequência de nós a partir do dicionário de predecessores."""
    caminho: List[str] = []
    atual: Optional[str] = destino
    while atual is not None:
        caminho.append(atual)
        atual = predecessores.get(atual)
    caminho.reverse()
    return caminho


def _somar_metricas_caminho(
    grafo: nx.DiGraph,
    caminho: List[str],
    peso_tempo: str = "tempo_pico_min",
) -> Tuple[float, float]:
    """Calcula tempo total (min) e distância total (km) de um caminho válido."""
    tempo_total = 0.0
    distancia_total = 0.0
    for u, v in zip(caminho[:-1], caminho[1:]):
        aresta = grafo[u][v]
        tempo_total += float(aresta[peso_tempo])
        distancia_total += float(aresta["distancia_km"])
    return round(tempo_total, 4), round(distancia_total, 4)


def buscar_a_estrela(
    grafo: nx.DiGraph,
    origem: str,
    destino: str,
    peso: str = "tempo_pico_min",
    tipo_heuristica: str = "euclidiana",
) -> ResultadoBusca:
    """Executa o algoritmo A* (A-Estrela) usando fila de prioridade (heapq).

    Minimiza f(n) = g(n) + h(n), onde g(n) é o custo acumulado real e h(n) é a
    heurística admissível baseada em distância euclidiana.
    """
    inicio_tempo: float = time.perf_counter()

    if origem == destino:
        elapsed_ms: float = (time.perf_counter() - inicio_tempo) * 1000.0
        return ResultadoBusca("A*", True, [origem], 0.0, 0.0, 1, elapsed_ms)

    vel_max: float = _calcular_velocidade_maxima_km_min(grafo, peso)
    h_inicial: float = calcular_heuristica(grafo, origem, destino, peso, tipo_heuristica, vel_max)

    fila_aberta: List[Tuple[float, float, str]] = [(h_inicial, 0.0, origem)]
    custo_g: Dict[str, float] = {origem: 0.0}
    predecessores: Dict[str, Optional[str]] = {origem: None}
    fechados: Set[str] = set()
    nos_expandidos: int = 0

    while fila_aberta:
        _, g_atual, atual = heapq.heappop(fila_aberta)

        if atual in fechados:
            continue
        fechados.add(atual)
        nos_expandidos += 1

        if atual == destino:
            caminho: List[str] = _reconstruir_caminho(predecessores, destino)
            tempo_total, dist_total = _somar_metricas_caminho(grafo, caminho, peso_tempo="tempo_pico_min")
            elapsed_ms = (time.perf_counter() - inicio_tempo) * 1000.0
            return ResultadoBusca(
                algoritmo="A*",
                encontrado=True,
                caminho=caminho,
                custo_tempo_min=tempo_total,
                distancia_km=dist_total,
                nos_expandidos=nos_expandidos,
                tempo_execucao_ms=elapsed_ms,
            )

        for vizinho in grafo.successors(atual):
            if vizinho in fechados:
                continue
            peso_aresta: float = float(grafo[atual][vizinho][peso])
            novo_g: float = g_atual + peso_aresta

            if novo_g < custo_g.get(vizinho, INFINITO):
                custo_g[vizinho] = novo_g
                predecessores[vizinho] = atual
                h_vizinho: float = calcular_heuristica(
                    grafo, vizinho, destino, peso, tipo_heuristica, vel_max
                )
                f_vizinho: float = novo_g + h_vizinho
                heapq.heappush(fila_aberta, (f_vizinho, novo_g, vizinho))

    elapsed_ms = (time.perf_counter() - inicio_tempo) * 1000.0
    return ResultadoBusca("A*", False, [], INFINITO, INFINITO, nos_expandidos, elapsed_ms)


def buscar_bfs(
    grafo: nx.DiGraph,
    origem: str,
    destino: str,
    peso_tempo: str = "tempo_pico_min",
) -> ResultadoBusca:
    """Executa Busca em Largura (BFS) como baseline de comparação."""
    inicio_tempo: float = time.perf_counter()

    if origem == destino:
        elapsed_ms: float = (time.perf_counter() - inicio_tempo) * 1000.0
        return ResultadoBusca("BFS", True, [origem], 0.0, 0.0, 1, elapsed_ms)

    fila: deque[str] = deque([origem])
    visitados: Set[str] = {origem}
    predecessores: Dict[str, Optional[str]] = {origem: None}
    nos_expandidos: int = 0

    while fila:
        atual: str = fila.popleft()
        nos_expandidos += 1

        if atual == destino:
            caminho: List[str] = _reconstruir_caminho(predecessores, destino)
            tempo_total, dist_total = _somar_metricas_caminho(grafo, caminho, peso_tempo)
            elapsed_ms = (time.perf_counter() - inicio_tempo) * 1000.0
            return ResultadoBusca(
                algoritmo="BFS",
                encontrado=True,
                caminho=caminho,
                custo_tempo_min=tempo_total,
                distancia_km=dist_total,
                nos_expandidos=nos_expandidos,
                tempo_execucao_ms=elapsed_ms,
            )

        for vizinho in sorted(grafo.successors(atual)):
            if vizinho not in visitados:
                visitados.add(vizinho)
                predecessores[vizinho] = atual
                fila.append(vizinho)

    elapsed_ms = (time.perf_counter() - inicio_tempo) * 1000.0
    return ResultadoBusca("BFS", False, [], INFINITO, INFINITO, nos_expandidos, elapsed_ms)


def buscar_dfs(
    grafo: nx.DiGraph,
    origem: str,
    destino: str,
    peso_tempo: str = "tempo_pico_min",
) -> ResultadoBusca:
    """Executa Busca em Profundidade (DFS) iterativa como baseline de comparação."""
    inicio_tempo: float = time.perf_counter()

    if origem == destino:
        elapsed_ms: float = (time.perf_counter() - inicio_tempo) * 1000.0
        return ResultadoBusca("DFS", True, [origem], 0.0, 0.0, 1, elapsed_ms)

    pilha: List[str] = [origem]
    visitados: Set[str] = set()
    predecessores: Dict[str, Optional[str]] = {origem: None}
    nos_expandidos: int = 0

    while pilha:
        atual: str = pilha.pop()
        if atual in visitados:
            continue
        visitados.add(atual)
        nos_expandidos += 1

        if atual == destino:
            caminho: List[str] = _reconstruir_caminho(predecessores, destino)
            tempo_total, dist_total = _somar_metricas_caminho(grafo, caminho, peso_tempo)
            elapsed_ms = (time.perf_counter() - inicio_tempo) * 1000.0
            return ResultadoBusca(
                algoritmo="DFS",
                encontrado=True,
                caminho=caminho,
                custo_tempo_min=tempo_total,
                distancia_km=dist_total,
                nos_expandidos=nos_expandidos,
                tempo_execucao_ms=elapsed_ms,
            )

        for vizinho in sorted(grafo.successors(atual), reverse=True):
            if vizinho not in visitados:
                if vizinho not in predecessores:
                    predecessores[vizinho] = atual
                pilha.append(vizinho)

    elapsed_ms = (time.perf_counter() - inicio_tempo) * 1000.0
    return ResultadoBusca("DFS", False, [], INFINITO, INFINITO, nos_expandidos, elapsed_ms)
