import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('..',import.meta.url)));
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const base=process.env.WEBOPS_URL||'http://127.0.0.1:4383';const browser=await chromium.launch({headless:true});const page=await browser.newPage({viewport:{width:1600,height:1000}});const errors=[];page.on('pageerror',e=>errors.push(e.message));await page.goto(base);await page.waitForSelector('.station');const runs=await page.evaluate(()=>fetch('/api/runs').then(r=>r.json()));const good=runs.find(r=>r.status==='approval_required'&&r.mode==='live');assert(good,'A successful live example is required');await page.locator('#picker').selectOption(good.id);await page.waitForFunction(()=>document.querySelector('#status').textContent==='Awaiting your review');await page.waitForTimeout(500);assert.equal(await page.locator('.station').count(),6);await page.locator('[data-station="3"]').click();assert.equal(await page.evaluate(()=>document.activeElement.dataset.station),'3');await page.locator('[data-tab=repairs]').click();assert.equal(await page.locator('.finding').count(),5);await page.locator('[data-finding="2"]').click();assert.match(await page.locator('.sheet').innerText(),/services\.html/);await page.locator('[data-tab=proof]').click();await page.waitForFunction(()=>[...document.querySelectorAll('#proof img')].every(i=>i.complete&&i.naturalWidth>0));
const response=await page.request.get(base+'/artifact/'+good.id+'/candidate/index.html');assert.match(response.headers()['content-security-policy'],/script-src 'none'/);const secret=await page.request.get(base+'/artifact/'+good.id+'/%2e%2e/%2e%2e/provider/auth.json');assert.equal(secret.status(),404);
const mobile=await browser.newPage({viewport:{width:390,height:844}});await mobile.goto(base);await mobile.waitForSelector('.station');assert(await mobile.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await mobile.locator('#picker').selectOption(good.id);await mobile.waitForFunction(()=>document.querySelector('#status').textContent==='Awaiting your review');await mobile.locator('[data-tab=repairs]').click();await mobile.locator('.finding').first().click();assert.equal(errors.length,0);
await page.locator('[data-tab=floor]').click();await page.screenshot({path:'.runtime/factory-floor.png',fullPage:true});fs.mkdirSync('.runtime/review',{recursive:true});fs.writeFileSync('.runtime/review/browser-check.json',JSON.stringify({ok:true,sourceRun:good.id,stations:6,repairs:5,desktopImagesLoaded:true,mobileOverflow:false,artifactTraversalBlocked:true,pageErrors:errors},null,2)+'\n');const audit=runs.find(r=>r.siteId==='field-guide'&&r.status==='pending_review');
if(audit){
 await page.locator('#sites').selectOption(audit.siteId);
 await page.waitForFunction(()=>Array.from(document.querySelectorAll('#picker option')).every(o=>o.value.length>0)&&document.querySelector('#coverage').textContent.includes('field-guide'));
 await page.locator('#picker').selectOption(audit.id);
 await page.waitForFunction(id=>document.querySelector('#coverage').textContent.includes(id),audit.id);
 assert.equal(await page.locator('#coverage details').count(),2);
 const row=page.locator('#coverage summary').last();
 await row.focus();await page.keyboard.press('Enter');
 assert.match(await page.locator('#coverage').innerText(),/fr\/carte.html/);
 assert.equal((await page.locator('#coverage a').count()),14);
}
await browser.close();console.log('Factory floor browser checks passed');
