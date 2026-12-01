import {generateClamp,evaluateClamp,cssNumber} from './clamp-core.js';

export function generateClampTokens(raw,settings,{prefix='fluid'}={}){
 if(typeof raw!=='string'||raw.length>12000)throw Error('Token input must fit within 12,000 characters.');
 if(!/^[A-Za-z][A-Za-z0-9_-]{0,31}$/.test(prefix))throw Error('Use a prefix of 1–32 ASCII letters, digits, hyphens or underscores, starting with a letter.');
 const lines=raw.replace(/\r\n/g,'\n').replace(/\n$/,'').split('\n');
 if(lines.length>30)throw Error('Use at most 30 named tokens.');
 const names=new Set(),tokens=[];
 for(const [i,line] of lines.entries()){
  const fields=line.split(',').map(value=>value.trim());
  if(fields.length!==3)throw Error(`Line ${i+1}: use name,start,end with no header, quotes or extra fields.`);
  const [name,start,end]=fields;
  if(!/^[A-Za-z][A-Za-z0-9_-]{0,47}$/.test(name))throw Error(`Line ${i+1}: token names must start with an ASCII letter and use at most 48 letters, digits, hyphens or underscores.`);
  if(names.has(name))throw Error(`Line ${i+1}: duplicate token name ${name}. Names are case-sensitive.`);
  names.add(name);let rule;
  try{rule=generateClamp({...settings,start,end},{allowZero:true});}catch(error){throw Error(`Line ${i+1}: ${error.message}`);}
  const mid=(rule.minWidth+rule.maxWidth)/2;
  tokens.push({name,property:`--${prefix}-${name}`,input:{start,end},rule,checks:[rule.minWidth,mid,rule.maxWidth].map(width=>({width,size:evaluateClamp(rule,width)}))});
 }
 const first=tokens[0].rule;
 const context=first.widthUnit==='cqw'?'/* Apply tokens to descendants of an eligible width query container. */\n.fluid-container {\n  container-type: inline-size;\n  writing-mode: horizontal-tb;\n}\n\n':'';
 const css=context+':root {\n'+tokens.map(token=>`  ${token.property}: ${token.rule.expression};`).join('\n')+'\n}\n';
 const manifest={version:1,reference:{root:first.root,inputUnit:first.inputUnit,outputUnit:first.outputUnit,widthUnit:first.widthUnit,minWidth:first.minWidth,maxWidth:first.maxWidth},prefix,tokens:tokens.map(({name,property,input,rule,checks})=>({name,property,input,expression:rule.expression,checks})),policy:'Widths are CSS pixels. cqw requires an eligible ancestor query container; it is physical width, not the logical inline axis. rem output is calibrated at the reference root. No automatic type scale, layout or accessibility guarantee is inferred.'};
 return {tokens,css,manifest,json:JSON.stringify(manifest,null,2)+'\n',note:`${tokens.length} tokens · ${first.widthUnit==='cqw'?'query-container':'viewport'} width · ${cssNumber(first.minWidth)}–${cssNumber(first.maxWidth)}px · reference root ${cssNumber(first.root)}px. All rows validated; zero lengths are allowed for spacing.`};
}
