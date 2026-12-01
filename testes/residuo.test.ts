import { expect, test } from "bun:test";
import { join } from "node:path";
import { RAIZ } from "./comum";

// os casos sintéticos moram em pipeline/testa_residuo.py; aqui eles entram na suíte de privacidade
test("privacidade: o teste de resíduo acha o agregado que vaza e deixa passar o que não vaza", () => {
  const r = Bun.spawnSync(["python3", "testa_residuo.py"], { cwd: join(RAIZ, "pipeline") });
  expect(r.stderr.toString()).toBe("");
  expect(r.exitCode).toBe(0);
});
