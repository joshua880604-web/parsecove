// A bounded, explicitly documented JSONPath subset over the original JSON AST.
// No eval, user-defined functions, dynamic regular expressions or Number values.
import {jsonDocument,numberIdentity} from './json-document.js';
import {createJsonExplorerModel} from './json-explorer-core.js';
import {requireUnicode} from './conversion-core.js';

export const JSONPATH_LIMITS=Object.freeze({query:4096,segments:64,predicateDepth:16,predicates:64,matches:10000,work:1000000,output:3000000,preview:20000,visible:100});
const missing=Object.freeze({type:'missing'});

class Parser{
 constructor(text){
  if(typeof text!=='string'||!text.length||text.length>JSONPATH_LIMITS.query)throw Error('Enter a JSONPath of 1–4,096 UTF-16 code units.');
  requireUnicode(text);this.text=text;this.i=0;this.depth=0;this.terms=0;
 }
 fail(message){throw Error(`JSONPath column ${this.i+1}: ${message}`);}
 ws(){while(/[\t\r\n ]/.test(this.text[this.i]??'')&&this.i<this.text.length)this.i++;}
 eat(value){this.ws();if(this.text.startsWith(value,this.i)){this.i+=value.length;return true;}return false;}
 need(value){if(!this.eat(value))this.fail(`Expected ${JSON.stringify(value)}.`);}
 name(){const match=/^[A-Za-z_\u0080-\uffff][A-Za-z_0-9\u0080-\uffff]*/.exec(this.text.slice(this.i));if(!match)this.fail('Use a property name or a quoted bracket key.');this.i+=match[0].length;return match[0];}
 quoted(){
  this.ws();const quote=this.text[this.i++];let value='';
  if(!['"',"'"].includes(quote))this.fail('Expected a quoted string.');
  while(this.i<this.text.length){
   const char=this.text[this.i++];if(char===quote){requireUnicode(value);return value;}
   if(char.charCodeAt(0)<32)this.fail('Escape control characters in quoted strings.');
   if(char!=='\\'){value+=char;continue;}
   const escape=this.text[this.i++],simple={'"':'"',"'":"'",'\\':'\\','/':'/','b':'\b','f':'\f','n':'\n','r':'\r','t':'\t'};
   if(escape==='u'){const hex=this.text.slice(this.i,this.i+4);if(!/^[0-9a-f]{4}$/i.test(hex))this.fail('Use four hexadecimal digits after \\u.');value+=String.fromCharCode(parseInt(hex,16));this.i+=4;}
   else if(Object.hasOwn(simple,escape))value+=simple[escape];else this.fail('Unsupported string escape.');
  }
  this.fail('Unterminated quoted string.');
 }
 integer(optional=false){this.ws();const match=/^-?(?:0|[1-9]\d*)/.exec(this.text.slice(this.i));if(!match){if(optional)return null;this.fail('Use a safe integer array index.');}this.i+=match[0].length;const value=Number(match[0]);if(!Number.isSafeInteger(value))this.fail('Array indexes and slice bounds must be safe integers.');return value;}
 bracket(singular=false){
  this.need('[');this.ws();let selector;
  if(['"',"'"].includes(this.text[this.i]))selector={kind:'name',name:this.quoted()};
  else if(!singular&&this.eat('*'))selector={kind:'wildcard'};
  else if(!singular&&this.eat('?')){this.need('(');selector={kind:'filter',expression:this.or()};this.need(')');}
  else{
   const start=this.integer(true);
   if(!singular&&this.eat(':')){
    const end=this.integer(true);let step=1;if(this.eat(':'))step=this.integer(true)??1;
    if(step===0)this.fail('Slice step zero is not supported; use a nonzero integer.');
    selector={kind:'slice',start,end,step};
   }else{if(start===null)this.fail('Use a key, index, wildcard, slice or supported filter.');selector={kind:'index',index:start};}
  }
  this.need(']');return selector;
 }
 path(singular=false){
  this.ws();const root=this.text[this.i++];if(root!=='$'&&(!singular||root!=='@'))this.fail('Start a document query with $. Filters may also use @.');
  const segments=[];
  while(true){
   this.ws();let selector,recursive=false;
   if(this.text[this.i]==='.'){
    this.i++;if(this.text[this.i]==='.'){if(singular)this.fail('Filter operands need singular paths, without recursive descent.');this.i++;recursive=true;}
    if(recursive&&this.text[this.i]==='[')selector=this.bracket();
    else if(!singular&&this.text[this.i]==='*'){this.i++;selector={kind:'wildcard'};}
    else selector={kind:'name',name:this.name()};
   }else if(this.text[this.i]==='[')selector=this.bracket(singular);else break;
   if(segments.length===JSONPATH_LIMITS.segments)this.fail('A path supports at most 64 segments.');segments.push({...selector,recursive});
  }
  return {root,segments};
 }
 operand(){
  this.ws();const char=this.text[this.i];
  if(char==='@'||char==='$')return {path:this.path(true)};
  if(char==='"'||char==="'")return {literal:{type:'string',value:this.quoted()}};
  for(const [token,value,type] of [['true',true,'boolean'],['false',false,'boolean'],['null',null,'null']])if(this.text.startsWith(token,this.i)){this.i+=token.length;return {literal:{type,value}};}
  const number=/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/.exec(this.text.slice(this.i));
  if(number){this.i+=number[0].length;numberIdentity(number[0]);return {literal:{type:'number',token:number[0]}};}
  this.fail('Use a singular @/$ path or a scalar JSON literal.');
 }
 predicate(){
  if(++this.terms>JSONPATH_LIMITS.predicates)this.fail('Use at most 64 filter terms.');
  if(++this.depth>JSONPATH_LIMITS.predicateDepth)this.fail('Filter nesting exceeds 16 levels.');
  let result;
  if(this.eat('!'))result={kind:'not',value:this.predicate()};
  else if(this.eat('(')){result=this.or();this.need(')');}
  else{
   const left=this.operand();this.ws();const op=/^(==|!=|<=|>=|<|>)/.exec(this.text.slice(this.i));
   if(op){this.i+=op[0].length;result={kind:'compare',op:op[0],left,right:this.operand()};}
   else{if(!left.path)this.fail('A filter existence test needs a path.');result={kind:'exists',value:left};}
  }
  this.depth--;return result;
 }
 and(){let value=this.predicate();while(this.eat('&&'))value={kind:'and',left:value,right:this.predicate()};return value;}
 or(){let value=this.and();while(this.eat('||'))value={kind:'or',left:value,right:this.and()};return value;}
 parse(){const result=this.path();this.ws();if(this.i!==this.text.length)this.fail('Unsupported syntax. Unions, functions, regex and arithmetic are not implemented.');return result;}
}

