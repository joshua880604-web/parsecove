"""Cross-check static navigation, preferred URLs, Sitemap, robots and canonical."""
from argparse import ArgumentParser
from collections import Counter, deque
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser
import csv
import json
import re
import xml.etree.ElementTree as ET


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonicals=[];self.og_urls=[];self.robot_meta=[];self.links=[];self.resources=[]
        self.ids=set();self.duplicate_ids=[];self.schemas=[];self.schema_buffer=''
        self.in_schema=False;self.in_dialog=False;self.in_main=False;self.in_breadcrumb=False
        self.breadcrumb_trails=[];self.active_breadcrumb=None;self.h1_count=0;self.title='';self.in_title=False;self.in_head=False

    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if a.get('id'):
            if a['id'] in self.ids:self.duplicate_ids.append(a['id'])
            self.ids.add(a['id'])
        if tag=='main':self.in_main=True
        if tag=='dialog':self.in_dialog=True
        if tag=='nav' and a.get('aria-label')=='Breadcrumb':
            self.in_breadcrumb=True;self.active_breadcrumb={'links':[],'names':[]}
            self.breadcrumb_trails.append(self.active_breadcrumb)
        if tag=='h1':self.h1_count+=1
        if tag=='head':self.in_head=True
        if tag=='title' and self.in_head:self.in_title=True
        if tag=='link' and 'canonical' in a.get('rel','').lower().split():self.canonicals.append(a.get('href',''))
        if tag=='meta':
            if a.get('property','').lower()=='og:url':self.og_urls.append(a.get('content',''))
            if a.get('name','').lower() in ['robots','googlebot','bingbot']:self.robot_meta.append(a.get('content','').lower())
        if tag=='a' and a.get('href'):
            self.links.append({'href':a['href'],'main':self.in_main,'dialog':self.in_dialog,'class':a.get('class','')})
            if self.in_breadcrumb:self.active_breadcrumb['links'].append(a['href'])
        if tag in ['script','img'] and a.get('src'):self.resources.append(a['src'])
        if tag=='link' and 'stylesheet' in a.get('rel','').lower().split():self.resources.append(a.get('href',''))
        if tag=='script' and a.get('type')=='application/ld+json':self.in_schema=True;self.schema_buffer=''

    def handle_endtag(self, tag):
        if tag=='main':self.in_main=False
        if tag=='dialog':self.in_dialog=False
        if tag=='nav':self.in_breadcrumb=False;self.active_breadcrumb=None
        if tag=='title':self.in_title=False
        if tag=='head':self.in_head=False
        if tag=='script' and self.in_schema:
            self.schemas.append(json.loads(self.schema_buffer));self.in_schema=False

    def handle_data(self, value):
        if self.in_schema:self.schema_buffer+=value
        if self.in_title:self.title+=value
        if self.in_breadcrumb and value.strip() and value.strip()!='/':self.active_breadcrumb['names'].append(value.strip())


