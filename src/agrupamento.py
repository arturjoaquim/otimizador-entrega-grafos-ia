"""Módulo de agrupamento espacial de pedidos (Camada 1: K-Means e validação)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score


@dataclass
class ResultadoAgrupamento:
    """Resultado do agrupamento de pedidos via K-Means."""

    pedidos_agrupados: pd.DataFrame
    centroides: np.ndarray
    num_clusters: int
    inercia: float
    indice_silhueta: float


def agrupar_pedidos_kmeans(
    pedidos_df: pd.DataFrame,
    num_entregadores: int = 3,
    semente: int = 42,
) -> ResultadoAgrupamento:
    """Agrupa pedidos geograficamente próximos em zonas de entrega usando K-Means.

    Args:
        pedidos_df: DataFrame contendo as colunas 'x' e 'y' dos pedidos.
        num_entregadores: Número de zonas/entregadores (k).
        semente: Semente aleatória para reprodutibilidade.

    Returns:
        ResultadoAgrupamento com rótulos de zona, centróides, inércia e silhueta.
    """
    if len(pedidos_df) < num_entregadores:
        raise ValueError(
            "O número de pedidos deve ser maior ou igual ao número de entregadores."
        )

    coordenadas: np.ndarray = pedidos_df[["x", "y"]].to_numpy(dtype=float)

    modelo: KMeans = KMeans(
        n_clusters=num_entregadores,
        n_init=20,
        random_state=semente,
    )
    rotulos: np.ndarray = modelo.fit_predict(coordenadas)

    # Ordena os IDs dos clusters pelo ângulo em relação ao centro (5, 5) para estabilidade visual
    centroides_orig: np.ndarray = modelo.cluster_centers_
    angulos: np.ndarray = np.arctan2(centroides_orig[:, 1] - 5.0, centroides_orig[:, 0] - 5.0)
    ordem: np.ndarray = np.argsort(angulos)
    mapa_rotulos: Dict[int, int] = {int(antigo): int(novo) for novo, antigo in enumerate(ordem)}

    rotulos_ordenados: np.ndarray = np.array([mapa_rotulos[int(r)] for r in rotulos])
    centroides_ordenados: np.ndarray = centroides_orig[ordem]

    silhueta: float = (
        float(silhouette_score(coordenadas, rotulos_ordenados))
        if 1 < num_entregadores < len(pedidos_df)
        else 0.0
    )

    df_resultado: pd.DataFrame = pedidos_df.copy()
    df_resultado["cluster"] = rotulos_ordenados
    df_resultado["entregador"] = [f"Entregador {c + 1}" for c in rotulos_ordenados]

    return ResultadoAgrupamento(
        pedidos_agrupados=df_resultado,
        centroides=centroides_ordenados,
        num_clusters=num_entregadores,
        inercia=float(modelo.inertia_),
        indice_silhueta=silhueta,
    )


def avaliar_k_otimo(
    pedidos_df: pd.DataFrame,
    k_min: int = 1,
    k_max: int = 7,
    semente: int = 42,
) -> List[Dict[str, float]]:
    """Avalia múltiplos valores de k usando Método do Cotovelo (inércia em km²) e Silhueta."""
    coordenadas: np.ndarray = pedidos_df[["x", "y"]].to_numpy(dtype=float)
    limite_max: int = min(k_max, len(pedidos_df) - 1)
    metricas: List[Dict[str, float]] = []

    for k in range(k_min, limite_max + 1):
        modelo: KMeans = KMeans(n_clusters=k, n_init=20, random_state=semente)
        rotulos: np.ndarray = modelo.fit_predict(coordenadas)
        silhueta: float = (
            float(silhouette_score(coordenadas, rotulos))
            if 1 < k < len(pedidos_df)
            else 0.0
        )
        metricas.append(
            {
                "k": float(k),
                "inercia": float(modelo.inertia_),
                "silhueta": silhueta,
            }
        )

    return metricas
