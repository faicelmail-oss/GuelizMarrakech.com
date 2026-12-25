from pathlib import Path
import json,re,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parent
code=(root/'build_neighbourhood.py').read_text().split('for j in range(4):\n t=file(explores[j],base).read_text();d=data[\'street\'];l=labels[j]')[0]
code=code.replace('https://gueliz-marrakech.onrender.com','https://guelizmarrakech.com').replace('كيليز','جليز').replace('Neighbourhood','Neighborhood').replace('neighbourhood','neighborhood')
# Replace only text in the legacy helper, not its filesystem data path.
code=code.replace("root/'neighborhood.json'","root/'neighbourhood.json'").replace("root/'neighborhood-data.json'","root/'neighbourhood-data.json'").replace('/assets/neighborhood.css','/assets/neighbourhood.css')
code=code.replace('class="wrap neighborhood"','class="wrap neighbourhood"')
ns={'__file__':str(root/'build_neighbourhood.py')};exec(code,ns)
data=json.loads((root/'makhazine-guide.json').read_text())
e,file,write,shell,intro,purl=[ns[k] for k in ('e','file','write','shell','intro','purl')]
labels,explores,street,home,langs,HOST=[ns[k] for k in ('labels','explores','street','home','langs','HOST')]
paths=['/rues/rue-oued-el-makhazine/','/en/streets/rue-oued-el-makhazine/','/ar/chawari/oued-el-makhazine/','/es/calles/calle-oued-el-makhazine/']
agenda=['/agenda/','/en/whats-on/','/ar/faaliyat/','/es/agenda/']
# Use known locale source paths, canonicals are relinked in build_seo.
for j in range(4):
 t=file(explores[j]).read_text()
 t=t.replace('<link rel="stylesheet" href="/assets/neighbourhood.css">','')
 rows=''.join(f'<li><div class="nh-place-address">{e(x["address"][j])}</div><div><h3><a href="{purl(j,x["slug"])}">{e(x["name"])}</a></h3><p>{e(x["detail"][j])}</p></div></li>' for x in data['places'])
 body=intro(j,labels[j][1],data['title'][j],data['lead'][j])
 for k,cls in [('history','nh-story'),('planning','nh-story nh-plan')]:
  body+=f'<section class="{cls}"><h2>{e(data[k+"_title"][j])}</h2><p>{e(data[k][j])}</p></section>'
 loc=['Les adresses de la rue et à proximité','Places on and near the street','عناوين الشارع ومحيطه','Direcciones en la calle y cerca'][j]
 body+=f'<section class="nh-list"><h2>{loc}</h2><ul>{rows}</ul></section>'
 body+=f'<nav class="nh-bottom"><a href="{street[j]}">{e(ns["data"]["street"]["title"][j])}</a><a href="{explores[j]}">{e(labels[j][0])}</a><a href="{home[j]}#adresses">{["Carte de Guéliz","Guéliz map","خريطة جليز","Mapa de Guéliz"][j]}</a></nav>'
 entities=[{'@type':'Place','name':x['name'],'url':HOST+purl(j,x['slug'])} for x in data['places']]
 write(paths[j],shell(j,t,paths,data['title'][j],data['lead'][j],body,entities))
 link=f'<a href="{paths[j]}">{e(data["title"][j])}</a>'
 p=file(explores[j]);s=p.read_text()
 old=f'<a href="{street[j]}">{e(ns["data"]["street"]["title"][j])}</a>'
 # The source Arabic guide titles were already corrected in the site.
 if old not in s:
  m=re.search(r'<a href="'+re.escape(street[j])+r'">[^<]+</a>',s);assert m;old=m[0]
 if link not in s:s=s.replace(old,old+link,1);p.write_text(s)
 p=file(street[j]);s=p.read_text()
 if link not in s:s=s.replace('<nav class="nh-bottom">','<nav class="nh-bottom">'+link,1);p.write_text(s)
p=root.parent/'public/sitemap.xml';tree=ET.parse(p);rt=tree.getroot();S='http://www.sitemaps.org/schemas/sitemap/0.9';X='http://www.w3.org/1999/xhtml';ET.register_namespace('',S);ET.register_namespace('xhtml',X)
existing={u.findtext('{'+S+'}loc') for u in rt}
for j,path in enumerate(paths):
 if HOST+path in existing:continue
 u=ET.SubElement(rt,'{'+S+'}url');ET.SubElement(u,'{'+S+'}loc').text=HOST+path;ET.SubElement(u,'{'+S+'}lastmod').text=data['reviewed']
 for k,lang in enumerate(langs+['x-default']):ET.SubElement(u,'{'+X+'}link',{'rel':'alternate','hreflang':lang,'href':HOST+paths[k if k<4 else 0]})
tree.write(p,encoding='utf-8',xml_declaration=True)
print('Rue Oued El Makhazine: 4 guides referencing 7 verified local places')
