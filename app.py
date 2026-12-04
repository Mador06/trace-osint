from flask import Flask, request, Response, render_template_string, jsonify
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests, re, json, time, os, secrets, socket, hashlib
from urllib.parse import urlparse

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(16))

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# -------- SITES WORDLIST (sherlock-style) ---------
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
    "Fiverr": {"url": "https://www.fiverr.com/{}", "code": 200},
    "ProductHunt": {"url": "https://www.producthunt.com/@{}", "code": 200},
    "IndieHackers": {"url": "https://www.indiehackers.com/{}", "code": 200},
    "Wellfound": {"url": "https://wellfound.com/u/{}", "code": 200},
    "Quora": {"url": "https://www.quora.com/profile/{}", "code": 200},
    "Giphy": {"url": "https://giphy.com/{}", "code": 200},
    "Goodreads": {"url": "https://www.goodreads.com/{}", "code": 200},
    "Letterboxd": {"url": "https://letterboxd.com/{}", "code": 200},
    "Trakt": {"url": "https://trakt.tv/users/{}", "code": 200},
    "Duolingo": {"url": "https://www.duolingo.com/profile/{}", "code": 200},
    "Mixcloud": {"url": "https://www.mixcloud.com/{}/", "code": 200},
    "Bandcamp": {"url": "https://{}.bandcamp.com/", "code": 200},
    "Wattpad": {"url": "https://www.wattpad.com/user/{}", "code": 200},
    "AO3": {"url": "https://archiveofourown.org/users/{}", "code": 200},
    "FanFiction": {"url": "https://www.fanfiction.net/u/{}", "code": 200},
    "9GAG": {"url": "https://9gag.com/u/{}", "code": 200},
    "VSCO": {"url": "https://vsco.co/{}", "code": 200},
    "Flipboard": {"url": "https://flipboard.com/@{}", "code": 200},
    "Thingiverse": {"url": "https://www.thingiverse.com/{}", "code": 200},
    "PCPartPicker": {"url": "https://pcpartpicker.com/user/{}", "code": 200},
    "Gumroad": {"url": "https://gumroad.com/{}", "code": 200},
    "Cash App": {"url": "https://cash.app/${}", "code": 200},
    "Venmo": {"url": "https://venmo.com/u/{}", "code": 200},
    "Telegram": {"url": "https://t.me/{}", "code": 200},
    "Signal (user.me)": {"url": "https://signal.me/#p/{}", "code": 200},
    "Lemmy": {"url": "https://lemmy.world/u/{}", "code": 200},
    "Minecraft (NameMC)": {"url": "https://namemc.com/profile/{}", "code": 200},
    "F-Droid dev": {"url": "https://f-droid.org/en/packages/{}", "code": 200},
}

HTTP_TIMEOUT = 10

# -------- USERNAME --------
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

