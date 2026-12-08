// Presentation only: filtering the bounded issue list never changes the validation verdict.
export function schemaIssueView(issues,{query='',keyword='',page=0}={}){
 const normalized=String(query).slice(0,256).trim().toLowerCase();
 const counts=new Map();
 for(const item of issues)counts.set(item.keyword,(counts.get(item.keyword)||0)+1);
 const keywords=[...counts].map(([name,count])=>({name,count}));
 const selected=typeof keyword==='string'?keyword:'';
 const matches=issues.map((issue,index)=>({issue,index})).filter(({issue})=>(!selected||issue.keyword===selected)&&(!normalized||[issue.keyword,issue.message,issue.instancePath,issue.schemaPath].some(value=>typeof value==='string'&&value.toLowerCase().includes(normalized))));
 const pages=Math.max(1,Math.ceil(matches.length/10)),current=Math.min(Math.max(Number.isFinite(page)?Math.trunc(page):0,0),pages-1);
 return {query:normalized,keyword:selected,keywords,total:issues.length,matches,rows:matches.slice(current*10,(current+1)*10),page:current,pages};
}

export function filteredSchemaIssueReport(result,filters){
 const view=schemaIssueView(result.issues,filters);
 const {issues,...validation}=result;
 return {view:'filtered-listed-issues',validation,filters:{query:view.query,keyword:view.keyword},listedIssues:issues.length,matchingListedIssues:view.matches.length,scope:'A filtered view of the bounded listed issues, not an exhaustive error scan. Zero matches does not mean valid JSON. The original validation verdict and truncation flag are unchanged.',issues:view.matches.map(({issue,index})=>({listedIssue:index+1,...issue}))};
}
