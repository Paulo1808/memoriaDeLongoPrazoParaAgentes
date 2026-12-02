"""Captura o Streamlit real com Playwright e Edge instalados no host Windows."""
import os
from pathlib import Path
from uuid import uuid4

import requests
from playwright.sync_api import expect, sync_playwright

API = "http://127.0.0.1:8000"
HEADERS = {"X-API-Key": "dev-key-joao"}
SAIDA = Path(__file__).parent / "capturas"


def main() -> None:
    SAIDA.mkdir(exist_ok=True)
    perfil = f"Perfil sintético {uuid4().hex[:8]} prefere chá verde."
    with sync_playwright() as playwright:
        navegador = playwright.chromium.launch(channel="msedge")
        pagina = navegador.new_page(viewport={"width": 1440, "height": 900})
        pagina.goto(os.getenv("MEMORYAI_UI_URL", "http://127.0.0.1:8501"))
        expect(pagina.get_by_role("heading", name="Configurações")).to_be_visible()
        menu = pagina.locator('[data-testid="stSidebar"]')
        busca = menu.get_by_label("Buscar por texto")
        busca.fill(perfil)
        busca.press("Enter")
        expect(menu.get_by_text("Nenhuma memória encontrada.")).to_be_visible()
        pagina.screenshot(path=SAIDA / "01-busca-vazia.png")

        menu.get_by_text("Adicionar memória manualmente").click()
        menu.get_by_role("button", name="Salvar memória").click()
        expect(menu.get_by_text("Digite um conteúdo válido.")).to_be_visible()
        pagina.screenshot(path=SAIDA / "02-validacao.png")
        menu.get_by_label("Conteúdo", exact=True).fill(perfil)
        menu.get_by_role("button", name="Salvar memória").click()

        try:
            item = menu.get_by_text(f"[GERAL] {perfil}", exact=True)
            expect(item).to_be_visible(timeout=15_000)
            item.click()
            pagina.screenshot(path=SAIDA / "03-memoria-salva.png")

            menu.get_by_role("combobox").first.click()
            pagina.get_by_role("option", name="dev-key-maria").click()
            expect(item).to_have_count(0)
            expect(menu.get_by_text("Nenhuma memória encontrada.")).to_be_visible()
            pagina.screenshot(path=SAIDA / "04-outra-conta.png")

            menu.get_by_role("combobox").first.click()
            pagina.get_by_role("option", name="dev-key-joao").click()
            expect(item).to_be_visible()
            excluir = menu.get_by_role("button", name="🗑️ Esquecer", exact=True)
            if not excluir.is_visible():
                item.click()
            excluir.click()
            expect(item).to_have_count(0)
            expect(menu.get_by_text("Nenhuma memória encontrada.")).to_be_visible()
            pagina.screenshot(path=SAIDA / "05-memoria-excluida.png")
        finally:
            resultado = requests.get(f"{API}/memories", headers=HEADERS,
                                     params={"q": perfil}, timeout=10)
            resultado.raise_for_status()
            for memoria in resultado.json():
                if memoria["content"] == perfil:
                    requests.delete(f"{API}/memories/{memoria['id']}",
                                    headers=HEADERS, timeout=10).raise_for_status()
            navegador.close()


if __name__ == "__main__":
    main()
