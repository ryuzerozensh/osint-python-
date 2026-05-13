#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║              OSINT EMAIL INVESTIGATOR  v1.0                     ║
║         Recherche de comptes liés à une adresse email           ║
╚══════════════════════════════════════════════════════════════════╝

AVERTISSEMENT LÉGAL:
  Cet outil est destiné à un usage éducatif et à la recherche en
  cybersécurité uniquement. Utilisez-le uniquement sur des comptes
  dont vous avez l'autorisation d'analyser. L'auteur décline toute
  responsabilité pour un usage malveillant.
"""

import re
import sys
import time
import json
import hashlib
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime

# ─── Couleurs ANSI ───────────────────────────────────────────────────────────

class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    BLUE    = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    BG_RED  = "\033[41m"
    BG_GRN  = "\033[42m"

# ─── Utilitaires d'affichage ─────────────────────────────────────────────────

def banner():
    print(f"""
{C.CYAN}{C.BOLD}
  ██████╗ ███████╗██╗███╗   ██╗████████╗
 ██╔═══██╗██╔════╝██║████╗  ██║╚══██╔══╝
 ██║   ██║███████╗██║██╔██╗ ██║   ██║
 ██║   ██║╚════██║██║██║╚██╗██║   ██║
 ╚██████╔╝███████║██║██║ ╚████║   ██║
  ╚═════╝ ╚══════╝╚═╝╚═╝  ╚═══╝   ╚═╝
{C.RESET}{C.MAGENTA}       Email Intelligence Tool  v1.0{C.RESET}
{C.DIM}  ─────────────────────────────────────────{C.RESET}
""")

def section(title, icon="◆"):
    print(f"\n{C.CYAN}{C.BOLD}{icon}  {title}{C.RESET}")
    print(f"  {C.DIM}{'─' * 50}{C.RESET}")

def found(platform, detail=""):
    tag = f"{C.BG_GRN}{C.WHITE} TROUVÉ {C.RESET}"
    print(f"  {tag} {C.GREEN}{C.BOLD}{platform}{C.RESET}  {C.DIM}{detail}{C.RESET}")

def not_found(platform, detail=""):
    tag = f"{C.RED}✗{C.RESET}"
    print(f"  {tag} {C.DIM}{platform}{C.RESET}  {C.DIM}{detail}{C.RESET}")

def info(msg):
    print(f"  {C.YELLOW}ℹ{C.RESET}  {msg}")

def warn(msg):
    print(f"  {C.RED}⚠{C.RESET}  {C.YELLOW}{msg}{C.RESET}")

def spinner_print(msg):
    chars = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
    for _ in range(6):
        for c in chars:
            sys.stdout.write(f"\r  {C.CYAN}{c}{C.RESET}  {msg}   ")
            sys.stdout.flush()
            time.sleep(0.05)
    sys.stdout.write("\r" + " " * 60 + "\r")
    sys.stdout.flush()

# ─── Validation email ────────────────────────────────────────────────────────

def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

# ─── Fonctions utilitaires réseau ────────────────────────────────────────────

def http_get(url, headers=None, timeout=8):
    """Effectue une requête GET et retourne (status_code, body)."""
    default_headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
    }
    if headers:
        default_headers.update(headers)

    req = urllib.request.Request(url, headers=default_headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="ignore")
            return resp.status, body
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return None, ""

# ─── Gravatar ────────────────────────────────────────────────────────────────

def check_gravatar(email):
    """Vérifie si un avatar Gravatar existe pour cet email."""
    md5_hash = hashlib.md5(email.strip().lower().encode()).hexdigest()
    url = f"https://www.gravatar.com/{md5_hash}.json"
    status, body = http_get(url)
    if status == 200:
        try:
            data = json.loads(body)
            entry = data.get("entry", [{}])[0]
            display = entry.get("displayName", "")
            profile_url = entry.get("profileUrl", "")
            avatar_url = f"https://www.gravatar.com/avatar/{md5_hash}?d=404"
            return True, {
                "display_name": display,
                "profile_url": profile_url,
                "avatar_url": avatar_url,
                "hash": md5_hash,
            }
        except Exception:
            return True, {"hash": md5_hash}
    return False, {}

# ─── Have I Been Pwned ───────────────────────────────────────────────────────

def check_hibp(email):
    """Vérifie les fuites de données via Have I Been Pwned (API publique)."""
    encoded = urllib.parse.quote(email)
    url = f"https://haveibeenpwned.com/api/v3/breachedaccount/{encoded}"
    headers = {
        "hibp-api-key": "VOTRE_CLE_API_HIBP",  # Clé gratuite sur haveibeenpwned.com
        "user-agent": "OSINT-Script-Educational",
    }
    status, body = http_get(url, headers=headers)
    if status == 200:
        try:
            breaches = json.loads(body)
            return True, breaches
        except Exception:
            return True, []
    elif status == 404:
        return False, []
    elif status == 401:
        return None, "API key requise"
    return None, f"Erreur HTTP {status}"

# ─── Hunter.io (vérification domaine) ───────────────────────────────────────

def check_hunter(email):
    """Vérifie la validité via Hunter.io (sans clé API, version limitée)."""
    domain = email.split("@")[1]
    url = f"https://api.hunter.io/v2/email-verifier?email={email}"
    status, body = http_get(url)
    # Sans clé API, Hunter renvoie 401 mais le domaine est quand même public
    return domain

# ─── Recherche username dérivés ──────────────────────────────────────────────

def derive_usernames(email):
    """Génère des usernames probables à partir de l'email."""
    local = email.split("@")[0]
    candidates = set()
    candidates.add(local)
    # Variantes communes
    candidates.add(local.replace(".", ""))
    candidates.add(local.replace(".", "_"))
    candidates.add(local.replace("_", "."))
    parts = re.split(r'[._\-]', local)
    if len(parts) >= 2:
        candidates.add(parts[0])
        candidates.add(parts[-1])
        candidates.add(parts[0] + parts[-1])
        candidates.add(parts[0][0] + parts[-1])  # initiale + nom
    return [u for u in candidates if len(u) >= 3]