function decimalOrder(a,b,tick){
 tick(a.length+b.length);const first=numberIdentity(a),second=numberIdentity(b);if(first===second)return 0;
 const parts=value=>{if(value==='0')return {sign:0,digits:'0',power:0n};const minus=value[0]==='-',split=value.indexOf('e'),digits=value.slice(minus?1:0,split);return {sign:minus?-1:1,digits,power:BigInt(value.slice(split+1))};};
 const x=parts(first),y=parts(second);if(x.sign!==y.sign)return x.sign<y.sign?-1:1;
 const xm=BigInt(x.digits.length)+x.power,ym=BigInt(y.digits.length)+y.power;
 let order;
 if(xm!==ym)order=xm<ym?-1:1;
 else{const length=Math.max(x.digits.length,y.digits.length),xd=x.digits.padEnd(length,'0'),yd=y.digits.padEnd(length,'0');order=xd===yd?0:xd<yd?-1:1;}
 return order*x.sign;
}
function stringOrder(a,b,tick){
 let i=0,j=0;
 while(i<a.length&&j<b.length){tick();const x=a.codePointAt(i),y=b.codePointAt(j);if(x!==y)return x<y?-1:1;i+=x>65535?2:1;j+=y>65535?2:1;}
 return i===a.length?(j===b.length?0:-1):1;
}

