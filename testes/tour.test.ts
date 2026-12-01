/* O tour (design/tour.md): o convite de ?tour=1, a carga só depois do clique, &t= no meio,
 * o fim sem erro e o Esc que devolve o estado de antes. */
import { afterAll, beforeAll, describe, expect, test } from "bun:test";
import { type Browser } from "playwright";
import { ESCOLHIDOS, LENTO, MOTORES, abre, fecha, roda } from "./comum";

const ESTADO = "return JSON.stringify({ ...T.est, desligadas: [...T.est.desligadas], abertas: [...T.est.abertas] })";

for (const motor of ESCOLHIDOS) {
  describe(motor, () => {
    let nav: Browser;
    beforeAll(async () => { nav = await MOTORES[motor].launch(); }, LENTO);
    afterAll(async () => { await nav?.close(); });

    test("?tour=1 abre o convite, sai do endereço e não baixa nada antes do clique", async () => {
      const x = await abre(nav, "?tour=1&t=112");
      const p = x.p;
      expect(await p.isVisible("#tour-convite")).toBe(true);
      expect(p.url()).not.toContain("tour");
      // sem parâmetros sobrando, a página abre na lavoura principal, como sempre
      expect(await roda<boolean>(p, "return T.est.disputa")).toBe(true);
      expect(await roda<boolean>(p, "return !!T.SOB.terra || !!T.SOB.fogo")).toBe(false);
      // &t=112: as cenas anteriores passam na hora, e o fim chega em poucos segundos
      await p.click("#tour-convite button");
      await p.waitForFunction(() => (window as any).tour.cena() === 9 && document.getElementById("tour-frase")!.textContent!.includes("Agora é com você"), null, { timeout: 60_000 });
      // o salto deixa o painel da cena do fogo ainda sumindo: espera a transição
      await p.waitForFunction(() => getComputedStyle(document.querySelector(".painel")!).opacity === "0", null, { timeout: 3000 });
      // o filme inteiro, com a saída, cabe em 2 minutos
      expect(await p.evaluate(() => (window as any).tour.total())).toBeLessThanOrEqual(119_300);
      await p.waitForFunction(() => !(window as any).tour.ativo(), null, { timeout: 60_000 });
      // antes do clique vale o estado de abertura: o último ano da PAM
      expect(await roda<string>(p, "return T.est.modo + T.est.disputa + (T.est.ano === T.M.anos.pam)")).toBe("pamtruetrue");
      expect(p.url()).not.toContain("tour");
      expect(x.erros).toEqual([]);
      await fecha(x);
    }, LENTO);

    // o WebKit do Playwright não toca áudio sem tela: lá, só confere o botão
    test("♪ liga o som fora do tour, M desliga, e ele dorme com o mapa parado", async () => {
      const x = await abre(nav, "");
      const p = x.p;
      expect(await p.isVisible("#btSom")).toBe(true);
      await p.click("#btSom");
      expect(await p.getAttribute("#btSom", "aria-pressed")).toBe("true");
      expect(await p.evaluate(() => (window as any).tour.somAmbiente())).toBe(true);
      if (motor !== "webkit") {
        // sobe e para em 0,22, abaixo do tour (0,5). Antes do 1º quadro de áudio, .value lê o padrão (1)
        await p.waitForFunction(() => { const g = (window as any).tour.ganho(); return g > 0.2 && g < 0.25; }, null, { timeout: 8000 });
      }
      await p.keyboard.press("m");
      expect(await p.getAttribute("#btSom", "aria-pressed")).toBe("false");
      expect(await p.evaluate(() => (window as any).tour.somAmbiente())).toBe(false);
      expect(x.erros).toEqual([]);
      await fecha(x);
    }, LENTO);

    test("os números das legendas saem dos blocos", async () => {
      const x = await abre(nav, "");
      const p = x.p;
      // começa em t segundos e espera a frase que casa com re (o texto vem dos blocos)
      const confere = async (t: number, re: RegExp) => {
        await p.evaluate(s => { (window as any).tour.iniciar(s); }, t);  // sem esperar o filme
        await p.waitForFunction(r => new RegExp(r).test(document.getElementById("tour-frase")!.textContent || ""), re.source, { timeout: 30_000 });
        await p.keyboard.press("Escape");
        await p.waitForFunction(() => !(window as any).tour.ativo());
      };
      // as referências estão em design/achados.md (parquets do pipeline)
      await confere(31, /De 5,1 para 46,2 milhões de hectares/);
      await confere(38, /^600 mil hectares de soja: a maior área do país/);
      await confere(87, /nova alta em 2022 \(28 mil\) e 15,6 mil em 2025, o menor da série/);
      await confere(60, /De 9\d para 238 milhões de cabeças/);
      await confere(99, /278 mil focos de calor, o maior número desde 2010/);
      expect(x.erros).toEqual([]);
      await fecha(x);
    }, LENTO);

    test("Esc devolve fonte, culturas, ano e ficha; o mapa fica onde a câmera estava", async () => {
      const x = await abre(nav, "?f=sat&c=cana&a=2003&mun=3550308");
      const p = x.p;
      const antes = await roda<string>(p, ESTADO);
      await p.click("#btTour");
      await p.waitForFunction(() => (window as any).tour.cena() >= 1, null, { timeout: 60_000 });
      await p.keyboard.press("Escape");
      await p.waitForFunction(() => !(window as any).tour.ativo());
      expect(await roda<string>(p, ESTADO)).toBe(antes);
      expect(await p.isVisible("#ficha.aberta")).toBe(true);
      expect(await p.isHidden("#tour-convite")).toBe(true);
      await p.waitForTimeout(1000);
      expect(await p.isHidden("#tour")).toBe(true);
      expect(new URL(p.url()).searchParams.get("f")).toBe("sat");
      expect(x.erros).toEqual([]);
      await fecha(x);
    }, LENTO);
  });
}