# ─── Vérification de présence sur plateformes ────────────────────────────────

PLATFORMS = {
    "GitHub": {
        "url": "https://api.github.com/search/users?q={email}+in:email",
        "method": "github_api",
    },
    "Twitter/X": {
        "url": "https://twitter.com/{username}",
        "method": "status_check",
        "ok": 200,
    },
    "Instagram": {
        "url": "https://www.instagram.com/{username}/?__a=1",
        "method": "status_check",
        "ok": 200,
    },
    "Facebook": {
        "url": "https://www.facebook.com/{username}",
        "method": "status_check",
        "ok": 200,
    },
    "LinkedIn": {
        "url": "https://www.linkedin.com/in/{username}",
        "method": "status_check",
        "ok": 200,
    },
    "YouTube": {
        "url": "https://www.youtube.com/@{username}",
        "method": "status_check",
        "ok": 200,
    },
    "Reddit": {
        "url": "https://www.reddit.com/user/{username}/about.json",
        "method": "json_check",
        "key": "name",
    },
    "TikTok": {
        "url": "https://www.tiktok.com/@{username}",
        "method": "status_check",
        "ok": 200,
    },
    "Pinterest": {
        "url": "https://www.pinterest.com/{username}/",
        "method": "status_check",
        "ok": 200,
    },
    "Twitch": {
        "url": "https://www.twitch.tv/{username}",
        "method": "status_check",
        "ok": 200,
    },
    "Snapchat": {
        "url": "https://www.snapchat.com/add/{username}",
        "method": "status_check",
        "ok": 200,
    },
    "Spotify": {
        "url": "https://open.spotify.com/user/{username}",
        "method": "status_check",
        "ok": 200,
    },
    "SoundCloud": {
        "url": "https://soundcloud.com/{username}",
        "method": "status_check",
        "ok": 200,
    },
    "GitLab": {
        "url": "https://gitlab.com/{username}",
        "method": "status_check",
        "ok": 200,
    },
    "Steam": {
        "url": "https://steamcommunity.com/id/{username}",
        "method": "status_check",
        "ok": 200,
    },
    "Pastebin": {
        "url": "https://pastebin.com/u/{username}",
        "method": "status_check",
        "ok": 200,
    },
    "Medium": {
        "url": "https://medium.com/@{username}",
        "method": "status_check",
        "ok": 200,
    },
    "Dev.to": {
        "url": "https://dev.to/{username}",
        "method": "status_check",
        "ok": 200,
    },
    "Keybase": {
        "url": "https://keybase.io/_/api/1.0/user/lookup.json?username={username}",
        "method": "json_check",
        "key": "them",
    },
    "Telegram": {
        "url": "https://t.me/{username}",
        "method": "content_check",
        "positive": "tgme_page_title",
    },
}


