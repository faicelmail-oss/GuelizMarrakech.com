from pathlib import Path
import json,re,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parent
# Reuse the established guide shell and language/navigation helpers, not its original one-street writer.
code=(root/'build_neighbourhood.py').read_text().split('for j in range(4):\n t=file(explores[j],base).read_text();d=data[\'street\'];l=labels[j]')[0]
ns={'__file__':str(root/'build_neighbourhood.py')}
exec(code,ns)
data=json.loads((root/'dmm-guide.json').read_text())
e, file, write, shell, intro, purl = [ns[k] for k in ('e','file','write','shell','intro','purl')]
labels, explores, street, news, home, langs, HOST=[ns[k] for k in ('labels','explores','street','news','home','langs','HOST')]
paths=['/rues/avenue-4eme-dmm/','/en/streets/avenue-4eme-dmm/','/ar/chawari/4eme-dmm/','/es/calles/avenida-4eme-dmm/']
zerktouni=['/rues/boulevard-mohamed-zerktouni/','/en/streets/boulevard-mohamed-zerktouni/','/ar/chawari/mohamed-zerktouni/','/es/calles/bulevar-mohamed-zerktouni/']
zerktouninames=json.loads((root/'zerktouni-guide.json').read_text())['title']
loubnane=['/rues/rue-loubnane/','/en/streets/rue-loubnane/','/ar/chawari/loubnane/','/es/calles/calle-loubnane/']
loubnanenames=json.loads((root/'loubnane-guide.json').read_text())['title']
liberte=['/rues/rue-de-la-liberte/','/en/streets/rue-de-la-liberte/','/ar/chawari/horriya/','/es/calles/calle-de-la-liberte/']
libnames=json.loads((root/'liberte-guide.json').read_text())['title']
yougoslavie=['/rues/rue-de-yougoslavie/','/en/streets/rue-de-yougoslavie/','/ar/chawari/yougoslavie/','/es/calles/calle-de-yougoslavie/']
younames=json.loads((root/'yougoslavie-guide.json').read_text())['title']
mansour=['/rues/boulevard-el-mansour-eddahbi/','/en/streets/boulevard-el-mansour-eddahbi/','/ar/chawari/mansour-eddahbi/','/es/calles/bulevar-el-mansour-eddahbi/']
mansournames=json.loads((root/'mansour-guide.json').read_text())['title']
elbeqal=['/rues/rue-mohammed-el-beqal/','/en/streets/rue-mohammed-el-beqal/','/ar/chawari/mohammed-el-beqal/','/es/calles/calle-mohammed-el-beqal/']
elbeqalnames=json.loads((root/'elbeqal-guide.json').read_text())['title']
tariq=['/rues/rue-tariq-ibn-ziad/','/en/streets/rue-tariq-ibn-ziad/','/ar/chawari/tariq-ibn-ziad/','/es/calles/calle-tariq-ibn-ziad/']
tariqnames=json.loads((root/'tariq-guide.json').read_text())['title']
locaddr=['Les adresses de la rue','Places on the street','عناوين الشارع','Direcciones de la calle']
explore_desc=['Les rues commerçantes, les galeries et les rendez-vous culturels de Guéliz.','The shopping streets, art galleries and cultural events of Guéliz.','شوارع التسوق وأروقة الفن والفعاليات الثقافية في كيليز.','Las calles comerciales, galerías y actividades culturales de Guéliz.']
for j in range(4):
 t=file(explores[j]).read_text()
 # Base shell expects original Explore language destinations.
 t=re.sub(r'<section class="nh-entry"[^>]*>.*?</section>','',t,flags=re.S).replace('<link rel="stylesheet" href="/assets/neighbourhood.css">','')
 rows=''.join(f'<li><div class="nh-place-address">{e(x["address"])}</div><div><h3><a href="{purl(j,x["slug"])}">{e(x["name"])}</a></h3><p>{e(x["detail"][j])}</p></div></li>' for x in data['places'])
 body=intro(j,labels[j][1],data['title'][j],data['lead'][j])+f'<section class="nh-story"><h2>{e(data["history_title"][j])}</h2><p>{e(data["history"][j])}</p></section><section class="nh-story nh-plan"><h2>{e(data["planning_title"][j])}</h2><p>{e(data["planning"][j])}</p></section><section class="nh-list"><h2>{e(locaddr[j])}</h2><ul>{rows}</ul></section><nav class="nh-bottom"><a href="{street[j]}">{e(ns["data"]["street"]["title"][j])}</a><a href="{liberte[j]}">{e(libnames[j])}</a><a href="{yougoslavie[j]}">{e(younames[j])}</a><a href="{mansour[j]}">{e(mansournames[j])}</a><a href="{elbeqal[j]}">{e(elbeqalnames[j])}</a><a href="{tariq[j]}">{e(tariqnames[j])}</a><a href="{loubnane[j]}">{e(loubnanenames[j])}</a><a href="{zerktouni[j]}">{e(zerktouninames[j])}</a><a href="{news[j]}">{e(labels[j][2])}</a><a href="{home[j]}#adresses">{["Carte du quartier","Neighbourhood map","خريطة الحي","Mapa del barrio"][j]}</a></nav>'
 entities=[{'@type':'Place','name':x['name'],'url':HOST+purl(j,x['slug'])} for x in data['places']]
 write(paths[j],shell(j,t,paths,data['title'][j],data['lead'][j],body,entities))
 p=file(explores[j]);s=p.read_text()
 link=f'<a href="{paths[j]}">{e(data["title"][j])}</a>'
 if link not in s:
  s=re.sub(r'(<section class="nh-entry"[^>]*><h2>.*?</h2><p>).*?(</p><nav>)',lambda m:m[1]+e(explore_desc[j])+m[2],s,count=1,flags=re.S)
  old=f'<a href="{street[j]}">{e(ns["data"]["street"]["title"][j])}</a>'
  assert old in s
  s=s.replace(old,old+link,1);p.write_text(s)
 for destination in [street[j],liberte[j],yougoslavie[j],mansour[j],elbeqal[j],tariq[j],loubnane[j],zerktouni[j],['/rues/boulevard-abdelkrim-el-khattabi/','/en/streets/boulevard-abdelkrim-el-khattabi/','/ar/chawari/abdelkrim-el-khattabi/','/es/calles/bulevar-abdelkrim-el-khattabi/'][j]]:
  p=file(destination);s=p.read_text()
  if link not in s:s=s.replace('<nav class="nh-bottom">','<nav class="nh-bottom">'+link,1);p.write_text(s)
p=root.parent/'public/sitemap.xml';tree=ET.parse(p);rt=tree.getroot();S='http://www.sitemaps.org/schemas/sitemap/0.9';X='http://www.w3.org/1999/xhtml';ET.register_namespace('',S);ET.register_namespace('xhtml',X)
existing={u.findtext('{'+S+'}loc') for u in rt}
for j,path in enumerate(paths):
 if HOST+path in existing:continue
 u=ET.SubElement(rt,'{'+S+'}url');ET.SubElement(u,'{'+S+'}loc').text=HOST+path;ET.SubElement(u,'{'+S+'}lastmod').text=data['reviewed']
 for k,lang in enumerate(langs+['x-default']):ET.SubElement(u,'{'+X+'}link',{'rel':'alternate','hreflang':lang,'href':HOST+paths[k if k<4 else 0]})
tree.write(p,encoding='utf-8',xml_declaration=True)
print('Avenue de la 4e D.M.M.: 4 localized guides',len(data['places']),'verified places')
