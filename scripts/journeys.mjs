// Exercise the local preview separately from Lens. Never navigate beyond the preview.
import { chromium } from 'playwright';
const [origin, ...routes] = process.argv.slice(2);
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(origin)) throw Error('Local preview required');
const browser = await chromium.launch({headless:true});
const results = {};
try {
  for (const [label,width,height] of [['desktop',1440,900],['mobile',390,844]]) {
    const page = await browser.newPage({viewport:{width,height},serviceWorkers:'block'});
    await page.route('**/*',route=>new URL(route.request().url()).origin===origin ? route.continue() : route.abort());
    for (const name of routes) {
      const url=origin+'/'+name.split('/').map(encodeURIComponent).join('/');
      const response=await page.goto(url);
      if (!response?.ok()) throw Error('Missing preview route');
      const links=await page.locator('a[href]').evaluateAll(nodes=>nodes.map(n=>({
        url:n.href, label:(n.getAttribute('aria-label')||n.innerText||n.querySelector('img')?.alt||'').slice(0,160)
      })));
      const missing=[], skipped=[];
      const seen=new Set();
      for (const {url} of links) {
        if (seen.has(url)) continue;
        seen.add(url);
        if (new URL(url).origin!==origin || seen.size>60) {skipped.push(url);continue;}
        const result=await page.request.get(url,{maxRedirects:0,timeout:5000});
        if (!result.ok()) missing.push(url);
        await result.dispose();
      }
      await page.keyboard.press('Tab');
      const focus=await page.evaluate(()=>document.activeElement?.tagName);
      results[name]??={};
      results[name][label]={missing,skipped,focus,unnamed:links.filter(l=>!l.label.trim()).length,links:links.length};
    }
    await page.close();
  }
  console.log(JSON.stringify(results));
} finally {await browser.close();}