def check_github_email(email):
    url = f"https://api.github.com/search/users?q={urllib.parse.quote(email)}+in:email"
    headers = {"Accept": "application/vnd.github+json"}
    status, body = http_get(url, headers=headers)
    if status == 200:
        try:
            data = json.loads(body)
            if data.get("total_count", 0) > 0:
                users = data.get("items", [])
                return True, [u.get("login") for u in users]
        except Exception:
            pass
    return False, []


def check_platform_username(platform_name, cfg, username):
    url = cfg["url"].format(username=username, email=username)
    method = cfg.get("method", "status_check")

    status, body = http_get(url)

    if method == "status_check":
        ok_code = cfg.get("ok", 200)
        if status == ok_code:
            return True
    elif method == "json_check":
        if status == 200:
            try:
                data = json.loads(body)
                key = cfg.get("key", "")
                if key in str(data):
                    return True
            except Exception:
                pass
    elif method == "content_check":
        positive = cfg.get("positive", "")
        if status == 200 and positive in body:
            return True

    return False

# ─── Analyse du domaine email ────────────────────────────────────────────────

MAJOR_PROVIDERS = {
    "gmail.com": "Google (Gmail)",
    "googlemail.com": "Google (Gmail)",
    "yahoo.com": "Yahoo Mail",
    "yahoo.fr": "Yahoo Mail (FR)",
    "hotmail.com": "Microsoft (Hotmail)",
    "hotmail.fr": "Microsoft (Hotmail FR)",
    "outlook.com": "Microsoft (Outlook)",
    "live.com": "Microsoft (Live)",
    "msn.com": "Microsoft (MSN)",
    "icloud.com": "Apple (iCloud)",
    "me.com": "Apple (Me)",
    "mac.com": "Apple (Mac)",
    "protonmail.com": "ProtonMail",
    "proton.me": "ProtonMail",
    "tutanota.com": "Tutanota",
    "laposte.net": "La Poste (FR)",
    "orange.fr": "Orange (FR)",
    "free.fr": "Free (FR)",
    "sfr.fr": "SFR (FR)",
    "wanadoo.fr": "Wanadoo (FR)",
    "aol.com": "AOL",
    "yandex.com": "Yandex",
    "yandex.ru": "Yandex (RU)",
    "mail.com": "Mail.com",
    "gmx.com": "GMX",
    "gmx.fr": "GMX (FR)",
    "zoho.com": "Zoho Mail",
}

def analyze_domain(email):
    domain = email.split("@")[1].lower()
    provider = MAJOR_PROVIDERS.get(domain, f"Domaine personnalisé ({domain})")
    is_corporate = domain not in MAJOR_PROVIDERS
    return domain, provider, is_corporate

# ─── Rapport final ───────────────────────────────────────────────────────────

def save_report(email, results):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"osint_{email.replace('@','_at_').replace('.','_')}_{timestamp}.txt"

    with open(filename, "w", encoding="utf-8") as f:
        f.write("=" * 65 + "\n")
        f.write(f"  RAPPORT OSINT — {email}\n")
        f.write(f"  Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M:%S')}\n")
        f.write("=" * 65 + "\n\n")

        f.write("AVERTISSEMENT: Usage légal et éthique uniquement.\n\n")

        for section_name, data in results.items():
            f.write(f"\n[ {section_name} ]\n")
            f.write("-" * 40 + "\n")
            if isinstance(data, dict):
                for k, v in data.items():
                    f.write(f"  {k}: {v}\n")
            elif isinstance(data, list):
                for item in data:
                    f.write(f"  • {item}\n")
            else:
                f.write(f"  {data}\n")

    return filename

