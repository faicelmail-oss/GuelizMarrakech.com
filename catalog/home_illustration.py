"""Approved homepage artwork. Patch only the hero intro, leaving all map code intact."""
import re,html
from pathlib import Path
HOME=['/','/en/','/ar/','/es/']
ALT=[
 'Illustration architecturale du Jardin Majorelle, du Grand Café de la Poste, du cinéma Le Colisée et du Théâtre Royal de Marrakech.',
 'Architectural illustration of Jardin Majorelle, Grand Café de la Poste, Cinema Le Colisée, and the Théâtre Royal in Marrakech.',
 'رسوم معمارية لحديقة ماجوريل والمقهى الكبير للبريد وسينما الكوليزي والمسرح الملكي بمراكش.',
 'Ilustración arquitectónica del Jardín Majorelle, el Grand Café de la Poste, el cine Le Colisée y el Teatro Real de Marrakech.'
]
def build(root,read,write):
 # Read actual dimensions so the illustration reserves space before it loads.
 w,h=1400,1050
 for j,u in enumerate(HOME):
  s=read(u)
  pattern=r'(<section class="hero district-hero"><div class="hero-copy">)(.*?)(<div class="hero-scenes">.*?</div>)(</div><div class="district-panel">)'
  m=re.search(pattern,s,re.S)
  if not m:raise ValueError(f'Approved homepage hero unexpectedly missing in {u}')
  copy=m[2].replace('style="color:#ffdc5d"','class="hero-title-dot"')
  # Place the live local clock within the existing title row, keeping the intro and search untouched.
  labels=[('Heure locale','Météo à Marrakech','Météo indisponible'),('Local time','Weather in Marrakech','Weather unavailable'),('التوقيت المحلي','الطقس في مراكش','الطقس غير متاح'),('Hora local','Tiempo en Marrakech','Tiempo no disponible')][j]
  widget=f'<div class="gueliz-live-clock" aria-label="{labels[0]}"><time class="gueliz-clock-time" dir="ltr">–:–</time><span class="gueliz-clock-label">{labels[0]}</span><div class="gueliz-clock-weather" hidden><span class="gueliz-weather-icon" aria-hidden="true"></span><span class="gueliz-weather-temp" dir="ltr"></span></div></div>'
  title_pattern=r'(<div class="eyebrow">.*?</div>\s*<h1>.*?</h1>)'
  copy,n=re.subn(title_pattern,lambda q:'<div class="gueliz-hero-title-row"><div class="gueliz-hero-title">'+q[0]+'</div>'+widget+'</div>',copy,count=1,flags=re.S)
  assert n==1, u
  art=f'<figure class="district-landmark-art"><img src="/assets/gueliz-landmark-sketches.webp" srcset="/assets/gueliz-landmark-sketches-small.webp 760w, /assets/gueliz-landmark-sketches.webp 1400w" sizes="(max-width: 650px) 90vw, (max-width: 900px) 42vw, 44vw" alt="{html.escape(ALT[j],quote=True)}" width="{w}" height="{h}" fetchpriority="high" decoding="async"><figcaption class="landmark-sky-caption" hidden><span></span><a href="https://aviationweather.gov/data/metar/?id=GMMX" target="_blank" rel="noopener noreferrer">METAR GMMX</a></figcaption></figure>'
  replacement=m[1].replace('hero district-hero','hero district-hero illustrated-hero')+copy+art+m[4]
  s=s[:m.start()]+replacement+s[m.end():]
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/home-illustration.css?v=4"></head>',1)
  s=s.replace('</body>','<script defer src="/assets/suncalc-1.9.0.js"></script><script defer src="/assets/landmark-sky.js?v=2"></script><script defer src="/assets/landmark-motion.js?v=14"></script><script defer src="/assets/home-local-clock.js?v=1"></script></body>',1)
  write(u,s)
