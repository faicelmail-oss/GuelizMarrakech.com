"""Optional, localized editorial profile sections; absent records retain legacy rendering."""
from html import escape
import re
from urllib.parse import urlsplit

CSS = '<link rel="stylesheet" href="/assets/editorial-profile.css?v=1">'
LOCALES = ('fr','en','ar','es')
ABOUT = ('À propos','About','نبذة','Acerca de')


def _localized(v, key):
    if not isinstance(v, list) or len(v) != 4 or any(not isinstance(x,str) or not x.strip() for x in v):
        raise ValueError(f'{key}: expected four nonempty localized strings')
    return v


def validate(record):
    if not isinstance(record,dict) or not isinstance(record.get('sections'),list) or not record['sections']:
        raise ValueError('editorialProfile must have nonempty sections')
    if 'about' in record: _localized(record['about'],'about')
    for section in record['sections']:
        _localized(section.get('title'),'section title')
        if 'subtitle' in section: _localized(section['subtitle'],'section subtitle')
        if section.get('layout') not in ('articles','facts'):
            raise ValueError('invalid editorial layout')
        if not isinstance(section.get('rows'),list) or not section['rows']:
            raise ValueError('editorial sections must have rows')
        for row in section['rows']:
            _localized(row.get('title'),'row title')
            if not row.get('text') and not row.get('link'):
                raise ValueError('editorial row needs prose or link')
            if 'text' in row: _localized(row['text'],'row text')
            if 'link' in row:
                link=row['link']
                target=urlsplit(link.get('url',''))
                if target.scheme!='https' or not target.hostname or target.username or target.password:
                    raise ValueError('editorial links require HTTPS with no credentials')
                _localized(link.get('label'),'link label')
                if 'badge' in link: _localized(link['badge'],'link badge')
    return record


def _link(link,j,article=False):
    if not link:return ''
    badge=('<span>'+escape(link['badge'][j])+'</span>') if link.get('badge') else ''
    klass=' class="restaurant-document"' if article else ''
    return f'<a{klass} href="{escape(link["url"],quote=True)}" target="_blank" rel="noopener noreferrer">{escape(link["label"][j])}{badge}</a>' 


def _sections(record,j):
    output=[]
    for i,section in enumerate(record['sections']):
        sid='practical' if i==0 else f'editorial-profile-{i+1}'
        title=escape(section['title'][j])
        subtitle='<span>'+escape(section['subtitle'][j])+'</span>' if section.get('subtitle') else ''
        head=f'<div class="restaurant-subhead"><h2>{title}</h2>{subtitle}</div>' if subtitle else f'<h2>{title}</h2>'
        if section['layout']=='articles':
            rows=[]
            for row in section['rows']:
                text=f'<p>{escape(row["text"][j])}</p>' if row.get('text') else ''
                link=_link(row.get('link'),j,article=True)
                rows.append(f'<article class="restaurant-menu-row{" has-document" if link else " no-document"}"><div class="restaurant-menu-copy"><h3>{escape(row["title"][j])}</h3>{text}</div>{link}</article>')
            content='<div class="restaurant-menu-list">'+''.join(rows)+'</div>'
        else:
            rows=[]
            for row in section['rows']:
                text=escape(row['text'][j]) if row.get('text') else ''
                link=_link(row.get('link'),j)
                rows.append(f'<div><dt>{escape(row["title"][j])}</dt><dd>{text}{" " if text and link else ""}{link}</dd></div>')
            content='<dl class="restaurant-visit-facts">'+''.join(rows)+'</dl>'
        output.append(f'<section class="information-section restaurant-menus" id="{sid}">{head}{content}</section>')
    return ''.join(output)


def enrich(s,d,j):
    """Replace only the initial generic About and Practical blocks; keep the rest untouched."""
    record=d.get('editorialProfile')
    if record is None:return s
    validate(record)
    about=re.search(r'<section\b[^>]*\bid="about"[^>]*>.*?</section>',s,re.S)
    if not about:
        raise ValueError(f'No About block for {d.get("name")} ({LOCALES[j]})')
    existing_heading=re.search(r'<h2[^>]*>(.*?)</h2>',about[0],re.S)
    heading=existing_heading[1] if existing_heading else ABOUT[j]
    if record.get('about'):
        description=escape(record['about'][j])
    else:
        existing_description=re.search(r'<p class="description"[^>]*>(.*?)</p>',about[0],re.S)
        if not existing_description: raise ValueError('No existing description')
        description=existing_description[1]
    about_html=f'<section id="about" class="information-section restaurant-overview"><h2>{heading}</h2><p class="description">{description}</p></section>'
    # Remove only legacy practical section (not additional healthcare/venue-specific sections).
    s=re.sub(r'<section\b[^>]*\bid="practical"[^>]*>.*?</section>','',s,count=1,flags=re.S)
    s=re.sub(r'<section\b[^>]*\bid="about"[^>]*>.*?</section>',lambda _:about_html+_sections(record,j),s,count=1,flags=re.S)
    if CSS not in s:s=s.replace('</head>',CSS+'</head>',1)
    return s
