"""Módulo de geração de gráficos e diagramas estáticos em /docs."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
import seaborn as sns

from src.agrupamento import ResultadoAgrupamento
from src.busca import ResultadoBusca
from src.roteamento import RotaEntregador

sns.set_theme(style="whitegrid", context="notebook")
CORES_ENTREGADORES = ["#1f77b4", "#2ca02c", "#ff7f0e", "#9467bd", "#8c564b"]


def _desenhar_base_grafo(ax: plt.Axes, grafo: nx.DiGraph, mostrar_rotulos: bool = False) -> None:
    """Desenha a malha viária sintética como plano de fundo em um eixo Matplotlib."""
    pos = {n: (d["x"], d["y"]) for n, d in grafo.nodes(data=True)}

    arestas_avenida = [
        (u, v) for u, v, d in grafo.edges(data=True) if d.get("tipo_via") == "avenida"
    ]
    arestas_secundarias = [
        (u, v) for u, v, d in grafo.edges(data=True) if d.get("tipo_via") != "avenida"
    ]

    nx.draw_networkx_edges(
        grafo,
        pos,
        edgelist=arestas_secundarias,
        ax=ax,
        edge_color="#cfd8dc",
        width=1.0,
        arrows=True,
        arrowsize=8,
        alpha=0.75,
        connectionstyle="arc3,rad=0.04",
    )
    nx.draw_networkx_edges(
        grafo,
        pos,
        edgelist=arestas_avenida,
        ax=ax,
        edge_color="#90a4ae",
        width=2.0,
        arrows=True,
        arrowsize=10,
        alpha=0.85,
        connectionstyle="arc3,rad=0.04",
    )

    nos_comuns = [n for n, d in grafo.nodes(data=True) if d.get("tipo") != "loja"]
    nos_loja = [n for n, d in grafo.nodes(data=True) if d.get("tipo") == "loja"]

    nx.draw_networkx_nodes(
        grafo, pos, nodelist=nos_comuns, ax=ax, node_size=75, node_color="#eceff1", edgecolors="#607d8b"
    )
    nx.draw_networkx_nodes(
        grafo, pos, nodelist=nos_loja, ax=ax, node_size=260, node_color="#d32f2f", node_shape="*", edgecolors="#000000"
    )

    if mostrar_rotulos:
        rotulos = {n: n for n in grafo.nodes()}
        nx.draw_networkx_labels(grafo, pos, labels=rotulos, ax=ax, font_size=7, font_weight="bold")


def plotar_grafo_cidade(grafo: nx.DiGraph, caminho_saida: Path) -> None:
    """Gera o diagrama estrutural do grafo urbano sintético (00_grafo_cidade.png)."""
    fig, ax = plt.subplots(figsize=(10, 8), dpi=200)
    _desenhar_base_grafo(ax, grafo, mostrar_rotulos=True)

    # Destaca arestas centrais com maior congestionamento no pico
    pos = {n: (d["x"], d["y"]) for n, d in grafo.nodes(data=True)}
    arestas_pico = [
        (u, v)
        for u, v, d in grafo.edges(data=True)
        if d["tempo_pico_min"] / max(d["tempo_normal_min"], 1e-6) >= 1.75
    ]
    nx.draw_networkx_edges(
        grafo,
        pos,
        edgelist=arestas_pico,
        ax=ax,
        edge_color="#ef5350",
        width=2.2,
        arrows=True,
        arrowsize=10,
        alpha=0.8,
        connectionstyle="arc3,rad=0.04",
    )

    ax.set_title("Mapa Sintético da Região Central — Sabor Express (10 km x 10 km)", fontsize=14, fontweight="bold")
    ax.set_xlabel("Coordenada X (km)")
    ax.set_ylabel("Coordenada Y (km)")
    ax.set_xlim(-0.2, 10.2)
    ax.set_ylim(-0.2, 10.2)

    # Legenda customizada
    from matplotlib.lines import Line2D
    elementos_legenda = [
        Line2D([0], [0], marker="*", color="w", label="Loja Sabor Express (N14)", markerfacecolor="#d32f2f", markersize=14),
        Line2D([0], [0], color="#90a4ae", lw=2.5, label="Avenida Principal"),
        Line2D([0], [0], color="#cfd8dc", lw=1.5, label="Rua Secundária (incl. mão única)"),
        Line2D([0], [0], color="#ef5350", lw=2.5, label="Gargalo de Horário de Pico (>=1.75x)"),
    ]
    ax.legend(handles=elementos_legenda, loc="upper right", frameon=True)
    plt.tight_layout()
    fig.savefig(caminho_saida, dpi=200)
    plt.close(fig)


def plotar_setorizacao_kmeans(
    resultado: ResultadoAgrupamento,
    grafo: nx.DiGraph,
    no_loja: str,
    caminho_saida: Path,
) -> None:
    """Gera o gráfico de dispersão da setorização via K-Means (01_setorizacao_kmeans.png)."""
    fig, ax = plt.subplots(figsize=(10, 8), dpi=200)
    df = resultado.pedidos_agrupados

    for c in range(resultado.num_clusters):
        sub = df[df["cluster"] == c]
        cor = CORES_ENTREGADORES[c % len(CORES_ENTREGADORES)]
        ax.scatter(
            sub["x"],
            sub["y"],
            s=110,
            color=cor,
            label=f"Entregador {c+1} ({len(sub)} pedidos)",
            edgecolors="black",
            linewidth=0.8,
            zorder=4,
        )
        for _, linha in sub.iterrows():
            ax.annotate(
                linha["pedido_id"],
                (linha["x"], linha["y"]),
                textcoords="offset points",
                xytext=(5, 5),
                fontsize=7.5,
                alpha=0.85,
            )

    # Centróides dos clusters
    ax.scatter(
        resultado.centroides[:, 0],
        resultado.centroides[:, 1],
        s=220,
        marker="X",
        color="#212121",
        edgecolors="white",
        linewidth=1.5,
        label="Centróide da Zona",
        zorder=5,
    )

    # Loja Sabor Express
    loja_x = grafo.nodes[no_loja]["x"]
    loja_y = grafo.nodes[no_loja]["y"]
    ax.scatter(
        [loja_x],
        [loja_y],
        s=380,
        marker="*",
        color="#d32f2f",
        edgecolors="black",
        linewidth=1.0,
        label="Loja Sabor Express",
        zorder=6,
    )

    ax.set_title(
        f"Setorização de Pedidos via K-Means (k={resultado.num_clusters} | Silhueta = {resultado.indice_silhueta:.3f})",
        fontsize=13,
        fontweight="bold",
    )
    ax.set_xlabel("Coordenada X (km)")
    ax.set_ylabel("Coordenada Y (km)")
    ax.set_xlim(-0.2, 10.2)
    ax.set_ylim(-0.2, 10.2)
    ax.legend(loc="upper right", frameon=True)
    plt.tight_layout()
    fig.savefig(caminho_saida, dpi=200)
    plt.close(fig)


def _desenhar_rotas_no_eixo(
    ax: plt.Axes,
    grafo: nx.DiGraph,
    rotas: List[RotaEntregador],
    titulo: str,
) -> None:
    """Desenha as rotas completas dos entregadores sobre o grafo da cidade.

    Quando múltiplos entregadores compartilham a mesma aresta direcionada,
    aplica curvaturas distintas (arcos paralelos) para evitar sobreposição.
    """
    from matplotlib.lines import Line2D

    _desenhar_base_grafo(ax, grafo, mostrar_rotulos=False)
    pos = {n: (d["x"], d["y"]) for n, d in grafo.nodes(data=True)}
    elementos_legenda = []

    entregadores_por_aresta: Dict[tuple[str, str], List[int]] = {}
    for idx, rota in enumerate(rotas):
        for u, v in zip(rota.caminho_completo_nos[:-1], rota.caminho_completo_nos[1:]):
            if u == v:
                continue
            lista = entregadores_por_aresta.setdefault((u, v), [])
            if idx not in lista:
                lista.append(idx)

    for idx, rota in enumerate(rotas):
        cor = CORES_ENTREGADORES[idx % len(CORES_ENTREGADORES)]
        arestas_rota = list(
            dict.fromkeys(
                (u, v)
                for u, v in zip(rota.caminho_completo_nos[:-1], rota.caminho_completo_nos[1:])
                if u != v
            )
        )

        arestas_por_rad: Dict[float, List[tuple[str, str]]] = {}
        for aresta in arestas_rota:
            grupo = entregadores_por_aresta[aresta]
            if len(grupo) == 1:
                rad = 0.06
            else:
                slot = grupo.index(idx)
                rad = round(0.04 + slot * 0.12, 2)
            arestas_por_rad.setdefault(rad, []).append(aresta)

        for rad, edgelist in arestas_por_rad.items():
            nx.draw_networkx_edges(
                grafo,
                pos,
                edgelist=edgelist,
                ax=ax,
                edge_color=cor,
                width=2.1,
                arrows=True,
                arrowsize=11,
                alpha=0.9,
                connectionstyle=f"arc3,rad={rad:.2f}",
            )

        elementos_legenda.append(
            Line2D(
                [0],
                [0],
                color=cor,
                lw=2.4,
                label=f"{rota.entregador}: {rota.distancia_total_km:.1f} km | {rota.tempo_total_min:.1f} min",
            )
        )

        # Marca as paradas atendidas por este entregador
        paradas_entrega = [n for n in rota.sequencia_paradas[1:-1]]
        px = [grafo.nodes[n]["x"] for n in paradas_entrega]
        py = [grafo.nodes[n]["y"] for n in paradas_entrega]
        ax.scatter(px, py, s=65, color=cor, edgecolors="black", zorder=5)

    ax.set_title(titulo, fontsize=11.5, fontweight="bold")
    ax.set_xlabel("Coordenada X (km)")
    ax.set_ylabel("Coordenada Y (km)")
    ax.set_xlim(-0.2, 10.2)
    ax.set_ylim(-0.2, 10.2)
    ax.legend(handles=elementos_legenda, loc="lower left", fontsize=8, frameon=True)


def plotar_comparativo_rotas(
    grafo: nx.DiGraph,
    rotas_manuais: List[RotaEntregador],
    rotas_otimizadas: List[RotaEntregador],
    caminho_saida: Path,
) -> None:
    """Gera o comparativo lado a lado (Manual vs. IA) (02_comparativo_rotas.png)."""
    fig, (ax_esq, ax_dir) = plt.subplots(1, 2, figsize=(16, 7.5), dpi=200)

    dist_manual = sum(r.distancia_total_km for r in rotas_manuais)
    tempo_manual = sum(r.tempo_total_min for r in rotas_manuais)
    dist_otim = sum(r.distancia_total_km for r in rotas_otimizadas)
    tempo_otim = sum(r.tempo_total_min for r in rotas_otimizadas)

    _desenhar_rotas_no_eixo(
        ax_esq,
        grafo,
        rotas_manuais,
        f"Baseline Manual (Sem Agrupamento)\nTotal: {dist_manual:.1f} km | {tempo_manual:.1f} min",
    )
    _desenhar_rotas_no_eixo(
        ax_dir,
        grafo,
        rotas_otimizadas,
        f"Solução IA (K-Means + A* + 2-opt)\nTotal: {dist_otim:.1f} km | {tempo_otim:.1f} min",
    )

    fig.suptitle(
        "Comparativo Visual de Rotas — Sabor Express (Horário de Pico)",
        fontsize=14,
        fontweight="bold",
    )
    plt.tight_layout()
    fig.savefig(caminho_saida, dpi=200)
    plt.close(fig)


def plotar_eficiencia_operacional(
    rotas_manuais: List[RotaEntregador],
    rotas_otimizadas: List[RotaEntregador],
    caminho_saida: Path,
) -> None:
    """Gera gráfico de barras de impacto operacional (03_eficiencia_operacional.png)."""
    dist_manual = sum(r.distancia_total_km for r in rotas_manuais)
    dist_otim = sum(r.distancia_total_km for r in rotas_otimizadas)
    tempo_medio_manual = float(np.mean([r.tempo_total_min for r in rotas_manuais]))
    tempo_medio_otim = float(np.mean([r.tempo_total_min for r in rotas_otimizadas]))

    reducao_dist = ((dist_manual - dist_otim) / dist_manual) * 100.0
    reducao_tempo = ((tempo_medio_manual - tempo_medio_otim) / tempo_medio_manual) * 100.0

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.5), dpi=200)

    metodos = ["Manual (Atual)", "IA (K-Means + A* + 2-opt)"]
    cores = ["#e57373", "#43a047"]

    barras1 = ax1.bar(metodos, [dist_manual, dist_otim], color=cores, width=0.55, edgecolor="black")
    ax1.set_title(f"Distância Total Percorrida (-{reducao_dist:.1f}%)", fontsize=12, fontweight="bold")
    ax1.set_ylabel("Distância Total (km)")
    ax1.set_ylim(0, max(dist_manual, dist_otim) * 1.2)
    for barra in barras1:
        h = barra.get_height()
        ax1.text(barra.get_x() + barra.get_width() / 2, h + 1.5, f"{h:.1f} km", ha="center", fontweight="bold")

    barras2 = ax2.bar(metodos, [tempo_medio_manual, tempo_medio_otim], color=cores, width=0.55, edgecolor="black")
    ax2.set_title(f"Tempo Médio por Entregador (-{reducao_tempo:.1f}%)", fontsize=12, fontweight="bold")
    ax2.set_ylabel("Tempo Médio de Rota (min)")
    ax2.set_ylim(0, max(tempo_medio_manual, tempo_medio_otim) * 1.2)
    for barra in barras2:
        h = barra.get_height()
        ax2.text(barra.get_x() + barra.get_width() / 2, h + 1.5, f"{h:.1f} min", ha="center", fontweight="bold")

    fig.suptitle("Eficiência Operacional — Impacto no Negócio (Sabor Express)", fontsize=14, fontweight="bold")
    plt.tight_layout()
    fig.savefig(caminho_saida, dpi=200)
    plt.close(fig)


def plotar_eficiencia_algoritmica(
    resultados_busca: List[ResultadoBusca],
    origem: str,
    destino: str,
    caminho_saida: Path,
) -> None:
    """Gera gráfico comparativo entre BFS, DFS e A* (04_eficiencia_algoritmica.png)."""
    algoritmos = [r.algoritmo for r in resultados_busca]
    nos_exp = [r.nos_expandidos for r in resultados_busca]
    tempos_ms = [r.tempo_execucao_ms for r in resultados_busca]
    custos_min = [r.custo_tempo_min for r in resultados_busca]

    cores = ["#64b5f6", "#ffb74d", "#43a047"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), dpi=200)

    # 1. Nós expandidos
    b1 = axes[0].bar(algoritmos, nos_exp, color=cores, edgecolor="black")
    axes[0].set_title("Nós Expandidos na Busca", fontsize=11.5, fontweight="bold")
    axes[0].set_ylabel("Quantidade de Nós")
    axes[0].set_ylim(0, max(nos_exp) * 1.25)
    for b in b1:
        h = b.get_height()
        axes[0].text(b.get_x() + b.get_width() / 2, h + 0.5, f"{int(h)}", ha="center", fontweight="bold")

    # 2. Tempo de execução (ms)
    b2 = axes[1].bar(algoritmos, tempos_ms, color=cores, edgecolor="black")
    axes[1].set_title("Tempo de Processamento (ms)", fontsize=11.5, fontweight="bold")
    axes[1].set_ylabel("Tempo (ms)")
    axes[1].set_ylim(0, max(tempos_ms) * 1.25 if max(tempos_ms) > 0 else 1.0)
    for b in b2:
        h = b.get_height()
        axes[1].text(b.get_x() + b.get_width() / 2, h + max(tempos_ms) * 0.03, f"{h:.3f} ms", ha="center", fontweight="bold")

    # 3. Custo do caminho encontrado (min)
    b3 = axes[2].bar(algoritmos, custos_min, color=cores, edgecolor="black")
    axes[2].set_title("Custo do Caminho Encontrado (min)", fontsize=11.5, fontweight="bold")
    axes[2].set_ylabel("Tempo Estimado (min)")
    axes[2].set_ylim(0, max(custos_min) * 1.25)
    for b in b3:
        h = b.get_height()
        axes[2].text(b.get_x() + b.get_width() / 2, h + 0.5, f"{h:.1f} min", ha="center", fontweight="bold")

    fig.suptitle(
        f"Eficiência Algorítmica: BFS vs. DFS vs. A* (Trajeto {origem} → {destino})",
        fontsize=13.5,
        fontweight="bold",
    )
    plt.tight_layout()
    fig.savefig(caminho_saida, dpi=200)
    plt.close(fig)


def plotar_metodo_cotovelo(
    avaliacao_k: List[Dict[str, float]],
    k_escolhido: int,
    num_pedidos: int,
    caminho_saida: Path,
) -> None:
    """Gera o gráfico do Método do Cotovelo usando exclusivamente a inércia (km²)."""
    ks = [int(item["k"]) for item in avaliacao_k]
    inercias = [float(item["inercia"]) for item in avaliacao_k]

    fig, ax = plt.subplots(figsize=(9.5, 5.5), dpi=200)
    ax.plot(
        ks,
        inercias,
        marker="o",
        color="#1f77b4",
        linewidth=2.4,
        markersize=8,
        label="Inércia (km²)",
    )

    # Destaca o ponto de cotovelo escolhido (k = num_entregadores)
    if k_escolhido in ks:
        idx = ks.index(k_escolhido)
        inercia_k = inercias[idx]
        ax.axvline(
            x=k_escolhido,
            color="#d32f2f",
            linestyle="--",
            linewidth=1.6,
            alpha=0.8,
        )
        ax.scatter(
            [k_escolhido],
            [inercia_k],
            color="#d32f2f",
            s=150,
            zorder=5,
            edgecolors="black",
            label=f"Escolha (Cotovelo): k = {k_escolhido} ({inercia_k:.2f} km²)",
        )
        ax.annotate(
            f"k = {k_escolhido} entregadores\nInércia = {inercia_k:.2f} km²",
            xy=(k_escolhido, inercia_k),
            xytext=(k_escolhido + 0.45, inercia_k + max(inercias) * 0.12),
            fontsize=10,
            fontweight="bold",
            color="#b71c1c",
            arrowprops={"arrowstyle": "->", "color": "#d32f2f", "lw": 1.5},
            bbox={"boxstyle": "round,pad=0.35", "facecolor": "#ffebee", "edgecolor": "#d32f2f"},
        )

    for k, inercia in zip(ks, inercias):
        if k != k_escolhido:
            ax.annotate(
                f"{inercia:.1f}",
                (k, inercia),
                textcoords="offset points",
                xytext=(0, 9),
                ha="center",
                fontsize=8.5,
                color="#37474f",
            )

    ax.set_title(
        f"Método do Cotovelo (K-Means) para {num_pedidos} Pedidos — Escolha do Número de Entregadores (k)",
        fontsize=12.5,
        fontweight="bold",
    )
    ax.set_xlabel("Número de Entregadores / Clusters (k)", fontsize=11)
    ax.set_ylabel("Inércia — Soma das Distâncias Quadráticas (km²)", fontsize=11)
    ax.set_xticks(ks)
    ax.set_ylim(0, max(inercias) * 1.15)
    ax.legend(loc="upper right", frameon=True)
    plt.tight_layout()
    fig.savefig(caminho_saida, dpi=200)
    plt.close(fig)


def plotar_silhueta_por_k(
    avaliacao_k: List[Dict[str, float]],
    k_escolhido: int,
    num_pedidos: int,
    caminho_saida: Path,
) -> None:
    """Gera o gráfico do Índice de Silhueta variando conforme o número de clusters (k >= 2)."""
    pontos_validos = [item for item in avaliacao_k if int(item["k"]) >= 2]
    ks = [int(item["k"]) for item in pontos_validos]
    silhuetas = [float(item["silhueta"]) for item in pontos_validos]

    fig, ax = plt.subplots(figsize=(9.5, 5.5), dpi=200)
    ax.plot(
        ks,
        silhuetas,
        marker="s",
        color="#2e7d32",
        linewidth=2.4,
        markersize=8,
        label="Índice de Silhueta",
    )

    if k_escolhido in ks:
        idx = ks.index(k_escolhido)
        sil_k = silhuetas[idx]
        ax.axvline(
            x=k_escolhido,
            color="#d32f2f",
            linestyle="--",
            linewidth=1.6,
            alpha=0.8,
        )
        ax.scatter(
            [k_escolhido],
            [sil_k],
            color="#d32f2f",
            s=150,
            zorder=5,
            edgecolors="black",
            label=f"Configuração Adotada: k = {k_escolhido} ({sil_k:.3f})",
        )
        ax.annotate(
            f"k = {k_escolhido} entregadores\nSilhueta = {sil_k:.3f}",
            xy=(k_escolhido, sil_k),
            xytext=(k_escolhido + 0.45, sil_k - 0.045),
            fontsize=10,
            fontweight="bold",
            color="#b71c1c",
            arrowprops={"arrowstyle": "->", "color": "#d32f2f", "lw": 1.5},
            bbox={"boxstyle": "round,pad=0.35", "facecolor": "#ffebee", "edgecolor": "#d32f2f"},
        )

    for k, sil in zip(ks, silhuetas):
        if k != k_escolhido:
            ax.annotate(
                f"{sil:.3f}",
                (k, sil),
                textcoords="offset points",
                xytext=(0, 9),
                ha="center",
                fontsize=8.5,
                color="#37474f",
            )

    ax.set_title(
        f"Índice de Silhueta (K-Means) para {num_pedidos} Pedidos — Variação por Número de Clusters (k)",
        fontsize=12.5,
        fontweight="bold",
    )
    ax.set_xlabel("Número de Entregadores / Clusters (k)", fontsize=11)
    ax.set_ylabel("Índice de Silhueta ([-1, 1])", fontsize=11)
    ax.set_xticks(ks)
    ax.set_ylim(0, min(1.0, max(silhuetas) * 1.28))
    ax.legend(loc="upper right", frameon=True)
    plt.tight_layout()
    fig.savefig(caminho_saida, dpi=200)
    plt.close(fig)
