import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {decodeHTML} from '../dist/assets/vendor/entities.js';
import {sharePayload,citationPayload,shareDestinations} from '../dist/assets/share-core.js';

const root=new URL('../dist/',import.meta.url);
async function documents(directory=root){
 const rows=[];
 for(const item of await readdir(directory,{withFileTypes:true})){
  const path=new URL(item.name+(item.isDirectory()?'/':''),directory);
  if(item.isDirectory())rows.push(...await documents(path));
  else if(item.name.endsWith('.html'))rows.push({path,text:await readFile(path,'utf8')});
 }
 return rows;
}
const docs=await documents();
const pages=docs.flatMap(({text})=>{
 const match=text.match(/<script type="application\/json" id="share-page-data">([\s\S]*?)<\/script>/);
 return match?[JSON.parse(match[1])]:[];
});
test('all 24 tools and 12 guides share only their canonical page or one of 17 listed public examples',()=>{
 assert.equal(pages.length,36);assert.equal(pages.filter(p=>p.kind==='tool').length,24);
 assert.equal(pages.filter(p=>p.kind==='guide').length,12);
 let examples=0;
 for(const page of pages){
  const plain=sharePayload(page);assert.equal(plain.url,page.url);assert.equal(new URL(plain.url).search,'');
  assert.equal(plain.text,page.description);assert.ok(plain.markdown.endsWith(']('+page.url+')'));
  for(const e of page.examples){
   const data=sharePayload(page,e.value),url=new URL(data.url);examples++;
   assert.equal(url.searchParams.size,1);assert.equal(url.searchParams.get('example'),e.value);
   assert.equal(url.pathname,new URL(page.url).pathname);assert.equal(url.hash,'');
   assert.ok(data.title.endsWith(e.label));
  }
  assert.throws(()=>sharePayload(page,'unlisted-private-input'),/listed public example/);
 }
 assert.equal(examples,17);
});
test('sharing rejects noncanonical URLs and treats Markdown titles as text',()=>{
 const page=pages[0];
 for(const url of ['https://evil.example/tool/','http://parsecove.com/base64/','https://parsecove.com/base64/?input=secret','https://parsecove.com/base64/#secret','https://name:password@parsecove.com/base64/','https://parsecove.com/base64','https://parsecove.com:1234/base64/']){
  assert.throws(()=>sharePayload({...page,url}),/Invalid public page configuration/);
 }
 const data=sharePayload({...page,title:'A [test] \\ next\nline'});
 assert.ok(data.markdown.startsWith('[A \\[test\\] \\\\ next line]('));
 assert.throws(()=>sharePayload({...page,examples:[{value:'x&input=secret',label:'Public'}]},'x&input=secret'),/listed public example/);
});
test('citations use the canonical page in three editable formats and escape HTML as text',()=>{
 for(const page of pages){
  assert.equal(citationPayload(page),sharePayload(page).markdown);
  assert.ok(citationPayload(page,'html').startsWith(`<a href="${page.url}">`));
  assert.equal(citationPayload(page,'text'),`ParseCove. ${page.title}. ${page.url}`);
  assert.throws(()=>citationPayload(page,'apa'),/Choose Markdown/);
 }
 const page={...pages[0],title:'A "title" <script>alert(1)</script> & test\nline'};
 const html=citationPayload(page,'html');
 assert.ok(html.includes('&quot;title&quot; &lt;script&gt;'));assert.ok(html.includes('&amp; test line'));
 assert.doesNotMatch(html,/<script>|\n/);
 assert.throws(()=>citationPayload({...page,url:page.url+'?input=PRIVATE'},'html'));
});
test('social and email drafts carry only a clean public page or listed example',()=>{
 for(const page of pages)for(const choice of ['',...page.examples.map(e=>e.value)]){
  const data=sharePayload(page,choice),destinations=shareDestinations({...page,currentInput:'PRIVATE',result:'PRIVATE'},choice);
  const x=new URL(destinations.x),linkedin=new URL(destinations.linkedin),email=new URL(destinations.email);
  assert.equal(x.origin,'https://x.com');assert.equal(x.pathname,'/intent/post');
  assert.equal(x.searchParams.get('url'),data.url);assert.equal(x.searchParams.get('text'),data.title);
  assert.equal(linkedin.origin,'https://www.linkedin.com');assert.equal(linkedin.searchParams.get('url'),data.url);
  assert.equal(email.protocol,'mailto:');assert.equal(email.searchParams.get('subject'),data.title);
  assert.equal(email.searchParams.get('body'),data.text+'\n\n'+data.url);
  assert.doesNotMatch(JSON.stringify(destinations),/PRIVATE|utm_|input=/);
  assert.equal(destinations.email.includes('+'),false,'mailto spaces use percent encoding');
 }
 assert.throws(()=>shareDestinations(pages[0],'private-preset'));
 assert.throws(()=>shareDestinations({...pages[0],url:pages[0].url+'#PRIVATE'}));
});
test('every indexable page has matching PNG Open Graph and large-card metadata',async()=>{
 let count=0;
 for(const {path,text} of docs){
  const meta=new Map([...text.matchAll(/<meta (?:property|name)="([^"]+)" content="([^"]*)">/g)].map(m=>[m[1],decodeHTML(m[2])]));
  if(path.pathname.includes('/embed/')){assert.equal(meta.get('robots'),'noindex,follow');assert.equal(meta.has('og:image'),false);continue;}
  if(path.pathname.endsWith('/404.html')){assert.equal(meta.has('og:image'),false);continue;}
  count++;assert.equal(meta.get('twitter:card'),'summary_large_image');
  assert.equal(meta.get('og:image'),meta.get('twitter:image'));assert.equal(meta.get('og:image:secure_url'),meta.get('og:image'));
  assert.equal(meta.get('og:image:width'),'1200');assert.equal(meta.get('og:image:height'),'630');
  assert.equal(meta.get('og:image:type'),'image/png');assert.ok(meta.get('og:image:alt').includes('Public developer example'));
  const url=new URL(meta.get('og:image'));assert.equal(url.origin,'https://parsecove.com');
  const png=await readFile(new URL('.'+url.pathname,root));
  assert.equal(png.subarray(1,4).toString(),'PNG');assert.equal(png.readUInt32BE(16),1200);assert.equal(png.readUInt32BE(20),630);
 }
 assert.equal(count,43);
});
test('all 40 committed public PNGs match their generated artwork sources',async()=>{
 const manifest=JSON.parse(await readFile(new URL('assets/share/cards-manifest.json',root),'utf8'));
 const rendered=JSON.parse(await readFile(new URL('assets/share/cards-rendered.json',root),'utf8'));
 assert.equal(manifest.length,40);assert.equal(rendered.length,40);
 for(const row of manifest){
  const source=await readFile(new URL('assets/share/'+row.source,root));
  const png=await readFile(new URL('assets/share/'+row.png,root));
  const record=rendered.find(r=>r.key===row.key);assert.ok(record,row.key);
  assert.equal(createHash('sha256').update(source).digest('hex'),row.source_sha256,row.key);
  assert.equal(record.source_sha256,row.source_sha256,row.key);
  assert.equal(createHash('sha256').update(png).digest('hex'),record.png_sha256,row.key);
 }
});
