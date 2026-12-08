import {build} from 'esbuild';
import {readFile,writeFile,readdir} from 'node:fs/promises';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';

const packages=['ajv','ajv-formats','fast-deep-equal','fast-uri','json-schema-traverse','require-from-string'],licenses=[],records=[];
for(const name of packages){
 const pkg=JSON.parse(await readFile(`node_modules/${name}/package.json`,'utf8'));
 const licenseName=(await readdir(`node_modules/${name}`)).find(file=>/^licen[sc]e(?:\.(?:txt|md))?$/i.test(file));
 const license=await readFile(`node_modules/${name}/${licenseName}`,'utf8');
 licenses.push(`${name} ${pkg.version} (${pkg.license})\n${license}`);
 records.push({name,version:pkg.version,license:pkg.license,source:`https://www.npmjs.com/package/${name}/v/${pkg.version}`});
}
const file='dist/assets/vendor/json-schema.js';
await build({entryPoints:['scripts/json-schema-vendor-entry.js'],outfile:file,bundle:true,minify:true,format:'esm',platform:'browser',target:'es2022',legalComments:'inline',alias:{'fast-deep-equal':resolve('scripts/json-schema-equal.cjs')},banner:{js:'/* Ajv + ajv-formats; JSON-only equality/uniqueness and exact multipleOf adapters. See json-schema.LICENSE.txt and json-schema-manifest.json. */'}});
await writeFile('dist/assets/vendor/json-schema.LICENSE.txt',licenses.join('\n\n---\n\n'));
await writeFile('dist/assets/vendor/json-schema-manifest.json',JSON.stringify({packages:records,file,sha256:createHash('sha256').update(await readFile(file)).digest('hex'),adapters:['JSON-only deep equality','JSON-only uniqueItems','enum handling for supported dialects','exact decimal multipleOf after numeric preflight','bundled HTTP/HTTPS meta-schema aliases']},null,2)+'\n');
console.log('Published pinned local JSON Schema validator bundle.');