export function queryJsonPath(raw,expression){return queryJsonDocument(jsonDocument(raw),expression,raw);}
export function queryJsonDocument(document,expression,original=document.source){
 const parsed=new Parser(expression).parse(),model=createJsonExplorerModel(document,original);let work=model.entries.length;
 const tick=(count=1)=>{work+=count;if(work>JSONPATH_LIMITS.work)throw Error('JSONPath evaluation exceeds its 1,000,000-step work budget. Use a narrower path.');};
 function child(id,selector){
  const item=model.entry(id);tick();
  if(selector.kind==='index'){if(item.node.type!=='array')return undefined;const n=selector.index<0?item.children.length+selector.index:selector.index;return item.children[n];}
  if(item.node.type!=='object')return undefined;
  for(const next of item.children){tick();if(model.entry(next).segment===selector.name)return next;}
 }
 function operand(value,context){
  if(value.literal)return value.literal;
  let id=value.path.root==='$'?0:context;
  for(const selector of value.path.segments){id=child(id,selector);if(id===undefined)return missing;}
  const node=model.entry(id).node;return {type:node.type,value:node.value,token:node.type==='number'?model.value(id):undefined};
 }
 function condition(value,context){
  tick();
  if(value.kind==='and')return condition(value.left,context)&&condition(value.right,context);
  if(value.kind==='or')return condition(value.left,context)||condition(value.right,context);
  if(value.kind==='not')return !condition(value.value,context);
  if(value.kind==='exists')return operand(value.value,context).type!=='missing';
  const a=operand(value.left,context),b=operand(value.right,context),op=value.op;
  if(['object','array'].includes(a.type)||['object','array'].includes(b.type))throw Error('This JSONPath subset compares scalar filter values only. Use a singular scalar path or an existence test.');
  let equal=false,order=null;
  if(a.type===b.type){
   if(a.type==='number'){order=decimalOrder(a.token,b.token,tick);equal=order===0;}
   else if(a.type==='string'){order=stringOrder(a.value,b.value,tick);equal=order===0;}
   else equal=a.type==='missing'||a.value===b.value;
  }
  if(op==='==')return equal;if(op==='!=')return !equal;
  if(order===null)return false;
  return op==='<'?order<0:op==='<='?order<=0:op==='>'?order>0:order>=0;
 }
 function select(id,selector,add){
  tick();const item=model.entry(id),children=item.children;
  if(['name','index'].includes(selector.kind)){const found=child(id,selector);if(found!==undefined)add(found);}
  else if(selector.kind==='wildcard'){for(const found of children){tick();add(found);}}
  else if(selector.kind==='filter'){for(const found of children){tick();if(condition(selector.expression,found))add(found);}}
  else if(item.node.type==='array'){
   const length=children.length,step=selector.step;
   const bound=(value,fallback)=>value===null?fallback:Math.max(step>0?0:-1,Math.min(value<0?value+length:value,step>0?length:length-1));
   const start=bound(selector.start,step>0?0:length-1),end=bound(selector.end,step>0?length:-1);
   for(let i=start;step>0?i<end:i>end;i+=step){tick();add(children[i]);}
  }
 }
 let ids=[0];
 for(const selector of parsed.segments){
  const next=[],add=id=>{if(next.length===JSONPATH_LIMITS.matches)throw Error('A JSONPath stage exceeds 10,000 matches. Use a narrower expression; no partial result was returned.');next.push(id);};
  for(const id of ids){
   if(!selector.recursive)select(id,selector,add);
   else{const stack=[id];while(stack.length){tick();const current=stack.pop();select(current,selector,add);const children=model.entry(current).children;for(let i=children.length-1;i>=0;i--)stack.push(children[i]);}}
  }
  ids=next;
 }
 const lineStarts=[0],crlfEnds=[];
 for(let i=0;i<original.length;i++){if(original[i]==='\r'){if(original[i+1]==='\n'){i++;crlfEnds.push(i+1);}lineStarts.push(i+1);}else if(original[i]==='\n')lineStarts.push(i+1);}
 const upper=(array,value)=>{let low=0,high=array.length;while(low<high){const mid=(low+high)>>1;if(array[mid]<=value)low=mid+1;else high=mid;}return low;};
 const bom=original.length-document.source.length,matches=[];let length=4;
 for(const id of ids){
  const source=model.value(id),pointer=model.path(id),node=model.entry(id).node,start=node.offset+bom,end=start+node.length,line=upper(lineStarts,start);
  if(pointer===null)throw Error('A matched JSON Pointer exceeds 4,096 characters. Use shorter keys or a smaller document.');
  length+=source.length+2;if(length>JSONPATH_LIMITS.output)throw Error('Matched JSON exceeds the 3,000,000-character output budget. Use a narrower expression.');
  matches.push({pointer,type:node.type,source,start,end,line,column:start-lineStarts[line-1]+1,editorStart:start-upper(crlfEnds,start),editorEnd:end-upper(crlfEnds,end)});
 }
 const output=matches.length?'[\n'+matches.map(match=>match.source).join(',\n')+'\n]':'[]';
 return {expression,count:matches.length,matches,output,work,policy:'Child selectors retain source order; recursive selectors visit parent containers before their descendants. Source number/string tokens are preserved. JSON Pointer locations are distinct from JSONPath expressions.'};
}