def check_username_hudsonrock(username):
    try:
        r = requests.get(
            "https://cavalier.hudsonrock.com/api/json/v2/osint-tools/search-by-username",
            params={"username": username},
            headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            d = r.json()
            return {"source": "Hudson Rock (infostealers)",
                    "message": d.get("message"),
                    "stealers": d.get("stealers", [])}
    except Exception as e:
        return {"source": "Hudson Rock", "error": str(e)[:100]}
    return {"source": "Hudson Rock", "message": "no match"}

# -------- EMAIL --------
def check_email_gravatar(email):
    h = hashlib.sha256(email.strip().lower().encode()).hexdigest()
    try:
        r = requests.get(f"https://api.gravatar.com/v3/profiles/{h}",
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            d = r.json()
            return {"source": "Gravatar", "found": True, "data": {
                "name": d.get("display_name"),
                "url": d.get("profile_url"),
                "location": d.get("location"),
                "bio": d.get("description"),
                "avatar": d.get("avatar_url"),
                "accounts": [{"name": a.get("service_label"), "url": a.get("url")}
                             for a in d.get("verified_accounts", [])],
            }}
    except Exception as e:
        return {"source": "Gravatar", "found": False, "error": str(e)[:80]}
    return {"source": "Gravatar", "found": False}

def check_email_breach_proxynova(email):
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
    except Exception as e:
        return {"source": "XposedOrNot", "error": str(e)[:80]}
    return {"source": "XposedOrNot", "found": False, "breaches": []}

def check_email_breach_analytics(email):
    try:
        r = requests.get("https://api.xposedornot.com/v1/breach-analytics",
                         params={"email": email},
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None

def check_email_hudsonrock(email):
    """Hudson Rock infostealer DB — did this email appear in stealer logs?"""
    try:
        r = requests.get(
            "https://cavalier.hudsonrock.com/api/json/v2/osint-tools/search-by-email",
            params={"email": email},
            headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            d = r.json()
            return {
                "source": "Hudson Rock (infostealers)",
                "message": d.get("message"),
                "stealers": d.get("stealers", []),
                "total_corporate_services": d.get("total_corporate_services"),
                "total_user_services": d.get("total_user_services"),
            }
    except Exception as e:
        return {"source": "Hudson Rock", "error": str(e)[:100]}
    return {"source": "Hudson Rock", "message": "no match"}

def check_email_emailrep(email):
    try:
        r = requests.get(
            f"https://emailrep.io/{email}",
            headers={"User-Agent": "trace-osint/1.0",
                     "Accept": "application/json"}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            d = r.json()
            det = d.get("details", {}) or {}
            return {
                "source": "EmailRep",
                "reputation": d.get("reputation"),
                "suspicious": d.get("suspicious"),
                "references": d.get("references"),
                "details": {
                    "blacklisted": det.get("blacklisted"),
                    "malicious_activity": det.get("malicious_activity"),
                    "credentials_leaked": det.get("credentials_leaked"),
                    "data_breach": det.get("data_breach"),
                    "first_seen": det.get("first_seen"),
                    "last_seen": det.get("last_seen"),
                    "domain_exists": det.get("domain_exists"),
                    "domain_reputation": det.get("domain_reputation"),
                    "days_since_domain_creation": det.get("days_since_domain_creation"),
                    "spam": det.get("spam"),
                    "free_provider": det.get("free_provider"),
                    "disposable": det.get("disposable"),
                    "deliverable": det.get("deliverable"),
                    "accept_all": det.get("accept_all"),
                    "profiles": det.get("profiles", []),
                },
            }
    except Exception as e:
        return {"source": "EmailRep", "error": str(e)[:100]}
    return {"source": "EmailRep", "reputation": "unknown"}

# -------- PHONE --------
def check_phone(phone):
    out = {"query": phone}
    try:
        import phonenumbers
        from phonenumbers import geocoder, carrier, timezone as tz
        parsed = None
        for region in [None, "FR", "US", "GB", "DE", "BE", "CH", "CA", "ES"]:
            try:
                p = phonenumbers.parse(phone, region)
                if phonenumbers.is_valid_number(p):
                    parsed = p
                    break
            except Exception:
                continue
        if not parsed:
            parsed = phonenumbers.parse(phone, "FR")
        out["valid"] = phonenumbers.is_valid_number(parsed)
        out["possible"] = phonenumbers.is_possible_number(parsed)
        out["country_code"] = parsed.country_code
        out["national_number"] = str(parsed.national_number)
        out["region"] = geocoder.description_for_number(parsed, "en")
        out["carrier"] = carrier.name_for_number(parsed, "en")
        out["timezones"] = list(tz.time_zones_for_number(parsed))
        type_map = {0: "FIXED_LINE", 1: "MOBILE", 2: "FIXED_LINE_OR_MOBILE", 3: "TOLL_FREE",
                    4: "PREMIUM_RATE", 5: "SHARED_COST", 6: "VOIP", 7: "PERSONAL_NUMBER",
                    8: "PAGER", 9: "UAN", 10: "VOICEMAIL", 27: "UNKNOWN"}
        out["type"] = type_map.get(phonenumbers.number_type(parsed), "UNKNOWN")
        out["e164"] = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
        out["international"] = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
        out["national"] = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL)
    except Exception as e:
        out["error"] = str(e)[:150]
    return out

# -------- IP --------
def ip_reverse_dns(ip):
    try:
        host, _, _ = socket.gethostbyaddr(ip)
        return host
    except Exception:
        return None

def ip_ripestat(ip):
    out = {}
    try:
        r = requests.get(f"https://stat.ripe.net/data/whois/data.json",
                         params={"resource": ip},
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            d = r.json().get("data", {})
            records = d.get("records", [])
            summary = []
            for rec in records[:3]:
                for item in rec:
                    if item.get("key") in ("inetnum", "netname", "country", "org-name",
                                           "descr", "role", "mnt-by", "created", "last-modified"):
                        summary.append({"key": item.get("key"), "value": item.get("value")})
            out["whois_summary"] = summary[:30]
    except Exception as e:
        out["whois_error"] = str(e)[:80]
    try:
        r = requests.get("https://stat.ripe.net/data/abuse-contact-finder/data.json",
                         params={"resource": ip},
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            d = r.json().get("data", {})
            out["abuse_contacts"] = d.get("abuse_contacts", [])
    except Exception:
        pass
    return out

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
    out["reverse_dns"] = ip_reverse_dns(ip)
    out["ripestat"] = ip_ripestat(ip)
    return out

# -------- DOMAIN --------
def dns_records(domain):
    res = {}
    try:
        import dns.resolver
        for rtype in ["A", "AAAA", "MX", "NS", "TXT", "SOA", "CNAME"]:
            try:
                answers = dns.resolver.resolve(domain, rtype, lifetime=5)
                res[rtype] = [str(a) for a in answers][:10]
            except Exception:
                res[rtype] = []
        # DMARC
        try:
            answers = dns.resolver.resolve(f"_dmarc.{domain}", "TXT", lifetime=5)
            res["DMARC"] = [str(a) for a in answers]
        except Exception:
            res["DMARC"] = []
        # SPF is in TXT, extract
        spfs = [t for t in res.get("TXT", []) if "spf1" in t.lower()]
        res["SPF"] = spfs
    except Exception as e:
        res["error"] = str(e)[:100]
    return res

def http_fingerprint(domain):
    out = {}
    for scheme in ("https", "http"):
        try:
            r = requests.get(f"{scheme}://{domain}", headers={"User-Agent": UA},
                             timeout=HTTP_TIMEOUT, allow_redirects=True)
            out["final_url"] = r.url
            out["status"] = r.status_code
            interesting = ["Server", "X-Powered-By", "X-Frame-Options", "Content-Security-Policy",
                           "Strict-Transport-Security", "X-Content-Type-Options", "Set-Cookie",
                           "X-AspNet-Version", "X-Generator", "Via", "X-Cache", "CF-Ray"]
            out["headers"] = {h: r.headers.get(h) for h in interesting if r.headers.get(h)}
            # title extract
            title_match = re.search(r"<title[^>]*>([^<]{0,200})</title>", r.text[:30000], re.I)
            if title_match:
                out["title"] = title_match.group(1).strip()
            return out
        except Exception as e:
            out[f"{scheme}_error"] = str(e)[:80]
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
                           for e in d.get("events", [])][:8],
                "nameservers": [ns.get("ldhName") for ns in d.get("nameservers", [])][:8],
                "registrar": next((v.get("vcardArray", [["",[]]])[1] for v in d.get("entities", [])
                                   if "registrar" in (v.get("roles", []))), []),
            }
    except Exception as e:
        out["rdap_error"] = str(e)[:80]
    try:
        r = requests.get(f"https://crt.sh/?q={domain}&output=json",
                         headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            certs = r.json()
            names = sorted({c.get("name_value", "") for c in certs})[:50]
            out["subdomains_from_ct"] = names
    except Exception as e:
        out["crt_error"] = str(e)[:80]
    out["dns_records"] = dns_records(domain)
    out["http"] = http_fingerprint(domain)
    return out

# -------- PASSWORD CHECK (HIBP k-anonymity) --------
def hibp_pwned_password(sha1_prefix):
    try:
        r = requests.get(f"https://api.pwnedpasswords.com/range/{sha1_prefix.upper()}",
                         headers={"User-Agent": UA, "Add-Padding": "true"},
                         timeout=HTTP_TIMEOUT)
        if r.status_code == 200:
            lines = {}
            for line in r.text.splitlines():
                if ":" in line:
                    suffix, count = line.split(":", 1)
                    try:
                        lines[suffix.strip().upper()] = int(count.strip().split()[0])
                    except Exception:
                        pass
            return {"source": "HIBP Pwned Passwords", "hashes": lines}
    except Exception as e:
        return {"source": "HIBP", "error": str(e)[:100]}
    return {"source": "HIBP", "hashes": {}}

# -------- CLASSIFY --------
def classify(q):
    q = q.strip()
    if "@" in q and "." in q.split("@")[-1]:
        return "email"
    if re.fullmatch(r"(\d{1,3}\.){3}\d{1,3}", q):
        return "ip"
    if re.fullmatch(r"[0-9a-fA-F:]+", q) and ":" in q:
        return "ip"
    if re.fullmatch(r"\+?\d[\d\s\-().]{6,20}", q):
        return "phone"
    if re.fullmatch(r"(?i)[a-z0-9-]+(\.[a-z0-9-]+)+", q) and " " not in q:
        return "domain"
    return "username"

# -------- INDEX HTML --------
INDEX = """<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<title>trace</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
 :root{--bg:#07070c;--fg:#e9e9f0;--ac:#7a5cff;--ac2:#ff2d95;--ac3:#ff8a3d;--mu:#6b6b85;--bd:#1a1a28;--card:#10101a;--ok:#7fffd4;--warn:#ffb86b;--bad:#ff5b7f}
 *{box-sizing:border-box}
 body{margin:0;background:radial-gradient(1200px 600px at 10% -10%,#1a0f2e 0%,transparent 60%),
      radial-gradient(900px 500px at 90% 10%,#2e0f24 0%,transparent 60%),var(--bg);
      color:var(--fg);font:14px/1.5 ui-sans-serif,system-ui,Inter,sans-serif;min-height:100vh}
 header{padding:3rem 1.5rem 1rem;max-width:1100px;margin:0 auto}
 h1{font-size:2.6rem;margin:0;letter-spacing:-.03em;
    background:linear-gradient(90deg,#7a5cff,#ff2d95,#ff8a3d);
    -webkit-background-clip:text;color:transparent;font-weight:900}
 p.sub{color:var(--mu);margin:.3rem 0 2rem;font-size:.95rem}
 .tabs{display:flex;gap:.4rem;max-width:1100px;margin:0 auto;padding:0 1.5rem 1rem}
 .tab{padding:.55rem 1.1rem;border:1px solid var(--bd);background:#10101a;color:var(--mu);
      border-radius:999px;cursor:pointer;font-size:.85rem;font-family:ui-monospace,monospace}
 .tab.active{color:#fff;background:linear-gradient(135deg,var(--ac),var(--ac2));border-color:transparent}
 form{display:flex;gap:.5rem;max-width:1100px;margin:0 auto;padding:0 1.5rem}
 input{flex:1;padding:1rem 1.2rem;border-radius:14px;border:1px solid var(--bd);
       background:#0e0e18;color:var(--fg);font-size:1rem;outline:none;font-family:ui-monospace,monospace}
 input:focus{border-color:var(--ac);box-shadow:0 0 0 3px rgba(122,92,255,.25)}
 button{padding:1rem 1.6rem;border:0;border-radius:14px;
        background:linear-gradient(135deg,var(--ac),var(--ac2));color:#fff;
        font-weight:800;cursor:pointer;font-size:1rem}
 .kind{max-width:1100px;margin:1rem auto 0;padding:0 1.5rem;color:var(--mu);font-size:.85rem}
 .kind b{color:var(--ac2);font-family:ui-monospace,monospace}
 main{max-width:1100px;margin:2rem auto;padding:0 1.5rem;display:grid;gap:1rem}
 .card{background:var(--card);border:1px solid var(--bd);border-radius:16px;padding:1.2rem 1.4rem}
 .card h3{margin:0 0 .8rem;font-size:.85rem;color:var(--ac);text-transform:uppercase;letter-spacing:.1em;font-weight:900}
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
 .chip{padding:.3rem .7rem;border-radius:999px;background:#1a1a28;border:1px solid var(--bd);
       font-family:ui-monospace,monospace;font-size:.75rem;color:var(--mu)}
 .chip b{color:var(--fg)}
 .chip.bad{color:#ff5b7f;border-color:#ff5b7f;background:#1f0a14}
 .chip.bad b{color:#ff5b7f}
 .chip.ok{color:#7fffd4;border-color:#7fffd4;background:#0a1a1a}
 .chip.ok b{color:#7fffd4}
 .chip.warn{color:#ffb86b;border-color:#ffb86b;background:#1f1708}
 .chip.warn b{color:#ffb86b}
 .spin{display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--ac);
       animation:p 1s infinite;margin-right:.4rem}
 @keyframes p{0%,100%{opacity:.3}50%{opacity:1}}
 footer{color:var(--mu);font-size:.8rem;text-align:center;padding:3rem 1rem}
 .examples{display:flex;gap:.4rem;flex-wrap:wrap;max-width:1100px;margin:.8rem auto 0;padding:0 1.5rem}
 .examples a{color:var(--mu);font-size:.8rem;padding:.3rem .7rem;border:1px solid var(--bd);
             border-radius:999px;text-decoration:none;background:#10101a;font-family:ui-monospace,monospace}
 .examples a:hover{color:var(--fg);border-color:var(--ac)}
 .kv{display:grid;grid-template-columns:160px 1fr;gap:.4rem .8rem;font-family:ui-monospace,monospace;font-size:.85rem}
 .kv dt{color:var(--mu)}
 .kv dd{margin:0;color:var(--fg);word-break:break-word}
 .pwd-input{width:100%;padding:1rem;border-radius:14px;border:1px solid var(--bd);background:#0e0e18;color:var(--fg);font-size:1rem;font-family:ui-monospace,monospace;outline:none}
</style></head><body>
<header>
 <h1>trace</h1>
 <p class="sub">OSINT scope. username / email / phone / IP / domain / password. tout cracher.</p>
</header>
<div class="tabs">
 <div class="tab active" data-mode="auto" onclick="setMode('auto')">auto-detect</div>
 <div class="tab" data-mode="password" onclick="setMode('password')">password check</div>
</div>
<form id="mainForm" onsubmit="return go(event)">
 <input id="q" autofocus placeholder="username / email / +33... / ip / domaine" autocomplete="off" spellcheck="false">
 <button>trace</button>
</form>
<form id="pwdForm" style="display:none;max-width:1100px;margin:0 auto;padding:0 1.5rem" onsubmit="return goPwd(event)">
 <input id="pwd" type="password" class="pwd-input" placeholder="colle un password — il reste dans ton browser (SHA1 k-anonymity vers HIBP)" autocomplete="off">
 <div style="margin-top:.5rem"><button type="submit">check pwd</button></div>
</form>
<div class="examples" id="examples">
 <a href="#" onclick="return ex('torvalds')">torvalds</a>
 <a href="#" onclick="return ex('contact@google.com')">contact@google.com</a>
 <a href="#" onclick="return ex('+33612345678')">+33612345678</a>
 <a href="#" onclick="return ex('1.1.1.1')">1.1.1.1</a>
 <a href="#" onclick="return ex('cloudflare.com')">cloudflare.com</a>
</div>
<div class="kind" id="kind"></div>
<main id="out"></main>
<footer>trace — OSINT passif. sources publiques. aucun login.</footer>
<script>
let MODE='auto';
function setMode(m){MODE=m;
  document.querySelectorAll('.tab').forEach(t=>t.classList.toggle('active',t.dataset.mode===m));
  document.getElementById('mainForm').style.display=m==='auto'?'flex':'none';
  document.getElementById('pwdForm').style.display=m==='password'?'block':'none';
  document.getElementById('examples').style.display=m==='auto'?'flex':'none';
  document.getElementById('kind').innerHTML=''; document.getElementById('out').innerHTML='';
}
function ex(v){document.getElementById('q').value=v; go(new Event('e')); return false}
function esc(s){return (''+s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function card(title, body){const d=document.createElement('div');d.className='card';
  d.innerHTML='<h3>'+esc(title)+'</h3>'+body; return d}
function chip(k,v,cls){if(v===undefined||v===null||v==='')return '';
  return '<span class="chip '+(cls||'')+'">'+esc(k)+' <b>'+esc(v)+'</b></span>'}
function boolChip(k,v){if(v===true)return chip(k,'OUI','bad');if(v===false)return chip(k,'non','ok');return ''}
async function go(e){e.preventDefault();
  const q=document.getElementById('q').value.trim(); if(!q) return false;
  const out=document.getElementById('out'); out.innerHTML='';
  const k=document.getElementById('kind'); k.innerHTML='<span class="spin"></span>analyse de <b>'+esc(q)+'</b>...';
  const res=await fetch('/api/classify?q='+encodeURIComponent(q)).then(r=>r.json());
  k.innerHTML='classifie: <b>'+esc(res.kind)+'</b> &middot; <b>'+esc(q)+'</b>';
  if(res.kind==='username'){ runUsername(q, out); }
  else if(res.kind==='email'){ runEmail(q, out); }
  else if(res.kind==='phone'){ runPhone(q, out); }
  else if(res.kind==='ip'){ runIp(q, out); }
  else if(res.kind==='domain'){ runDomain(q, out); }
  else { runUsername(q, out); }
  return false;
}
function runUsername(q, out){
  const c=card('sondage plateformes',
    '<p style="color:var(--mu);margin:.2rem 0 .8rem">parcours de '+SITES_COUNT+' plateformes...</p>'+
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
  // Hudson Rock
  fetch('/api/hudsonrock-username?q='+encodeURIComponent(q)).then(r=>r.json()).then(d=>{
    let h='<div class="row">'+chip('source','Hudson Rock')+'</div>';
    if(d.stealers && d.stealers.length){
      h+='<p style="color:#ff5b7f;margin:.4rem 0">cet username est apparu dans '+d.stealers.length+' logs d\\'infostealers.</p>';
      h+='<pre>'+esc(JSON.stringify(d.stealers,null,2))+'</pre>';
    } else { h+='<p style="color:var(--mu)">'+esc(d.message||'rien')+'</p>'; }
    out.appendChild(card('logs infostealers (Hudson Rock)', h));
  });
}
async function runEmail(q, out){
  out.appendChild(card('email scope','<p style="color:var(--mu)">gravatar + XposedOrNot + ProxyNova + Hudson Rock + EmailRep...</p>'));
  const r=await fetch('/api/email?q='+encodeURIComponent(q)).then(r=>r.json());
  // Gravatar
  const g=r.gravatar;
  let gh='<div class="row">';
  if(g && g.found){
    gh+='<div style="display:flex;gap:1rem;align-items:center"><img src="'+esc(g.data.avatar||'')+'" style="width:72px;height:72px;border-radius:50%;border:1px solid var(--bd)"><div>';
    gh+='<div style="font-weight:800">'+esc(g.data.name||'')+'</div>';
    gh+='<div style="color:var(--mu);font-size:.85rem">'+esc(g.data.location||'')+'</div>';
    gh+='<div style="color:var(--mu);font-size:.85rem">'+esc(g.data.bio||'')+'</div>';
    if(g.data.url) gh+='<a href="'+esc(g.data.url)+'" target="_blank" style="color:#7fffd4;font-size:.85rem">'+esc(g.data.url)+'</a>';
    gh+='</div></div>';
    if(g.data.accounts && g.data.accounts.length){
      gh+='<div class="row" style="margin-top:.6rem">';
      for(const a of g.data.accounts){
        gh+='<a href="'+esc(a.url||'#')+'" target="_blank" class="chip ok"><b>'+esc(a.name||'')+'</b></a>';
      }
      gh+='</div>';
    }
  } else { gh+='<span class="chip">gravatar <b>vide</b></span>'; }
  gh+='</div>';
  out.appendChild(card('gravatar', gh));
  // EmailRep
  const er=r.emailrep||{};
  if(er.reputation && er.reputation!=='unknown'){
    let eh='<div class="row">';
    eh+=chip('reputation', er.reputation, er.reputation==='high'?'ok':er.reputation==='low'?'bad':'warn');
    eh+=boolChip('suspicious', er.suspicious);
    eh+=chip('references', er.references);
    const det=er.details||{};
    eh+=boolChip('credentials_leaked', det.credentials_leaked);
    eh+=boolChip('data_breach', det.data_breach);
    eh+=boolChip('malicious', det.malicious_activity);
    eh+=boolChip('blacklisted', det.blacklisted);
    eh+=boolChip('spam', det.spam);
    eh+=boolChip('disposable', det.disposable);
    eh+=boolChip('free_provider', det.free_provider);
    eh+=boolChip('deliverable', det.deliverable);
    eh+=chip('first_seen', det.first_seen);
    eh+=chip('last_seen', det.last_seen);
    eh+=chip('domain_age_days', det.days_since_domain_creation);
    eh+='</div>';
    if(det.profiles && det.profiles.length){
      eh+='<div class="row" style="margin-top:.6rem">';
      for(const p of det.profiles) eh+='<span class="chip ok"><b>'+esc(p)+'</b></span>';
      eh+='</div>';
    }
    out.appendChild(card('reputation & meta (EmailRep)', eh));
  }
  // Hudson Rock
  const hr=r.hudsonrock||{};
  let hrh='<div class="row">'+chip('source','Hudson Rock');
  if(hr.stealers && hr.stealers.length){
    hrh+=chip('machines infectees', hr.stealers.length, 'bad');
    hrh+=chip('services corpo', hr.total_corporate_services||0);
    hrh+=chip('services perso', hr.total_user_services||0);
    hrh+='</div><p style="color:#ff5b7f;margin:.6rem 0">cet email est apparu dans des logs d\\'infostealers. Les machines ont fuite leurs mots de passe chrome/firefox/edge.</p>';
    hrh+='<pre>'+esc(JSON.stringify(hr.stealers,null,2))+'</pre>';
  } else { hrh+='</div><p style="color:var(--mu)">'+esc(hr.message||'rien')+'</p>'; }
  out.appendChild(card('logs infostealers (Hudson Rock)', hrh));
  // XposedOrNot breaches
  const x=r.xposed||{};
  let xh='<div class="row">'+chip('source','XposedOrNot');
  if(x.breaches && x.breaches.length){
    xh+=chip('leaks', x.breaches.length, 'bad')+'</div>';
    xh+='<div class="row" style="margin-top:.6rem">';
    for(const b of x.breaches) xh+='<span class="chip bad"><b>'+esc(b)+'</b></span>';
    xh+='</div>';
    const a=r.analytics||{};
    if(a && a.BreachMetrics && a.BreachMetrics.risk && a.BreachMetrics.risk[0]){
      const risk = a.BreachMetrics.risk[0];
      xh+='<div class="row" style="margin-top:.6rem">'+chip('score risque', risk.risk_score)+chip('niveau', risk.risk_label)+'</div>';
    }
  } else { xh+='</div><p style="color:var(--mu)">pas dans XposedOrNot.</p>'; }
  out.appendChild(card('breaches (dans quelles fuites)', xh));
  // ProxyNova COMB
  const b=r.breach||{};
  let bh='<div class="row">'+chip('source','ProxyNova COMB')+chip('matchs exacts', b.count||0, (b.count||0)>0?'bad':'');
  if(b.total_raw) bh+=chip('total domaine', b.total_raw);
  bh+='</div>';
  if(b.lines && b.lines.length){
    bh+='<p style="color:#ff8a3d;font-size:.85rem;margin:.6rem 0 .2rem">format: <code>email:password</code> &middot; change ces mots de passe partout.</p>';
    bh+='<pre>'+esc(b.lines.join('\\n'))+'</pre>';
  } else bh+='<p style="color:var(--mu)">pas dans la COMB.</p>';
  out.appendChild(card('credentials leakes (passwords clairs)', bh));
}
async function runPhone(q, out){
  out.appendChild(card('phone scope','<p style="color:var(--mu)">parsing + operator + region + timezone...</p>'));
  const r=await fetch('/api/phone?q='+encodeURIComponent(q)).then(r=>r.json());
  let h='<dl class="kv">';
  const row=(k,v)=>v?'<dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd>':'';
  h+=row('valide', r.valid?'oui':(r.valid===false?'non':'?'));
  h+=row('possible', r.possible?'oui':(r.possible===false?'non':'?'));
  h+=row('E.164', r.e164);
  h+=row('international', r.international);
  h+=row('national', r.national);
  h+=row('indicatif', r.country_code?'+'+r.country_code:'');
  h+=row('region', r.region);
  h+=row('operateur', r.carrier);
  h+=row('type', r.type);
  h+=row('timezones', (r.timezones||[]).join(', '));
  if(r.error) h+=row('erreur', r.error);
  h+='</dl>';
  out.appendChild(card('parse telephone', h));
}
async function runIp(q, out){
  out.appendChild(card('ip scope','<p style="color:var(--mu)">geoloc + ISP + reverse DNS + RIPE whois + abuse...</p>'));
  const r=await fetch('/api/ip?q='+encodeURIComponent(q)).then(r=>r.json());
  const a=r.ipapi||{}, b=r.ipwhois||{};
  let h='<div class="row">';
  h+=chip('pays', a.country || b.country);
  h+=chip('ville', a.city || b.city);
  h+=chip('region', a.regionName || b.region);
  h+=chip('isp', a.isp || (b.connection && b.connection.isp));
  h+=chip('as', a.as || (b.connection && b.connection.asn));
  h+=chip('zip', a.zip || b.postal);
  h+=chip('lat,lon', (a.lat&&a.lon)?(a.lat+','+a.lon):(b.latitude&&b.longitude?(b.latitude+','+b.longitude):''));
  h+=chip('timezone', a.timezone || (b.timezone && b.timezone.id));
  h+=chip('reverse DNS', r.reverse_dns);
  if(a.mobile===true) h+=chip('mobile','oui','warn');
  if(a.proxy===true) h+=chip('proxy/VPN','OUI','bad');
  if(a.hosting===true) h+=chip('datacenter','OUI','warn');
  h+='</div>';
  if(r.ripestat){
    const rs=r.ripestat;
    if(rs.abuse_contacts && rs.abuse_contacts.length){
      h+='<div class="row" style="margin-top:.6rem">';
      for(const c of rs.abuse_contacts) h+=chip('abuse contact', c);
      h+='</div>';
    }
    if(rs.whois_summary && rs.whois_summary.length){
      h+='<h4 style="margin:1rem 0 .4rem;color:var(--mu);text-transform:uppercase;font-size:.7rem;letter-spacing:.15em">whois RIPE</h4>';
      h+='<dl class="kv">';
      for(const w of rs.whois_summary) h+='<dt>'+esc(w.key)+'</dt><dd>'+esc(w.value)+'</dd>';
      h+='</dl>';
    }
  }
  out.appendChild(card('ip '+esc(q), h));
}
async function runDomain(q, out){
  out.appendChild(card('domain scope','<p style="color:var(--mu)">DNS + RDAP whois + crt.sh + HTTP fingerprint...</p>'));
  const r=await fetch('/api/domain?q='+encodeURIComponent(q)).then(r=>r.json());
  let h='<div class="row">';
  h+=chip('ip', r.ip);
  if(r.rdap){
    h+=chip('handle', r.rdap.handle);
    if(r.rdap.events) for(const e of r.rdap.events) h+=chip(e.action, (e.date||'').slice(0,10));
  }
  h+='</div>';
  if(r.http){
    const http=r.http;
    h+='<div class="row" style="margin-top:.6rem">';
    h+=chip('status', http.status);
    h+=chip('title', (http.title||'').slice(0,60));
    h+='</div>';
    if(http.headers){
      h+='<h4 style="margin:1rem 0 .4rem;color:var(--mu);text-transform:uppercase;font-size:.7rem;letter-spacing:.15em">HTTP headers</h4><dl class="kv">';
      for(const k in http.headers) h+='<dt>'+esc(k)+'</dt><dd>'+esc(http.headers[k])+'</dd>';
      h+='</dl>';
    }
  }
  if(r.rdap && r.rdap.nameservers){
    h+='<div class="row" style="margin-top:.6rem">'+r.rdap.nameservers.map(ns=>chip('ns',ns)).join('')+'</div>';
  }
  if(r.dns_records){
    h+='<h4 style="margin:1rem 0 .4rem;color:var(--mu);text-transform:uppercase;font-size:.7rem;letter-spacing:.15em">DNS records</h4><dl class="kv">';
    for(const t of ['A','AAAA','MX','NS','TXT','DMARC','SPF','CNAME','SOA']){
      const vs=r.dns_records[t]||[]; if(vs.length) h+='<dt>'+t+'</dt><dd>'+esc(vs.join(' | ').slice(0,500))+'</dd>';
    }
    h+='</dl>';
  }
  if(r.subdomains_from_ct && r.subdomains_from_ct.length){
    h+='<h4 style="margin:1rem 0 .4rem;color:var(--mu);text-transform:uppercase;font-size:.7rem;letter-spacing:.15em">subdomains (certificate transparency)</h4>';
    h+='<pre>'+esc(r.subdomains_from_ct.join('\\n'))+'</pre>';
  }
  out.appendChild(card('domain '+esc(q), h));
}
// --- password check via HIBP k-anonymity (SHA1 prefix) ---
async function sha1Hex(str){
  const buf=new TextEncoder().encode(str);
  const hash=await crypto.subtle.digest('SHA-1', buf);
  return Array.from(new Uint8Array(hash)).map(b=>b.toString(16).padStart(2,'0')).join('').toUpperCase();
}
async function goPwd(e){
  e.preventDefault();
  const pwd=document.getElementById('pwd').value;
  if(!pwd) return false;
  const out=document.getElementById('out'); out.innerHTML='';
  const k=document.getElementById('kind');
  k.innerHTML='<span class="spin"></span>hashing + lookup HIBP...';
  const hash=await sha1Hex(pwd);
  const prefix=hash.slice(0,5), suffix=hash.slice(5);
  const r=await fetch('/api/password-prefix?p='+prefix).then(r=>r.json());
  const hashes=r.hashes||{};
  const hits=hashes[suffix]||0;
  k.innerHTML='checked via <b>HIBP Pwned Passwords</b> (ton password n\\'est jamais envoye en clair)';
  let h='<div class="row">';
  h+=chip('SHA1 prefix envoye', prefix);
  if(hits>0){
    h+=chip('vu dans fuites', hits.toLocaleString(), 'bad');
    h+='</div>';
    h+='<p style="color:#ff5b7f;margin:.8rem 0">Ce password a ete vu <b>'+hits.toLocaleString()+' fois</b> dans des leaks publics. Ne l\\'utilise JAMAIS nulle part.</p>';
  } else {
    h+=chip('vu dans fuites','0','ok');
    h+='</div>';
    h+='<p style="color:#7fffd4;margin:.8rem 0">Ce password specifique n\\'apparait dans AUCUNE fuite indexee par HIBP. Pas garanti qu\\'il soit sur, mais pas leak non plus.</p>';
  }
  out.appendChild(card('resultat HIBP Pwned Passwords', h));
  return false;
}
const SITES_COUNT = __SITES_COUNT__;
</script>
</body></html>"""

# -------- ROUTES --------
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

@app.route("/api/hudsonrock-username")
def api_hr_username():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"error": "bad"}), 400
    return jsonify(check_username_hudsonrock(q))

@app.route("/api/email")
def api_email():
    q = request.args.get("q", "").strip()
    if not q or "@" not in q:
        return jsonify({"error": "bad email"}), 400
    with ThreadPoolExecutor(max_workers=6) as pool:
        f_g = pool.submit(check_email_gravatar, q)
        f_b = pool.submit(check_email_breach_proxynova, q)
        f_x = pool.submit(check_email_xposedornot, q)
        f_a = pool.submit(check_email_breach_analytics, q)
        f_h = pool.submit(check_email_hudsonrock, q)
        f_e = pool.submit(check_email_emailrep, q)
        return jsonify({
            "email": q,
            "gravatar": f_g.result(),
            "breach": f_b.result(),
            "xposed": f_x.result(),
            "analytics": f_a.result(),
            "hudsonrock": f_h.result(),
            "emailrep": f_e.result(),
        })

@app.route("/api/phone")
def api_phone():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"error": "bad phone"}), 400
    return jsonify(check_phone(q))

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

@app.route("/api/password-prefix")
def api_pwd():
    p = request.args.get("p", "").strip()
    if not re.fullmatch(r"[0-9A-Fa-f]{5}", p):
        return jsonify({"error": "bad prefix (must be 5 hex chars)"}), 400
    return jsonify(hibp_pwned_password(p))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
