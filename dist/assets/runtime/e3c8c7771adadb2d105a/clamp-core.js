// CSS pixels are the reference coordinate system; rem is resolved at an explicit root.
export const clampDefaults={start:'16',end:'32',minWidth:'400',maxWidth:'1200',root:'16',inputUnit:'px',outputUnit:'rem'};
function number(value,label,min,max,integer=false){
 const s=String(value).trim();
 if(!/^(?:\d+(?:\.\d*)?|\.\d+)$/.test(s))throw Error(`Enter ${label} as a plain decimal number.`);
 const n=Number(s);
 if(!Number.isFinite(n)||n<min||n>max||(integer&&!Number.isInteger(n)))throw Error(`${label} must be ${integer?'a whole number ':''}from ${min} to ${max}.`);
 return n;
}
export function cssNumber(n){return Number(n.toFixed(10)).toString();}
export function generateClamp(values){
 const {inputUnit,outputUnit}=values;
 if(!['px','rem'].includes(inputUnit)||!['px','rem'].includes(outputUnit))throw Error('Choose px or rem units.');
 const root=number(values.root,'reference root size',1,100);
 const start=number(values.start,'starting font size',0.01,1000)*(inputUnit==='rem'?root:1);
 const end=number(values.end,'ending font size',0.01,1000)*(inputUnit==='rem'?root:1);
 if(start>1000||end>1000)throw Error('Each font size must resolve to at most 1000 CSS px at the reference root.');
 const minWidth=number(values.minWidth,'smaller viewport',100,10000,true);
 const maxWidth=number(values.maxWidth,'larger viewport',100,10000,true);
 if(maxWidth<=minWidth)throw Error('The larger viewport must be greater than the smaller viewport.');
 const slope=(end-start)/(maxWidth-minWidth),intercept=start-slope*minWidth;
 const divisor=outputUnit==='rem'?root:1;
 const low=Math.min(start,end)/divisor,high=Math.max(start,end)/divisor;
 const preferred=slope===0?`${cssNumber(low)}${outputUnit}`:`calc(${cssNumber(intercept/divisor)}${outputUnit} ${slope<0?'-':'+'} ${cssNumber(Math.abs(slope*100))}vw)`;
 const expression=`clamp(${cssNumber(low)}${outputUnit}, ${preferred}, ${cssNumber(high)}${outputUnit})`;
 return {expression,css:`.fluid-text {\n  font-size: ${expression};\n}`,start,end,minWidth,maxWidth,root,inputUnit,outputUnit,slope,intercept,low,high};
}
export function evaluateClamp(result,width,actualRoot=result.root){
 const scale=result.outputUnit==='rem'?actualRoot/result.root:1;
 return Math.max(Math.min(result.start,result.end)*scale,Math.min(Math.max(result.start,result.end)*scale,result.intercept*scale+result.slope*width));
}
