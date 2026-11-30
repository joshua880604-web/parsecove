// Share only build-provided public pages and explicitly listed example tokens.
export function sharePayload(page,choice=''){
 const url=new URL(page.url);
 if(url.origin!=='https://parsecove.com'||url.username||url.password||url.search||url.hash||!/^\/(?:[a-z0-9]+(?:-[a-z0-9]+)*\/)*$/.test(url.pathname))throw Error('Invalid public page configuration.');
 let title=page.title;
 if(choice){
  const example=(page.examples||[]).find(item=>item.value===choice);
  if(!example||!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(example.value))throw Error('Choose a listed public example.');
  url.searchParams.set('example',example.value);title+=' — '+example.label;
 }
 const label=String(title).replace(/[\r\n]+/g,' ').replace(/([\\\[\]])/g,'\\$1');
 return {title,text:page.description,url:url.href,markdown:`[${label}](${url.href})`};
}
