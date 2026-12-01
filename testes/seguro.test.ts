/* Produtividade sem tendência, risco do município, plausibilidade e o download em lote
 * (pipeline/series_seguro.py e monta_series.py). */
import { afterAll, beforeAll, describe, expect, test } from "bun:test";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { gunzipSync } from "node:zlib";
import { type Browser } from "playwright";
import { ESCOLHIDOS, FIXTURE, LENTO, MOTORES, RAIZ, abre, fecha, quadro, roda } from "./comum";

const SERIES = join(RAIZ, "site", "series");
const le = (arq: string) => {
  const t = arq.endsWith(".gz") ? gunzipSync(readFileSync(join(SERIES, arq))).toString() : readFileSync(join(SERIES, arq), "utf8");
  return t.trimEnd().split("\n");
};

describe("séries em lote", () => {
  test("cada coluna de cada CSV está no dicionário, e nenhuma é de crédito", () => {
    const dic = new Set(le("dicionario.csv").slice(1).map(l => l.split(";").slice(0, 2).join(";")));
    const arqs = readdirSync(SERIES).filter(f => f.endsWith(".csv.gz"));
    expect(arqs.length).toBe(11);
    // SEEG e Trase não podem ser redistribuídos (docs/licencas.md)
    expect(arqs).not.toContain("emissoes.csv.gz");
    let total = 0;
    for (const a of arqs) {
      const cab = le(a)[0].split(";");
      expect(cab.slice(0, 2)).toEqual(["id_municipio", "ano"]);
      for (const c of cab.slice(2)) {
        expect(dic.has(a + ";" + c), `${a}: ${c}`).toBe(true);
        expect(/^(cr_|ci_|if_|cd_|ce_v|ce_a$|ccar|pp_|eb_|bn_|top10|tomadores|rk_conc|soja_|carne_t)/.test(c), c).toBe(false);
      }
      total += statSync(join(SERIES, a)).size;
    }
    expect(total).toBeLessThan(30e6);
    expect(dic.size).toBe(arqs.reduce((n, a) => n + le(a)[0].split(";").length - 2, 0));
  });
  test("produtividade em CSV bate com o pipeline, e a perda total entra como rendimento zero", () => {
    const l = le("produtividade.csv.gz"), F = FIXTURE.produt;
    expect(l.length - 1).toBe(F.linhas);
    expect(l.find(x => x.startsWith(`${F.mun};${F.ano};Soja;`))!.split(";").slice(5)).toEqual([String(F.desvio), "0"]);
    expect(l.find(x => x.startsWith(`${F.perda.mun};${F.perda.ano};Soja;`))!.split(";").slice(5)).toEqual([String(F.perda.desvio), "1"]);
    expect(l.filter(x => x.split(";")[3] === "0" && x.endsWith(";-100;1")).length).toBeGreaterThan(1000);
  });
  test("risco em CSV: sem valor fica vazio, nunca zero, e o índice é a média ponderada dos componentes com dado", () => {
    const l = le("risco.csv.gz"), cab = l[0].split(";"), pesos: Record<string, number> = { proagro: 30, seca: 25, desm: 15, des: 15, fogo: 15 };
    expect(l.length - 1).toBe(5570);
    let sem = 0;
    for (const x of l.slice(1)) {
      const v = Object.fromEntries(x.split(";").map((c, i) => [cab[i], c]));
      let s = 0, p = 0;
      for (const k in pesos) if (v["rk_" + k] !== "") { s += pesos[k] * +v["rk_" + k]; p += pesos[k]; } else { sem++; expect(v["rv_" + k], k).toBe(""); }
      expect(Math.abs(s / p - +v.rk)).toBeLessThan(0.51);
      expect(v.rk_seca).not.toBe("");
    }
    expect(sem).toBeGreaterThan(1000);
  });
  test.if(existsSync(join(RAIZ, "dist", "index.html")))("a pasta vai para dist/, e a página das séries liga os arquivos", () => {
    const html = readFileSync(join(RAIZ, "dist", "series", "index.html"), "utf8");
    for (const a of readdirSync(SERIES).filter(f => f.endsWith(".gz"))) {
      expect(html).toContain(`href="${a}"`);
      expect(statSync(join(RAIZ, "dist", "series", a)).size).toBe(statSync(join(SERIES, a)).size);
    }
  });
});

