import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {embedCode} from '../dist/assets/embed-core.js';

const dist=new URL('../dist/',import.meta.url),slugs=['px-to-rem','rem-to-px','hex-to-rgba','css-clamp-generator','unix-timestamp-converter'];
const text=path=>readFile(new URL(path,dist),'utf8');
const data=html=>JSON.parse(html.match(/id="share-page-data">([\s\S]*?)<\/script>/)[1]);
const pages=await Promise.all(slugs.map(async slug=>data(await text(slug+'/index.html'))));

test('five supported calculators expose embed code with allowlisted public appearance settings',()=>{
 for(const page of pages)for(const width of ['responsive','360','600'])for(const height of [560,680,800])for(const credit of [true,false])for(const theme of ['light','dark','auto']){
  const result=embedCode({...page,currentInput:'PRIVATE_INPUT',currentResult:'PRIVATE_RESULT'},{width,height,credit,theme});
  assert.equal(result.path,`/embed/${page.embed.tool}/`);
  assert.equal(result.src,result.path+'#theme='+theme);
  assert.ok(result.code.includes(`src="https://parsecove.com${result.src}"`));
  assert.equal(new URL('https://parsecove.com'+result.src).search,'');
  assert.ok(result.style.includes('color-scheme:'+(theme==='auto'?'light dark':theme)+';'));
  assert.ok(result.code.includes(`height="${height}"`));
  assert.ok(result.code.includes('sandbox="allow-scripts allow-same-origin"'));
  assert.ok(result.code.includes('allow="clipboard-write"'));
  assert.ok(result.code.includes('referrerpolicy="no-referrer"'));
  assert.equal(result.code.includes('<a '),credit);
  if(credit)assert.ok(result.code.includes(`href="${page.url}" target="_blank" rel="nofollow noopener"`));
  assert.doesNotMatch(result.code,/PRIVATE_|\?input=|#input|postMessage/);
  assert.equal(embedCode(page,{width,height,credit,theme}).code,result.code);
 }
});
test('invalid routes, origins and dimensions cannot enter generated iframe markup',()=>{
 const page=pages[0];
 for(const change of [{embed:null},{embed:{...page.embed,tool:'base64'}},{embed:{...page.embed,path:'/embed/px-to-rem/?input=secret'}},{url:'https://evil.example/px-to-rem/'},{url:page.url+'?input=secret'},{url:page.url+'#secret'},{url:'https://parsecove.com/rem-to-px/'}])assert.throws(()=>embedCode({...page,...change}));
 for(const options of [{width:'500'},{width:360},{width:'360" onload="alert(1)'},{height:10000},{height:'680'},{credit:'true'},{credit:1},{theme:'system'},{theme:'dark&input=secret'},{theme:'DARK'},{theme:'dark" onload="alert(1)'}])assert.throws(()=>embedCode(page,options));
 const escaped=embedCode({...page,embed:{...page.embed,title:'A "title" <tag> & test'}});
 assert.ok(escaped.code.includes('A &quot;title&quot; &lt;tag&gt; &amp; test'));
 assert.doesNotMatch(escaped.code,/<tag>/);
});
test('embedded copies are crawlable noindex pages, canonicalized to main tools and absent from Sitemap',async()=>{
 const sitemap=await text('sitemap.xml'),robots=await text('robots.txt'),headers=await text('_headers');
 assert.doesNotMatch(sitemap,/\/embed\//);assert.doesNotMatch(robots,/Disallow:\s*\/embed/);
 assert.ok(headers.startsWith('/embed/*\n'));
 assert.match(headers,/X-Robots-Tag: noindex, follow/);assert.match(headers,/frame-ancestors \*/);
 assert.match(headers,/connect-src 'none'/);assert.match(headers,/Referrer-Policy: no-referrer/);
 assert.doesNotMatch(headers,/X-Frame-Options|^\/\*/m);
 for(const slug of slugs){
  const html=await text('embed/'+slug+'/index.html');
  assert.ok(html.includes('<meta name="robots" content="noindex,follow">'));
  assert.ok(html.includes(`<link rel="canonical" href="https://parsecove.com/${slug}/">`));
  assert.equal((html.match(/<h1>/g)||[]).length,1);
  assert.doesNotMatch(html,/application\/ld\+json|og:|share-dialog|share-page-data|<iframe|<a /);
  assert.ok(html.includes('<noscript>'));assert.ok(html.includes('No input uploads.'));
 }
});
