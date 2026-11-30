import {evaluateRegex,regexReportJSON} from './regex-core.js';
self.onmessage=event=>{
 try{const report=evaluateRegex(event.data);self.postMessage({type:'result',report,json:regexReportJSON(report)});}
 catch(error){self.postMessage({type:'error',message:error?.message||'Regular expression testing failed.'});}
};
self.postMessage({type:'ready'});
