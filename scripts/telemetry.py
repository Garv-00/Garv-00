import os, json, urllib.request, datetime as dt
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path('assets')
BG, FG, MUTED, LINE = '#070d15', '#5af5da', '#a8bac8', '#23434a'

def start(w,h):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" rx="8" fill="{BG}"/><g font-family="monospace">']
def text(x,y,s,size=12,color=MUTED,anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(str(s))}</text>'
def save(name,parts):
    OUT.mkdir(exist_ok=True)
    (OUT/name).write_text(''.join(parts)+ '</g></svg>',encoding='utf-8')
def render(data=None):
    u=data or {}; c=u.get('contributionsCollection',{}); cal=c.get('contributionCalendar',{})
    s=start(450,180); s.append(text(20,27,'GITHUB / STATISTICS',13,FG))
    for i,(label,value) in enumerate([('Contributions',cal.get('totalContributions','—')),('Commits',c.get('totalCommitContributions','—')),('Pull requests',c.get('totalPullRequestContributions','—')),('Public repos',u.get('repositories',{}).get('totalCount','—'))]):
        x=20+(i%2)*218; y=51+(i//2)*55
        s.extend([text(x,y,label,12),text(x,y+27,value,25,FG)])
    s.append(text(20,166,'PAST YEAR / GITHUB DATA' if data else 'AWAITING FIRST DATA SYNC',10));save('stats.svg',s)
    s=start(900,185);s.append(text(24,25,'CONTRIBUTION SIGNAL / LAST 16 WEEKS',13,FG))
    for y in (48,76,104,132):s.append(f'<path d="M24 {y}H876" stroke="{LINE}" stroke-dasharray="3 5"/>')
    weeks=cal.get('weeks',[])[-16:]; vals=[sum(d['contributionCount'] for d in w['contributionDays']) for w in weeks]
    if vals:
        peak=max(1,*vals); pts=[(35+i*830/max(1,len(vals)-1),132-v*84/peak) for i,v in enumerate(vals)]
        path=' '.join(f'{x:.1f},{y:.1f}' for x,y in pts)
        s.append(f'<polygon points="{pts[0][0]},132 {path} {pts[-1][0]},132" fill="{FG}" opacity=".09"/><polyline points="{path}" fill="none" stroke="{FG}" stroke-width="2"/>')
        for (x,y),v in zip(pts,vals):s.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{FG}"/>')
        s.append(text(24,154,weeks[0]['contributionDays'][0]['date'],10));s.append(text(876,154,weeks[-1]['contributionDays'][-1]['date'],10,anchor='end'))
        s.append(text(450,174,'WEEKLY CONTRIBUTIONS / PEAK '+str(max(vals)),10,anchor='middle'))
    else:s.append(text(450,95,'Awaiting first GitHub data sync',14,FG,'middle'))
    save('activity.svg',s)

def fetch():
    query="""query($login:String!){user(login:$login){repositories(ownerAffiliations:[OWNER],privacy:PUBLIC){totalCount} contributionsCollection{totalCommitContributions totalPullRequestContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':query,'variables':{'login':'Garv-00'}}).encode(),headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json','User-Agent':'nexus-profile'})
    with urllib.request.urlopen(req,timeout=30) as response: result=json.load(response)
    if result.get('errors'):raise RuntimeError(result['errors'])
    return result['data']['user']

if __name__=='__main__':
    data = fetch()
    if not data or not data.get('contributionsCollection', {}).get('contributionCalendar', {}).get('weeks'):
        raise RuntimeError('No contribution calendar returned; preserving existing SVGs')
    render(data)
