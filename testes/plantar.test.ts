/* "O que plantar aqui", comparação com pares, relatório para imprimir e mapa embutível. */
import { afterAll, beforeAll, describe, expect, test } from "bun:test";
import { type Browser } from "playwright";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { ESCOLHIDOS, FIXTURE, LENTO, MOTORES, RAIZ, abre, fecha, roda } from "./comum";

const F = FIXTURE.plantar;
const perto = (a: number, b: number, tol = 0.011) => expect(Math.abs(a / b - 1)).toBeLessThan(tol);

for (const motor of ESCOLHIDOS) {
  describe(motor, () => {
    let nav: Browser;
    beforeAll(async () => { nav = await MOTORES[motor].launch(); }, LENTO);
    afterAll(async () => { await nav?.close(); });

    test("o que plantar em Nova Friburgo: vizinhos, R$/m², R$/kg, série curta, ordem e links", async () => {
      const x = await abre(nav, "?mun=" + F.mun);
      // a ficha não baixa o bloco: oferece o botão
      expect(await roda<boolean>(x.p, "return !!T.SOB.plantar")).toBe(false);
      await x.p.click(".carrega-plantar");
      await x.p.waitForFunction(() => { const S = (window as any).__T.SOB; return S.plantar && S.calend && document.querySelector(".pares"); }, null, { timeout: 60_000 });
      const d = await roda<any>(x.p, `const d = T.dadosPlantar(T.est.mun); return { viz: d.viz.map(v => T.M.mun.nome[v]).sort(),
        l: d.lista.map(e => ({ nome: T.ITENS[e.i].nome, aqui: e.aqui, vm2: e.vm2, ref: e.ref.m2, pequena: e.pequena, meses: e.meses, cores: e.viz.length })) }`);
      expect(d.viz).toEqual(F.vizinhos);
      for (const v of ["Bom Jardim", "Sumidouro", "Teresópolis", "Casimiro de Abreu"]) expect(d.viz).toContain(v);
      const de = (n: string) => d.l.find((l: any) => l.nome === n);
      perto(de("Morango").aqui.m2, F.morango.m2); perto(de("Morango").aqui.kg, F.morango.kg);
      perto(de("Tomate").aqui.m2, F.tomate.m2); perto(de("Tomate").aqui.kg, F.tomate.kg);
      expect(de("Morango").aqui.anos).toBeLessThanOrEqual(2);
      expect(de("Tomate").aqui.anos).toBeGreaterThan(2);
      expect(de("Tomate").meses.planta.length).toBeGreaterThan(2);
      expect(de("Morango").aqui.tArea).toBe(0);      // sem série não há tendência
      expect(de("Tomate").aqui.tArea).toBeGreaterThan(0);
      // por R$/m², com as áreas pequenas no fim
      const grandes = d.l.filter((l: any) => !l.pequena).map((l: any) => l.ref);
      expect(grandes).toEqual([...grandes].sort((a, b) => b - a));
      const corte = d.l.findIndex((l: any) => l.pequena);
      if (corte >= 0) expect(d.l.slice(corte).every((l: any) => l.pequena)).toBe(true);
      // há lavoura que só os vizinhos têm
      expect(d.l.some((l: any) => !l.aqui && l.cores > 0)).toBe(true);
      const sec = x.p.locator('.ficha details[data-chave="O que plantar aqui"]');
      expect(await sec.textContent()).toContain("não lucro");
      expect(await sec.locator(".pl", { hasText: "Morango" }).first().textContent()).toContain("série curta");
      expect(await sec.locator(".pl", { hasText: "Tomate" }).first().locator("em").count()).toBe(0);
      for (const h of await sec.locator(".pl a").evaluateAll(as => as.map(a => a.getAttribute("href")!)))
        expect(existsSync(join(RAIZ, "site", h, "index.html")), h).toBe(true);
      // as demais lavouras abrem com o botão
      const resto = sec.locator(".pl-resto .pl").first();
      expect(await resto.isVisible()).toBe(false);
      await sec.locator(".pl-mais").click();
      expect(await x.p.locator(".pl-resto .pl").first().isVisible()).toBe(true);
      expect(x.erros).toEqual([]);
      await fecha(x);
    }, LENTO);

    test("todo município: vizinhança recíproca, e as lavouras abrem sem erro", async () => {
      const x = await abre(nav, "?c=soja&a=2024");
      await roda(x.p, "T.garante(['plantar'])");
      await x.p.waitForFunction(() => (window as any).__T.SOB.plantar, null, { timeout: 60_000 });
      const r = await roda<any>(x.p, `const A = T.SOB.plantar.A, V = []; let o = 0;
        for (const n of A.viz_n) { V.push(new Set(A.viz.subarray(o, o + n))); o += n; }
        let falta = 0, sozinho = 0;
        V.forEach((s, m) => { if (!s.size) sozinho++; for (const v of s) if (!V[v].has(m) || v === m) falta++; });
        const i = T.M.mun.id, ilha = T.M.mun.nome.indexOf('Fernando de Noronha'), df = i.indexOf('5300108');
        return { falta, sozinho, ilha: T.dadosPlantar(ilha).viz.length, df: T.medianasPares(df).map(p => p.uf), total: A.p_m.length }`);
      expect(r.falta).toBe(0);
      expect(r.sozinho).toBeLessThan(5);
      expect(r.ilha).toBe(0);
      expect(r.df.every((v: number) => Number.isNaN(v))).toBe(true);   // o DF não tem par na UF
      expect(r.total).toBeGreaterThan(50_000);
      for (const id of ["5300108", "2605459", "5107925"]) {
        await roda(x.p, `T.seleciona(T.M.mun.id.indexOf('${id}'))`);
        expect(await x.p.locator(".ficha .pares").count(), id).toBe(1);
      }
      expect(x.erros).toEqual([]);
      await fecha(x);
    }, LENTO);

    test("pares: a mediana confere, e o crédito é a soma do que o mapa já publica", async () => {
      const x = await abre(nav, "?mun=" + F.mun);
      await roda(x.p, "T.garante(['plantar', 'credrs'])");
      await x.p.waitForFunction(() => { const S = (window as any).__T.SOB; return S.plantar && S.credrs; }, null, { timeout: 60_000 });
      const r = await roda<any>(x.p, `const m = T.est.mun, P = T.medianasPares(m), A = T.SOB.plantar.A, k = P.findIndex(p => p.nome.startsWith('Com irrigação'));
        const val = x => Math.exp((A['c' + k][x] - 1) / T.M.k) / 100 - 0.01, viz = T.dadosPlantar(m).viz.map(val).filter(Number.isFinite).sort((a, b) => a - b);
        const R = T.SOB.credrs.A; let s = 0; const kk = T.M.k;
        for (let i = 0; i < R.cr_m.length; i++) if (R.cr_m[i] === m && R.cr_s[i] === 24) s += Math.exp((R.cr_v[i] - 1) / kk) - 1;
        return { med: P[k].viz, esp: viz[4], cred: P.find(p => p.nome.startsWith('Crédito')).aqui, pub: s / (T.RURAL_KM2[m] * 100), n: P.length }`);
      perto(r.med, r.esp);
      perto(r.cred, r.pub, 0.02);
      expect(r.n).toBeGreaterThanOrEqual(10);
      await fecha(x);
    }, LENTO);

    test("imprimir: baixa o que falta, abre tudo em papel claro e devolve a ficha como estava", async () => {
      const x = await abre(nav, "?mun=" + F.mun);
      await x.p.evaluate(() => { (window as any).print = () => { (window as any).__impr = ((window as any).__impr || 0) + 1; }; });
      const sec = '.ficha details[data-chave="Área do município"]';
      await x.p.click(sec + " > summary");
      await x.p.waitForFunction(s => !(document.querySelector(s) as any).open, sec);
      await x.p.click("#imprimir");
      await x.p.waitForFunction(() => (window as any).__impr === 1, null, { timeout: 90_000 });
      expect(await roda<boolean>(x.p, "return ['plantar', 'calend', 'censo', 'imovel', 'prodqv'].every(id => T.SOB[id])")).toBe(true);
      await x.p.evaluate(() => { dispatchEvent(new Event("beforeprint")); });
      await x.p.emulateMedia({ media: "print" });
      expect(await x.p.evaluate(() => [...document.querySelectorAll(".ficha > details")].every(d => (d as any).open))).toBe(true);
      expect(await x.p.locator("#mapa").isVisible()).toBe(false);
      expect(await x.p.locator("#painel").isVisible()).toBe(false);
      expect(await x.p.locator("#imprimir").isVisible()).toBe(false);
      const cab = await x.p.locator(".so-impressao").textContent();
      expect(cab).toContain("relatório do município");
      expect(cab).toContain("PAM 2025");
      expect(cab).not.toContain("Fora deste relatório");
      expect(await x.p.locator(".ficha .fontes").isVisible()).toBe(true);
      expect(await x.p.evaluate(() => getComputedStyle(document.getElementById("ficha")!).position)).toBe("static");
      expect(await x.p.evaluate(() => getComputedStyle(document.getElementById("ficha")!).backgroundColor)).toBe("rgb(255, 255, 255)");
      expect(await x.p.locator(".pl-resto .pl").first().isVisible()).toBe(true);
      await x.p.emulateMedia({ media: "screen" });
      await x.p.evaluate(() => { dispatchEvent(new Event("afterprint")); });
      expect(await x.p.evaluate(s => (document.querySelector(s) as any).open, sec)).toBe(false);
      expect(await x.p.locator(".so-impressao").count()).toBe(0);
      expect(await x.p.evaluate(() => document.documentElement.classList.contains("imprime"))).toBe(false);
      expect(x.erros).toEqual([]);
      await fecha(x);
    }, LENTO);

    test("embed=1: só o mapa, no recorte da URL, e o endereço guarda o embed", async () => {
      const x = await abre(nav, "?embed=1&c=cafe&a=2024&uf=MG", { viewport: { width: 700, height: 420 } });
      for (const s of ["#painel", "#painel-legenda", "#tempo", "#canto", ".rodape", "#ficha"]) expect(await x.p.locator(s).first().isVisible(), s).toBe(false);
      expect(await x.p.locator("#mapa").isVisible()).toBe(true);
      const u = new URL(x.p.url()).searchParams;
      expect([u.get("embed"), u.get("uf"), u.get("a"), u.get("c")]).toEqual(["1", "MG", "2024", "cafe"]);
      const cred = x.p.locator("#embed-credito");
      expect(await cred.textContent()).toContain("2024 · MG");
      expect(await cred.getAttribute("href")).not.toContain("embed");
      expect(await cred.getAttribute("href")).toContain("uf=MG");
      // clicar num município não abre a ficha nem baixa bloco
      await roda(x.p, "T.seleciona(T.M.mun.id.indexOf('3106200'))");
      expect(await x.p.locator("#ficha").isVisible()).toBe(false);
      expect(await roda<boolean>(x.p, "return !!T.SOB.prodqv")).toBe(false);
      expect(x.erros).toEqual([]);
      await fecha(x);
      // sem outro parâmetro, abre como a página: a lavoura principal
      const y = await abre(nav, "?embed=1");
      expect(await roda<boolean>(y.p, "return T.est.disputa")).toBe(true);
      await fecha(y);
    }, LENTO);
  });
}
