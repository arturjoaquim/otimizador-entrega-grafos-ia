"""Geração e carregamento do grafo urbano sintético e dos pedidos de entrega."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Tuple

import networkx as nx
import numpy as np
import pandas as pd

DIRETORIO_RAIZ = Path(__file__).resolve().parent.parent
DIRETORIO_DADOS_PADRAO = DIRETORIO_RAIZ / "data"

NOMES_BAIRROS = [
    "Centro Histórico",
    "Vila Mariana",
    "Jardim Paulista",
    "Bela Vista",
    "Santa Cecília",
    "Liberdade",
    "Consolação",
    "Higienópolis",
    "Aclimação",
]


def _distancia_euclidiana(x1: float, y1: float, x2: float, y2: float) -> float:
    """Calcula a distância euclidiana em km entre dois pontos no plano cartesiano."""
    return math.hypot(x2 - x1, y2 - y1)


def gerar_dados_sinteticos(
    diretorio_dados: Path = DIRETORIO_DADOS_PADRAO,
    semente: int = 42,
    num_pedidos: int = 27,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Gera o mapa urbano sintético (6x6 cruzamentos) e pedidos em horário de pico.

    O mapa cobre uma área de 10 km x 10 km com a loja Sabor Express na região
    central, avenidas principais, ruas secundárias (incluindo vias de mão única)
    e gargalos de trânsito no horário de pico.

    Args:
        diretorio_dados: Pasta onde os arquivos CSV serão salvos.
        semente: Semente aleatória para reprodutibilidade.
        num_pedidos: Quantidade de pedidos simultâneos simulados.

    Returns:
        Tupla com DataFrames (nos_df, arestas_df, pedidos_df).
    """
    rng: np.random.Generator = np.random.default_rng(semente)
    diretorio_dados.mkdir(parents=True, exist_ok=True)

    linhas, colunas = 6, 6
    espacamento_km = 1.75
    margem_km = 0.625

    nos = []
    mapa_grade = {}
    no_loja_id = "N14"  # Posição central aproximada (linha 2, coluna 2)

    for r in range(linhas):
        for c in range(colunas):
            idx = r * colunas + c
            no_id = f"N{idx:02d}"
            base_x = margem_km + c * espacamento_km
            base_y = margem_km + r * espacamento_km

            # Pequena variação orgânica nos nós internos mantendo a topologia em grade
            if 0 < r < linhas - 1 and 0 < c < colunas - 1:
                x = round(float(base_x + rng.uniform(-0.18, 0.18)), 3)
                y = round(float(base_y + rng.uniform(-0.18, 0.18)), 3)
            else:
                x = round(float(base_x), 3)
                y = round(float(base_y), 3)

            tipo = "loja" if no_id == no_loja_id else "cruzamento"
            bairro = NOMES_BAIRROS[(r // 2) * 3 + (c // 2)]
            nome = (
                "Sabor Express (Matriz)"
                if tipo == "loja"
                else f"Cruzamento {bairro} ({r+1},{c+1})"
            )

            nos.append(
                {
                    "id": no_id,
                    "nome": nome,
                    "bairro": bairro,
                    "x": x,
                    "y": y,
                    "tipo": tipo,
                }
            )
            mapa_grade[(r, c)] = (no_id, x, y)

    nos_df = pd.DataFrame(nos)

    arestas = []

    def adicionar_aresta(
        origem_id: str,
        x1: float,
        y1: float,
        destino_id: str,
        x2: float,
        y2: float,
        via: str,
        tipo_via: str,
        mao_unica: bool,
        eh_centro: bool,
    ) -> None:
        dist_reta = _distancia_euclidiana(x1, y1, x2, y2)
        tortuosidade = float(rng.uniform(1.02, 1.08))
        distancia_km = round(dist_reta * tortuosidade, 3)

        if tipo_via == "avenida":
            velocidade_kmh = float(rng.uniform(42.0, 50.0))
            fator_pico = float(rng.uniform(1.65, 2.15)) if eh_centro else float(rng.uniform(1.25, 1.45))
        else:
            velocidade_kmh = float(rng.uniform(25.0, 32.0))
            fator_pico = float(rng.uniform(1.35, 1.65)) if eh_centro else float(rng.uniform(1.10, 1.25))

        tempo_normal_min = round((distancia_km / velocidade_kmh) * 60.0, 2)
        tempo_pico_min = round(tempo_normal_min * fator_pico, 2)

        arestas.append(
            {
                "origem": origem_id,
                "destino": destino_id,
                "via": via,
                "tipo_via": tipo_via,
                "mao_unica": mao_unica,
                "distancia_km": distancia_km,
                "velocidade_normal_kmh": round(velocidade_kmh, 1),
                "tempo_normal_min": tempo_normal_min,
                "tempo_pico_min": tempo_pico_min,
            }
        )

    # Conexões horizontais (ruas Leste-Oeste)
    for r in range(linhas):
        eh_avenida = r in (2, 3)
        nome_via = f"Av. Central {r+1}" if eh_avenida else f"Rua Horizontal {r+1}"
        tipo_via = "avenida" if eh_avenida else "secundaria"
        for c in range(colunas - 1):
            u_id, ux, uy = mapa_grade[(r, c)]
            v_id, vx, vy = mapa_grade[(r, c + 1)]
            eh_centro = (1 <= r <= 4) and (1 <= c <= 4)

            # Vias secundárias alternam trechos de mão única mantendo conectividade forte
            if not eh_avenida and (r in (1, 4)) and (c % 2 == 1):
                if r == 1:
                    adicionar_aresta(u_id, ux, uy, v_id, vx, vy, nome_via, tipo_via, True, eh_centro)
                else:
                    adicionar_aresta(v_id, vx, vy, u_id, ux, uy, nome_via, tipo_via, True, eh_centro)
            else:
                adicionar_aresta(u_id, ux, uy, v_id, vx, vy, nome_via, tipo_via, False, eh_centro)
                adicionar_aresta(v_id, vx, vy, u_id, ux, uy, nome_via, tipo_via, False, eh_centro)

    # Conexões verticais (ruas Norte-Sul)
    for c in range(colunas):
        eh_avenida = c in (2, 3)
        nome_via = f"Av. Metrópole {c+1}" if eh_avenida else f"Rua Vertical {c+1}"
        tipo_via = "avenida" if eh_avenida else "secundaria"
        for r in range(linhas - 1):
            u_id, ux, uy = mapa_grade[(r, c)]
            v_id, vx, vy = mapa_grade[(r + 1, c)]
            eh_centro = (1 <= r <= 4) and (1 <= c <= 4)

            if not eh_avenida and (c in (1, 4)) and (r % 2 == 1):
                if c == 1:
                    adicionar_aresta(u_id, ux, uy, v_id, vx, vy, nome_via, tipo_via, True, eh_centro)
                else:
                    adicionar_aresta(v_id, vx, vy, u_id, ux, uy, nome_via, tipo_via, True, eh_centro)
            else:
                adicionar_aresta(u_id, ux, uy, v_id, vx, vy, nome_via, tipo_via, False, eh_centro)
                adicionar_aresta(v_id, vx, vy, u_id, ux, uy, nome_via, tipo_via, False, eh_centro)

    # Atalhos diagonais arteriais para enriquecer a topologia urbana
    atalhos = [
        ((0, 0), (1, 1), "Av. Radial Sudoeste"),
        ((1, 4), (0, 5), "Av. Radial Sudeste"),
        ((4, 1), (5, 0), "Av. Radial Noroeste"),
        ((4, 4), (5, 5), "Av. Radial Nordeste"),
    ]
    for pos_u, pos_v, nome_via in atalhos:
        u_id, ux, uy = mapa_grade[pos_u]
        v_id, vx, vy = mapa_grade[pos_v]
        adicionar_aresta(u_id, ux, uy, v_id, vx, vy, nome_via, "avenida", False, False)
        adicionar_aresta(v_id, vx, vy, u_id, ux, uy, nome_via, "avenida", False, False)

    arestas_df: pd.DataFrame = pd.DataFrame(arestas)

    # Verifica conectividade forte do grafo dirigido
    grafo_teste: nx.DiGraph = _construir_digrafo(nos_df, arestas_df)
    if not nx.is_strongly_connected(grafo_teste):
        raise RuntimeError("O grafo gerado não é fortemente conexo.")

    # Simulação de pedidos simultâneos no horário de pico (excluindo o nó da loja)
    nos_candidatos: pd.DataFrame = nos_df[nos_df["id"] != no_loja_id].copy()
    nos_escolhidos: pd.DataFrame = nos_candidatos.sample(
        n=min(num_pedidos, len(nos_candidatos)),
        random_state=semente,
    ).reset_index(drop=True)

    pedidos = []
    for i, linha in nos_escolhidos.iterrows():
        minuto = int(rng.integers(0, 25))
        prioridade = "alta" if rng.random() < 0.3 else "normal"
        pedidos.append(
            {
                "pedido_id": f"P{i+1:02d}",
                "no_id": linha["id"],
                "bairro_ref": linha["bairro"],
                "x": linha["x"],
                "y": linha["y"],
                "horario_pedido": f"12:{minuto:02d}",
                "prioridade": prioridade,
            }
        )

    pedidos_df: pd.DataFrame = pd.DataFrame(pedidos)

    nos_df.to_csv(diretorio_dados / "nos.csv", index=False)
    arestas_df.to_csv(diretorio_dados / "arestas.csv", index=False)
    pedidos_df.to_csv(diretorio_dados / "pedidos.csv", index=False)

    return nos_df, arestas_df, pedidos_df


def _construir_digrafo(nos_df: pd.DataFrame, arestas_df: pd.DataFrame) -> nx.DiGraph:
    """Constrói um DiGraph do NetworkX a partir dos DataFrames de nós e arestas."""
    grafo: nx.DiGraph = nx.DiGraph()
    for _, linha in nos_df.iterrows():
        grafo.add_node(
            linha["id"],
            nome=linha["nome"],
            bairro=linha["bairro"],
            x=float(linha["x"]),
            y=float(linha["y"]),
            tipo=linha["tipo"],
        )

    for _, linha in arestas_df.iterrows():
        grafo.add_edge(
            linha["origem"],
            linha["destino"],
            via=linha["via"],
            tipo_via=linha["tipo_via"],
            mao_unica=bool(linha["mao_unica"]),
            distancia_km=float(linha["distancia_km"]),
            velocidade_normal_kmh=float(linha["velocidade_normal_kmh"]),
            tempo_normal_min=float(linha["tempo_normal_min"]),
            tempo_pico_min=float(linha["tempo_pico_min"]),
        )
    return grafo


def carregar_dados_e_grafo(
    diretorio_dados: Path = DIRETORIO_DADOS_PADRAO,
) -> Tuple[nx.DiGraph, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Carrega os arquivos CSV de /data e reconstrói o grafo dirigido.

    Caso os arquivos ainda não existam, gera-os automaticamente.
    """
    caminho_nos = diretorio_dados / "nos.csv"
    caminho_arestas = diretorio_dados / "arestas.csv"
    caminho_pedidos = diretorio_dados / "pedidos.csv"

    if not (caminho_nos.exists() and caminho_arestas.exists() and caminho_pedidos.exists()):
        nos_df, arestas_df, pedidos_df = gerar_dados_sinteticos(diretorio_dados)
    else:
        nos_df = pd.read_csv(caminho_nos)
        arestas_df = pd.read_csv(caminho_arestas)
        pedidos_df = pd.read_csv(caminho_pedidos)

    grafo = _construir_digrafo(nos_df, arestas_df)
    return grafo, nos_df, arestas_df, pedidos_df


def obter_no_loja(grafo: nx.DiGraph) -> str:
    """Retorna o ID do nó correspondente à loja Sabor Express."""
    for no_id, dados in grafo.nodes(data=True):
        if dados.get("tipo") == "loja":
            return no_id
    raise ValueError("Nenhum nó do tipo 'loja' encontrado no grafo.")