for (const motor of ESCOLHIDOS) {
  describe(motor, () => {
    let nav: Browser;
    beforeAll(async () => { nav = await MOTORES[motor].launch(); }, LENTO);
    afterAll(async () => { await nav?.close(); });

    test("produtividade: o desvio de Sorriso bate, a escala é divergente e a seca de 2005 no RS é perda", async () => {
      const F = FIXTURE.produt;
      const x = await abre(nav, `?f=produt&m=pd_soja&a=${F.perda.ano}&c=soja`);
      await x.p.waitForFunction(() => (window as any).__T.SOB.produt, null, { timeout: 60_000 });
      await quadro(x.p);
      const val = (mun: string) => roda<number>(x.p, `return T.VAL[T.M.mun.id.indexOf('${mun}')]`);
      expect(await val(F.perda.mun)).toBe(F.perda.desvio);
      await roda(x.p, `T.defineAno(${F.ano})`);
      expect(await val(F.mun)).toBe(F.desvio);
      expect(await x.p.locator("#legenda .rotulos").textContent()).toContain("perda");
      // média do grupo, não soma: um desvio agregado fica na ordem do municipal
      await roda(x.p, `T.est.agrupa = 'uf'; T.calcula(${F.perda.ano})`);
      const rs = await val(F.perda.mun);
      expect(rs).toBeGreaterThan(-100);
      expect(rs).toBeLessThan(-30);
      // o bloco só traz lavoura × município × ano da PAM (nada de crédito)
      const b = await roda<any>(x.p, `const A = T.SOB.produt.A; return { estranhas: Object.keys(A).filter(k => !/^pd_[a-z0-9-]+_[mavt]$/.test(k)), n: Object.keys(T.SOB.produt.meta.series).length }`);
      expect(b).toEqual({ estranhas: [], n: F.lavouras });
      expect(x.erros).toEqual([]);
      await fecha(x);
    }, LENTO);

    test("risco: as notas batem, o componente sem dado não vira zero e cada um diz o período", async () => {
      const F = FIXTURE.risco;
      const x = await abre(nav, `?f=risco&m=rk&mun=${F.mun}`);
      await x.p.waitForFunction(() => (window as any).__T.SOB.risco, null, { timeout: 60_000 });
      await quadro(x.p);
      expect(await roda<number>(x.p, `return T.VAL[T.M.mun.id.indexOf('${F.mun}')]`)).toBe(F.rk);
      const ficha = (await x.p.locator("#ficha").textContent())!;
      expect(ficha).toContain(`Índice ${F.rk} de 100`);
      for (const t of ["2000–2019", "retrato de 2026", "safras 2014–2025", "2021–2025", "sem dado", "Desastres (S2iD): sem reconhecimento vigente"]) expect(ficha, t).toContain(t);
      await roda(x.p, "T.est.metrica = 'rk_des'; T.calcula()");
      expect(await roda<boolean>(x.p, `return Number.isNaN(T.VAL[T.M.mun.id.indexOf('${F.sem_des}')])`)).toBe(true);
      // nada derivado do crédito no bloco
      const ks = await roda<string[]>(x.p, "return Object.keys(T.SOB.risco.meta.series).sort()");
      expect(ks).toEqual(["rk", ...["des", "desm", "fogo", "proagro", "seca"].flatMap(k => ["rk_" + k, "rv_" + k])].sort());
      expect(x.erros).toEqual([]);
      await fecha(x);
    }, LENTO);

    test("plausibilidade: a ficha dá a faixa, aponta o pedido fora dela e guarda o que foi digitado", async () => {
      const x = await abre(nav, "?f=produt&m=pd_soja&a=2024&mun=5107925&c=soja");
      await x.p.waitForFunction(() => (window as any).__T.SOB.produt && document.getElementById("seg-area") && document.getElementById("seg-saida")!.textContent!.includes("R$/ha"), null, { timeout: 60_000 });
      await x.p.fill("#seg-area", "500");
      await x.p.fill("#seg-prod", "9000");
      await x.p.fill("#seg-valor", "400000");
      const saida = async () => (await x.p.locator("#seg-saida").textContent())!;
      expect(await saida()).toContain("acima da faixa");
      expect(await saida()).toContain("abaixo da faixa");   // R$ 800 por ha, contra uns R$ 5 a 10 mil
      expect(await saida()).toContain("Produção em 500 ha");
      expect(x.p.url()).toContain("mun=5107925");   // digitar não dispara atalho
      await x.p.fill("#seg-area", "99000000");
      expect(await saida()).toContain("passa de toda a declarada");
      // trocar de ano remonta a ficha e mantém o formulário
      await roda(x.p, "T.defineAno(2020)");
      expect(await x.p.inputValue("#seg-prod")).toBe("9000");
      // a mediana esperada fica perto da tendência de Sorriso
      const ultima = await roda<number>(x.p, `const A = T.SOB.produt.A, m = T.M.mun.id.indexOf('5107925'); let t = 0; for (let r = 0; r < A.pd_soja_m.length; r++) if (A.pd_soja_m[r] === m) t = Math.exp((A.pd_soja_t[r] - 1) / T.M.k) - 1; return t`);
      expect(Math.abs(ultima / 3771 - 1)).toBeLessThan(0.02);
      const outro = await x.p.locator("#seg-item option").allTextContents();
      expect(outro.length).toBeGreaterThan(3);
      expect(x.erros).toEqual([]);
      await fecha(x);
    }, LENTO);

    test("celular: o formulário da ficha não cria rolagem horizontal", async () => {
      const x = await abre(nav, "?f=produt&mun=5107925&c=soja", { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: motor !== "firefox" });
      await x.p.waitForFunction(() => document.getElementById("seg-area"), null, { timeout: 60_000 });
      expect(await x.p.evaluate(() => { const f = document.getElementById("ficha")!; return f.scrollWidth <= f.clientWidth && document.documentElement.scrollWidth <= innerWidth; })).toBe(true);
      await fecha(x);
    }, LENTO);
  });
}
