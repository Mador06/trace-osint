from flask import Flask, request, Response, render_template_string, jsonify
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests, re, json, time, os, secrets, socket, hashlib
from urllib.parse import urlparse

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(16))

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# -------- SITES WORDLIST (sherlock-style) ---------
# Each entry: name -> {"url": profile url with {} for username, "err": optional response text that means NOT found, "code": optional http status that means found}
SITES = {
    "GitHub": {"url": "https://github.com/{}", "code": 200},
    "GitLab": {"url": "https://gitlab.com/{}", "code": 200},
    "Reddit": {"url": "https://www.reddit.com/user/{}/about.json", "code": 200},
    "Twitter/X": {"url": "https://x.com/{}", "code": 200},
    "Instagram": {"url": "https://www.instagram.com/{}/", "code": 200},
    "TikTok": {"url": "https://www.tiktok.com/@{}", "code": 200},
    "YouTube": {"url": "https://www.youtube.com/@{}", "code": 200},
    "Twitch": {"url": "https://www.twitch.tv/{}", "code": 200},
    "Steam": {"url": "https://steamcommunity.com/id/{}", "err": "The specified profile could not be found"},
    "Roblox": {"url": "https://www.roblox.com/user.aspx?username={}", "code": 200},
    "Spotify": {"url": "https://open.spotify.com/user/{}", "code": 200},
    "SoundCloud": {"url": "https://soundcloud.com/{}", "code": 200},
    "Vimeo": {"url": "https://vimeo.com/{}", "code": 200},
    "Medium": {"url": "https://medium.com/@{}", "code": 200},
    "Dev.to": {"url": "https://dev.to/{}", "code": 200},
    "HackerNews": {"url": "https://news.ycombinator.com/user?id={}", "err": "No such user."},
    "Pastebin": {"url": "https://pastebin.com/u/{}", "code": 200},
    "Keybase": {"url": "https://keybase.io/{}", "code": 200},
    "AboutMe": {"url": "https://about.me/{}", "code": 200},
    "Gravatar": {"url": "https://en.gravatar.com/{}", "code": 200},
    "Behance": {"url": "https://www.behance.net/{}", "code": 200},
    "Dribbble": {"url": "https://dribbble.com/{}", "code": 200},
    "Tumblr": {"url": "https://{}.tumblr.com", "code": 200},
    "Flickr": {"url": "https://www.flickr.com/people/{}", "code": 200},
    "Imgur": {"url": "https://imgur.com/user/{}", "code": 200},
    "DeviantArt": {"url": "https://www.deviantart.com/{}", "code": 200},
    "Patreon": {"url": "https://www.patreon.com/{}", "code": 200},
    "Kick": {"url": "https://kick.com/{}", "code": 200},
    "Threads": {"url": "https://www.threads.net/@{}", "code": 200},
    "BuyMeACoffee": {"url": "https://www.buymeacoffee.com/{}", "code": 200},
    "Ko-fi": {"url": "https://ko-fi.com/{}", "code": 200},
    "Linktree": {"url": "https://linktr.ee/{}", "code": 200},
    "Snapchat": {"url": "https://www.snapchat.com/add/{}", "code": 200},
    "Facebook": {"url": "https://www.facebook.com/{}", "code": 200},
    "Pinterest": {"url": "https://www.pinterest.com/{}", "code": 200},
    "VK": {"url": "https://vk.com/{}", "code": 200},
    "LastFM": {"url": "https://www.last.fm/user/{}", "code": 200},
    "AniList": {"url": "https://anilist.co/user/{}", "code": 200},
    "MyAnimeList": {"url": "https://myanimelist.net/profile/{}", "code": 200},
    "Chess.com": {"url": "https://www.chess.com/member/{}", "code": 200},
    "Lichess": {"url": "https://lichess.org/@/{}", "code": 200},
    "Codeforces": {"url": "https://codeforces.com/profile/{}", "code": 200},
    "LeetCode": {"url": "https://leetcode.com/{}", "code": 200},
    "HackTheBox": {"url": "https://app.hackthebox.com/users/{}", "code": 200},
    "TryHackMe": {"url": "https://tryhackme.com/p/{}", "code": 200},
    "Replit": {"url": "https://replit.com/@{}", "code": 200},
    "CodePen": {"url": "https://codepen.io/{}", "code": 200},
    "Bitbucket": {"url": "https://bitbucket.org/{}", "code": 200},
    "HuggingFace": {"url": "https://huggingface.co/{}", "code": 200},
    "Kaggle": {"url": "https://www.kaggle.com/{}", "code": 200},
    "StackOverflow": {"url": "https://stackoverflow.com/users/{}", "code": 200},
    "WordPress": {"url": "https://{}.wordpress.com/", "code": 200},
    "Blogger": {"url": "https://{}.blogspot.com/", "code": 200},
    "Mastodon": {"url": "https://mastodon.social/@{}", "code": 200},
    "Bluesky": {"url": "https://bsky.app/profile/{}.bsky.social", "code": 200},
    "Discord-invite": {"url": "https://discord.com/users/{}", "code": 200},
    "Fiverr": {"url": "https://www.fiverr.com/{}", "code": 200},
    "Upwork": {"url": "https://www.upwork.com/freelancers/~{}", "code": 200},
    "ProductHunt": {"url": "https://www.producthunt.com/@{}", "code": 200},
    "IndieHackers": {"url": "https://www.indiehackers.com/{}", "code": 200},
    "AngelList/Wellfound": {"url": "https://wellfound.com/u/{}", "code": 200},
    "Quora": {"url": "https://www.quora.com/profile/{}", "code": 200},
    "Giphy": {"url": "https://giphy.com/{}", "code": 200},
    "Goodreads": {"url": "https://www.goodreads.com/{}", "code": 200},
    "Letterboxd": {"url": "https://letterboxd.com/{}", "code": 200},
    "Trakt": {"url": "https://trakt.tv/users/{}", "code": 200},
    "Duolingo": {"url": "https://www.duolingo.com/profile/{}", "code": 200},
    "FortniteTracker": {"url": "https://fortnitetracker.com/profile/all/{}", "code": 200},
    "OsuTracker": {"url": "https://osu.ppy.sh/users/{}", "code": 200},
    "Mixcloud": {"url": "https://www.mixcloud.com/{}/", "code": 200},
    "Bandcamp": {"url": "https://{}.bandcamp.com/", "code": 200},
    "Wattpad": {"url": "https://www.wattpad.com/user/{}", "code": 200},
    "AO3": {"url": "https://archiveofourown.org/users/{}", "code": 200},
    "FanFiction": {"url": "https://www.fanfiction.net/u/{}", "code": 200},
    "Giters": {"url": "https://giters.com/{}", "code": 200},
    "ProductForums": {"url": "https://ycombinator.com/user?id={}", "err": "No such user."},
    "9GAG": {"url": "https://9gag.com/u/{}", "code": 200},
    "4chan-archive": {"url": "https://archived.moe/_/search/username/{}/", "code": 200},
    "VSCO": {"url": "https://vsco.co/{}", "code": 200},
    "Giphy-profile": {"url": "https://giphy.com/channel/{}", "code": 200},
    "Flipboard": {"url": "https://flipboard.com/@{}", "code": 200},
    "MyMiniFactory": {"url": "https://www.myminifactory.com/users/{}", "code": 200},
    "Thingiverse": {"url": "https://www.thingiverse.com/{}", "code": 200},
    "PCPartPicker": {"url": "https://pcpartpicker.com/user/{}", "code": 200},
    "F-Droid": {"url": "https://f-droid.org/en/packages/{}", "code": 200},
}

