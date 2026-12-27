"""Private, read-only presentation layer for the existing moderation routes.

Does not change any decision, authorization, CSRF, revision or publication logic.
All counters are computed from the existing database; no fabricated activity.
"""
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from markupsafe import Markup, escape
from flask import render_template_string

BASE='/owner/moderation'
DEMO='bistrot-azurial-test-f4427cd1'
# Icon paths are local, simple UI glyphs. No third-party assets or tracking.
ICONS={
 'overview':'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
 'owners':'<path d="M4 21V7l8-4 8 4v14M3 21h18M9 10h1m4 0h1m-6 4h1m4 0h1m-5 7v-4h4v4"/>',
 'submissions':'<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M12 8v8m-4-4h8"/>',
 'reviews':'<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-2.9-5.6 2.9 1.1-6.2L3 9.6l6.2-.9L12 3z"/>',
 'questions':'<path d="M20 11.5a7.5 7.5 0 0 1-7.5 7.5H5l1.6-4A7.5 7.5 0 1 1 20 11.5Z"/><path d="M10 9a2 2 0 0 1 4 0c0 1-2 2-2 3m0 2v.1"/>',
 'replies':'<path d="M9 10h11v10H9l-5 2v-5H2V7h16v3M5 10h1m6 4h5m-5 3h4"/>',
 'photos':'<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8" cy="9" r="2"/><path d="m3 17 5-5 4 4 4-6 5 7"/>',
 'corrections':'<path d="M4 20h4l13-13-4-4L4 16v4Zm10-14 4 4M3 21h18"/>',
 'publications':'<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 7h8M8 11h8m-8 4h5"/>',
 'contact':'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 6 9 7 9-7"/>',
 'property':'<path d="m3 10 9-7 9 7M5 9v12h14V9M10 21v-7h4v7"/>',
 'shield':'<path d="M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6l-8-3Z"/><path d="m8 12 3 3 5-6"/>',
 'menu':'<path d="M4 6h16M4 12h16M4 18h16"/>',
 'search':'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
 'logout':'<path d="M10 4H4v16h6m4-13 5 5-5 5m5-5H8"/>',
 'chevron':'<path d="m9 6 6 6-6 6"/>',
 'refresh':'<path d="M20 7v5h-5M4 17v-5h5M5 9a7 7 0 0 1 12-4l3 3M4 16l3 3a7 7 0 0 0 12-4"/>',
 'time':'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
}
def icon(key):
 return Markup('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+ICONS.get(key,ICONS['overview'])+'</svg>')
NAV=[
 ('Overview',[('overview','Operations overview',BASE,'overview',None)]),
 ('Business management',[('owners','Ownership & profile updates',BASE+'/owners','owners','ownership'),('submissions','New business requests',BASE+'/business-submissions','submissions','submissions'),('publications','Business publications',BASE+'/publications','publications','publications')]),
 ('Community',[('reviews','Customer reviews',BASE+'#review-queue','reviews','reviews'),('questions','Questions & answers',BASE+'/questions','questions','qa'),('replies','Business review replies',BASE+'/review-replies','replies','replies'),('photos','Photos',BASE+'#photo-queue','photos','photos'),('corrections','Listing corrections',BASE+'#correction-queue','corrections','corrections')]),
 ('Operations',[('contact','Contact inbox',BASE+'/contact','contact','contacts'),('property','Real estate requests',BASE+'/property','property','property')])
]
PAGES={
 '':('Operations overview','Review activity across Guéliz Marrakech.','overview'),
 'owners':('Business ownership','Verify business representatives, manage verified access and review proposed profile updates.','owners'),
 'business-submissions':('New business requests','Review new establishment submissions before creating a public profile.','submissions'),
 'publications':('Business publications','Review business announcements, offers, menus and events.','publications'),
 'questions':('Questions & answers','Moderate public questions and verified business answers.','questions'),
 'review-replies':('Business review replies','Review responses submitted by verified representatives.','replies'),
 'contact':('Contact inbox','Messages submitted through the website contact form.','contact'),
 'property':('Real estate requests','Manage private property submissions and search inquiries.','property')
}
QUEUE=[
 ('owners','Ownership & profile updates','Business access requests and owner proposals',BASE+'/owners','ownership'),
 ('submissions','New business requests','Establishments requesting a public profile',BASE+'/business-submissions','submissions'),
 ('publications','Business publications','Menus, offers, events and announcements',BASE+'/publications','publications'),
 ('reviews','Customer reviews','Visitor reviews waiting for moderation',BASE+'#review-queue','reviews'),
 ('questions','Questions & answers','Questions and verified business answers',BASE+'/questions','qa'),
 ('replies','Business review replies','Responses from verified representatives',BASE+'/review-replies','replies'),
 ('photos','Photos','Visitor and business images',BASE+'#photo-queue','photos'),
 ('corrections','Listing corrections','Reported information changes',BASE+'#correction-queue','corrections'),
 ('contact','Contact inbox','General, business, support and privacy messages',BASE+'/contact','contacts'),
 ('property','Real estate requests','Property offers and search requests',BASE+'/property','property')
]
# The same eligibility predicates as the existing queues. Ownership includes
# pending real claims and active owner proposals; the fictional QA claim is separate.
COUNT_SQL="""SELECT
 (SELECT count(*) FROM owner_claims WHERE status='pending' AND place<>%s) claims,
 (SELECT count(*) FROM owner_claims WHERE status='pending' AND place=%s) test_claims,
 (SELECT count(*) FROM owner_claims WHERE status='approved' AND place<>%s) verified,
 (SELECT count(*) FROM owner_proposals p JOIN owner_claims q ON q.id=p.claim_id WHERE p.status IN ('pending','accepted') AND q.status='approved' AND q.place<>%s) proposals,
 (SELECT count(*) FROM business_submissions WHERE status='pending') submissions,
 (SELECT count(*) FROM owner_publications p JOIN owner_claims c ON c.id=p.claim_id AND c.place=p.place AND c.status='approved' JOIN member m ON m.id=c.member_id AND m.verified=true WHERE p.status='pending' AND p.place<>%s) publications,
 (SELECT count(*) FROM reviews WHERE status='pending' AND place<>%s) reviews,
 (SELECT count(*) FROM business_questions WHERE status='pending' AND place<>%s) questions,
 (SELECT count(*) FROM business_answers a JOIN business_questions q ON q.id=a.question_id JOIN owner_claims o ON o.id=a.claim_id JOIN member m ON m.id=o.member_id WHERE a.status='pending' AND q.status='approved' AND o.status='approved' AND m.verified=true AND o.place=q.place AND q.place<>%s) answers,
 (SELECT count(*) FROM owner_review_replies a JOIN reviews r ON r.member_id=a.reviewer_id AND r.place=a.place AND r.revision=a.review_revision JOIN owner_claims o ON o.id=a.claim_id AND o.place=a.place JOIN member m ON m.id=o.member_id WHERE a.status='pending' AND r.status='approved' AND o.status='approved' AND m.verified=true AND a.place<>%s) replies,
 (SELECT count(*) FROM photos WHERE status='pending' AND place<>%s) photos,
 (SELECT count(*) FROM corrections WHERE status='pending' AND place<>%s) corrections,
 (SELECT count(*) FROM site_contact WHERE resolved IS NULL) contacts,
 (SELECT count(*) FROM estate_requests WHERE status='pending') property,
 (SELECT count(*) FROM moderation_audit WHERE created >= now()-interval '7 days' AND kind<>'owner_demo_claim') decisions"""
def metrics(db):
 try:
  with db() as c:
   row=c.execute(COUNT_SQL,(DEMO,)*11).fetchone()
   d={k:int(v) for k,v in row.items()}
   recent=c.execute("SELECT kind,status,created FROM moderation_audit WHERE kind<>'owner_demo_claim' ORDER BY created DESC LIMIT 8").fetchall()
  d['ownership']=d['claims']+d['proposals'];d['qa']=d['questions']+d['answers']
  d['community']=sum(d[k] for k in ('reviews','qa','replies','photos','corrections'))
  d['pending']=sum(d[k] for _,_,_,_,k in QUEUE)
  return d,recent
 except Exception:
  # No fabricated zero, no sensitive error details exposed; the real forms
  # below still render from their own authorized route.
  return None,[]
def format_recent(rows):
 kinds={'owner_claim':'Business ownership','owner_claim_info_requested':'Information requested','owner_proposal':'Profile change','owner_publication':'Business publication','review':'Customer review','photo':'Photo','correction':'Correction','business_question':'Question','business_answer':'Answer','owner_review_reply':'Review response','business_submission':'New business','estate_request':'Property request','site_contact':'Contact message'}
 return [{'kind':kinds.get(r['kind'],str(r['kind']).replace('_',' ').capitalize()),'status':str(r['status']).replace('_',' ').capitalize(),'state':r['status'],'date':r['created'].astimezone(ZoneInfo('Africa/Casablanca')).strftime('%d %b · %H:%M') if hasattr(r['created'],'astimezone') else str(r['created'])} for r in rows]

# Extract the original server-rendered, escaped form markup. The underlying
# actions/revision tokens/checkboxes remain intact. Never transform user text.
def legacy_content(html):
 body=re.search(r'<body\b[^>]*>([\s\S]*)',html,re.I)
 if body:content=body.group(1)
 else:
  marker=re.search(r'</style\s*>',html,re.I)
  content=html[marker.end():] if marker else html
 content=re.sub(r'</(?:body|html)>\s*','',content,flags=re.I)
 content=re.sub(r'^\s*<main\b[^>]*>','',content,flags=re.I)
 content=re.sub(r'</main>\s*$','',content,flags=re.I)
 content=re.sub(r'^\s*<header>[\s\S]*?</header>','',content,count=1,flags=re.I)
 content=re.sub(r'(?:<p>\s*)?<a\b[^>]*>\s*(?:Return to moderation|Moderation home)\s*</a>(?:\s*</p>)?','',content,flags=re.I)
 content=re.sub(r'<h1(?:\s[^>]*)?>[\s\S]*?</h1>','',content,count=1,flags=re.I)
 content=re.sub(r'<form\b[^>]*action="/(?:owner/)?moderation/logout"[^>]*>[\s\S]*?</form>','',content,count=1,flags=re.I)
 content=re.sub(r'<p>\s*<a href="/(?:owner/)?moderation/owners">Business verification and owner proposals</a>[\s\S]*?</p>','',content,count=1,flags=re.I)
 content=re.sub(r'(\b(?:href|src|action)=")(/moderation(?=[/"]))',r'\1/owner\2',content)
 return content

# Only views with known top-level headings are grouped. H2s on publication
# and business-submission cards, for example, remain within their cards.
GROUPS={
 '': [('Information corrections awaiting review','correction-queue','Information corrections',False),('Reviews awaiting moderation','review-queue','Customer reviews',False),('Add business-provided photos','upload-photos','Add business-provided photos',False),('Photos awaiting moderation','photo-queue','Photos awaiting review',False),('Published contributions','published-queue','Published contributions',False)],
 'owners':[('Pending claims','claim-requests','Pending ownership requests',True),('Verified access','verified-roles','Verified business access',False),('Owner proposals','owner-proposals','Profile update proposals',True)],
 'questions':[('Questions','question-queue','Questions',True),('Answers','answer-queue','Answers',True)]
}
def group_content(content,part):
 spec=GROUPS.get(part)
 if not spec:return content
 matches=[]
 for prefix,ident,title,opened in spec:
  m=re.search(r'<h2>'+re.escape(prefix)+r'(?:\s*\([^<]*\))?</h2>',content)
  if m:matches.append((m.start(),m.end(),ident,title,opened,m.group()))
 if not matches:return content
 matches.sort()
 out=content[:matches[0][0]]
 for i,(start,end,ident,title,opened,heading) in enumerate(matches):
  rest=content[end:matches[i+1][0] if i+1<len(matches) else len(content)]
  count=len(re.findall(r'<article\b',rest))
  tag=f'<span class="section-count">{count}</span>' if ident!='upload-photos' else ''
  out+=f'<details class="queue-section" id="{ident}"'+(' open' if opened else '')+f'><summary><span>{escape(title)}</span>{tag}<span class="section-toggle" aria-hidden="true">⌄</span></summary><div class="section-body">{rest}</div></details>'
 return out

CSS=r"""
:root{color-scheme:light;--bg:#f4f6f9;--panel:#fff;--line:#e1e6ed;--ink:#17283f;--muted:#607087;--nav:#17263a;--nav-deep:#122034;--blue:#2263b6;--blue-dark:#1b5094;--blue-soft:#eaf2ff;--green:#14745a;--red:#a62d36;--amber:#9a651b;--shadow:0 2px 6px #19344c09}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:90px}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 "Segoe UI",Inter,Arial,sans-serif;max-width:none;padding:0}
button,input,textarea,select{font:inherit}button,a,input,select,textarea,summary{-webkit-tap-highlight-color:transparent}a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}button{cursor:pointer}button:disabled{opacity:.55;cursor:not-allowed}button:focus-visible,a:focus-visible,summary:focus-visible,input:focus-visible,textarea:focus-visible,select:focus-visible{outline:2px solid #2e7bdc;outline-offset:3px}svg{width:20px;height:20px;flex-shrink:0}img{max-width:100%} [hidden]{display:none!important}
.admin-layout{display:grid;grid-template-columns:258px minmax(0,1fr);grid-template-rows:minmax(100vh,auto);align-items:start;min-height:100vh}.admin-overlay{display:none}.admin-sidebar{grid-column:1;grid-row:1}.admin-stage{grid-column:2;grid-row:1;min-width:0;width:100%}
.admin-sidebar{background:var(--nav);color:#e2ebf5;min-height:100vh;position:sticky;top:0;align-self:start;height:100vh;overflow-y:auto;display:flex;flex-direction:column}
.admin-brand{padding:27px 22px 21px;display:flex;align-items:center;gap:12px;border-bottom:1px solid #344459;color:white;text-decoration:none}
.admin-brand:hover{text-decoration:none}.admin-brand-logo img{width:31px;height:31px;object-fit:contain}.admin-brand-logo{width:43px;height:43px;display:grid;place-items:center;font-size:23px;font-weight:800;letter-spacing:-.08em;background:#eff4fa;color:#17263a;border-radius:8px}.admin-brand b{display:block;font-size:18px;line-height:1.2;letter-spacing:-.02em}.admin-brand small{color:#a7bacf;font-size:11px;letter-spacing:.07em;text-transform:uppercase;font-weight:650}
.admin-nav{padding:18px 12px;flex:1}.nav-group{margin-bottom:20px}.nav-group h2{color:#9aadbf;font-size:10px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;margin:0 10px 7px}.nav-link{display:flex;gap:10px;align-items:center;min-height:42px;padding:8px 10px;border-radius:5px;color:#d9e3ed;margin:3px 0;font-weight:550;font-size:13px;position:relative;text-decoration:none}.nav-link svg{width:17px;height:17px;color:#a8bed6}.nav-link span:first-of-type{flex:1;min-width:0}.nav-link:hover{background:#263951;text-decoration:none}.nav-link.active{background:#294568;color:white}.nav-link.active::before{content:"";position:absolute;left:0;top:8px;bottom:8px;width:3px;background:#81b8fb;border-radius:3px}.nav-link.active svg{color:#c3ddff}.nav-link .nav-count{flex:0 0 auto;background:#3a4b60;color:#d8e6f4;border-radius:5px;font-size:11px;padding:1px 6px;font-weight:700}.nav-link .nav-count.nonzero{background:#dcecff;color:#1a477e}
.admin-side-bottom{margin-top:auto;padding:17px 22px;color:#adc0d3;border-top:1px solid #344459;font-size:12px;display:flex;gap:9px;align-items:center}.admin-side-bottom svg{width:16px;height:16px}
.admin-stage{min-width:0}.admin-top{position:sticky;top:0;z-index:10;background:#fff;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;gap:15px;min-height:65px;padding:10px 28px;box-shadow:0 1px 3px #1f32450a}.admin-top-left,.admin-top-right{display:flex;gap:12px;align-items:center}.admin-crumb{display:flex;align-items:center;gap:9px;color:var(--muted);font-size:13px;line-height:1.3}.admin-crumb b{color:var(--ink);font-weight:650}.admin-crumb svg{width:13px;height:13px;color:#8da0b5}.admin-top-right form{margin:0;display:inline-flex}.admin-session{display:flex;align-items:center;gap:7px;color:var(--muted);font-size:12px}.admin-session svg{width:17px;height:17px;color:#2f6d5f}.top-action{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--line);background:#fff;color:var(--ink);font-weight:650;border-radius:5px;padding:8px 12px;text-decoration:none;min-height:37px}.top-action:hover{background:#f3f6fa;text-decoration:none}.top-action svg{width:16px;height:16px}.admin-menu-btn{display:none}
.admin-main{max-width:1540px;padding:28px 30px 60px;margin:auto}.admin-page-head{display:flex;align-items:flex-start;justify-content:space-between;gap:20px;margin-bottom:24px}.admin-page-head h1{font-size:30px;font-weight:700;line-height:1.15;letter-spacing:-.035em;margin:0 0 7px}.admin-page-head p{margin:0;color:var(--muted);font-size:14px}.admin-page-head .scope{display:flex;align-items:center;gap:7px;color:#617187;font-size:12px;white-space:nowrap;margin-top:8px}.scope svg{width:16px;height:16px}
.kpi-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:13px;margin:0 0 23px}.kpi{background:#fff;border:1px solid var(--line);border-radius:8px;padding:17px 18px;box-shadow:var(--shadow);min-width:0}.kpi-head{display:flex;justify-content:space-between;align-items:center;color:var(--muted);gap:10px;font-weight:650;font-size:12px}.kpi-icon{display:grid;place-items:center;width:34px;height:34px;border-radius:6px;color:#315d99;background:#edf3fb}.kpi-icon svg{width:19px;height:19px}.kpi strong{display:block;font-size:32px;line-height:1.2;font-variant-numeric:tabular-nums;letter-spacing:-.04em;margin:9px 0 3px}.kpi-sub{font-size:11px;color:var(--muted)}.kpi.primary{border-top:3px solid #367cc8;padding-top:15px}.kpi.primary .kpi-icon{background:#e8f2ff;color:#2263b6}
.overview-grid{display:grid;grid-template-columns:minmax(0,1.65fr) minmax(0,1fr);gap:17px;margin-bottom:24px}.panel{background:#fff;border:1px solid var(--line);border-radius:8px;box-shadow:var(--shadow);min-width:0}.panel-heading{padding:17px 18px 13px;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:flex-start;gap:10px}.panel-heading h2{font-size:16px;line-height:1.3;margin:0;color:var(--ink);font-weight:700}.panel-heading small{display:block;color:var(--muted);margin:3px 0 0;font-size:12px}.panel-heading .tag{font-size:11px;font-weight:650;color:#385f91;background:#edf4fd;padding:4px 8px;border-radius:4px;white-space:nowrap}
.queue-list{list-style:none;padding:0;margin:0}.queue-list li+li{border-top:1px solid #edf0f4}.queue-row{display:flex;align-items:center;gap:11px;min-height:54px;padding:10px 17px;color:var(--ink)}.queue-row:hover{background:#f5f8fc;text-decoration:none}.queue-row>svg{color:#4b6a91;width:19px;height:19px}.queue-row .q-name{flex:1;min-width:0}.q-name b{display:block;font-size:13px;font-weight:650}.q-name small{display:block;font-size:11px;line-height:1.35;color:var(--muted);margin-top:2px}.q-count{min-width:34px;text-align:center;padding:3px 6px;border-radius:4px;color:#62738a;background:#f0f3f7;font-size:12px;font-weight:700;font-variant-numeric:tabular-nums}.q-count.nonzero{background:#e9f2ff;color:#1d579d}.queue-row .arrow{color:#9babbc;width:14px;height:14px}
.activity-list{list-style:none;margin:0;padding:0}.activity-list li{display:flex;align-items:center;gap:12px;border-bottom:1px solid #edf0f4;padding:12px 17px}.activity-list li:last-child{border:0}.activity-dot{width:8px;height:8px;border-radius:50%;background:#7d9bb8;flex:none}.activity-text{flex:1;min-width:0}.activity-text b{font-size:13px;display:block;font-weight:650}.activity-text small{color:var(--muted);font-size:11px}.activity-empty{padding:24px 18px;color:var(--muted);font-size:13px}.test-notice{margin:0 0 18px;padding:12px 15px;display:flex;gap:9px;align-items:center;border:1px solid #e8d5a8;background:#fffbef;border-radius:6px;color:#6e501a;font-size:13px}.test-notice a{font-weight:700;color:#705019;text-decoration:underline}
.module-bar{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin:0 0 14px;padding:12px;background:#fff;border:1px solid var(--line);border-radius:7px}.module-bar-left{display:flex;gap:9px;align-items:center;flex-wrap:wrap;flex:1;min-width:0}.searchbox{display:flex;align-items:center;gap:8px;border:1px solid #cad4e0;background:#fff;border-radius:5px;max-width:360px;flex:1;min-width:180px;padding:0 10px}.searchbox svg{color:#6b819a;width:17px;height:17px}.searchbox input{width:100%;border:0;padding:10px 0;outline:none!important;min-height:36px;color:var(--ink);background:none}.module-bar select{border:1px solid #cad4e0;padding:9px 12px;min-height:40px;border-radius:5px;background:#fff;color:var(--ink);min-width:126px}.module-count{color:var(--muted);font-size:12px;white-space:nowrap}.module-label{font-size:17px;font-weight:700;margin:0 0 12px}.module-bar button{padding:8px 12px}
.admin-content{min-width:0}.admin-content>p:first-child{margin:0 0 16px;color:#4f627a;background:#edf3fa;border-left:3px solid #7d9fc6;padding:12px 15px;border-radius:3px;font-size:13px}.admin-content>p{color:var(--muted)}.admin-content>h2{font-size:18px;margin:0 0 12px}
.queue-section{background:#fff;border:1px solid var(--line);border-radius:7px;margin:0 0 13px;box-shadow:var(--shadow);overflow:hidden}.queue-section>summary{list-style:none;display:flex;align-items:center;gap:10px;padding:16px 18px;min-height:54px;font-weight:700;font-size:15px;cursor:pointer;background:#fff}.queue-section>summary::-webkit-details-marker{display:none}.queue-section>summary:hover{background:#f8fafc}.queue-section>summary span:first-child{flex:1}.section-count{font-size:11px;background:#eef2f6;border:1px solid #dfe5ec;color:#4e627b;border-radius:5px;padding:3px 6px;min-width:25px;text-align:center;font-weight:700}.section-toggle{font-size:18px;color:#70839a;transform:rotate(-90deg);transition:transform .15s}.queue-section[open] .section-toggle{transform:none}.queue-section[open]>summary{border-bottom:1px solid var(--line)}.section-body{padding:12px 15px 15px;min-width:0}.section-body>p{color:var(--muted);font-size:13px;margin:6px 3px}.section-body>form{padding:14px}
.admin-content article{position:relative;background:#fff;border:1px solid var(--line);border-radius:7px;padding:17px 18px;margin:0 0 12px;overflow-wrap:anywhere;box-shadow:var(--shadow);min-width:0}.section-body article{box-shadow:none}.admin-content article:last-child{margin-bottom:0}.admin-content article>h2,.admin-content article>h3{font-size:17px;line-height:1.35;margin:0 0 8px;letter-spacing:-.01em}.admin-content article>strong{font-size:15px;font-weight:700;color:var(--ink)}.admin-content article p{margin:7px 0 10px;white-space:pre-wrap;overflow-wrap:anywhere;color:#33445a;font-size:13px}.admin-content article small,.admin-content .meta{font-size:12px;color:var(--muted)}.admin-content article img{max-width:100%;width:auto;max-height:300px;object-fit:contain;border-radius:5px;border:1px solid var(--line);margin:6px 0}.admin-content article dl{display:grid;grid-template-columns:minmax(115px,150px) minmax(0,1fr);gap:0 18px;margin:14px 0}.admin-content article dt,.admin-content article dd{margin:0;padding:8px 0;border-bottom:1px solid #edf0f3;font-size:13px}.admin-content article dt{color:#607087;font-weight:650}.admin-content article dd{white-space:pre-wrap;color:var(--ink)}
.admin-content form{margin:12px 0 0;display:flex;gap:10px;align-items:center;flex-wrap:wrap}.admin-content article form{padding:12px 0 0;border-top:1px solid #edf0f3}.admin-content form label{display:block;flex-basis:100%;color:#34445a;font-size:13px;font-weight:650;margin:3px 0;min-width:0}.admin-content form fieldset{flex-basis:100%;border:1px solid #d9e1eb!important;border-radius:6px;padding:14px 16px!important;margin:6px 0!important;min-inline-size:0}.admin-content legend{font-weight:700;font-size:13px;padding:0 6px;color:#34465e}.admin-content textarea,.admin-content select,.admin-content input:not([type=hidden]):not([type=checkbox]):not([type=radio]){display:block;width:100%;min-height:40px;max-width:100%;border:1px solid #c5d1df;border-radius:5px;padding:9px 11px;background:#fff;color:var(--ink);margin:6px 0 0;font:inherit;font-weight:400}.admin-content textarea{min-height:80px;resize:vertical;white-space:pre-wrap}.admin-content input[type=checkbox]{width:17px;height:17px;accent-color:var(--blue);margin:0 7px 0 0;vertical-align:middle}.admin-content .check{display:flex;align-items:flex-start;gap:6px}.admin-content form [type=hidden]{display:none!important}.admin-content form label:has(input[type=checkbox]){background:#f6f9fd;padding:10px;border:1px solid #e4e9f0;border-radius:4px;line-height:1.6}.admin-content button,button.console-btn{border:1px solid var(--blue);background:var(--blue);color:#fff;border-radius:5px;font-weight:650;font-size:12px;padding:9px 14px;min-height:37px;white-space:normal}.admin-content button:hover,button.console-btn:hover{background:var(--blue-dark)}.admin-content button[value=rejected],.admin-content button[value=revoked],.admin-content button[value=closed],.admin-content button[value=duplicate]{background:white;color:var(--red);border-color:#d6a5a9}.admin-content button[value=rejected]:hover,.admin-content button[value=revoked]:hover,.admin-content button[value=closed]:hover,.admin-content button[value=duplicate]:hover{background:#fff0f0}.admin-content button[value=request_info],.admin-content button[value=matched],.admin-content button[value=reviewed]{background:#fff;color:var(--blue);border-color:#adbfd5}.admin-content button[value=request_info]:hover,.admin-content button[value=matched]:hover,.admin-content button[value=reviewed]:hover{background:#edf4fd}.admin-content .error,[role=alert]{color:#a62d36;background:#fff2f3;border:1px solid #f1c7cb;border-radius:5px;padding:10px 12px}.admin-content .status{color:#345b85;background:#edf4fc;border-radius:4px;padding:10px 12px}.admin-content .grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}.admin-content .wide{grid-column:1/-1}.admin-content .photo-upload-message:empty{display:none}.inbox-card .inbox-title{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;flex-wrap:wrap}.inbox-card h2{margin:0;font-size:17px;font-weight:650}.inbox-card .inbox-reference{font-size:11px;color:var(--muted);font-weight:550}.inbox-card .inbox-meta{margin:12px 0 16px}.inbox-card .inbox-message{padding:14px 15px;background:#f7f9fc;border:1px solid #e1e6ed;border-radius:5px;margin:14px 0;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.55}.inbox-card .inbox-message-label{display:block;color:var(--muted);font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.045em;margin-bottom:8px}.inbox-card .inbox-meta dd{font-weight:500}.inbox-empty{padding:31px 20px;text-align:center;border:1px solid var(--line);border-radius:7px;background:white;color:var(--muted)}.inbox-empty strong{display:block;font-size:16px;color:var(--ink);margin-bottom:5px}.inbox-notice{margin:0 0 15px;padding:12px 15px;border:1px solid #dfe6ed;background:white;border-radius:5px;color:var(--muted);font-size:12px}.inbox-notice strong{color:var(--ink)}
.state-pill{font-size:11px;line-height:1.4;padding:4px 8px;border-radius:4px;font-weight:700;display:inline-block;background:#e9edf3;color:#4d627b;white-space:nowrap}.state-pill[data-state=pending],.state-pill[data-state=waiting]{color:#835411;background:#fff3d8}.state-pill[data-state=approved],.state-pill[data-state=published],.state-pill[data-state=accepted],.state-pill[data-state=resolved],.state-pill[data-state=reviewed]{color:#176247;background:#e4f2eb}.state-pill[data-state=rejected],.state-pill[data-state=revoked],.state-pill[data-state=closed]{color:#942e34;background:#fbe9e9}.card-state{margin-bottom:8px;display:flex;justify-content:flex-end}.demo-test{display:inline-block;font-size:11px;font-weight:750;color:#82591e;background:#fff3d8;border:1px solid #f0dfb6;padding:4px 8px;border-radius:4px;margin:0 0 7px}.claim-card dl{grid-template-columns:minmax(115px,148px) minmax(0,1fr)}.claim-card .claim-summary{display:flex;justify-content:space-between;gap:15px;align-items:flex-start;flex-wrap:wrap}.claim-card .claim-summary h3{margin:0;font-size:17px}.claim-card .claim-summary small{display:block;margin-top:5px}.claim-card .claim-evidence{padding:11px 13px;background:#f7f9fc;border:1px solid #e3e8ef;border-radius:5px;margin:11px 0}.claim-card .claim-evidence summary{cursor:pointer;font-size:13px;font-weight:650;color:#315d99}.claim-card .claim-evidence[open] summary{color:#17283f}.claim-card .claim-evidence p{white-space:pre-wrap}.module-no-results{padding:24px;background:#fff;border:1px dashed #cbd6e2;color:#607087;border-radius:7px;text-align:center}
.login-layout{display:grid;grid-template-columns:minmax(360px,1fr) minmax(430px,1fr);min-height:100vh;background:#f5f7fb}.login-cover{background:#17263a;color:white;padding:clamp(35px,6vw,85px);display:flex;flex-direction:column;justify-content:space-between;min-height:100vh}.login-cover .admin-brand{border:0;padding:0}.login-cover h1{font-size:clamp(32px,4vw,47px);letter-spacing:-.045em;line-height:1.13;max-width:510px;margin:0 0 17px}.login-cover p{max-width:460px;color:#aebfd2;font-size:16px;line-height:1.7}.login-cover-foot{display:flex;gap:9px;align-items:center;font-size:12px;color:#aebfd2}.login-cover-foot svg{width:16px;height:16px}.login-side{display:grid;place-items:center;padding:26px}.login-panel{width:100%;max-width:420px;padding:35px;background:#fff;border:1px solid var(--line);border-radius:9px;box-shadow:0 15px 45px #16314f0e}.login-panel .login-icon{display:grid;place-items:center;width:43px;height:43px;border-radius:8px;color:#2263b6;background:#eaf2ff;margin-bottom:18px}.login-panel .login-icon svg{width:23px;height:23px}.login-panel h2{font-size:25px;line-height:1.2;margin:0 0 8px;letter-spacing:-.025em}.login-panel>p{color:#607087;margin:0 0 22px;font-size:13px}.login-panel label{display:block;font-weight:650;font-size:13px}.login-panel input[type=password]{display:block;width:100%;min-height:47px;border:1px solid #bac9d9;border-radius:5px;margin:8px 0 0;padding:12px;font:inherit}.login-panel button{display:block;width:100%;border:0;border-radius:5px;background:#2263b6;color:#fff;font-weight:700;padding:12px;min-height:45px}.login-panel button:hover{background:#1b5094}.login-panel form p{margin:18px 0 0}.login-panel .back-site{display:inline-block;margin-top:19px;color:#607087;font-size:12px}.login-panel .login-note{font-size:11px;margin:17px 0 0;color:var(--muted);line-height:1.5}
@media(min-width:1500px){.admin-layout{grid-template-columns:280px minmax(0,1fr)}.admin-main{padding:33px 40px 70px}}
@media(max-width:1130px){.admin-layout{grid-template-columns:225px minmax(0,1fr)}.admin-main{padding:24px 22px 45px}.kpi-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.overview-grid{grid-template-columns:1fr}.admin-brand{padding-inline:17px}.nav-link{font-size:12px}.admin-top{padding:10px 20px}.admin-session{display:none}}
@media(max-width:760px){.admin-layout{display:block}.admin-sidebar{position:fixed;inset:0 auto 0 0;width:min(290px,85vw);height:100dvh;z-index:30;transform:translateX(-105%);transition:transform .18s ease;box-shadow:0 8px 24px #17263a33}.admin-layout.menu-open .admin-sidebar{transform:translateX(0)}.admin-overlay{background:#13263c85;position:fixed;inset:0;z-index:25;display:none}.admin-layout.menu-open .admin-overlay{display:block}.admin-menu-btn{display:inline-grid;place-items:center;width:36px;height:36px;border:1px solid var(--line);background:white;border-radius:5px;color:var(--ink)}.admin-top{padding:10px 13px;min-height:58px}.admin-top-left,.admin-top-right{gap:7px}.admin-crumb>span,.admin-crumb>svg{display:none}.admin-crumb{font-size:12px}.top-action{padding:7px 9px;font-size:12px}.top-action span{display:none}.admin-main{padding:22px 13px 40px}.admin-page-head{display:block;margin-bottom:18px}.admin-page-head h1{font-size:25px}.admin-page-head .scope{margin-top:9px}.kpi-grid{gap:9px}.kpi{padding:12px}.kpi.primary{padding-top:10px}.kpi strong{font-size:26px}.kpi-head{font-size:11px}.kpi-icon{width:29px;height:29px}.overview-grid{gap:13px}.panel-heading{padding:14px}.queue-row{padding:10px 13px}.q-name small{font-size:10px}.module-bar{align-items:flex-start}.module-bar-left{flex-basis:100%}.searchbox{max-width:none;width:100%;flex-basis:100%}.module-bar select{flex:1}.admin-content article{padding:13px}.admin-content article dl{grid-template-columns:1fr;gap:0}.admin-content article dt{border:0;padding-bottom:0;font-size:11px}.admin-content article dd{padding-top:3px}.admin-content form{gap:7px}.admin-content form button{flex:1}.section-body{padding:10px}.queue-section>summary{padding:13px 12px}.admin-content .grid{grid-template-columns:1fr}.login-layout{display:block}.login-cover{min-height:0;padding:22px 22px 30px}.login-cover h1{font-size:29px;margin:28px 0 10px}.login-cover p{font-size:13px;margin:0}.login-cover-foot{display:none}.login-side{padding:22px 14px}.login-panel{padding:24px}.login-cover .admin-brand b{font-size:17px}}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important}}
"""
JS=r"""
(function(){
 const root=document.querySelector('.admin-layout');if(!root)return;
 const toggle=document.querySelector('.admin-menu-btn'),overlay=document.querySelector('.admin-overlay');
 function menu(open){root.classList.toggle('menu-open',open);toggle.setAttribute('aria-expanded',String(open));}
 if(toggle){toggle.addEventListener('click',()=>menu(!root.classList.contains('menu-open')));if(overlay)overlay.addEventListener('click',()=>menu(false));document.addEventListener('keydown',e=>{if(e.key==='Escape')menu(false);});}
 const content=document.querySelector('.admin-content');if(!content)return;
 const cards=Array.from(content.querySelectorAll('article'));
 const labels={pending:'Pending',waiting:'Awaiting information',approved:'Approved',published:'Published',accepted:'Accepted',reviewed:'Reviewed',rejected:'Rejected',revoked:'Revoked',withdrawn:'Withdrawn',duplicate:'Duplicate',closed:'Closed',matched:'Contacted',resolved:'Resolved'};
 for(const card of cards){
  const state=card.dataset.state;if(!state||!labels[state]||card.querySelector('.state-pill'))continue;
  const row=document.createElement('div');row.className='card-state';
  const pill=document.createElement('span');pill.className='state-pill';pill.dataset.state=state;pill.textContent=labels[state];row.appendChild(pill);card.prepend(row);
 }
 const search=document.getElementById('queue-search'),state=document.getElementById('queue-state'),counter=document.getElementById('queue-result'),empty=document.getElementById('no-queue-results');
 const groups=Array.from(content.querySelectorAll('.queue-section'));
 if(state){const states=[...new Set(cards.map(c=>c.dataset.state).filter(x=>labels[x]))];for(const k of Object.keys(labels).filter(k=>states.includes(k))){const opt=document.createElement('option');opt.value=k;opt.textContent=labels[k];state.append(opt);}}
 function update(){
  const q=(search?.value||'').trim().toLocaleLowerCase(),s=state?.value||'all';let shown=0;const active=Boolean(q||s!=='all');
  for(const card of cards){const ok=(!q||card.textContent.toLocaleLowerCase().includes(q))&&(s==='all'||card.dataset.state===s);card.hidden=!ok;if(ok)shown++}
  for(const g of groups){const owned=Array.from(g.querySelectorAll('article'));g.hidden=active&&owned.length>0&&owned.every(x=>x.hidden);if(active&&!g.hidden&&owned.length>0)g.open=true}
  if(counter)counter.textContent=shown+' of '+cards.length+' displayed records';
  if(empty)empty.hidden=!active||shown>0;
 }
 if(search)search.addEventListener('input',update);if(state)state.addEventListener('change',update);update();
 function hashTarget(){const id=location.hash.slice(1);if(!id)return;const d=document.getElementById(id);if(d&&d.matches('.queue-section')){d.open=true;d.hidden=false;requestAnimationFrame(()=>d.scrollIntoView({block:'start'}));}}
 addEventListener('hashchange',hashTarget);hashTarget();
 for(const a of document.querySelectorAll('.nav-link'))a.addEventListener('click',()=>{if(toggle)menu(false)});
 content.addEventListener('submit',e=>{const b=e.submitter,c=e.target.closest('article');if(!b)return;const v=b.value;const f=e.target,msg=f.querySelector('.approval-validation');if(msg)msg.hidden=true;
 if(v==='approved'&&f.querySelector('[name=verification_source]')){
  let missing=[];const method=f.querySelector('[name=method]'),source=f.querySelector('[name=verification_source]'),note=f.querySelector('[name=note]');
  if(!method.value)missing.push([method,'Choose a verification method.']);
  if(!source.value.trim()||!source.validity.valid)missing.push([source,'Enter the independently verified public source URL.']);
  if(note.value.trim().length<40)missing.push([note,'Enter a verification record of at least 40 characters.']);
  for(const name of ['source_checked','authority_checked','verified']){const field=f.querySelector('[name='+name+']');if(!field.checked)missing.push([field,'Complete the verification checklist.']);}
  if(missing.length){e.preventDefault();if(msg){msg.className='approval-validation error';msg.textContent=[...new Set(missing.map(x=>x[1]))].join(' ');msg.hidden=false;}missing[0][0].focus();return;}
 }if(v==='revoked'||(c&&c.dataset.state==='approved'&&v==='rejected')||(c&&c.dataset.state==='published'&&v==='closed')){if(!window.confirm('Confirm this action? The public access or contribution will be removed.'))e.preventDefault();}});
})();
"""
HTML=r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive"><meta name="referrer" content="same-origin"><title>{{title}} · Guéliz Admin</title><link rel="icon" type="image/svg+xml" href="/assets/gueliz-icon.svg"><style>{{css|safe}}</style></head>
<body>{% if not authorized %}
<div class="login-layout"><section class="login-cover"><a class="admin-brand" href="/"><span class="admin-brand-logo"><img src="/assets/gueliz-icon.svg" alt="" width="31" height="31"></span><span><b>Guéliz Marrakech</b><small>Administration</small></span></a><div><h1>Guéliz operations workspace.</h1><p>Manage business verification, community content, contact requests and property inquiries from one secure place.</p></div><div class="login-cover-foot">{{icon('shield')}} Authorized personnel only</div></section><main class="login-side"><section class="login-panel"><span class="login-icon">{{icon('shield')}}</span><h2>Sign in to administration</h2><p>Enter your moderator access key to continue.</p>{{content|safe}}<p class="login-note">Access is restricted and time-limited. Never share your moderator key.</p><a class="back-site" href="/">Return to Guéliz Marrakech</a></section></main></div>
{% else %}
<div class="admin-layout"><div class="admin-overlay" aria-hidden="true"></div><aside class="admin-sidebar" id="admin-sidebar"><a class="admin-brand" href="{{base}}"><span class="admin-brand-logo"><img src="/assets/gueliz-icon.svg" alt="" width="31" height="31"></span><span><b>Guéliz Marrakech</b><small>Administration</small></span></a><nav class="admin-nav" aria-label="Administration navigation">{% for section,items in nav %}<div class="nav-group"><h2>{{section}}</h2>{% for key,label,href,ic,count in items %}<a class="nav-link{{' active' if key==active else ''}}" href="{{href}}" {% if key==active %}aria-current="page"{% endif %}>{{icon(ic)}}<span>{{label}}</span>{% if count and data is not none %}<span class="nav-count{{' nonzero' if data[count] else ''}}">{{data[count]}}</span>{% endif %}</a>{% endfor %}</div>{% endfor %}</nav><div class="admin-side-bottom">{{icon('shield')}}Private administration</div></aside>
<div class="admin-stage"><header class="admin-top"><div class="admin-top-left"><button class="admin-menu-btn" aria-controls="admin-sidebar" aria-expanded="false" aria-label="Open navigation">{{icon('menu')}}</button><div class="admin-crumb"><span>Administration</span>{{icon('chevron')}}<b>{{title}}</b></div></div><div class="admin-top-right"><span class="admin-session">{{icon('shield')}} Moderator session</span><a class="top-action" href="/" target="_blank" rel="noopener noreferrer" aria-label="Open public website">Public website</a><form method="post" action="{{base}}/logout"><input type="hidden" name="csrf" value="{{csrf}}"><button type="submit" class="top-action" aria-label="Sign out">{{icon('logout')}}<span>Sign out</span></button></form></div></header>
<main class="admin-main"><div class="admin-page-head"><div><h1>{{title}}</h1><p>{{subtitle}}</p></div><div class="scope">{{icon('time')}} {{stamp}} · Marrakech</div></div>
{% if active=='overview' %}
{% if data is not none %}<div class="kpi-grid">
<div class="kpi primary"><div class="kpi-head">Open review items<span class="kpi-icon">{{icon('overview')}}</span></div><strong>{{data.pending}}</strong><div class="kpi-sub">Across all operational queues</div></div>
<div class="kpi"><div class="kpi-head">Verified businesses<span class="kpi-icon">{{icon('shield')}}</span></div><strong>{{data.verified}}</strong><div class="kpi-sub">Current verified management access</div></div>
<div class="kpi"><div class="kpi-head">Community moderation<span class="kpi-icon">{{icon('reviews')}}</span></div><strong>{{data.community}}</strong><div class="kpi-sub">Reviews, questions, photos &amp; corrections</div></div>
<div class="kpi"><div class="kpi-head">Review actions · 7 days<span class="kpi-icon">{{icon('time')}}</span></div><strong>{{data.decisions}}</strong><div class="kpi-sub">Recorded moderation activity</div></div></div>
{% if data.test_claims %}<div class="test-notice">{{icon('shield')}}<span>{{data.test_claims}} private fictional test request{{'s' if data.test_claims!=1 else ''}} (excluded from real business counts). <a href="{{base}}/owners">View ownership requests</a></span></div>{% endif %}
{% else %}<div class="test-notice">Summary counters are temporarily unavailable. The moderation queues below remain available.</div>{% endif %}
<div class="overview-grid"><section class="panel"><div class="panel-heading"><div><h2>Moderation queues</h2><small>Choose a queue to review its items.</small></div><div class="tag">Live workspace</div></div><ul class="queue-list">{% for ic,label,desc,href,key in queues %}<li><a href="{{href}}" class="queue-row">{{icon(ic)}}<span class="q-name"><b>{{label}}</b><small>{{desc}}</small></span><span class="q-count{{' nonzero' if data and data[key] else ''}}">{{data[key] if data is not none else '—'}}</span><span class="arrow">{{icon('chevron')}}</span></a></li>{% endfor %}</ul></section>
<section class="panel"><div class="panel-heading"><div><h2>Recent moderation activity</h2><small>Latest recorded decisions</small></div></div>{% if recent %}<ul class="activity-list">{% for r in recent %}<li><span class="activity-dot"></span><span class="activity-text"><b>{{r.kind}}</b><small>{{r.date}}</small></span><span class="state-pill" data-state="{{r.state}}">{{r.status}}</span></li>{% endfor %}</ul>{% else %}<p class="activity-empty">{{'No moderation decisions recorded yet.' if data is not none else 'Activity unavailable at the moment.'}}</p>{% endif %}</section></div>
<h2 class="module-label">Community review workspace</h2>
{% endif %}
<div class="module-bar"><div class="module-bar-left"><label class="searchbox">{{icon('search')}}<input id="queue-search" placeholder="Search displayed records…" type="search" aria-label="Search displayed moderation records" autocomplete="off"></label><label><span hidden>Filter status</span><select id="queue-state" aria-label="Filter by status"><option value="all">All statuses</option></select></label><a class="top-action" href="{{page_url}}" aria-label="Refresh this page">{{icon('refresh')}} Refresh</a></div><span class="module-count" id="queue-result" aria-live="polite"></span></div>
<div class="admin-content">{{content|safe}}</div><p id="no-queue-results" class="module-no-results" hidden>No displayed records match your search or filter.</p>
</main></div></div><script>{{js|safe}}</script>{% endif %}</body></html>"""
def decorate(html,part,authorized,csrf,db):
 title,subtitle,active=PAGES.get(part,PAGES[''])
 content=legacy_content(html)
 if authorized:
  counts,recent=metrics(db)
  content=group_content(content,part)
 else:counts,recent=None,[]
 return render_template_string(HTML,title=title,subtitle=subtitle,active=active,authorized=authorized,content=Markup(content),csrf=csrf,base=BASE,nav=NAV,data=counts,recent=format_recent(recent),queues=QUEUE,icon=icon,stamp=datetime.now(ZoneInfo('Africa/Casablanca')).strftime('%d %b %Y · %H:%M'),page_url=BASE+('/'+part if part else ''),css=CSS,js=JS)
