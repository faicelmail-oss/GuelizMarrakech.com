"""Keep visitor contributions and owner controls ahead of recommendations."""
import re

def reorder_profile_contributions(s):
    # Reorder sections without recreating controls, IDs, links or localized text.
    review=re.search(r'<section\b[^>]*\bid="reviews"[^>]*>.*?</section>',s,re.S)
    question=re.search(r'<section\b[^>]*\bid="business-questions"[^>]*>.*?</section>',s,re.S)
    correction=re.search(r'<div class="profile-correction">.*?</div>',s,re.S)
    if not (review and question and correction):
        return s
    if question.start()<review.start():
        q=question[0]
        s=s[:question.start()]+s[question.end():]
        s=re.sub(r'(<section\b[^>]*\bid="reviews"[^>]*>.*?</section>)',lambda m:m[0]+q,s,count=1,flags=re.S)
    # Retain exactly one navigation link for each action, in the same order.
    def nav(m):
        t=m[0]
        q=re.search(r'<a href="#business-questions">.*?</a>',t,re.S)
        rv=re.search(r'<a href="#reviews">.*?</a>',t,re.S)
        if q and rv and q.start()<rv.start():
            link=q[0];t=t[:q.start()]+t[q.end():]
            t=re.sub(r'<a href="#reviews">.*?</a>',lambda a:a[0]+link,t,count=1,flags=re.S)
        return t
    s=re.sub(r'<nav class="section-nav"[^>]*>.*?</nav>',nav,s,count=1,flags=re.S)
    # Put all address/similar-place recommendations after review, Q&A,
    # correction and ownership links in the main content, never before them.
    sections=[]
    for pattern in (r'<section\b[^>]*\bid="local-connections"[^>]*>.*?</section>',
                    r'<section\b[^>]*class="information-section related"[^>]*>.*?</section>'):
        m=re.search(pattern,s,re.S)
        if m:
            sections.append(m[0]);s=s[:m.start()]+s[m.end():]
    if sections:
        s=re.sub(r'<div class="profile-correction">.*?</div>',lambda m:m[0]+''.join(sections),s,count=1,flags=re.S)
    return s
