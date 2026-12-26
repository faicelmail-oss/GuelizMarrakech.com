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
 'la-rosa-marrakech':['live_music','dj'],
 'leone-discoteca-marrakech':['nightclub_access','dj'],
 'the-mix-marrakech':['dj'],
 'le-douar-m-avenue':['rooftop']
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
# Reviewed event-specific evidence, not inferred from the host or category.
# In particular, a restaurant gala does not promise nightclub admission and
# recorded opera screenings do not count as live music.
EVENT_SOURCE = {'auberge-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'azar-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'babouchka-adam-trigger-20261229': ['dj', 'nightclub_access'],
 'babouchka-ajna-20261225': ['dj', 'nightclub_access'],
 'babouchka-aryme-20261230': ['dj', 'nightclub_access'],
 'babouchka-kimotion-20261228': ['dj', 'nightclub_access'],
 'babouchka-nye-20261231': ['dj', 'nightclub_access'],
 'babouchka-ochok-20261227': ['dj', 'nightclub_access'],
 'babouchka-residents-20261226': ['dj', 'nightclub_access'],
 'comptoir-darna-dj-amine-k-20261226': ['dj', 'nightclub_access'],
 'comptoir-darna-dj-chicks-luv-us-20261230': ['dj', 'nightclub_access'],
 'comptoir-darna-dj-ii-faces-20270101': ['dj', 'nightclub_access'],
 'comptoir-darna-dj-jaden-thompson-20270102': ['dj', 'nightclub_access'],
 'comptoir-darna-dj-nait-20261227': ['dj', 'nightclub_access'],
 'comptoir-darna-dj-nathabes-20261228': ['dj', 'nightclub_access'],
 'comptoir-darna-dj-wahm-20261229': ['dj', 'nightclub_access'],
 'comptoir-darna-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'epicurien-nye-2027': ['dinner_show', 'live_music'],
 'es-saadi-mosalini-recital-20261226': ['live_music'],
 'folk-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'four-seasons-gala-nye-2027': ['dinner_show', 'live_music'],
 'four-seasons-kids-nye-2027': ['family'],
 'four-seasons-zest-kanpai-golden-hour-2026': ['rooftop'],
 'four-seasons-zest-sundown-20261231': ['rooftop'],
 'hajib-on-tour-20270102': ['live_music'],
 'hamid-el-kasri-20270122': ['live_music'],
 'ikoya-nye-2027': ['dinner_show'],
 'kenzi-rose-garden-glam-shine-20261231': ['dinner_show'],
 'lao-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'le-choeur-du-sud-20270123': ['live_music'],
 'le-douar-nye-2027': ['dinner_show', 'live_music'],
 'le-palace-nye-2027': ['dj'],
 'lemma-walid-rahmani-noureddine-rajraji-20261226': ['live_music'],
 'leone-bontan-20270109': ['dj', 'nightclub_access'],
 'leone-cartoon-record-dimmish-20261226': ['dj', 'nightclub_access'],
 'leone-kalua-20261229': ['dj', 'nightclub_access'],
 'leone-moblack-20261230': ['dj', 'nightclub_access'],
 'leone-notre-dame-20261227': ['dj', 'nightclub_access'],
 'leone-paloma-20261231': ['dj', 'nightclub_access'],
 'leone-themba-20261228': ['dj', 'nightclub_access'],
 'little-italy-nye-2027': ['dinner_show'],
 'loulous-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'meridien-nfis-nye-2027': ['dinner_show', 'live_music'],
 'meydene-aissaoua-achraf-abdesslam-20270109': ['live_music'],
 'meydene-layali-al-bahja-20261226': ['live_music'],
 'meydene-rhany-en-prive-20270122': ['live_music'],
 'meydene-tchubi-a-gun-show-20270128': ['live_music'],
 'meydene-tchubi-a-gun-show-20270129': ['live_music'],
 'movenpick-royal-ballroom-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'movenpick-sultanoel-2027': ['family'],
 'nobu-restaurant-marrakech-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'noto-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'ofrenchy-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'palais-congres-daft-punkz-tribute-20270108': ['live_music'],
 'palais-jad-mahal-nye-2027': ['dinner_show'],
 'rooftop-garden-nobu-nye-2027': ['dinner_show', 'dj', 'rooftop'],
 'savoy-grand-hotel-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'secret-room-masquerade-nye-2027': ['dj', 'nightclub_access'],
 'sofitel-orangerie-nye-2027': ['dinner_show', 'live_music'],
 'tapero-nye-2027': ['dinner_show', 'dj', 'live_music'],
 'the-mix-nye-2027': ['dinner_show', 'live_music'],
 'theatro-dont-believe-the-hype-20261230': ['nightclub_access'],
 'theatro-dont-believe-the-hype-20270106': ['nightclub_access'],
 'theatro-hangover-20270103': ['nightclub_access'],
 'theatro-i-hate-mondays-20270104': ['nightclub_access'],
 'theatro-jon-rocca-20261227': ['dj', 'nightclub_access'],
 'theatro-ladies-night-20270105': ['nightclub_access'],
 'theatro-nye-20261231': ['dj', 'nightclub_access'],
 'theatro-raphymotion-20261228': ['dj', 'nightclub_access'],
 'theatro-scandalicious-20270109': ['nightclub_access'],
 'theatro-short-lived-20261225': ['nightclub_access'],
 'theatro-short-lived-20270101': ['nightclub_access'],
 'theatro-smashed-20270107': ['nightclub_access'],
 'theatro-theodora-20270102': ['live_music', 'nightclub_access'],
 'theatro-vacra-20261229': ['live_music', 'nightclub_access'],
 'theatro-viga-20261226': ['dj', 'nightclub_access'],
 'yslm-florian-noack-20270317': ['live_music'],
 'yslm-francois-frederic-guy-20270120': ['live_music'],
 'yslm-marie-josephe-jude-20270217': ['live_music'],
 'yslm-nour-ayadi-20270414': ['live_music'],
 'yslm-roger-muraro-20270526': ['live_music']}
EVENT_ALLOWED = frozenset(LABELS) | {'family'}
def event_features(e):
    # New events should carry explicit verified eventFeatures in their own record.
    # An empty list explicitly overrides historical classification.
    values=e.get('eventFeatures',EVENT_SOURCE.get(e['id'],[]))
    if not isinstance(values,list) or any(not isinstance(v,str) or v not in EVENT_ALLOWED for v in values):
        raise ValueError(f"Unknown event feature for {e['id']}: {values}")
    return sorted(set(values))
