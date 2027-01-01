// Exercise history changes without modifying any operator evidence.
import assert from 'node:assert/strict';
import {chromium} from 'playwright';
const browser=await chromium.launch({headless:true});
try {
  const page=await browser.newPage();
  const base=process.env.WEBOPS_URL||'http://127.0.0.1:4383';
  const runs=await (await page.request.get(base+'/api/runs')).json();
  const owner=runs.find(r=>r.status==='pending_review' && r.mode==='authored' && r.siteId==='field-guide');
  assert(owner,'Run scripts/qualify.py first');
  let response=[owner];
  await page.route('**/api/runs',route=>route.fulfill({json:response}));
  await page.goto(base);
  await page.waitForSelector('#coverage details');
  await page.locator('[data-tab=repairs]').click();
  await page.waitForSelector('.finding');
  response=[];
  await page.waitForFunction(()=>document.getElementById('status').textContent==='Ready for a website');
  assert.equal(await page.locator('#coverage a, .finding, #proof img, .metric').count(),0);
  assert.equal(await page.locator('#picker').inputValue(),'');
  response=[owner];
  await page.waitForSelector('#coverage details');
  assert.equal(await page.locator('#picker').inputValue(),owner.id);
  console.log('Empty history and evidence restoration passed');
} finally {await browser.close()}
