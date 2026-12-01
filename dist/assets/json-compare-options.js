import {parsePointer,resolvePointer,pointerSegment} from './json-pointer.js';

export function comparisonOptions(left,right,{ignorePaths=[],arrayMode='ordered',arrayPath='/items',arrayKey='/id'},numberIdentity){
 if(!['ordered','unordered','keyed'].includes(arrayMode))throw Error('Choose ordered arrays, unordered values or one keyed object array.');
 if(!Array.isArray(ignorePaths)||ignorePaths.length>100)throw Error('Use at most 100 exact ignored JSON Pointer paths.');
 const ignored=new Set(),matches=[];let pathBudget=0;
 function crossesArray(root,tokens){let node=root;for(const token of tokens){if(node?.type==='array')return true;node=resolvePointer(node,[token]);if(!node)break;}return false;}
 for(const path of ignorePaths){
  const tokens=parsePointer(path,{allowRoot:false});pathBudget+=path.length;if(pathBudget>20000)throw Error('Ignored paths exceed 20,000 characters in total.');
  const canonical='/'+tokens.map(pointerSegment).join('/');if(ignored.has(canonical))continue;
  if(arrayMode!=='ordered'&&(crossesArray(left.root,tokens)||crossesArray(right.root,tokens)))throw Error('Per-index exclusions require ordered arrays. In other modes, exclude a whole array or a field outside arrays.');
  ignored.add(canonical);matches.push({path:canonical,left:!!resolvePointer(left.root,tokens),right:!!resolvePointer(right.root,tokens)});
 }
 let targetLeft,targetRight,leftKeys,rightKeys,keyTokens;
 function keyedRows(node,doc,side){
  const map=new Map();if(!node)return map;if(node.type!=='array')throw Error(`${side}: the keyed array path must address an array.`);
  for(const [index,item] of (node.children||[]).entries()){
   const key=item.type==='object'?resolvePointer(item,keyTokens):null;
   if(!key||!['string','number'].includes(key.type))throw Error(`${side}: item ${index} needs an object with a string or number at the selected item-key pointer.`);
   const identity=key.type==='string'?'s:'+JSON.stringify(key.value):'n:'+numberIdentity(doc.source.slice(key.offset,key.offset+key.length));
   if(map.has(identity))throw Error(`${side}: duplicate item key at indexes ${map.get(identity).index} and ${index}. Keyed matching requires unique values.`);
   map.set(identity,{node:item,index});
  }
  return map;
 }
 if(arrayMode==='keyed'){
  const targetTokens=parsePointer(arrayPath);keyTokens=parsePointer(arrayKey,{allowRoot:false});
  arrayPath=targetTokens.length?'/'+targetTokens.map(pointerSegment).join('/'):'';arrayKey='/'+keyTokens.map(pointerSegment).join('/');
  if([...ignored].some(path=>arrayPath===path||arrayPath.startsWith(path+'/')))throw Error('The keyed array cannot also be excluded by an ignored path.');
  targetLeft=resolvePointer(left.root,targetTokens);targetRight=resolvePointer(right.root,targetTokens);
  if(!targetLeft&&!targetRight)throw Error('The keyed array path was not found in either document.');
  leftKeys=keyedRows(targetLeft,left,'Left');rightKeys=keyedRows(targetRight,right,'Right');
 }
 const ids=new WeakMap(),intern=new Map();let next=1,signatureWork=0;
 function semanticId(node,doc){
  if(ids.has(node))return ids.get(node);let key;
  if(node.type==='object')key='o:'+JSON.stringify((node.children||[]).map(p=>[p.children[0].value,semanticId(p.children[1],doc)]).sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0));
  else if(node.type==='array')key='a:'+JSON.stringify((node.children||[]).map(n=>semanticId(n,doc)).sort((a,b)=>a-b));
  else if(node.type==='number')key='n:'+numberIdentity(doc.source.slice(node.offset,node.offset+node.length));
  else key=node.type+':'+JSON.stringify(node.value);
  signatureWork+=key.length;if(signatureWork>4000000)throw Error('Unordered matching exceeds its 4,000,000-character semantic-work budget. Use ordered mode or a smaller document.');
  let id=intern.get(key);if(id===undefined){id=next++;intern.set(key,id);}ids.set(node,id);return id;
 }
 return {
  ignored,
  rules:{arrayMode,arrayPath:arrayMode==='keyed'?arrayPath:null,arrayKey:arrayMode==='keyed'?arrayKey:null,ignoredPaths:[...ignored],ignoreMatches:matches},
  isKeyed:(a,b)=>arrayMode==='keyed'&&a===targetLeft&&b===targetRight,
  keyedPairs:()=>[...new Set([...leftKeys.keys(),...rightKeys.keys()])].map(key=>[leftKeys.get(key),rightKeys.get(key)]),
  unordered(a,b,pathA,pathB,emit){
   const rightIds=(b.children||[]).map(node=>semanticId(node,right)),buckets=new Map(),used=new Set();
   rightIds.forEach((id,index)=>{if(!buckets.has(id))buckets.set(id,{indices:[],cursor:0});buckets.get(id).indices.push(index);});
   for(const [index,node] of (a.children||[]).entries()){
    const bucket=buckets.get(semanticId(node,left));
    if(bucket&&bucket.cursor<bucket.indices.length)used.add(bucket.indices[bucket.cursor++]);
    else if(!emit(pathA+'/'+index,null,node,null))return;
   }
   for(const [index,node] of (b.children||[]).entries())if(!used.has(index)&&!emit(null,pathB+'/'+index,null,node))return;
  }
 };
}
