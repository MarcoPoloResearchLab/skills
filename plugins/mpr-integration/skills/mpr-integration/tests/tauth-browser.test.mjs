// @ts-check
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import puppeteer from 'puppeteer';
import { sharedUiCandidate } from './shared-ui-candidate.mjs';

const SDK = `window.google={accounts:{id:{
 initialize(config){this.config=config;},
 renderButton(host,options){const button=document.createElement('button');button.dataset.fixtureGoogle='true';button.textContent='Google';button.onclick=()=>{options.click_listener();this.config.callback({credential:'fixture-credential',state:options.state});};host.replaceChildren(button);},
 prompt(){},disableAutoSelect(){},cancel(){}
}}};`;
const HEADER = 'mpr-header';
const ORIGINAL_ORIGIN = 'http://localhost:8080';
for (const width of [390,1280]) {
  test(`I010: real fixture authentication at ${width}px`, { timeout: 25000 }, async () => {
    const assets = await sharedUiCandidate();
    const html = await readFile(new URL('../assets/fixtures/tauth-site/index.html', import.meta.url));
    const config = await readFile(new URL('../assets/fixtures/tauth-site/config-ui.yaml', import.meta.url), 'utf8');
    const server = createServer((_request,response) => {response.writeHead(200,{'Content-Type':'text/html'});response.end(html);});
    await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
    const origin = `http://127.0.0.1:${server.address().port}`;
    let browser;
    try {
      browser = await puppeteer.launch({headless:true,args:['--no-sandbox'],executablePath:process.env.PUPPETEER_EXECUTABLE_PATH});
      const page = await browser.newPage();
      await page.setViewport({width,height:900});
      page.setDefaultTimeout(4000);
      const errors = [];
      const requests = [];
      let authenticated = false;
      const profile = {user_id:'fixture-user',user_email:'fixture@example.test',display:'Fixture User'};
      page.on('pageerror',error=>errors.push(error.message));
      await page.setRequestInterception(true);
      page.on('request',async request=>{
        const url = new URL(request.url());
        const assetName = url.pathname.split('/').at(-1);
        if (url.hostname==='cdn.jsdelivr.net' && assets.has(assetName)) {
          await request.respond({status:200,contentType:assetName.endsWith('.css')?'text/css':'application/javascript',body:assets.get(assetName)});
        } else if (url.hostname==='accounts.google.com') {
          await request.respond({status:200,contentType:'application/javascript',body:SDK});
        } else if (url.origin===origin && url.pathname==='/config-ui.yaml') {
          await request.respond({status:200,contentType:'text/yaml',body:config.replaceAll(ORIGINAL_ORIGIN,origin)});
        } else if (url.origin===origin && url.pathname.startsWith('/auth/')) {
          requests.push({path:url.pathname,tenant:request.headers()['x-tauth-tenant'],payload:request.postData()});
          let status=200;
          let payload={};
          if(url.pathname==='/auth/nonce') payload={nonce:'fixture-nonce'};
          else if(url.pathname==='/auth/google'){authenticated=true;payload=profile;}
          else if(url.pathname==='/auth/session'){status=authenticated?200:401;payload=authenticated?profile:{error:'unauthorized'};}
          else if(url.pathname==='/auth/logout'){authenticated=false;status=204;}
          else if(url.pathname==='/auth/refresh') status=authenticated?204:401;
          else {status=404;payload={error:'unexpected_auth_path'};}
          await request.respond({status,contentType:'application/json',body:status===204?'':JSON.stringify(payload)});
        } else await request.continue();
      });
      await page.goto(origin,{waitUntil:'domcontentloaded'});
      await page.waitForSelector(`${HEADER}[auth-config]`);
      const auth=await page.$eval(HEADER,node=>JSON.parse(node.getAttribute('auth-config')));
      assert.equal(auth.tenantId,'example');
      assert.equal(auth.sessionPath,'/auth/session');
      assert.equal(auth.providers.google.clientId,'example-google-client-id');
      assert.deepEqual(auth.providers.apple,{enabled:false});
      assert.deepEqual(auth.providers.password,{enabled:false});
      await page.waitForSelector('[data-fixture-google]',{visible:true});
      await page.click('[data-fixture-google]');
      await page.waitForSelector('mpr-user[data-mpr-user-status="authenticated"]');
      const exchange=requests.find(request=>request.path==='/auth/google');
      assert.equal(exchange?.tenant,'example');
      assert.equal(JSON.parse(exchange?.payload).google_id_token,'fixture-credential');
      assert.equal(JSON.parse(exchange?.payload).nonce_token,'fixture-nonce');
      await page.reload({waitUntil:'domcontentloaded'});
      await page.waitForSelector('mpr-user[data-mpr-user-status="authenticated"]');
      assert.ok(requests.some(request=>request.path==='/auth/session'));
      await page.click('[data-mpr-user="trigger"]');
      await page.waitForSelector('[data-mpr-user="logout"]',{visible:true});
      await page.click('[data-mpr-user="logout"]');
      await page.waitForSelector('[data-fixture-google]',{visible:true});
      assert.equal(authenticated,false);
      assert.ok(requests.some(request=>request.path==='/auth/logout'));
      assert.deepEqual(errors,[]);
    } finally {
      if(browser) await browser.close();
      await new Promise(resolve=>server.close(resolve));
    }
  });
}
