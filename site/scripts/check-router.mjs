// Runs the CloudFront Function embedded in infra/site.yaml against the cases it must handle.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const yaml = readFileSync(new URL("../infra/site.yaml", import.meta.url), "utf8");
const block = yaml.split("FunctionCode: |\n")[1].split(/\n(?= {2}\S)/)[0];
const handler = new Function(`${block}\nreturn handler;`)();

const ask = (uri, { host = "opentelescope.click", lang } = {}) =>
  handler({
    request: {
      uri,
      headers: { host: { value: host }, ...(lang && { "accept-language": { value: lang } }) },
    },
  });
const location = (...args) => ask(...args).headers.location.value;

assert.equal(location("/", { lang: "pt-BR" }), "/pt-br/");
assert.equal(location("/", { lang: "es-AR" }), "/es/");
assert.equal(location("/", { lang: "de-DE" }), "/en/");
assert.equal(location("/"), "/en/");
assert.equal(location("/", { lang: "de-DE,es;q=0.8,en;q=0.5" }), "/es/");
assert.equal(location("/", { lang: "en;q=0.4,pt;q=0.9" }), "/pt-br/");
assert.equal(ask("/").statusCode, 302);
const www = ask("/es/", { host: "www.opentelescope.click" });
assert.deepEqual([www.statusCode, www.headers.location.value], [301, "https://opentelescope.click/es/"]);
assert.equal(ask("/es/").uri, "/es/index.html");
assert.equal(ask("/img/hero.webp").uri, "/img/hero.webp");
console.log("router: every case passed");
