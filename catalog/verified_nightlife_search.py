"""Conservative nightlife search facets from reviewed operator/profile facts.
Explicit flags only; no music genre / access / admission or price predictions."""
LABELS={
 'nightclub_access':['Discothèque','Nightclub','نادٍ ليلي','Discoteca'],
 'dinner_show':['Dîner-spectacle','Dinner show','عشاء مع عرض','Cena con espectáculo'],
 'live_music':['Musique live','Live music','موسيقى حية','Música en directo'],
 'rooftop':['Rooftop','Rooftop','تراس على السطح','Azotea'],
 'cocktail_bar':['Bar à cocktails','Cocktail bar','بار كوكتيل','Coctelería'],
 'wine_bar':['Bar à vin','Wine bar','بار للنبيذ','Bar de vinos'],
 'dj':['DJ sets','DJ sets','عروض دي جي','Sesiones de DJ'],
 'karaoke':['Karaoké','Karaoke','كاريوكي','Karaoke']
}
# Explicit classification by named place and category; references remain in profile audit.
SOURCE={
 'pointbar-marrakech':['dj','cocktail_bar'],
 'le-palace-marrakech':['nightclub_access','dj','cocktail_bar','wine_bar'],
 'secret-room-marrakech':['nightclub_access','dj'],
 'babouchka-marrakech':['nightclub_access','dj','cocktail_bar'],
 'buddha-bar-marrakech':['dinner_show','dj','cocktail_bar'],
 'montecristo-marrakech':['nightclub_access','live_music','dj','cocktail_bar','dinner_show'],
 'barometre-marrakech':['cocktail_bar'],
 'so-lounge-marrakech':['nightclub_access','live_music','dj','cocktail_bar'],
 'the-lotus-club':['dinner_show','dj','cocktail_bar'],
 'theatro-marrakech':['nightclub_access','dj'],
 'comptoir-darna':['nightclub_access','dinner_show','live_music','dj','cocktail_bar'],
 'azar':['dinner_show','live_music','dj','cocktail_bar'],
 'palais-jad-mahal':['dinner_show','live_music'],
 'lepicurien':['live_music','dj','cocktail_bar'],
 'my-kechmara':['rooftop','cocktail_bar'],
 'lao-marrakech':['live_music','karaoke'],
 'rooftop-garden-nobu':['rooftop','cocktail_bar','dj'],
 'le-68-bar-a-vin':['wine_bar'],
 'lauberge-espagnole':['live_music'],
 'napa-chapter-one':['cocktail_bar','wine_bar'],
 'mizaan':['dj','cocktail_bar'],
 'la-rosa-marrakech':['live_music','dj']
}
DAY=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
import re
def intervals(d):
    """Only explicit published intervals. Unknown dates remain unknown."""
    if not d.get('officialHours') or not isinstance(d.get('hours'),str):return []
    out=[]
    for part in d['hours'].split(','):
        m=re.fullmatch(r'\s*(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+(\d\d):(\d\d)-(\d\d):(\d\d)\s*',part)
        if m:
            h,mi,eh,emi=map(int,m.groups()[1:])
            if h<24 and eh<24 and mi<60 and emi<60:
                start=h*60+mi;end=eh*60+emi
                if end<start:end+=1440
                if end>start:out.append([DAY.index(m[1]),start,end])
            continue
        m=re.fullmatch(r'\s*(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) open 24 hours\s*',part,re.I)
        if m:out.append([DAY.index(m[1].title()),0,1440])
    return out
def nightlife_facets(d):
    out=set(SOURCE.get(d['slug'],[]))
    mapping={'nightclub':'nightclub_access','dinnershow':'dinner_show','cocktailbar':'cocktail_bar','winebar':'wine_bar'}
    if d['type'] in mapping:out.add(mapping[d['type']])
    return sorted(out)
def event_features(e):
    f=set()
    if e.get('discoveryCategory')=='nightlife':
        f.add('nightclub_access')
        if e['id'].startswith('babouchka-') or any(s in e['id'] for s in ('viga','jon-rocca','raphymotion','hype','short-lived','nye')):f.add('dj')
        if any(s in e['id'] for s in ('vacra','theodora')):f.add('live_music')
    if e['id']=='es-saadi-mosalini-recital-20261226':f.add('live_music')
    if e['id'] in ('azar-nye-2027','comptoir-darna-nye-2027','palais-jad-mahal-nye-2027'):f.add('dinner_show')
    if e['id']=='epicurien-nye-2027':f.add('live_music')
    if e['id']=='loulous-nye-2027':f.update(('dinner_show','live_music','dj'))
    if e['id']=='movenpick-royal-ballroom-nye-2027':f.update(('dinner_show','live_music','dj'))
    if e['id']=='movenpick-sultanoel-2027':f.add('family')
    if e['id']=='four-seasons-gala-nye-2027':f.update(('dinner_show','live_music'))
    if e['id']=='four-seasons-kids-nye-2027':f.add('family')
    if e['id']=='four-seasons-zest-sundown-20261231':f.add('rooftop')
    if e['id'] in ('lemma-walid-rahmani-noureddine-rajraji-20261226','hajib-on-tour-20270102','hamid-el-kasri-20270122','le-choeur-du-sud-20270123','meydene-layali-al-bahja-20261226','meydene-rhany-en-prive-20270122'):f.add('live_music')
    if e['id']=='rooftop-garden-nobu-nye-2027':f.add('rooftop')
    if e['id'] in ('yslm-florian-noack-20270317','yslm-nour-ayadi-20270414','yslm-roger-muraro-20270526'):f.add('live_music')
    if e['id'].startswith('comptoir-darna-dj-'):f.update(('dj','nightclub_access'))
    if e['id']=='kenzi-rose-garden-glam-shine-20261231':f.add('dinner_show')
    if e['id'] in ('yslm-francois-frederic-guy-20270120','yslm-marie-josephe-jude-20270217','palais-congres-daft-punkz-tribute-20270108'):f.add('live_music')
    return sorted(f)
