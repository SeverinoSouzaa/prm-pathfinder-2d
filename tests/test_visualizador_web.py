"""Testes unitarios e de integracao HTTP para o visualizador web cientifico."""

from __future__ import annotations

from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
import threading
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

import pytest

from visualizador_web.servidor import (
    ManipuladorVisualizador,
    carregar_payload_experimentos,
    executar_payload_cenario,
)

# Opener sem proxy para conectar diretamente ao loopback local (127.0.0.1)
_OPEN_DIRETO = build_opener(ProxyHandler({})).open


@pytest.fixture(scope="module")
def servidor_http():
    """Sobe o servidor real em porta efemera (0) numa thread daemon para testes."""
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), ManipuladorVisualizador)
    porta = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield ("127.0.0.1", porta, f"http://127.0.0.1:{porta}")
    httpd.shutdown()
    httpd.server_close()


def test_payload_cenario_base_seed102():
    payload = executar_payload_cenario(seed=102, num_amostras=100, k=5)
    assert payload["mapa"]["seed"] == 102
    assert payload["prm"]["seed_prm"] == 1102
    assert payload["prm"]["num_vertices"] == 102
    assert payload["prm"]["num_arestas"] == 298
    assert payload["prm"]["componentes_conexos"] == 1

    # Garante fidelidade com os numeros oficiais do cenario base
    bfs = payload["buscas"]["BFS"]
    dfs = payload["buscas"]["DFS"]
    dijk = payload["buscas"]["Dijkstra"]

    assert bfs["encontrou_caminho"] is True
    assert dfs["encontrou_caminho"] is True
    assert dijk["encontrou_caminho"] is True
    assert bfs["num_arestas_caminho"] == 14
    assert dfs["num_arestas_caminho"] == 29
    assert dijk["num_arestas_caminho"] == 15
    assert dijk["distancia_total"] < bfs["distancia_total"] < dfs["distancia_total"]
    assert len(bfs["ordem_visita"]) == bfs["vertices_visitados"]
    assert len(dfs["ordem_visita"]) == dfs["vertices_visitados"]
    assert len(dijk["ordem_visita"]) == dijk["vertices_visitados"]


def test_payload_seed101_bolsao_sem_caminho():
    payload = executar_payload_cenario(seed=101, num_amostras=100, k=5)
    assert payload["prm"]["seed_prm"] == 1101
    assert payload["buscas"]["BFS"]["encontrou_caminho"] is False
    assert payload["buscas"]["Dijkstra"]["distancia_total"] is None


def test_payload_experimentos_oficiais():
    exp = carregar_payload_experimentos()
    assert len(exp["exp1_mapa_base_seed102"]) == 4
    assert len(exp["exp2_multimapa_resumo_N"]) == 4
    assert len(exp["exp3_multimapa_resumo_k"]) == 5
    assert len(exp["exp2_multimapa_bruto"]) == 20
    assert len(exp["figuras"]["cenario_base"]) == 6
    assert len(exp["figuras"]["rastreabilidade"]) == 3
    assert len(exp["figuras"]["experimentos"]) == 9


def test_rotas_estaticas_e_api_http(servidor_http):
    _, _, base_url = servidor_http

    # 1. Pagina principal HTML
    with _OPEN_DIRETO(f"{base_url}/") as resp:
        assert resp.status == 200
        html = resp.read().decode("utf-8")
        assert "Planejamento de Caminhos com Roadmap Probabilístico (PRM)" in html
        assert "/static/assets/logo-grafo.png" in html
        assert "/static/canvas_prm.js" in html

    # 2. Arquivos estaticos JS, CSS e logo personalizada
    for path in ("/static/styles.css", "/static/canvas_prm.js", "/static/app.js"):
        with _OPEN_DIRETO(f"{base_url}{path}") as resp:
            assert resp.status == 200
            assert len(resp.read()) > 500

    with _OPEN_DIRETO(f"{base_url}/static/assets/logo-grafo.png") as resp:
        assert resp.status == 200
        assert resp.headers.get("Content-Type") == "image/png"
        assert resp.read(8).startswith(b"\x89PNG")

    # 3. API /api/executar
    with _OPEN_DIRETO(f"{base_url}/api/executar?seed=102&amostras=100&k=5") as resp:
        assert resp.status == 200
        data = json.loads(resp.read().decode("utf-8"))
        assert data["prm"]["num_arestas"] == 298
        assert "0" in data["grafo"]["lista_adjacencia"]

    # 4. API /api/experimentos
    with _OPEN_DIRETO(f"{base_url}/api/experimentos") as resp:
        assert resp.status == 200
        exp = json.loads(resp.read().decode("utf-8"))
        assert len(exp["exp1_mapa_base_seed102"]) == 4

    # 5. Figura oficial servida como PNG
    with _OPEN_DIRETO(f"{base_url}/figuras/cenario_base/01_mapa.png") as resp:
        assert resp.status == 200
        assert resp.headers.get("Content-Type") == "image/png"
        assert resp.read(8).startswith(b"\x89PNG")


def test_tratamento_erros_e_seguranca_http(servidor_http):
    host, porta, base_url = servidor_http

    # Parametro invalido -> 400
    with pytest.raises(HTTPError) as exc_bad:
        _OPEN_DIRETO(f"{base_url}/api/executar?seed=-5")
    assert exc_bad.value.code == 400

    # Rota inexistente -> 404
    with pytest.raises(HTTPError) as exc_404:
        _OPEN_DIRETO(f"{base_url}/rota-que-nao-existe")
    assert exc_404.value.code == 404

    # Tentativa de path traversal -> 403
    conn = HTTPConnection(host, porta)
    try:
        conn.request("GET", "/static/../../mapa.py")
        resp = conn.getresponse()
        resp.read()
        assert resp.status == 403
    finally:
        conn.close()