HTTP_TIMEOUT = 8

def check_site(username, name, meta):
    url = meta["url"].format(username)
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT, allow_redirects=True)
        status = r.status_code
        body = r.text if len(r.text) < 300_000 else r.text[:300_000]
    except Exception as e:
        return {"site": name, "url": url, "found": False, "error": str(e)[:80]}
    found = False
    if "err" in meta:
        found = (meta["err"] not in body) and status == 200
    elif "code" in meta:
        found = status == meta["code"]
    return {"site": name, "url": url, "found": found, "status": status}

def check_email_breach_proxynova(email):
    """Search ProxyNova's COMB breach database. Strict filter on exact email match."""
    email_lower = email.strip().lower()
    try:
        r = requests.get(
            "https://api.proxynova.com/comb",
            params={"query": email_lower, "start": 0, "limit": 200},
            headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT,
        )
        if r.status_code == 200:
            data = r.json()
            raw = data.get("lines", [])
            matched = []
            for line in raw:
                parts = line.split(":", 1)
                if len(parts) != 2:
                    continue
                left = parts[0].strip().lower()
                right = parts[1].strip()
                if left == email_lower and right and right != email_lower:
                    matched.append(f"{left}:{right}")
            return {"source": "ProxyNova COMB",
                    "total_raw": data.get("count", 0),
                    "count": len(matched),
                    "lines": matched[:40]}
    except Exception as e:
        return {"source": "ProxyNova COMB", "error": str(e)[:80]}
    return {"source": "ProxyNova COMB", "count": 0, "lines": []}

