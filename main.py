import os
import sys
import time
import json
import random
import string
import re
import traceback
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

# Fix for frozen EXE (PyInstaller)
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
    os.chdir(BASE_DIR)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

try:
    from colorama import Fore, Style, init
    init(autoreset=True)
except:
    class Fore:
        MAGENTA = CYAN = WHITE = YELLOW = GREEN = RED = ""
    class Style:
        RESET_ALL = ""

try:
    import undetected_chromedriver as uc
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.support.ui import WebDriverWait, Select
    from selenium.webdriver.support import expected_conditions as EC
except Exception as e:
    print("Missing selenium / undetected-chromedriver")
    print(str(e))
    input("Press Enter to exit...")
    sys.exit(1)

BANNER = f"""
{Fore.MAGENTA}
██╗   ██╗███████╗███████╗██████╗ ███████╗██████╗ 
██║   ██║██╔════╝██╔════╝██╔══██╗██╔════╝██╔══██╗
██║   ██║█████╗  ███████╗██████╔╝█████╗  ██████╔╝
╚██╗ ██╔╝██╔══╝  ╚════██║██╔═══╝ ██╔══╝  ██╔══██╗
 ╚████╔╝ ███████╗███████║██║     ███████╗██║  ██║
  ╚═══╝  ╚══════╝╚══════╝╚═╝     ╚══════╝╚═╝  ╚═╝
{Fore.CYAN}          TOKEN GENERATOR  |  VESPER v3.2
{Fore.WHITE}"""

def safe_print(msg):
    try:
        print(msg)
        sys.stdout.flush()
    except:
        pass

def pause(msg="Press Enter to exit..."):
    try:
        input(msg)
    except:
        time.sleep(15)

def load_config():
    default = {
        "invite_code": "",
        "threads": 1,
        "headless": False,
        "proxy": "",
        "captcha_wait": 25,
        "auto_dob": True
    }
    config_path = os.path.join(BASE_DIR, "config.json")
    try:
        if not os.path.exists(config_path):
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(default, f, indent=2)
            return default
        with open(config_path, encoding="utf-8") as f:
            cfg = json.load(f)
            for k, v in default.items():
                if k not in cfg:
                    cfg[k] = v
            return cfg
    except Exception as e:
        safe_print(f"{Fore.YELLOW}Config load error: {e} → using defaults")
        return default

def random_string(length=11):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

def generate_username():
    adj = ["dark", "silent", "neon", "shadow", "void", "lunar", "storm", "blaze",
           "ghost", "cyber", "frost", "crimson", "nova", "echo", "pulse", "raven",
           "steel", "iron", "obsidian", "azure", "ember", "pixel", "quantum"]
    noun = ["wolf", "fox", "raven", "blade", "hunter", "knight", "spirit", "reaper",
            "phoenix", "tiger", "viper", "specter", "drift", "core", "edge", "flux",
            "shade", "byte", "node", "spark", "crest", "veil"]
    return f"{random.choice(adj)}{random.choice(noun)}{random.randint(1000, 9999)}"

def generate_password():
    return random_string(10) + "A7!x"

# ==================== TEMP MAIL PROVIDERS ====================

def create_guerrilla():
    try:
        sess = requests.Session()
        sess.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        r = sess.get("https://api.guerrillamail.com/ajax.php",
                     params={"f": "get_email_address", "ip": "127.0.0.1", "agent": "Mozilla_foo"},
                     timeout=8)
        data = r.json()
        email = data.get("email_addr")
        sid = data.get("sid_token")
        if email and sid:
            return email, sid, sess, "guerrilla"
    except:
        pass
    return None, None, None, None

def create_mailtm():
    for base in ["https://api.mail.tm", "https://api.mail.gw"]:
        try:
            r = requests.get(f"{base}/domains", timeout=6)
            domains = r.json().get("hydra:member", [])
            if not domains:
                continue
            random.shuffle(domains)
            for d in domains[:6]:
                domain = d.get("domain")
                if not domain:
                    continue
                address = f"{random_string(10)}@{domain}"
                password = random_string(14)
                try:
                    acc = requests.post(f"{base}/accounts",
                                        json={"address": address, "password": password},
                                        timeout=6)
                    if acc.status_code in (200, 201):
                        tok = requests.post(f"{base}/token",
                                            json={"address": address, "password": password},
                                            timeout=6)
                        if tok.status_code == 200:
                            return address, tok.json()["token"], base, "mailtm"
                except:
                    continue
        except:
            continue
    return None, None, None, None

def create_1secmail():
    try:
        domains = ["1secmail.com", "1secmail.org", "1secmail.net"]
        domain = random.choice(domains)
        login = random_string(12)
        email = f"{login}@{domain}"
        return email, login, domain, "1secmail"
    except:
        return None, None, None, None

def create_temp_mail():
    for fn in [create_guerrilla, create_mailtm, create_1secmail]:
        try:
            result = fn()
            if result[0]:
                return result
        except:
            continue
    raise Exception("All temp mail providers failed")

def wait_for_verification_link(provider_data, timeout=60):
    start = time.time()
    patterns = [
        r'https://click\.discord\.com/ls/click\?upn=[^\s"\'<>\\]+',
        r'https://discord\.com/verify[^\s"\'<>\\]+',
        r'https://discordapp\.com/verify[^\s"\'<>\\]+',
        r'https://discord\.com/[^"\s]*verify[^"\s]*',
        r'https://discord\.com/[^"\s]*email[^"\s]*',
    ]
    provider = provider_data[0]

    while time.time() - start < timeout:
        try:
            if provider == "guerrilla":
                email, sid, sess = provider_data
