import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {decodeHTML} from 'entities';
import {webcrypto} from 'node:crypto';
import {fromISO,decodeText,parseImage,convertUnits} from '../dist/assets/core.js';
import {generateClamp,evaluateClamp} from '../dist/assets/clamp-core.js';
import {hexColor,unescapeJson,hexBytes,utf8Text} from '../dist/assets/conversion-core.js';
import {rgbaFromHex} from '../dist/assets/rgba-core.js';
import {transformJson,compareJson} from '../dist/assets/json-document.js';
import {yamlToJson} from '../dist/assets/yaml-core.js';
import {csvToJson} from '../dist/assets/csv-core.js';
import {inspectJsonl} from '../dist/assets/jsonl-core.js';
import {removeDuplicateLines} from '../dist/assets/dedupe-lines-core.js';
import {evaluateRegex} from '../dist/assets/regex-core.js';
import {generateUuids,formatUuids} from '../dist/assets/uuid-core.js';
import {htmlEncode} from '../dist/assets/html-entities-core.js';
import {urlTransform} from '../dist/assets/encoding-core.js';
import {parseWebURL} from '../dist/assets/url-parser-core.js';
import {textToBinary} from '../dist/assets/binary-core.js';

const root=new URL('../',import.meta.url);
const cases=JSON.parse(readFileSync(new URL('tool-topic-cases.json',root),'utf8'));
const v4=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const display=value=>typeof value==='string'?value:JSON.stringify(value,null,2);
function rendered(html,id){
 const match=html.match(new RegExp(`<pre id="${id}"[^>]*><code>([\\s\\S]*?)</code></pre>`));
 assert.ok(match,`Missing complete ${id}`);return decodeHTML(match[1]);
}
for(const [slug,c] of Object.entries(cases))test(`published worked case: ${slug}`,()=>{
 let result;
 switch(c.kind){
  case 'timestamp':{const r=fromISO(c.input);result={seconds:r.seconds,milliseconds:r.ms,UTC:r.iso};break;}
  case 'unit-px':case 'unit-rem':{const rem=c.kind==='unit-rem';result=convertUnits(c.input,c.settings.root,rem?'rem':'px',c.settings.precision).map(r=>r.output+(rem?'px':'rem')).join('\n');break;}
  case 'clamp':{const r=generateClamp(c.input);result=r.expression;assert.deepEqual([400,800,1200].map(w=>evaluateClamp(r,w)),[16,20,24]);break;}
  case 'base64':case 'base64url':result=decodeText(c.input,c.settings.variant);break;
  case 'image-decode':{const r=parseImage(c.input),png=readFileSync(new URL('dist'+c.asset,root));assert.deepEqual(Buffer.from(r.bytes),png);result={mime:r.mime,width:png.readUInt32BE(16),height:png.readUInt32BE(20),bytes:png.length};break;}
  case 'image-encode':result='data:image/png;base64,'+readFileSync(new URL('dist'+c.asset,root)).toString('base64');break;
  case 'hex-color':result=hexColor(c.input).rgb;break;
  case 'rgba':{const r=rgbaFromHex(c.input,c.settings.opacity);result=r.rgba;assert.equal(r.hex,c.nearestHex);break;}
  case 'json-unescape':result=unescapeJson(c.input,c.settings.kind);break;
  case 'json-minify':result=transformJson(c.input,c.settings).output;break;
  case 'json-compare':{const r=compareJson(c.input,c.second);result={equal:r.equal,changedPaths:r.differences.map(d=>d.path)};break;}
  case 'yaml':result=yamlToJson(c.input).output;break;
  case 'csv':result=csvToJson(c.input,c.settings).output;break;
  case 'jsonl':{const r=inspectJsonl(c.input,c.settings);result={total:r.total,valid:r.valid,errors:r.errors};break;}
  case 'dedupe':result=removeDuplicateLines(c.input,c.settings).output;break;
  case 'regex':result=evaluateRegex({...c.settings,input:c.input}).replacement.text;break;
  case 'uuid':{
   const refs=c.expected.trim().split('\n');assert.equal(refs.length,c.input.count);assert.ok(refs.every(v=>v4.test(v)));
   const fresh=generateUuids(c.input.count,webcrypto);assert.equal(fresh.length,2);assert.ok(fresh.every(v=>v4.test(v)));
   assert.equal(new Set(fresh).size,2);assert.equal(formatUuids(fresh,c.input),fresh.join('\n')+'\n');
   result=c.expected;break;
  }
  case 'html':result=htmlEncode(c.input,c.settings.style);break;
  case 'url':result=urlTransform(c.input,c.settings);break;
  case 'url-parser':{const r=parseWebURL(c.input,c.settings);result={hostname:r.components.hostname,queryPairs:r.query.pairs.map(p=>[p.name,p.value]),fragment:r.components.hash};break;}
  case 'hex':result=utf8Text(hexBytes(c.input));break;
  case 'binary':result=textToBinary(c.input,c.settings).binary;break;
  default:assert.fail(`Untested case kind: ${c.kind}`);
 }
 assert.deepEqual(result,c.expected,'The public expectation must agree with the production converter');
 const html=readFileSync(new URL(`dist/${slug}/index.html`,root),'utf8');
 assert.equal(rendered(html,'topic-case-input'),display(c.input));
 if(c.second)assert.equal(rendered(html,'topic-case-second'),c.second);
 assert.equal(rendered(html,'topic-case-result'),display(c.expected),'Rendered HTML must retain complete bytes, entities, escapes and newlines');
 assert.equal((html.match(/class="topic-nav"/g)||[]).length,1);
 assert.equal((html.match(/class="topic-steps"/g)||[]).length,1);
 assert.equal((html.match(/class="topic-section topic-scope"/g)||[]).length,1);
 assert.ok(html.includes('Choose it when '),'The scope section must give a task-specific selection reason');
 assert.ok(html.includes('Limits and interpretation'),'Capabilities must state their boundaries');
 assert.ok(html.includes('Verify the worked case'),'The selection reason must link to reproducible evidence');
 assert.ok(html.indexOf('id="topic-tool"')<html.indexOf('id="topic-case"'),'Workbench remains ahead of supporting content');
});