# ─── Programme principal ─────────────────────────────────────────────────────

def main():
    banner()

    # Saisie de l'email
    print(f"{C.WHITE}  Entrez l'adresse email à investiguer :{C.RESET}")
    print(f"  {C.DIM}(Ctrl+C pour quitter){C.RESET}\n")

    try:
        email = input(f"  {C.CYAN}❯{C.RESET} ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        print(f"\n\n  {C.YELLOW}Investigation annulée.{C.RESET}\n")
        sys.exit(0)

    if not email:
        warn("Aucun email fourni.")
        sys.exit(1)

    if not validate_email(email):
        warn(f"Format d'email invalide : {email}")
        sys.exit(1)

    print(f"\n  {C.GREEN}✓{C.RESET}  Email validé : {C.BOLD}{email}{C.RESET}")
    print(f"  {C.DIM}Démarrage de l'investigation...{C.RESET}")
    time.sleep(0.5)

    results = {}

    # ── 1. Analyse du domaine ────────────────────────────────────────────────
    section("Analyse du domaine", "🌐")
    domain, provider, is_corporate = analyze_domain(email)
    print(f"  {C.CYAN}Domaine   :{C.RESET} {domain}")
    print(f"  {C.CYAN}Fournisseur:{C.RESET} {provider}")
    if is_corporate:
        print(f"  {C.YELLOW}⚠{C.RESET}  Adresse professionnelle / domaine personnalisé détecté")
        print(f"       Conseil: Recherchez {domain} sur LinkedIn, Societe.com, etc.")
    results["Domaine"] = {"domaine": domain, "fournisseur": provider}

    # ── 2. Gravatar ──────────────────────────────────────────────────────────
    section("Gravatar", "🖼")
    spinner_print("Recherche Gravatar...")
    grav_found, grav_data = check_gravatar(email)
    if grav_found:
        found("Gravatar", f"Hash MD5 : {grav_data.get('hash', '')}")
        if grav_data.get("display_name"):
            info(f"Nom affiché : {C.WHITE}{grav_data['display_name']}{C.RESET}")
        if grav_data.get("profile_url"):
            info(f"Profil : {C.BLUE}{grav_data['profile_url']}{C.RESET}")
        info(f"Avatar : {C.BLUE}https://www.gravatar.com/avatar/{grav_data.get('hash')}?s=200{C.RESET}")
        results["Gravatar"] = grav_data
    else:
        not_found("Gravatar", "Aucun profil trouvé")

    # ── 3. Have I Been Pwned ─────────────────────────────────────────────────
    section("Fuites de données (HIBP)", "🔓")
    spinner_print("Vérification des fuites de données...")
    hibp_found, hibp_data = check_hibp(email)
    if hibp_found is True and isinstance(hibp_data, list) and hibp_data:
        found("Have I Been Pwned", f"{len(hibp_data)} fuite(s) détectée(s)")
        for breach in hibp_data[:5]:
            name = breach.get("Name", "Inconnu")
            breach_date = breach.get("BreachDate", "")
            data_classes = ", ".join(breach.get("DataClasses", [])[:3])
            info(f"{C.RED}⚠{C.RESET} {name} ({breach_date}) → {data_classes}")
        if len(hibp_data) > 5:
            info(f"… et {len(hibp_data) - 5} autre(s) fuite(s)")
        results["Fuites"] = [b.get("Name") for b in hibp_data]
    elif hibp_found is False:
        not_found("Have I Been Pwned", "Aucune fuite connue ✓")
    else:
        warn(f"HIBP : {hibp_data}")
        info("Obtenez une clé API gratuite sur https://haveibeenpwned.com/API/Key")

    # ── 4. GitHub (par email) ────────────────────────────────────────────────
    section("GitHub (recherche par email)", "💻")
    spinner_print("Recherche sur GitHub...")
    gh_found, gh_users = check_github_email(email)
    if gh_found:
        found("GitHub", f"{len(gh_users)} compte(s) trouvé(s)")
        for u in gh_users:
            info(f"Profil : {C.BLUE}https://github.com/{u}{C.RESET}")
        results["GitHub"] = gh_users
    else:
        not_found("GitHub", "Email non exposé publiquement")

    # ── 5. Recherche par username dérivés ─────────────────────────────────
    section("Recherche par nom d'utilisateur dérivé", "🔍")
    usernames = derive_usernames(email)
    print(f"  {C.DIM}Usernames testés : {', '.join(usernames)}{C.RESET}\n")

    platform_results = {}

    for platform, cfg in PLATFORMS.items():
        if cfg.get("method") == "github_api":
            continue  # Déjà traité ci-dessus

        hits = []
        for username in usernames:
            spinner_print(f"Test {platform} → @{username}")
            try:
                if check_platform_username(platform, cfg, username):
                    url = cfg["url"].format(username=username, email=username)
                    hits.append((username, url))
            except Exception:
                pass

        if hits:
            for username, url in hits:
                found(platform, f"@{username}")
                info(f"URL : {C.BLUE}{url}{C.RESET}")
            platform_results[platform] = [u for u, _ in hits]
        else:
            not_found(platform)

    results["Plateformes"] = platform_results

    # ── 6. Liens de recherche manuels ────────────────────────────────────────
    section("Liens de recherche complémentaires", "🔗")
    encoded_email = urllib.parse.quote(email)
    local_part = email.split("@")[0]

    manual_links = {
        "Google (email)": f"https://www.google.com/search?q=%22{encoded_email}%22",
        "Google (username)": f"https://www.google.com/search?q=%22{urllib.parse.quote(local_part)}%22+site:instagram.com+OR+site:twitter.com+OR+site:linkedin.com",
        "Bing": f"https://www.bing.com/search?q=%22{encoded_email}%22",
        "DuckDuckGo": f"https://duckduckgo.com/?q=%22{encoded_email}%22",
        "Pipl": f"https://pipl.com/search/?q={encoded_email}",
        "Spokeo": f"https://www.spokeo.com/search?q={encoded_email}",
        "Truecaller": f"https://www.truecaller.com/search/fr/{encoded_email}",
        "Shodan": f"https://www.shodan.io/search?query={encoded_email}",
    }

    for name, url in manual_links.items():
        print(f"  {C.CYAN}•{C.RESET} {C.WHITE}{name:<20}{C.RESET} {C.BLUE}{url}{C.RESET}")

    results["Liens manuels"] = manual_links

    # ── 7. Synthèse ──────────────────────────────────────────────────────────
    section("Synthèse", "📊")

    found_count = sum(1 for v in platform_results.values() if v)
    if gh_found:
        found_count += 1
    if grav_found:
        found_count += 1

    total = len(PLATFORMS) + 2  # GitHub + Gravatar

    score_color = C.GREEN if found_count == 0 else C.YELLOW if found_count < 5 else C.RED
    print(f"  {C.WHITE}Email analysé  :{C.RESET} {C.BOLD}{email}{C.RESET}")
    print(f"  {C.WHITE}Comptes trouvés:{C.RESET} {score_color}{C.BOLD}{found_count}{C.RESET}{C.DIM}/{total}{C.RESET}")
    print(f"  {C.WHITE}Fournisseur    :{C.RESET} {provider}")

    if found_count > 0:
        print(f"\n  {C.YELLOW}⚠  Empreinte numérique significative détectée.{C.RESET}")
        print(f"  {C.DIM}   Vérifiez les liens manuels pour approfondir.{C.RESET}")

    # ── 8. Sauvegarde ─────────────────────────────────────────────────────
    section("Rapport", "💾")
    try:
        filename = save_report(email, results)
        print(f"  {C.GREEN}✓{C.RESET}  Rapport sauvegardé : {C.BOLD}{filename}{C.RESET}")
    except Exception as e:
        warn(f"Impossible de sauvegarder le rapport : {e}")

    print(f"\n{C.DIM}  ─────────────────────────────────────────{C.RESET}")
    print(f"  {C.DIM}Investigation terminée • Usage légal & éthique uniquement{C.RESET}\n")


if __name__ == "__main__":
    main()
