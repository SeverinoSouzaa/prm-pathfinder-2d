"""Servidor HTTP leve em Python puro para o Visualizador Web do PRM Pathfinder 2D.

Usa exclusivamente a biblioteca padrao do Python (http.server, json, csv,
urllib.parse) e invoca diretamente os modulos reais do projeto:
    mapa.py -> grafo.py -> prm.py -> buscas.py -> resultados/

Zero dependencias externas adicionais (mantem requirements.txt intacto).

Execucao:
    .venv/bin/python visualizador_web/servidor.py
    # ou especificando porta:
    .venv/bin/python visualizador_web/servidor.py --porta 8080
"""

from __future__ import annotations

import argparse
import csv
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import sys
from typing import Any
from urllib.parse import parse_qs, urlparse

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
DIR_STATIC = Path(__file__).resolve().parent / "static"
DIR_RESULTADOS = RAIZ_PROJETO / "resultados"

if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))

from buscas import contar_componentes_conexos, executar_todas_buscas  # noqa: E402
from mapa import gerar_mapa  # noqa: E402
from prm import ID_INICIO, ID_OBJETIVO, construir_prm  # noqa: E402


def _parse_int(params: dict[str, list[str]], chave: str, padrao: int, minimo: int, maximo: int) -> int:
    bruto = params.get(chave, [str(padrao)])[0]
    valor = int(bruto)
    if valor < minimo or valor > maximo:
        raise ValueError(f"Parametro '{chave}' fora da faixa [{minimo}, {maximo}]: {valor}")
    return valor


def _parse_float(
    params: dict[str, list[str]],
    chave: str,
    padrao: float,
    minimo: float,
    maximo: float,
) -> float:
    bruto = params.get(chave, [str(padrao)])[0]
    valor = float(bruto)
    if valor < minimo or valor > maximo:
        raise ValueError(f"Parametro '{chave}' fora da faixa [{minimo}, {maximo}]: {valor}")
    return valor


