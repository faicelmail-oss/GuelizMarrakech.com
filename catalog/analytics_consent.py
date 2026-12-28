"""Install optional, consent-gated aggregate analytics on public pages only."""
from html import escape
import re
COOKIE_PATHS={'fr':'/cookies/','en':'/en/cookies/','ar':'/ar/cookies/','es':'/es/cookies/'}
LABELS={'fr':'Préférences de cookies','en':'Cookie preferences','ar':'تفضيلات ملفات الارتباط','es':'Preferencias de cookies'}
# No tracking of potentially sensitive health/religion, private services, contact or search.
EXCLUDE={'sante','health','sihha','salud','lieux-de-culte','places-of-worship','amakine-al-ibada','lugares-de-culto','sport-bien-etre','fitness-wellness','riyada-wa-rafah','deporte-bienestar','recherche','search','bahth','buscar','contact','ittisal','contacto','services-prives','private-services','khadamat-khassa','servicios-privados','confidentialite','privacy','khususiyya','privacidad','cookies','conditions-utilisation','terms','chourout-istikhdam','condiciones-de-uso','mentions-legales','legal-notice','ma-loumat-qanouniyya','aviso-legal'}
def install_page(path,content):
 assert path.startswith('/') and path.endswith('/')
 parts=path.strip('/').split('/')
 lang=parts.pop(0) if parts[0] in ('en','ar','es') else 'fr'
 enabled=not any(p in EXCLUDE for p in parts)
 if 'id="gueliz-analytics-consent"' in content:return content
 assert '</head>' in content and '</body>' in content
 # Local asset only; Google's script is loaded by the user's affirmative consent.
 content=content.replace('</head>','<link rel="stylesheet" href="/assets/analytics-consent.css?v=2"></head>',1)
 link=f'<button type="button" class="gueliz-cookie-settings" data-cookie-preferences>{escape(LABELS[lang])}</button>'
 if '</footer>' in content:
  # Place with the footer's existing legal links without touching navigation.
  content=content.replace('</footer>',f'<div class="gueliz-cookie-footer">{link}</div></footer>',1)
 else:content=content.replace('</body>',f'<div class="gueliz-cookie-footer">{link}</div></body>',1)
 if path==COOKIE_PATHS[lang]:
  content=content.replace('</main>',f'<div class="gueliz-cookie-legal">{link}</div></main>',1)
 content=content.replace('</body>',f'<script id="gueliz-analytics-consent" defer src="/assets/analytics-consent.js?v=2" data-measure="{"yes" if enabled else "no"}"></script></body>',1)
 return content
def build(indexed,read,write):
 count=0
 for u in indexed:
  s=install_page(u,read(u));write(u,s)
  assert s.count('id="gueliz-analytics-consent"')==1
  count+=1
 print(f'Consent controls installed on {count} canonical public pages; no tracking on excluded categories.')
