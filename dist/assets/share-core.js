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

const htmlText=value=>String(value).replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
export function citationPayload(page,format='markdown'){
 const data=sharePayload(page),title=String(data.title).replace(/[\r\n]+/g,' ').trim();
 if(format==='markdown')return data.markdown;
 if(format==='html')return `<a href="${data.url}">${htmlText(title)} — ParseCove</a>`;
 if(format==='text')return `ParseCove. ${title}. ${data.url}`;
 throw Error('Choose Markdown, HTML or plain text.');
}

export function shareDestinations(page,choice=''){
 const data=sharePayload(page,choice),title=String(data.title).replace(/[\r\n]+/g,' ');
 return {
  x:'https://x.com/intent/post?'+new URLSearchParams({url:data.url,text:title}),
  linkedin:'https://www.linkedin.com/sharing/share-offsite/?'+new URLSearchParams({url:data.url}),
  email:'mailto:?'+new URLSearchParams({subject:title,body:data.text+'\n\n'+data.url}).toString().replace(/\+/g,'%20'),
 };
}