def executar_payload_cenario(
    seed: int = 102,
    num_amostras: int = 100,
    k: int = 5,
    inicio: tuple[float, float] = (5.0, 5.0),
    objetivo: tuple[float, float] = (95.0, 95.0),
    num_obstaculos: int = 10,
) -> dict[str, Any]:
    """Executa o pipeline real (mapa -> grafo -> prm -> buscas) e serializa para JSON."""
    mapa = gerar_mapa(
        seed=seed,
        inicio=inicio,
        objetivo=objetivo,
        num_obstaculos=num_obstaculos,
    )
    prm = construir_prm(mapa, num_amostras=num_amostras, k=k)
    g = prm.grafo
    buscas = executar_todas_buscas(g, ID_INICIO, ID_OBJETIVO)
    componentes = contar_componentes_conexos(g)

    vertices_lista = []
    for vid in sorted(g.vertices()):
        x, y = g.coordenada(vid)
        tipo = "inicio" if vid == ID_INICIO else ("objetivo" if vid == ID_OBJETIVO else "amostra")
        vertices_lista.append(
            {
                "id": vid,
                "x": round(x, 4),
                "y": round(y, 4),
                "grau": g.grau(vid),
                "tipo": tipo,
            }
        )

    arestas_lista = [
        {"u": u, "v": v, "peso": round(peso, 4)}
        for u, v, peso in g.arestas()
    ]

    lista_adj_dict = {
        str(vid): [[viz, round(peso, 4)] for viz, peso in g.vizinhos(vid)]
        for vid in sorted(g.vertices())
    }

    buscas_serializadas: dict[str, Any] = {}
    for nome in ("BFS", "DFS", "Dijkstra"):
        r = buscas[nome]
        arestas_caminho = []
        for idx in range(len(r.caminho) - 1):
            u, v = r.caminho[idx], r.caminho[idx + 1]
            peso = g.peso_aresta(u, v)
            arestas_caminho.append(
                {
                    "u": u,
                    "v": v,
                    "peso": round(peso, 4) if peso is not None else 0.0,
                }
            )
        buscas_serializadas[nome] = {
            "algoritmo": r.algoritmo,
            "encontrou_caminho": r.encontrou_caminho,
            "vertices_visitados": r.vertices_visitados,
            "num_vertices_caminho": r.num_vertices_caminho,
            "num_arestas_caminho": r.num_arestas_caminho,
            "distancia_total": round(r.distancia_total, 4) if r.distancia_total is not None else None,
            "tempo_execucao_ms": round(r.tempo_execucao * 1000.0, 4),
            "ordem_visita": r.ordem_visita,
            "caminho": r.caminho,
            "arestas_caminho": arestas_caminho,
        }

    return {
        "mapa": {
            "largura": mapa.largura,
            "altura": mapa.altura,
            "seed": mapa.seed,
            "inicio": [mapa.inicio[0], mapa.inicio[1]],
            "objetivo": [mapa.objetivo[0], mapa.objetivo[1]],
            "tentativas_geracao": mapa.tentativas_geracao,
            "taxa_ocupacao_pct": round(mapa.taxa_ocupacao_aproximada() * 100.0, 2),
            "valido_grade": mapa.validar_alcancabilidade(),
            "obstaculos": [
                {"id": f"O{idx}", **obs.para_dict()}
                for idx, obs in enumerate(mapa.obstaculos, start=1)
            ],
        },
        "prm": {
            "seed_prm": prm.seed,
            "num_amostras": prm.num_amostras,
            "k": prm.k,
            "id_inicio": ID_INICIO,
            "id_objetivo": ID_OBJETIVO,
            "num_vertices": g.num_vertices,
            "num_arestas": g.num_arestas,
            "grau_medio": round(g.grau_medio(), 4),
            "densidade": round(g.densidade(), 6),
            "componentes_conexos": componentes,
            "amostras_rejeitadas": prm.amostras_rejeitadas,
            "taxa_rejeicao_pct": round(prm.taxa_rejeicao_amostras * 100.0, 2),
            "conexoes_testadas": prm.conexoes_testadas,
            "conexoes_bloqueadas": prm.conexoes_bloqueadas,
            "taxa_colisao_pct": round(prm.taxa_colisao_arestas * 100.0, 2),
            "tempo_construcao_ms": round(prm.tempo_construcao * 1000.0, 4),
        },
        "grafo": {
            "vertices": vertices_lista,
            "arestas": arestas_lista,
            "lista_adjacencia": lista_adj_dict,
        },
        "buscas": buscas_serializadas,
    }


def carregar_payload_experimentos(dir_resultados: Path = DIR_RESULTADOS) -> dict[str, Any]:
    """Carrega o JSON consolidado, os dados brutos multi-mapa e o catalogo de figuras oficiais."""
    arq_json = dir_resultados / "dados" / "resumo_experimentos.json"
    if not arq_json.exists():
        raise FileNotFoundError(
            "Arquivo resultados/dados/resumo_experimentos.json nao encontrado. "
            "Execute 'python main.py --experimentos' primeiro."
        )

    dados = json.loads(arq_json.read_text(encoding="utf-8"))

    # Anexa o detalhamento das 20 execucoes individuais (5 mapas x 4 N)
    arq_bruto = dir_resultados / "dados" / "exp2_multimapa_escalabilidade_N_bruto.csv"
    detalhe_20: list[dict[str, Any]] = []
    if arq_bruto.exists():
        with arq_bruto.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                detalhe_20.append(row)

    # Lista organizada das figuras oficiais existentes
    figuras: dict[str, list[dict[str, str]]] = {
        "cenario_base": [],
        "rastreabilidade": [],
        "experimentos": [],
    }
    dir_fig = dir_resultados / "figuras"
    for grupo in ("cenario_base", "rastreabilidade", "experimentos"):
        pasta = dir_fig / grupo
        if pasta.exists():
            for arq in sorted(pasta.glob("*.png")):
                figuras[grupo].append(
                    {
                        "nome": arq.name,
                        "url": f"/figuras/{grupo}/{arq.name}",
                    }
                )

    return {
        **dados,
        "exp2_multimapa_bruto": detalhe_20,
        "figuras": figuras,
    }


