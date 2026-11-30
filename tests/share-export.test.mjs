import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {pageExport} from '../dist/assets/share-export-core.js';

const root=new URL('../dist/',import.meta.url);
async function documents(directory=root){
 const rows=[];
 for(const item of await readdir(directory,{withFileTypes:true})){
  const url=new URL(item.name+(item.isDirectory()?'/':''),directory);
  if(item.isDirectory())rows.push(...await documents(url));
  else if(item.name.endsWith('.html'))rows.push(await readFile(url,'utf8'));
 }
 return rows;
}
const pages=(await documents()).flatMap(text=>{
 const data=text.match(/id="share-page-data">([\s\S]*?)<\/script>/);return data?[JSON.parse(data[1])]:[];
});
test('all 38 tool/guide pages export deterministic UTF-8 public summaries in two formats',()=>{
 assert.equal(pages.length,38);
 for(const page of pages)for(const format of ['markdown','text']){
  const file=pageExport({...page,currentInput:'PRIVATE_EXPORT',result:'PRIVATE_EXPORT',example:'PRIVATE_EXPORT'},format);
  assert.equal(file.text,pageExport(page,format).text);
  assert.ok(file.text.includes(page.url));assert.ok(file.text.includes('ParseCove'));
  assert.ok(file.text.endsWith('\n'));assert.ok(file.text.includes('Tool inputs and results are not included.'));
  assert.doesNotMatch(file.text,/PRIVATE_EXPORT|\?example=|\?input=|#theme=/);
  assert.match(file.filename,/^parsecove-[a-z0-9-]+-page\.(md|txt)$/);
  assert.equal(file.mime,format==='markdown'?'text/markdown;charset=utf-8':'text/plain;charset=utf-8');
  assert.equal(file.text.startsWith('# '),format==='markdown');
  assert.equal(Buffer.from(file.text,'utf8').toString('utf8'),file.text);
  assert.equal(file.text.charCodeAt(0)===0xfeff,false);
 }
});
test('public cover exports resolve to existing 1200 by 630 PNG files with safe download names',async()=>{
 for(const page of pages){
  const file=pageExport(page);assert.equal(file.coverPath,page.cover);
  assert.match(file.coverFilename,/^parsecove-[a-z0-9-]+-public-cover\.png$/);
  const png=await readFile(new URL('.'+file.coverPath,root));
  assert.equal(png.subarray(1,4).toString(),'PNG');assert.equal(png.readUInt32BE(16),1200);assert.equal(png.readUInt32BE(20),630);
 }
});
test('exports reject noncanonical resources and render Markdown labels as text',()=>{
 const page=pages[0];
 for(const change of [{url:page.url+'?input=PRIVATE'},{url:page.url+'#PRIVATE'},{url:'https://evil.example/tool/'},{kind:'page'},{cover:'https://evil.example/image.png'},{cover:'/assets/share/cards/../secret.png'},{cover:'javascript:alert(1)'},{cover:'/assets/share/cards/image.png?input=PRIVATE'}])assert.throws(()=>pageExport({...page,...change}));
 for(const format of ['html','json','md',null])assert.throws(()=>pageExport(page,format));
 const file=pageExport({...page,title:'<script>alert(1)</script> [x] *value*\n#next',description:'<img src=x onerror=alert(1)> & text'});
 assert.doesNotMatch(file.text,/<script|<img/);assert.ok(file.text.includes('&lt;script&gt;'));
 assert.ok(file.text.includes('\\[x\\] \\*value\\* \\#next'));
});
