"""Current activities on the verified host's profile, with one canonical detail page."""
import html,json,re
from collections import defaultdict
from datetime import datetime,date,time,timedelta
from zoneinfo import ZoneInfo
from section_routes import eventpaths,storypaths
from local_updates import artwork_link_label
ZONE=ZoneInfo('Africa/Casablanca')
HEAD=['Au programme','What’s on here','البرنامج الحالي','Próximamente']
NEWS=['Actualité du lieu','Venue news','أخبار المكان','Novedades del lugar']
ALL=['Voir les détails','View details','التفاصيل','Ver detalles']
def esc(v):return html.escape(str(v),quote=True)
def pick(v,j):return v[j] if isinstance(v,list) else v
def end_at(x):
    d=date.fromisoformat(x['end'])
    cutoff=x.get('endTime') or x.get('discoveryEndTime')
    if cutoff:return datetime.combine(d,time.fromisoformat(cutoff),ZONE)
    return datetime.combine(d+timedelta(days=1),time.min,ZONE)
def show_date(x):
    a=x['start'];b=x['end'];t=x.get('startTime')
    return f'<time datetime="{esc(a)}" data-venue-date>{esc(a)}</time>'+ (f' – <time datetime="{esc(b)}" data-venue-date>{esc(b)}</time>' if a!=b else '')+(f' · {esc(t)}' if t else '')
def build(root,origin,read,write,data,new,graph,setgraph):
    nh=json.loads((root/'catalog/neighbourhood.json').read_text())
    news=json.loads((root/'catalog/local-news.json').read_text())
    places={d['slug']:d for d in data};by=defaultdict(list);by_news=defaultdict(list)
    programme_by={v['slug']:v['officialProgramme'] for v in nh['venues'].values() if v.get('officialProgramme')}
    extra_programmes={v['slug']:v.get('additionalProgrammes',[]) for v in nh['venues'].values()}
    now=datetime.now(ZONE);by_event={x['id']:x for x in nh['events']}
    for x in nh['events']:
        slug=nh['venues'][x['venue']]['slug']
        if slug not in places:raise ValueError(f'Unresolved venue {slug}')
        if not x.get('discoveryHold') and end_at(x)>now:by[slug].append(x)
    for x in news:
        slug=x.get('venueSlug')
        if not slug and x.get('event') in by_event:
            slug=nh['venues'][by_event[x['event']]['venue']]['slug']
        if slug and slug in places:by_news[slug].append(x)
    for slug in sorted(set(by)|set(by_news)):
        place=places[slug]
        for j in range(4):
            path=new(j,place);s=read(path);items=[];links=[]
            for x in sorted(by[slug],key=lambda x:(x['start'],x.get('startTime',''),x['id'])):
                dest=eventpaths(x)[j];title=pick(x['title'],j);image=x.get('image')
                alt=pick(x.get('imageAlt',title),j)
                # Label any venue-atmosphere photograph separately from actual event artwork.
                img=f'<img src="{esc(image)}" alt="{esc(alt)}" loading="lazy" decoding="async" referrerpolicy="no-referrer">' if image else ''
                illustration=f'<span class="venue-art-caption">{esc(["Photo du lieu","Venue photo","صورة المكان","Foto del local"][j])}</span>' if x.get('imageIllustrative') and img else ''
                poster=''
                if not img and x.get('officialArtworkUrl'):
                    label=artwork_link_label(x,j)
                    poster=f'<a class="venue-official-poster" href="{esc(x["officialArtworkUrl"])}" target="_blank" rel="noopener noreferrer">{esc(label)}</a>'
                items.append(f'<li data-venue-expiry="{end_at(x).isoformat()}"><a class="venue-activity-link" href="{esc(dest)}">{img}<span><span class="venue-event-date">{show_date(x)}</span><strong>{esc(title)}</strong>{illustration}<span class="venue-detail-label">{esc(ALL[j])}</span></span></a>{poster}</li>')
                links.append({'@id':origin+eventpaths(x)[0]+'#event'})
            block=''
            if items:
                programme=programme_by.get(slug)
                programme_link=f'<p><a href="{esc(programme)}" rel="noopener noreferrer">{esc(["Programme complet","Full program","البرنامج الكامل","Programa completo"][j])}</a></p>' if programme else ''
                for extra in extra_programmes.get(slug,[]):
                    programme_link+=f'<p><a href="{esc(extra["url"])}" rel="noopener noreferrer">{esc(extra["label"][j])}</a></p>'
                block=f'<section class="information-section venue-activity" id="venue-activity"><h2>{esc(HEAD[j])}</h2><ul>{"".join(items)}</ul>{programme_link}</section>'
            if by_news[slug]:
                stories=[]
                for x in by_news[slug]:
                    title=pick(x['title'],j);dest=storypaths(x)[j]
                    stories.append(f'<li><a href="{esc(dest)}">{esc(title)}</a></li>')
                    links.append({'@id':origin+storypaths(x)[j]+'#article'})
                block+=f'<section class="information-section venue-news"><h2>{esc(NEWS[j])}</h2><ul>{"".join(stories)}</ul></section>'
            # Keep all existing contacts, hours, and profile content unchanged.
            if not re.search(r'<aside class="side-info"[^>]*>',s):raise ValueError(f'No side info: {path}')
            s=re.sub(r'(<aside class="side-info"[^>]*>)',lambda m:m[1]+block,s,count=1)
            if items:
                s=re.sub(r'(<nav class="section-nav"[^>]*>)(.*?)(</nav>)',lambda m:m[1]+m[2]+f'<a href="#venue-activity" data-venue-jump>{esc(HEAD[j])}</a>'+m[3],s,count=1,flags=re.S)
            g=graph(s);entity=next((x for x in g['@graph'] if x.get('@id')==origin+new(0,place)+'#place'),None)
            if entity:
                existing=entity.get('subjectOf',[])
                if not isinstance(existing,list):existing=[existing]
                for link in links:
                    if link not in existing:existing.append(link)
                entity['subjectOf']=existing
            s=setgraph(s,g).replace('</head>','<link rel="stylesheet" href="/assets/venue-activity.css?v=3"></head>',1).replace('</body>','<script defer src="/assets/venue-activity.js?v=1"></script></body>',1)
            write(path,s)
    print(f'Current venue activities: {sum(map(len,by.values()))} activities on {len(by)} venue profiles in four languages')
