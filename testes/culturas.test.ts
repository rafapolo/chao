/* As páginas de cultura (pipeline/monta_culturas.py), servidas de dist/ sob /chao/, como
 * no Pages: SEO, links, console limpo, sem rolagem lateral, e o service worker, que não
 * pode guardar uma página de cultura no lugar do mapa. */
import { afterAll, describe, expect, test } from "bun:test";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { ESCOLHIDOS, LENTO, MOTORES, RAIZ } from "./comum";

const build = Bun.spawnSync(["bun", "scripts/build.js"], { cwd: RAIZ });
if (build.exitCode !== 0) throw new Error("build falhou:\n" + build.stderr.toString());
const DIST = join(RAIZ, "dist"), CULT = join(DIST, "cultura"), BASE = "https://rafapolo.github.io/chao/";
const slugs = readdirSync(CULT).filter(f => statSync(join(CULT, f)).isDirectory()).sort();
const html = (s: string) => readFileSync(join(CULT, s, "index.html"), "utf8");
const servidor = Bun.serve({
  port: 0, idleTimeout: 0,
  async fetch(req) {
    let c = decodeURIComponent(new URL(req.url).pathname);
    if (!c.startsWith("/chao/")) return new Response("não achei", { status: 404 });
    c = c.slice(5); if (c.endsWith("/")) c += "index.html";
    const arq = Bun.file(join(DIST, c));
    return (await arq.exists()) ? new Response(arq) : new Response("não achei", { status: 404 });
  },
});
afterAll(() => servidor.stop(true));
const URL0 = `http://localhost:${servidor.port}/chao/`;

test("83 páginas, cada uma com título, descrição, canonical e h1 próprios", () => {
  expect(slugs.length).toBe(83);
  const tit = new Set<string>(), desc = new Set<string>();
  for (const s of slugs) {
    const h = html(s), t = h.match(/<title>(.*?)<\/title>/)![1], d = h.match(/name="description" content="(.*?)"/)![1];
    expect(h).toContain(`<link rel="canonical" href="${BASE}cultura/${s}/">`);
    expect(h.match(/<h1>/g)!.length).toBe(1);
    expect(t.length).toBeLessThanOrEqual(70);
    expect(d.length).toBeLessThanOrEqual(190);
    tit.add(t); desc.add(d);
    const ld = JSON.parse(h.match(/<script type="application\/ld\+json">(.*?)<\/script>/)![1]);
    const ds = ld["@graph"].find((x: any) => x["@type"] === "Dataset");
    for (const x of ds.distribution) expect(existsSync(join(DIST, x.contentUrl.slice(BASE.length)))).toBe(true);
    expect(/\b(NaN|None|nan|inf|undefined)\b/.test(h.replace(/<script[\s\S]*?<\/script>/g, ""))).toBe(false);
  }
  expect(tit.size).toBe(83); expect(desc.size).toBe(83);
});

