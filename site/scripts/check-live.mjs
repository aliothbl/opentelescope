// Checks the published site: language redirect, HTTPS, www, links, SEO tags and 404.
import assert from "node:assert/strict";

const site = "https://opentelescope.click";
const get = (url, headers = {}) => fetch(url, { headers, redirect: "manual" });

for (const [accept, path] of [["pt-BR", "/pt-br/"], ["es-AR", "/es/"], ["de-DE", "/en/"]]) {
  const r = await get(`${site}/`, { "accept-language": accept });
  assert.equal(r.status, 302);
  assert.equal(new URL(r.headers.get("location"), site).pathname, path, accept);
}

const www = await get("https://www.opentelescope.click/es/");
assert.equal(www.status, 301);
assert.equal(www.headers.get("location"), `${site}/es/`);

for (const lang of ["pt-br", "es", "en"]) {
  const r = await get(`${site}/${lang}/`);
  assert.equal(r.status, 200);
  const html = await r.text();
  assert.match(html, /class="banner"/, `${lang}: banner`);
  assert.match(html, /href="https:\/\/github\.com\/aliothbl\/opentelescope"/, `${lang}: repository link`);
  assert.equal(html.match(/hreflang="[^"]+" href="https:/g)?.length, 4, `${lang}: hreflang links`);
  assert.equal((await get(`${site}/og/${lang}.png`)).status, 200, `${lang}: share image`);
}
assert.equal((await get(`${site}/sitemap-index.xml`)).status, 200);
assert.equal((await get(`${site}/no-such-page`)).status, 404);
console.log("live site: every check passed");