def audit(dist, origin):
    origin=origin.rstrip('/');preferred=origin+'/'
    internal_hosts={urlsplit(preferred).hostname,'www.'+urlsplit(preferred).hostname}
    failures=[];pending=[];docs={};rows=[]
    def fail(area, issue, route, detail):failures.append({'area':area,'issue':issue,'route':route,'detail':detail})
    for file in sorted(dist.rglob('*.html')):
        relative=file.relative_to(dist).as_posix()
        route='/' if relative=='index.html' else '/'+relative.removesuffix('index.html') if relative.endswith('/index.html') else '/'+relative
        doc=Document();doc.feed(file.read_text());docs[route]=doc
        if relative!='404.html' and not relative.endswith('index.html'):fail('URL','unexpected_html_route',route,relative)
    error_route='/404.html'
    embed_routes={'/embed/'+slug+'/':'/'+slug+'/' for slug in ['px-to-rem','rem-to-px','hex-to-rgba','css-clamp-generator','unix-timestamp-converter','hex-to-rgb','url-encode-decode','base64']}
    indexable={k:v for k,v in docs.items() if k!=error_route and k not in embed_routes}
    for route in embed_routes:
        if route not in docs:fail('Structure','missing_embed_page',route,'Expected generated calculator')
    aliases={'/index.html':'/'}
    for route in indexable:
        if route!='/':aliases.update({route+'index.html':route,route.rstrip('/'):route,route.rstrip('/')+'.html':route})
    tree=ET.parse(dist/'sitemap.xml');ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
    if tree.getroot().tag!=ns+'urlset':fail('Sitemap','namespace','/sitemap.xml',tree.getroot().tag)
    sitemap=[node.text or '' for node in tree.findall(ns+'url/'+ns+'loc')]
    if len(sitemap)!=len(set(sitemap)):fail('Sitemap','duplicate_url','/sitemap.xml','Repeated loc')
    expected_urls={origin+route for route in indexable}
    for url in sorted(expected_urls-set(sitemap)):fail('Sitemap','missing_page',url,'Indexable generated page is absent')
    for url in sorted(set(sitemap)-expected_urls):fail('Sitemap','unexpected_page',url,'Not an indexable generated route')
    robots=RobotFileParser();robots.parse((dist/'robots.txt').read_text().splitlines())
    if robots.site_maps()!=[origin+'/sitemap.xml']:fail('robots','sitemap_mismatch','/robots.txt',str(robots.site_maps()))
    graph={route:set() for route in indexable};content_graph={route:set() for route in indexable}
    link_checks=0;resource_checks=0;breadcrumbs=0;app_routes=[];hub_routes=[];preset_links=[]
    for route,doc in docs.items():
        url=origin+route
        if route==error_route:
            if doc.canonicals:fail('canonical','error_page_canonical',route,str(doc.canonicals))
            if not any('noindex' in value.split(',') for value in doc.robot_meta):fail('canonical','error_page_not_noindex',route,'404 template should not be an indexable content page')
        elif route in embed_routes:
            if not any(re.search(r'\bnoindex\b',value) for value in doc.robot_meta):fail('robots','embed_not_noindex',route,'Embedded copies must not be indexed')
            if doc.canonicals!=[origin+embed_routes[route]]:fail('canonical','embed_parent_mismatch',route,str(doc.canonicals))
            if embed_routes[route] not in indexable:fail('canonical','embed_parent_missing',route,embed_routes[route])
            if doc.schemas or doc.og_urls or 'share-dialog' in doc.ids:fail('Structure','embed_content_metadata',route,'Embed should omit content schema and sharing UI')
            if not robots.can_fetch('Googlebot',url):fail('robots','embed_noindex_not_crawlable',route,'Crawling is needed to read noindex')
            if doc.h1_count!=1 or doc.duplicate_ids:fail('Structure','invalid_embed_document',route,str(doc.duplicate_ids))
        else:
            if not re.fullmatch(r'/(?:[a-z0-9]+(?:-[a-z0-9]+)*/)*',route):fail('URL','nonstandard_route',route,'Expected lowercase, hyphenated, trailing-slash directory URLs')
            if doc.canonicals!=[url]:fail('canonical','not_unique_self_reference',route,str(doc.canonicals))
            if doc.og_urls!=[url]:fail('canonical','og_url_mismatch',route,str(doc.og_urls))
            if doc.h1_count!=1:fail('Structure','h1_count',route,str(doc.h1_count))
            if doc.duplicate_ids:fail('Structure','duplicate_fragment_ids',route,str(doc.duplicate_ids))
            for directive in doc.robot_meta:
                if re.search(r'\b(noindex|none)\b',directive):fail('robots','indexable_page_noindex',route,directive)
            if not robots.can_fetch('Googlebot',url):fail('robots','blocked_page',route,'Disallowed for Googlebot')
            graph_entities=[entity for schema in doc.schemas for entity in schema.get('@graph',[])]
            types={x.get('@type') for x in graph_entities}
            if 'WebApplication' in types:app_routes.append(route)
            if 'CollectionPage' in types and route!='/guides/':hub_routes.append(route)
            trails=[x for x in graph_entities if x.get('@type')=='BreadcrumbList']
            if route!='/' and len(trails)==1:
                trail=trails[0]['itemListElement'];breadcrumbs+=1
                expected=[x['item'] for x in trail[:-1]]
                actual=[[urljoin(url,x) for x in b['links']] for b in doc.breadcrumb_trails]
                if expected not in actual:fail('Structure','visible_schema_breadcrumb_paths',route,json.dumps({'visible_trails':actual,'schema':expected}))
                names=[x['name'] for x in trail]
                actual_names=[b['names'] for b in doc.breadcrumb_trails]
                if names not in actual_names:fail('Structure','visible_schema_breadcrumb_names',route,json.dumps({'visible_trails':actual_names,'schema':names},ensure_ascii=False))
        for entry in doc.links:
            href=entry['href'];absolute=urljoin(url,href);parts=urlsplit(absolute)
            if parts.hostname not in internal_hosts:continue
            if parts.scheme not in ['http','https']:continue
            if parts.hostname!=urlsplit(preferred).hostname:fail('URL','nonpreferred_internal_host',route,href)
            path=unquote(parts.path) or '/';target=docs.get(path)
            if target:
                if parts.fragment and unquote(parts.fragment) not in target.ids:fail('Structure','broken_fragment',route,href)
                if route in graph and path in indexable and not entry['dialog']:
                    graph[route].add(path)
                    if entry['main']:content_graph[route].add(path)
                if parts.query:
                    pairs=parse_qsl(parts.query,keep_blank_values=True)
                    if len(pairs)==1 and pairs[0][0]=='example' and re.fullmatch(r'[a-z0-9-]+',pairs[0][1]):preset_links.append({'source':route,'href':href,'preferred_page':origin+path})
                    else:fail('URL','internal_query_needs_review',route,href)
                if parts.scheme!='https' or parts.path!=path:fail('URL','nonpreferred_internal_link',route,href)
            else:
                local=dist/path.lstrip('/')
                if path in aliases:fail('URL','nonpreferred_internal_alias',route,json.dumps({'href':href,'preferred_path':aliases[path]}))
                elif not local.is_file():fail('Structure','broken_internal_link',route,href)
            link_checks+=1
        for resource in doc.resources:
            absolute=urljoin(url,resource);parts=urlsplit(absolute)
            if parts.hostname!=urlsplit(preferred).hostname:continue
            if not (dist/unquote(parts.path).lstrip('/')).is_file():fail('Structure','missing_resource',route,resource)
            if not robots.can_fetch('Googlebot',absolute):fail('robots','blocked_resource',route,resource)
            resource_checks+=1
        rows.append({'route':route,'canonical':' | '.join(doc.canonicals),'sitemap':url in sitemap,'robots_allowed':robots.can_fetch('Googlebot',url),'breadcrumb_paths':json.dumps(doc.breadcrumb_trails,ensure_ascii=False),'title':doc.title,'is_error_template':route==error_route})
    def distances(edges):
        depth={'/':0};queue=deque(['/'])
        while queue:
            current=queue.popleft()
            for target in edges[current]:
                if target not in depth:depth[target]=depth[current]+1;queue.append(target)
        return depth
    navigation_depth=distances(graph);content_depth=distances(content_graph)
    for route in sorted(set(indexable)-set(navigation_depth)):fail('Structure','orphan_page',route,'Not reachable from home through static links outside the search dialog')
    for route in app_routes:
        if route not in content_depth:fail('Structure','tool_missing_content_path',route,'No content-link path from the home directory')
    for hub in hub_routes:
        doc=docs[hub]
        cards=[urlsplit(urljoin(origin+hub,e['href'])).path for e in doc.links if e['main'] and 'tool-card' in e['class'].split()]
        listing=[x for schema in doc.schemas for x in schema.get('@graph',[]) if x.get('@type')=='ItemList']
        if len(listing)!=1 or cards!=[urlsplit(x['url']).path for x in listing[0]['itemListElement']]:fail('Structure','hub_members_schema_mismatch',hub,'Visible cards and schema list differ')
    pending=[
        'Production HTTP status and response headers for all preferred URLs, robots.txt and sitemap.xml',
        'HTTP to HTTPS, www to apex, /index.html, .html aliases and missing trailing slash redirect behavior',
        'Unknown paths return HTTP 404; no redirect loops/chains or edge-injected X-Robots-Tag conflicts',
    ]
    summary={'indexable_pages':len(indexable),'embedded_pages':sum(route in docs for route in embed_routes),'tools':len(app_routes),'guides':sum(any(x.get('@type')=='TechArticle' for s in d.schemas for x in s.get('@graph',[])) for d in indexable.values()),'tool_collections':len(hub_routes),'sitemap_urls':len(sitemap),'internal_link_checks':link_checks,'local_resource_checks':resource_checks,'orphan_pages':sorted(set(indexable)-set(navigation_depth)),'maximum_static_navigation_depth':max(navigation_depth.values()),'tools_reachable_through_content_links':sum(x in content_depth for x in app_routes),'breadcrumbs_checked':breadcrumbs,'failures':len(failures),'runtime_checks_not_proven_by_static_audit':pending}
    for row in rows:row['static_navigation_depth']=navigation_depth.get(row['route'])
    return {'summary':summary,'findings':failures,'pages':rows,'functional_example_links':preset_links,'robots_txt':(dist/'robots.txt').read_text(),'preferred_origin':origin,'static_navigation_graph':{k:sorted(v) for k,v in graph.items()}}


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--dist',type=Path,default=Path(__file__).resolve().parents[1]/'dist')
    parser.add_argument('--origin',default='https://parsecove.com')
    parser.add_argument('--output-dir',type=Path)
    args=parser.parse_args();report=audit(args.dist,args.origin)
    if args.output_dir:
        args.output_dir.mkdir(parents=True,exist_ok=True)
        (args.output_dir/'static-seo-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        with (args.output_dir/'page-inventory.csv').open('w',encoding='utf-8-sig',newline='') as out:
            writer=csv.DictWriter(out,fieldnames=list(report['pages'][0]));writer.writeheader();writer.writerows(report['pages'])
    print(json.dumps({'summary':report['summary'],'findings':report['findings']},ensure_ascii=False,indent=2))
    raise SystemExit(bool(report['findings']))