test("todo link interno existe, e o índice, o sitemap e o mapa levam às páginas", () => {
  for (const s of ["", ...slugs]) {
    for (const [, l] of html(s).matchAll(/(?:href|src)="([^"#]+)"/g)) {
      if (/^https?:/.test(l)) continue;
      const u = new URL(l.replace(/&amp;/g, "&"), `http://x/chao/cultura/${s ? s + "/" : ""}`);
      let c = u.pathname.replace("/chao/", ""); if (c === "" || c.endsWith("/")) c += "index.html";
      if (!existsSync(join(DIST, c))) throw new Error(`${s}: ${l}`);
    }
    for (const [, l] of html(s).matchAll(/href="#([^"]+)"/g)) expect(html(s)).toContain(`id="${l}"`);
  }
  const map = readFileSync(join(DIST, "sitemap.xml"), "utf8"), idx = html("");
  for (const s of slugs) { expect(map).toContain(`<loc>${BASE}cultura/${s}/</loc>`); expect(idx).toContain(`href="${s}/"`); }
  expect(readFileSync(join(DIST, "index.html"), "utf8")).toMatch(/href="?cultura\/"?/);
  // a ficha liga cada lavoura à página dela pelo slug do mapa: todo slug de lavoura tem página
  const mapa = readFileSync(join(RAIZ, "site", "index.html"), "utf8");
  expect(mapa).toContain("cultura/${ITENS[i].slug}/");
});

test("as páginas estão no git (o Pages publica o que foi commitado, não o disco)", () => {
  // um "index.html" solto no .gitignore já deixou as 84 de fora (2026-12-01)
  const ign = Bun.spawnSync(["git", "check-ignore", "site/cultura/soja/index.html", "site/cultura/index.html"], { cwd: RAIZ });
  expect(ign.stdout.toString().trim()).toBe("");
});

test("os slugs das páginas com link ao mapa existem no mapa", () => {
  const com = slugs.filter(s => html(s).includes('href="../../?c='));
  expect(com.length).toBe(69);   // as 14 que estreiam em 2025 ainda não estão no mapa
});

test("os números conferem: soja 2025 e o arbóreo, que acaba em 2013", () => {
  const soja = readFileSync(join(CULT, "soja", "brasil.csv"), "utf8").trim().split("\n").at(-1)!.split(";");
  expect(soja[0]).toBe("2025"); expect(+soja[1]).toBe(47621662);
  const arb = readFileSync(join(CULT, "algodao-arboreo", "brasil.csv"), "utf8").trim().split("\n");
  expect(arb.length).toBe(41); expect(arb.at(-1)!.startsWith("2013;32")).toBe(true);
  expect(readFileSync(join(CULT, "laranja", "brasil.csv"), "utf8")).toMatch(/\n2000;\d+(\.0)?;;/);   // fruta: sem quantidade antes de 2001
});

for (const motor of ESCOLHIDOS) describe(`${motor} · cultura/`, () => {
  test("celular e desktop: console limpo, sem rolagem lateral; hover, busca e filtro", async () => {
    const nav = await MOTORES[motor].launch();
    try {
      for (const [w, h] of [[390, 844], [1280, 900]]) {
        const ctx = await nav.newContext({ viewport: { width: w, height: h }, serviceWorkers: "block" });
        const p = await ctx.newPage(); const erros: string[] = [];
        p.on("pageerror", e => erros.push(e.message)); p.on("console", m => { if (m.type() === "error") erros.push(m.text()); });
        for (const s of ["soja", "algodao-arboreo", "canola", "sisal-ou-agave", "abacaxi", ""]) {
          await p.goto(URL0 + "cultura/" + (s ? s + "/" : ""));
          const larg = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
          if (larg > 0) throw new Error(`${s} ${w}px: sobra ${larg}px`);
        }
        await p.fill("#filtro", "macaxeira");
        expect(await p.locator("[data-nome]:not([hidden])").count()).toBe(1);
        await p.goto(URL0 + "cultura/soja/");
        await p.locator("#s-area").hover({ position: { x: 100, y: 60 } });
        expect(await p.locator("#s-area .cur text").textContent()).toMatch(/^\d{4}: .+ ha$/);
        await p.locator("#busca").fill("sorriso");
        await p.waitForSelector("#achou li");
        expect(await p.locator("#achou").textContent()).toContain("Sorriso (MT)");
        expect(erros).toEqual([]);
        await ctx.close();
      }
    } finally { await nav.close(); }
  }, LENTO);

  // o WebKit do Playwright não recarrega offline
  test.skipIf(motor === "webkit")("service worker: visitar uma cultura não troca o mapa offline", async () => {
    const nav = await MOTORES[motor].launch();
    try {
      const ctx = await nav.newContext(); const p = await ctx.newPage();
      await p.goto(URL0);
      await p.evaluate(() => navigator.serviceWorker.ready.then(() => new Promise<void>(r => navigator.serviceWorker.controller ? r() : navigator.serviceWorker.addEventListener("controllerchange", () => r(), { once: true }))));
      await p.goto(URL0 + "cultura/soja/");
      expect(await p.locator("h1").textContent()).toBe("Soja no Brasil");
      await p.waitForTimeout(500);
      await ctx.setOffline(true);
      await p.goto(URL0, { waitUntil: "commit" });
      await p.waitForSelector("#legenda", { state: "attached" });
      await p.goto(URL0 + "cultura/soja/");
      expect(await p.locator("h1").textContent()).toBe("Soja no Brasil");
    } finally { await nav.close(); }
  }, LENTO);
});