class ManipuladorVisualizador(BaseHTTPRequestHandler):
    """Manipulador HTTP servindo a API JSON e os arquivos estaticos do visualizador."""

    def log_message(self, format: str, *args: Any) -> None:
        # Log limpo no terminal sem poluicao excessiva
        sys.stdout.write(f"[web] {self.address_string()} - {format % args}\n")

    def _enviar_json(self, dados: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _enviar_arquivo_seguro(self, base_dir: Path, rel_path: str) -> None:
        alvo = (base_dir / rel_path).resolve()
        try:
            alvo.relative_to(base_dir.resolve())
        except ValueError:
            self.send_error(HTTPStatus.FORBIDDEN, "Acesso negado.")
            return

        if not alvo.exists() or not alvo.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Arquivo nao encontrado.")
            return

        tipo_mime, _ = mimetypes.guess_type(str(alvo))
        conteudo = alvo.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", tipo_mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(conteudo)))
        self.end_headers()
        self.wfile.write(conteudo)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        rota = parsed.path

        if rota in ("/", "/index.html"):
            self._enviar_arquivo_seguro(DIR_STATIC, "index.html")
            return

        if rota.startswith("/static/"):
            self._enviar_arquivo_seguro(DIR_STATIC, rota.removeprefix("/static/"))
            return

        if rota.startswith("/figuras/"):
            self._enviar_arquivo_seguro(DIR_RESULTADOS / "figuras", rota.removeprefix("/figuras/"))
            return

        if rota == "/api/executar":
            try:
                params = parse_qs(parsed.query)
                seed = _parse_int(params, "seed", 102, 0, 999999)
                amostras = _parse_int(params, "amostras", 100, 0, 1000)
                k = _parse_int(params, "k", 5, 0, 50)
                obstaculos = _parse_int(params, "obstaculos", 10, 0, 30)
                sx = _parse_float(params, "sx", 5.0, 0.0, 100.0)
                sy = _parse_float(params, "sy", 5.0, 0.0, 100.0)
                gx = _parse_float(params, "gx", 95.0, 0.0, 100.0)
                gy = _parse_float(params, "gy", 95.0, 0.0, 100.0)

                payload = executar_payload_cenario(
                    seed=seed,
                    num_amostras=amostras,
                    k=k,
                    inicio=(sx, sy),
                    objetivo=(gx, gy),
                    num_obstaculos=obstaculos,
                )
                self._enviar_json(payload)
            except (ValueError, RuntimeError) as exc:
                self._enviar_json({"erro": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            return

        if rota == "/api/experimentos":
            try:
                payload = carregar_payload_experimentos()
                self._enviar_json(payload)
            except FileNotFoundError as exc:
                self._enviar_json({"erro": str(exc)}, status=HTTPStatus.NOT_FOUND)
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Rota nao encontrada.")


def iniciar_servidor(host: str = "127.0.0.1", porta: int = 8000) -> None:
    """Inicia o servidor HTTP multithread para o visualizador cientifico."""
    servidor = ThreadingHTTPServer((host, porta), ManipuladorVisualizador)
    print("=" * 72)
    print("  PRM PATHFINDER 2D — VISUALIZADOR WEB CIENTIFICO (Python stdlib)")
    print("=" * 72)
    print(f"  Acesse no navegador: http://{host}:{porta}")
    print("  Backend real ativo : mapa.py + grafo.py + prm.py + buscas.py")
    print("  Pressione Ctrl+C para encerrar.")
    print("=" * 72)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando visualizador web...")
    finally:
        servidor.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor do Visualizador Web PRM Pathfinder 2D.")
    parser.add_argument("--host", default="127.0.0.1", help="Endereco de escuta (padrao: 127.0.0.1).")
    parser.add_argument("--porta", type=int, default=8000, help="Porta HTTP (padrao: 8000).")
    args = parser.parse_args()
    iniciar_servidor(host=args.host, porta=args.porta)


if __name__ == "__main__":
    main()
