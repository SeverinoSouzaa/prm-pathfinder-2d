"""Testes unitarios e de integracao para experimentos.py e main.py."""

import csv
import json
from pathlib import Path

from experimentos import (
    executar_cenario,
    experimento_mapa_base,
    experimento_multimapa_n,
    experimento_sensibilidade_k,
    exportar_tabelas,
    salvar_csv,
    salvar_json,
)
from main import main
from mapa import gerar_mapa
from visualizacao import plotar_mosaico_mapas


class TestExperimentos:
    def test_executar_cenario_retorna_todas_metricas_secao_16(self) -> None:
        mapa = gerar_mapa(seed=102)
        res = executar_cenario(mapa, num_amostras=50, k=5)

        chaves_obrigatorias = {
            "seed_mapa", "seed_prm", "N", "k",
            "vertices", "arestas", "grau_medio", "componentes",
            "encontrou_caminho",
            "visitados_bfs", "visitados_dfs", "visitados_dijkstra",
            "vertices_cam_bfs", "vertices_cam_dfs", "vertices_cam_dijkstra",
            "arestas_cam_bfs", "arestas_cam_dfs", "arestas_cam_dijkstra",
            "dist_bfs", "dist_dfs", "dist_dijkstra",
            "tempo_construcao_ms", "tempo_bfs_ms", "tempo_dfs_ms", "tempo_dijkstra_ms",
        }
        assert chaves_obrigatorias.issubset(res.keys())
        assert res["vertices"] == 52
        assert res["encontrou_caminho"] is True
        assert res["dist_dijkstra"] <= res["dist_bfs"] + 1e-6
        assert res["arestas_cam_bfs"] <= res["arestas_cam_dfs"]

    def test_experimentos_reduzidos_e_exportacoes(self, tmp_path: Path) -> None:
        exp1 = experimento_mapa_base(seed=102, valores_n=(30, 60), k=5)
        bruto_n, resumo_n = experimento_multimapa_n(seeds=(101, 102), valores_n=(30, 60), k=5)
        bruto_k, resumo_k = experimento_sensibilidade_k(seeds=(101, 102), num_amostras=40, valores_k=(2, 5))

        assert len(exp1) == 2
        assert len(bruto_n) == 4 and len(resumo_n) == 2
        assert len(bruto_k) == 4 and len(resumo_k) == 2

        # Taxa de sucesso deve estar entre 0 e 100
        for item in resumo_n + resumo_k:
            assert 0.0 <= item["taxa_sucesso_pct"] <= 100.0

        # Exportacao CSV, JSON e Tabelas MD/LaTeX
        arq_csv = salvar_csv(exp1, tmp_path / "exp1.csv")
        arq_json = salvar_json({"exp1": exp1}, tmp_path / "resumo.json")
        exportar_tabelas(exp1, bruto_n, resumo_n, resumo_k, tmp_path / "tabelas")

        with arq_csv.open(encoding="utf-8") as f:
            linhas = list(csv.DictReader(f))
        assert len(linhas) == 2
        assert json.loads(arq_json.read_text(encoding="utf-8"))["exp1"][0]["N"] == 30

        for nome in (
            "tabela_01_comparacao_buscas_seed102",
            "tabela_02_exp1_mapa_base_seed102",
            "tabela_03_exp2_multimapa_N",
            "tabela_04_exp3_sensibilidade_k",
        ):
            md_txt = (tmp_path / "tabelas" / f"{nome}.md").read_text(encoding="utf-8")
            # Nao deve haver '|V|' ou '|E|' solto quebrando colunas Markdown
            assert "|V|" not in md_txt and "|E|" not in md_txt
            tex = (tmp_path / "tabelas" / f"{nome}.tex").read_text(encoding="utf-8")
            assert r"\begin{table}" in tex and r"\bottomrule" in tex

    def test_mosaico_mapas(self, tmp_path: Path) -> None:
        mapas = [gerar_mapa(seed=s) for s in (101, 102, 103)]
        arq = tmp_path / "mosaico.png"
        plotar_mosaico_mapas(mapas, caminho_arquivo=arq, dpi=100)
        assert arq.exists() and arq.stat().st_size > 1000


class TestMainCLI:
    def test_main_terminal_custom_sem_figuras(self, capsys) -> None:
        codigo = main([
            "--seed", "103",
            "--amostras", "40",
            "--k", "5",
            "--inicio", "10", "10",
            "--objetivo", "90", "90",
            "--mostrar-adj", "3",
            "--mostrar-visitas",
            "--sem-figuras",
        ])
        assert codigo == 0
        saida = capsys.readouterr().out
        assert "seed=103" in saida
        assert "BFS" in saida and "DFS" in saida and "Dijkstra" in saida
        assert "Caminhos Reconstruidos:" in saida
        assert "Ordem Completa de Visitacao dos Vertices:" in saida
        assert "0 ->" in saida

    def test_main_salva_figuras_em_diretorio_customizado(self, tmp_path: Path) -> None:
        dir_out = tmp_path / "defesa_live"
        codigo = main([
            "--seed", "102",
            "--amostras", "30",
            "--k", "5",
            "--rotulos",
            "--saida", str(dir_out),
        ])
        assert codigo == 0
        for nome in ("01_mapa.png", "02_prm.png", "03_bfs.png", "04_dfs.png", "05_dijkstra.png", "06_comparativo.png"):
            assert (dir_out / nome).exists()