def check_email_xposedornot(email):
    """XposedOrNot public API: lists breaches where email appeared, no key required."""
    try:
        r = requests.get(f"https://api.xposedornot.com/v1/check-email/{email}",
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            data = r.json()
            breaches = data.get("breaches", [])
            flat = []
            for b in breaches:
                if isinstance(b, list):
                    flat.extend(b)
                else:
                    flat.append(str(b))
            return {"source": "XposedOrNot", "found": bool(flat), "breaches": flat}
        if r.status_code == 404:
            return {"source": "XposedOrNot", "found": False, "breaches": []}
    except Exception as e:
        return {"source": "XposedOrNot", "error": str(e)[:80]}
    return {"source": "XposedOrNot", "found": False, "breaches": []}

def check_email_breach_analytics(email):
    """XposedOrNot detailed analytics: year-by-year breach count + severity."""
    try:
        r = requests.get("https://api.xposedornot.com/v1/breach-analytics",
                         params={"email": email},
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None

def check_email_gravatar(email):
    h = hashlib.sha256(email.strip().lower().encode()).hexdigest()
    try:
        r = requests.get(f"https://api.gravatar.com/v3/profiles/{h}",
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            d = r.json()
            return {"source": "Gravatar", "found": True, "data": {
                "name": d.get("display_name"), "url": d.get("profile_url"),
                "location": d.get("location"), "bio": d.get("description"),
                "avatar": d.get("avatar_url"),
            }}
    except Exception as e:
        return {"source": "Gravatar", "found": False, "error": str(e)[:80]}
    return {"source": "Gravatar", "found": False}

def check_email_sites(email):
    """Lightweight holehe-style check: ping a few password-reset flows that leak account existence."""
    checks = []
    # Basic: domain MX record
    try:
        import dns.resolver  # optional
        parts = email.split("@", 1)
        if len(parts) == 2:
            mx = dns.resolver.resolve(parts[1], "MX")
            checks.append({"service": "DNS MX", "valid": True, "value": str(mx[0].exchange)})
    except Exception:
        pass
    # Guess shape only (we don't attack real services)
    return checks

def ip_lookup(ip):
    out = {"query": ip}
    try:
        r = requests.get(f"http://ip-api.com/json/{ip}?fields=66842623",
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            out["ipapi"] = r.json()
    except Exception as e:
        out["ipapi_error"] = str(e)[:80]
    try:
        r = requests.get(f"https://ipwho.is/{ip}",
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            out["ipwhois"] = r.json()
    except Exception as e:
        out["ipwhois_error"] = str(e)[:80]
    return out

def domain_lookup(domain):
    out = {"domain": domain}
    try:
        ip = socket.gethostbyname(domain)
        out["ip"] = ip
    except Exception as e:
        out["ip_error"] = str(e)[:80]
    try:
        r = requests.get(f"https://rdap.org/domain/{domain}",
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            d = r.json()
            out["rdap"] = {
                "handle": d.get("handle"),
                "status": d.get("status"),
                "events": [{"action": e.get("eventAction"), "date": e.get("eventDate")}
                           for e in d.get("events", [])][:5],
                "nameservers": [ns.get("ldhName") for ns in d.get("nameservers", [])][:6],
            }
    except Exception as e:
        out["rdap_error"] = str(e)[:80]
    try:
        r = requests.get(f"https://crt.sh/?q={domain}&output=json",
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            certs = r.json()
            names = sorted({c.get("name_value", "") for c in certs})[:40]
            out["subdomains_from_ct"] = names
    except Exception as e:
        out["crt_error"] = str(e)[:80]
    return out

def classify(q):
    q = q.strip()
    if "@" in q and "." in q.split("@")[-1]:
        return "email"
    if re.fullmatch(r"(\d{1,3}\.){3}\d{1,3}", q):
        return "ip"
    if re.fullmatch(r"[0-9a-fA-F:]+", q) and ":" in q:
        return "ip"
    if re.fullmatch(r"(?i)[a-z0-9-]+(\.[a-z0-9-]+)+", q) and " " not in q:
        return "domain"
    if re.fullmatch(r"\+?\d[\d\s\-()]{6,}", q):
        return "phone"
    return "username"

# -------- ROUTES --------
INDEX = """<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<title>trace</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
 :root{--bg:#07070c;--fg:#e9e9f0;--ac:#7a5cff;--ac2:#ff2d95;--mu:#6b6b85;--bd:#1a1a28;--card:#10101a}
 *{box-sizing:border-box}
 body{margin:0;background:radial-gradient(1200px 600px at 10% -10%,#1a0f2e 0%,transparent 60%),
      radial-gradient(900px 500px at 90% 10%,#2e0f24 0%,transparent 60%),var(--bg);
      color:var(--fg);font:14px/1.5 ui-sans-serif,system-ui,Inter,sans-serif;min-height:100vh}
 header{padding:3rem 1.5rem 1rem;max-width:960px;margin:0 auto}
 h1{font-size:2.6rem;margin:0;letter-spacing:-.03em;
    background:linear-gradient(90deg,#7a5cff,#ff2d95,#ff8a3d);
    -webkit-background-clip:text;color:transparent;font-weight:900}
 p.sub{color:var(--mu);margin:.3rem 0 2rem;font-size:.95rem}
 form{display:flex;gap:.5rem;max-width:960px;margin:0 auto;padding:0 1.5rem}
 input{flex:1;padding:1rem 1.2rem;border-radius:14px;border:1px solid var(--bd);
       background:#0e0e18;color:var(--fg);font-size:1rem;outline:none;font-family:ui-monospace,monospace}
 input:focus{border-color:var(--ac);box-shadow:0 0 0 3px rgba(122,92,255,.25)}
 button{padding:1rem 1.6rem;border:0;border-radius:14px;
        background:linear-gradient(135deg,var(--ac),var(--ac2));color:#fff;
        font-weight:800;cursor:pointer;font-size:1rem}
 .kind{max-width:960px;margin:1rem auto 0;padding:0 1.5rem;color:var(--mu);font-size:.85rem}
 .kind b{color:var(--ac2);font-family:ui-monospace,monospace}
 main{max-width:960px;margin:2rem auto;padding:0 1.5rem;display:grid;gap:1rem}
 .card{background:var(--card);border:1px solid var(--bd);border-radius:16px;padding:1.2rem 1.4rem}
 .card h3{margin:0 0 .8rem;font-size:1rem;color:var(--ac);text-transform:uppercase;letter-spacing:.08em}
 .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:.5rem}
 .hit{display:flex;justify-content:space-between;gap:.5rem;padding:.5rem .8rem;border-radius:8px;
      background:#15151f;border:1px solid var(--bd)}
 .hit a{color:#7fffd4;text-decoration:none;font-family:ui-monospace,monospace;font-size:.85rem;
        overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:200px}
 .hit.found{border-color:rgba(122,92,255,.5);background:linear-gradient(135deg,#1b1530,#1a1428)}
 .hit .site{font-weight:700}
 .hit .state{font-family:ui-monospace,monospace;font-size:.75rem;color:var(--mu)}
 .hit.found .state{color:#7fffd4}
 pre{background:#0a0a14;border:1px solid var(--bd);border-radius:10px;padding:1rem;
     overflow:auto;font-size:.8rem;max-height:420px;color:#c9c9d6}
 .row{display:flex;gap:.6rem;flex-wrap:wrap;margin-bottom:.4rem}
 .chip{padding:.25rem .6rem;border-radius:999px;background:#1a1a28;border:1px solid var(--bd);
       font-family:ui-monospace,monospace;font-size:.75rem;color:var(--mu)}
 .chip b{color:var(--fg)}
 .spin{display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--ac);
       animation:p 1s infinite}
 @keyframes p{0%,100%{opacity:.3}50%{opacity:1}}
 footer{color:var(--mu);font-size:.8rem;text-align:center;padding:3rem 1rem}
 .examples{display:flex;gap:.4rem;flex-wrap:wrap;max-width:960px;margin:.8rem auto 0;padding:0 1.5rem}
 .examples a{color:var(--mu);font-size:.8rem;padding:.3rem .7rem;border:1px solid var(--bd);
             border-radius:999px;text-decoration:none;background:#10101a;font-family:ui-monospace,monospace}
 .examples a:hover{color:var(--fg);border-color:var(--ac)}
</style></head><body>
<header>
 <h1>trace</h1>
 <p class="sub">OSINT scope. username, email, IP, domain. une case, un clic, tout cracher.</p>
</header>
<form onsubmit="return go(event)">
 <input id="q" autofocus placeholder="username / email / ip / domaine" autocomplete="off" spellcheck="false">
 <button>trace</button>
</form>
<div class="examples">
 <a href="#" onclick="return ex('torvalds')">torvalds</a>
 <a href="#" onclick="return ex('john.doe@gmail.com')">john.doe@gmail.com</a>
 <a href="#" onclick="return ex('1.1.1.1')">1.1.1.1</a>
 <a href="#" onclick="return ex('google.com')">google.com</a>
</div>
<div class="kind" id="kind"></div>
<main id="out"></main>
<footer>trace — pur OSINT passif. sources publiques. aucun login.</footer>
<script>
function ex(v){document.getElementById('q').value=v; go(new Event('e')); return false}
function esc(s){return (''+s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function card(title, body){const d=document.createElement('div');d.className='card';
  d.innerHTML='<h3>'+esc(title)+'</h3>'+body; return d}
async function go(e){e.preventDefault();
  const q=document.getElementById('q').value.trim(); if(!q) return false;
  const out=document.getElementById('out'); out.innerHTML='';
  const k=document.getElementById('kind'); k.innerHTML='<span class="spin"></span> analyse de <b>'+esc(q)+'</b>...';
  const res=await fetch('/api/classify?q='+encodeURIComponent(q)).then(r=>r.json());
  k.innerHTML='classifie: <b>'+esc(res.kind)+'</b> &middot; <b>'+esc(q)+'</b>';
  if(res.kind==='username'){ runUsername(q, out); }
  else if(res.kind==='email'){ runEmail(q, out); }
  else if(res.kind==='ip'){ runIp(q, out); }
  else if(res.kind==='domain'){ runDomain(q, out); }
  else { runUsername(q, out); }
  return false;
}
function runUsername(q, out){
  const c=card('username hunt',
    '<p style="color:var(--mu);margin:.2rem 0 .8rem">sondage de '+SITES_COUNT+' plateformes...</p>'+
    '<div class="grid" id="grid"></div>'+
    '<p id="meta" style="color:var(--mu);margin-top:.8rem;font-size:.8rem">0 trouves</p>');
  out.appendChild(c);
  const grid=c.querySelector('#grid'); const meta=c.querySelector('#meta');
  let found=0, total=0;
  const es=new EventSource('/api/username?q='+encodeURIComponent(q));
  es.addEventListener('hit',ev=>{
    const d=JSON.parse(ev.data); total++;
    if(d.found){
      found++;
      const h=document.createElement('div'); h.className='hit found';
      h.innerHTML='<div><div class="site">'+esc(d.site)+'</div><a href="'+esc(d.url)+'" target="_blank">'+esc(d.url)+'</a></div><div class="state">OK</div>';
      grid.appendChild(h);
    }
    meta.textContent=found+' trouves / '+total+' sondes';
  });
  es.addEventListener('done',ev=>{es.close(); meta.textContent='fini : '+found+' trouves / '+total+' sondes';});
}
async function runEmail(q, out){
  out.appendChild(card('email scope','<p style="color:var(--mu)">gravatar + XposedOrNot + ProxyNova COMB + DNS...</p>'));
  const r=await fetch('/api/email?q='+encodeURIComponent(q)).then(r=>r.json());
  const g=r.gravatar;
  let gh='<div class="row">';
  if(g && g.found){
    gh+='<div style="display:flex;gap:1rem;align-items:center"><img src="'+esc(g.data.avatar||'')+'" style="width:72px;height:72px;border-radius:50%;border:1px solid var(--bd)"><div>';
    gh+='<div style="font-weight:800">'+esc(g.data.name||'')+'</div>';
    gh+='<div style="color:var(--mu);font-size:.85rem">'+esc(g.data.location||'')+'</div>';
    gh+='<div style="color:var(--mu);font-size:.85rem">'+esc(g.data.bio||'')+'</div>';
    if(g.data.url) gh+='<a href="'+esc(g.data.url)+'" target="_blank" style="color:#7fffd4;font-size:.85rem">'+esc(g.data.url)+'</a>';
    gh+='</div></div>';
  } else { gh+='<span class="chip">gravatar <b>vide</b></span>'; }
  gh+='</div>';
  out.appendChild(card('gravatar', gh));

  // Breaches via XposedOrNot (lists where email was pwned)
  const x=r.xposed||{};
  let xh='<div class="row"><span class="chip">source <b>XposedOrNot</b></span>';
  if(x.breaches && x.breaches.length){
    xh+='<span class="chip">leaks <b>'+x.breaches.length+'</b></span></div>';
    xh+='<div class="row" style="margin-top:.6rem">';
    for(const b of x.breaches){
      xh+='<span class="chip" style="color:#ff2d95;border-color:#ff2d95;background:#1b1020"><b>'+esc(b)+'</b></span>';
    }
    xh+='</div>';
    const a=r.analytics||{};
    if(a && a.BreachMetrics){
      const risk = a.BreachMetrics.risk;
      if(risk && risk[0]){
        xh+='<div class="row" style="margin-top:.6rem"><span class="chip">score risque <b>'+esc(risk[0].risk_score||'?')+'</b></span><span class="chip">niveau <b>'+esc(risk[0].risk_label||'?')+'</b></span></div>';
      }
    }
  } else {
    xh+='</div><p style="color:var(--mu)">pas trouve dans les breaches indexees XposedOrNot.</p>';
  }
  out.appendChild(card('breaches (dans quelles fuites)', xh));

  // Credentials via ProxyNova COMB (filtered strict on this exact email)
  const b=r.breach||{};
  let bh='<div class="row"><span class="chip">source <b>ProxyNova COMB</b></span>';
  bh+='<span class="chip">matchs exacts <b>'+(b.count||0)+'</b></span>';
  if(b.total_raw) bh+='<span class="chip">total domaine <b>'+b.total_raw+'</b></span>';
  bh+='</div>';
  if(b.lines && b.lines.length){
    bh+='<p style="color:#ff8a3d;font-size:.85rem;margin:.6rem 0 .2rem">format: <code>email:password_leake</code> &middot; change ces mots de passe partout.</p>';
    bh+='<pre>'+esc(b.lines.join('\\n'))+'</pre>';
  } else {
    bh+='<p style="color:var(--mu)">aucun credential en clair trouve pour cet email exact. Ca ne veut pas dire pas leak - juste pas dans la COMB.</p>';
  }
  out.appendChild(card('credentials leakes (passwords)', bh));
}
async function runIp(q, out){
  out.appendChild(card('ip scope','<p style="color:var(--mu)">geoloc, ISP, flags proxy/VPN...</p>'));
  const r=await fetch('/api/ip?q='+encodeURIComponent(q)).then(r=>r.json());
  const a=r.ipapi||{}, b=r.ipwhois||{};
  let h='<div class="row">';
  const row=(k,v)=>v?'<span class="chip">'+esc(k)+' <b>'+esc(v)+'</b></span>':'';
  h+=row('pays', a.country || b.country);
  h+=row('ville', a.city || b.city);
  h+=row('region', a.regionName || (b.region));
  h+=row('isp', a.isp || (b.connection && b.connection.isp));
  h+=row('as', a.as);
  h+=row('zip', a.zip || b.postal);
  h+=row('lat,lon', (a.lat&&a.lon)?(a.lat+','+a.lon):(b.latitude&&b.longitude?(b.latitude+','+b.longitude):''));
  h+=row('timezone', a.timezone || (b.timezone && b.timezone.id));
  h+=row('mobile', a.mobile===true?'oui':'');
  h+=row('proxy', a.proxy===true?'OUI':'');
  h+=row('hosting', a.hosting===true?'OUI':'');
  h+='</div><pre>'+esc(JSON.stringify(r,null,2))+'</pre>';
  out.appendChild(card('ip '+esc(q), h));
}
async function runDomain(q, out){
  out.appendChild(card('domain scope','<p style="color:var(--mu)">DNS, RDAP whois, certificats CT...</p>'));
  const r=await fetch('/api/domain?q='+encodeURIComponent(q)).then(r=>r.json());
  let h='<div class="row">';
  h+='<span class="chip">ip <b>'+esc(r.ip||'?')+'</b></span>';
  if(r.rdap){
    h+='<span class="chip">handle <b>'+esc(r.rdap.handle||'?')+'</b></span>';
    if(r.rdap.events) for(const e of r.rdap.events) h+='<span class="chip">'+esc(e.action)+' <b>'+esc((e.date||'').slice(0,10))+'</b></span>';
  }
  h+='</div>';
  if(r.rdap && r.rdap.nameservers) h+='<div class="row">'+r.rdap.nameservers.map(ns=>'<span class="chip">ns <b>'+esc(ns)+'</b></span>').join('')+'</div>';
  if(r.subdomains_from_ct && r.subdomains_from_ct.length){
    h+='<h4 style="margin:1rem 0 .4rem;color:var(--mu);text-transform:uppercase;font-size:.75rem;letter-spacing:.1em">subdomains (certificate transparency)</h4>';
    h+='<pre>'+esc(r.subdomains_from_ct.join('\\n'))+'</pre>';
  }
  out.appendChild(card('domain '+esc(q), h));
}
const SITES_COUNT = __SITES_COUNT__;
</script>
</body></html>"""

@app.route("/")
def index():
    return render_template_string(INDEX.replace("__SITES_COUNT__", str(len(SITES))))

@app.route("/api/classify")
def api_classify():
    q = request.args.get("q", "")
    return jsonify({"kind": classify(q), "q": q})

@app.route("/api/username")
def api_username():
    q = request.args.get("q", "").strip()
    if not q:
        return "bad", 400
    def gen():
        with ThreadPoolExecutor(max_workers=24) as pool:
            futs = {pool.submit(check_site, q, name, meta): name for name, meta in SITES.items()}
            for f in as_completed(futs):
                try:
                    r = f.result()
                except Exception as e:
                    r = {"site": futs[f], "found": False, "error": str(e)[:80]}
                yield f"event: hit\ndata: {json.dumps(r)}\n\n"
        yield "event: done\ndata: {}\n\n"
    return Response(gen(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

@app.route("/api/email")
def api_email():
    q = request.args.get("q", "").strip()
    if not q or "@" not in q:
        return jsonify({"error": "bad email"}), 400
    with ThreadPoolExecutor(max_workers=4) as pool:
        f_g = pool.submit(check_email_gravatar, q)
        f_b = pool.submit(check_email_breach_proxynova, q)
        f_x = pool.submit(check_email_xposedornot, q)
        f_a = pool.submit(check_email_breach_analytics, q)
        return jsonify({
            "email": q,
            "gravatar": f_g.result(),
            "breach": f_b.result(),
            "xposed": f_x.result(),
            "analytics": f_a.result(),
        })

@app.route("/api/ip")
def api_ip():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"error": "bad ip"}), 400
    return jsonify(ip_lookup(q))

@app.route("/api/domain")
def api_domain():
    q = request.args.get("q", "").strip().lower()
    if not q:
        return jsonify({"error": "bad domain"}), 400
    return jsonify(domain_lookup(q))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
