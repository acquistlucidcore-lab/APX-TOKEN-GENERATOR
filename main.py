import os
import sys
import time
import json
import random
import string
import re
import hashlib
import traceback
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from colorama import Fore, Style, init
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException

init(autoreset=True)

BANNER = f"""
{Fore.MAGENTA}
██╗   ██╗███████╗███████╗██████╗ ███████╗██████╗ 
██║   ██║██╔════╝██╔════╝██╔══██╗██╔════╝██╔══██╗
██║   ██║█████╗  ███████╗██████╔╝█████╗  ██████╔╝
╚██╗ ██╔╝██╔══╝  ╚════██║██╔═══╝ ██╔══╝  ██╔══██╗
 ╚████╔╝ ███████╗███████║██║     ███████╗██║  ██║
  ╚═══╝  ╚══════╝╚══════╝╚═╝     ╚══════╝╚═╝  ╚═╝
{Fore.CYAN}          TOKEN GENERATOR  |  VESPER v3
{Fore.WHITE}"""

# Common temp-mail domains (temp-mail.org style + others that work well)
TEMP_DOMAINS = [
    "1secmail.com", "1secmail.org", "1secmail.net",
    "esiix.com", "wwjmp.com", "yopmail.com",
    "guerrillamail.com", "guerrillamail.net", "sharklasers.com",
    "grr.la", "guerrillamail.biz", "guerrillamail.de",
    "mailinator.com", "temp-mail.org", "tmpmail.net",
    "tmpmail.org", "tempmailo.com", "tempail.com"
]

def safe_print(msg):
    try:
        print(msg)
    except:
        pass

def load_config():
    default = {
        "invite_code": "",
        "threads": 1,
        "headless": False,
        "proxy": "",
        "captcha_wait": 25,
        "auto_dob": True
    }
    try:
        if not os.path.exists("config.json"):
            with open("config.json", "w") as f:
                json.dump(default, f, indent=2)
            return default
        with open("config.json") as f:
            cfg = json.load(f)
            for k, v in default.items():
                if k not in cfg:
                    cfg[k] = v
            return cfg
    except:
        return default

def random_string(length=11):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

def generate_username():
    # High availability style usernames that rarely collide
    adj = ["dark", "silent", "neon", "shadow", "void", "lunar", "storm", "blaze",
           "ghost", "cyber", "frost", "crimson", "nova", "echo", "pulse", "raven",
           "steel", "iron", "obsidian", "azure", "ember", "pixel", "quantum"]
    noun = ["wolf", "fox", "raven", "blade", "hunter", "knight", "spirit", "reaper",
            "phoenix", "tiger", "viper", "specter", "drift", "core", "edge", "flux",
            "shade", "byte", "node", "spark", "crest", "veil"]
    # Longer random suffix reduces collision chance
    return f"{random.choice(adj)}{random.choice(noun)}{random.randint(1000, 9999)}"

def generate_password():
    # Strong enough for Discord
    return random_string(10) + "A7!x"

# ==================== TEMP MAIL (1secmail + mail.tm fallback) ====================

def create_temp_mail_1secmail():
    """Fast public 1secmail API - no account needed"""
    try:
        domains = ["1secmail.com", "1secmail.org", "1secmail.net", "esiix.com", "wwjmp.com"]
        domain = random.choice(domains)
        login = random_string(10)
        email = f"{login}@{domain}"
        return email, login, domain, "1secmail"
    except:
        return None, None, None, None

def create_temp_mail_mailtm(max_retries=3):
    """mail.tm API fallback"""
    for attempt in range(max_retries):
        try:
            r = requests.get("https://api.mail.tm/domains", timeout=6)
            domains = r.json().get("hydra:member", [])
            if not domains:
                time.sleep(0.8)
                continue
            random.shuffle(domains)
            for d in domains[:5]:
                domain = d.get("domain")
                if not domain:
                    continue
                address = f"{random_string(9)}@{domain}"
                password = random_string(12)
                try:
                    acc = requests.post("https://api.mail.tm/accounts",
                                        json={"address": address, "password": password},
                                        timeout=6)
                    if acc.status_code == 201:
                        tok = requests.post("https://api.mail.tm/token",
                                            json={"address": address, "password": password},
                                            timeout=6)
                        if tok.status_code == 200:
                            return address, password, tok.json()["token"], "mailtm"
                except:
                    continue
        except:
            time.sleep(1)
    return None, None, None, None

def create_temp_mail():
    # Prefer fast 1secmail first
    email, login, domain, provider = create_temp_mail_1secmail()
    if email:
        return email, login, domain, provider
    # Fallback
    email, password, token, provider = create_temp_mail_mailtm()
    if email:
        return email, password, token, provider
    raise Exception("Could not create temporary email")

def wait_for_verification_link(email_data, provider, timeout=55):
    """Poll for Discord verification link"""
    start = time.time()
    patterns = [
        r'https://click\.discord\.com/ls/click\?upn=[^\s"\'<>\\]+',
        r'https://discord\.com/verify[^\s"\'<>\\]+',
        r'https://discordapp\.com/verify[^\s"\'<>\\]+',
        r'https://discord\.com/[^"\s]*verify[^"\s]*',
    ]

    while time.time() - start < timeout:
        try:
            if provider == "1secmail":
                login, domain = email_data[0], email_data[1]
                url = f"https://www.1secmail.com/api/v1/?action=getMessages&login={login}&domain={domain}"
                msgs = requests.get(url, timeout=5).json()
                if isinstance(msgs, list) and len(msgs) > 0:
                    msg_id = msgs[0]["id"]
                    full = requests.get(
                        f"https://www.1secmail.com/api/v1/?action=readMessage&login={login}&domain={domain}&id={msg_id}",
                        timeout=5
                    ).json()
                    body = str(full.get("textBody", "")) + " " + str(full.get("htmlBody", "")) + " " + str(full.get("body", ""))
                    for p in patterns:
                        m = re.search(p, body)
                        if m:
                            return m.group(0)
            else:
                # mail.tm
                token = email_data
                headers = {"Authorization": f"Bearer {token}"}
                msgs = requests.get("https://api.mail.tm/messages", headers=headers, timeout=5).json()
                if msgs.get("hydra:totalItems", 0) > 0:
                    msg_id = msgs["hydra:member"][0]["id"]
                    full = requests.get(f"https://api.mail.tm/messages/{msg_id}", headers=headers, timeout=5).json()
                    body = str(full.get("text", "")) + " " + str(full.get("html", ""))
                    for p in patterns:
                        m = re.search(p, body)
                        if m:
                            return m.group(0)
        except:
            pass
        time.sleep(1.6)
    return None

# ==================== DRIVER ====================

def create_driver(cfg):
    options = uc.ChromeOptions()
    if cfg.get("headless"):
        options.add_argument("--headless=new")
    if cfg.get("proxy"):
        options.add_argument(f"--proxy-server={cfg['proxy']}")

    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=520,800")
    options.add_argument("--lang=en-US")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-popup-blocking")

    driver = uc.Chrome(options=options, use_subprocess=True)
    driver.set_page_load_timeout(22)
    return driver

def safe_find(driver, by, value, timeout=7):
    try:
        return WebDriverWait(driver, timeout).until(EC.presence_of_element_located((by, value)))
    except:
        return None

def safe_click(driver, by, value, timeout=6):
    try:
        el = WebDriverWait(driver, timeout).until(EC.element_to_be_clickable((by, value)))
        el.click()
        return True
    except:
        return False

def set_dob_fast(driver, index):
    """Fast DOB fill - tries multiple methods, prioritizes speed"""
    year = str(random.randint(1990, 2003))
    month_idx = random.randint(1, 12)
    day_idx = random.randint(1, 28)

    # Method 1: native <select> elements (fastest when present)
    try:
        selects = driver.find_elements(By.TAG_NAME, "select")
        if len(selects) >= 3:
            Select(selects[0]).select_by_index(month_idx)
            Select(selects[1]).select_by_index(day_idx)
            Select(selects[2]).select_by_value(year)
            safe_print(f"{Fore.GREEN}[{index}] DOB set (select) → {year}")
            return True
    except:
        pass

    # Method 2: aria-label based selects
    try:
        for label, val, is_year in [
            ("Month", None, False),
            ("Day", None, False),
            ("Year", year, True)
        ]:
            el = driver.find_element(By.XPATH, f"//select[contains(@aria-label,'{label}')]")
            if is_year:
                Select(el).select_by_value(val)
            else:
                Select(el).select_by_index(random.randint(1, 12 if label == "Month" else 28))
        safe_print(f"{Fore.GREEN}[{index}] DOB set (aria) → {year}")
        return True
    except:
        pass

    # Method 3: custom Discord dropdowns (click + type)
    try:
        # Month
        month_el = WebDriverWait(driver, 4).until(
            EC.element_to_be_clickable((By.XPATH, "//div[contains(@class,'month') or contains(@class,'Month')]//div[@role='button' or contains(text(),'Select') or contains(@class,'select')]"))
        )
        month_el.click()
        time.sleep(0.25)
        opt = driver.find_element(By.XPATH, f"//div[@role='option' or contains(@class,'option')][{month_idx}]")
        opt.click()
        time.sleep(0.2)

        # Day
        day_el = driver.find_element(By.XPATH, "//div[contains(@class,'day') or contains(@class,'Day')]//div[@role='button' or contains(text(),'Select')]")
        day_el.click()
        time.sleep(0.25)
        opt = driver.find_element(By.XPATH, f"//div[@role='option' or contains(@class,'option')][{day_idx}]")
        opt.click()
        time.sleep(0.2)

        # Year
        year_el = driver.find_element(By.XPATH, "//div[contains(@class,'year') or contains(@class,'Year')]//div[@role='button' or contains(text(),'Select')]")
        year_el.click()
        time.sleep(0.25)
        # Type year directly if input appears
        try:
            inp = driver.find_element(By.XPATH, "//input[@aria-label='Year' or contains(@placeholder,'Year')]")
            inp.clear()
            inp.send_keys(year)
            inp.send_keys(Keys.ENTER)
        except:
            opt = driver.find_element(By.XPATH, f"//div[contains(text(),'{year}')]")
            opt.click()
        safe_print(f"{Fore.GREEN}[{index}] DOB set (dropdown) → {year}")
        return True
    except:
        pass

    # Method 4: last resort - find any year input and force value
    try:
        year_inputs = driver.find_elements(By.XPATH, "//input[contains(@aria-label,'Year') or contains(@placeholder,'Year') or contains(@name,'year')]")
        if year_inputs:
            year_inputs[0].clear()
            year_inputs[0].send_keys(year)
            safe_print(f"{Fore.YELLOW}[{index}] DOB partial (year only) → {year}")
            return True
    except:
        pass

    safe_print(f"{Fore.RED}[{index}] DOB auto-fill failed - solve manually if needed")
    return False

def create_account(cfg, index):
    safe_print(f"{Fore.YELLOW}[{index}] Starting...")
    driver = None
    try:
        email, data1, data2, provider = create_temp_mail()
        username = generate_username()
        password = generate_password()

        safe_print(f"{Fore.CYAN}[{index}] Email    : {email}")
        safe_print(f"{Fore.CYAN}[{index}] Username : {username}")
        safe_print(f"{Fore.CYAN}[{index}] Provider : {provider}")

        driver = create_driver(cfg)
        driver.get("https://discord.com/register")
        time.sleep(0.9)

        # Email
        email_el = safe_find(driver, By.NAME, "email")
        if email_el:
            email_el.clear()
            email_el.send_keys(email)

        # Display name
        try:
            disp = driver.find_element(By.NAME, "global_name")
            disp.clear()
            disp.send_keys(username)
        except:
            pass

        # Username
        user_el = safe_find(driver, By.NAME, "username")
        if user_el:
            user_el.clear()
            user_el.send_keys(username)

        # Password
        pass_el = safe_find(driver, By.NAME, "password")
        if pass_el:
            pass_el.clear()
            pass_el.send_keys(password)

        time.sleep(0.25)

        # Auto DOB (no manual needed)
        if cfg.get("auto_dob", True):
            set_dob_fast(driver, index)

        time.sleep(0.2)

        # Submit
        try:
            btn = driver.find_element(By.XPATH, "//button[@type='submit']")
            btn.click()
        except:
            try:
                driver.find_element(By.XPATH, "//button[contains(.,'Continue') or contains(.,'Register') or contains(.,'Create')]").click()
            except:
                pass

        captcha_wait = int(cfg.get("captcha_wait", 25))
        safe_print(f"{Fore.YELLOW}[{index}] CAPTCHA → solve now ({captcha_wait}s)")
        time.sleep(captcha_wait)

        # Verification email
        safe_print(f"{Fore.CYAN}[{index}] Waiting verification mail...")
        if provider == "1secmail":
            link = wait_for_verification_link((data1, data2), "1secmail", timeout=50)
        else:
            link = wait_for_verification_link(data2, "mailtm", timeout=50)

        if link:
            driver.get(link)
            safe_print(f"{Fore.GREEN}[{index}] Email verified")
            time.sleep(1.8)
        else:
            safe_print(f"{Fore.RED}[{index}] No verification link")

        # Optional invite
        invite = cfg.get("invite_code", "").strip()
        if invite:
            try:
                driver.get(f"https://discord.com/invite/{invite}")
                time.sleep(1.5)
                for xpath in [
                    "//button[contains(.,'Accept Invite')]",
                    "//button[contains(.,'Join')]",
                    "//button[contains(.,'Continue to Discord')]"
                ]:
                    try:
                        b = WebDriverWait(driver, 3).until(EC.element_to_be_clickable((By.XPATH, xpath)))
                        b.click()
                        safe_print(f"{Fore.GREEN}[{index}] Joined server")
                        break
                    except:
                        continue
                time.sleep(1)
            except:
                pass

        # Token extraction
        token = None
        try:
            token = driver.execute_script("return localStorage.getItem('token')")
            if token:
                token = token.replace('"', '')
        except:
            pass

        if not token:
            try:
                token = driver.execute_script("""
                    try {
                        return (webpackChunkdiscord_app.push([[Math.random()],{},e=>{m=[];for(let c in e.c)m.push(e.c[c])}]),m)
                            .find(m=>m?.exports?.default?.getToken!==void 0).exports.default.getToken();
                    } catch(e) { return null; }
                """)
            except:
                pass

        line = f"{email}:{password}:{username}:{token or 'NO_TOKEN'}"

        with open("accounts.txt", "a", encoding="utf-8") as f:
            f.write(line + "\n")

        safe_print(f"{Fore.GREEN}[{index}] SUCCESS → {line}")
        return line

    except Exception as e:
        safe_print(f"{Fore.RED}[{index}] Failed: {e}")
        return None
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass

def main():
    os.system("cls" if os.name == "nt" else "clear")
    safe_print(BANNER)

    cfg = load_config()

    safe_print(f"{Fore.WHITE}[1] Generate Accounts")
    safe_print(f"{Fore.WHITE}[2] Exit")

    try:
        choice = input(f"\n{Fore.CYAN}Option → ").strip()
    except:
        choice = "1"
        safe_print(f"{Fore.YELLOW}Auto-start enabled")

    if choice != "1":
        safe_print("Exiting...")
        time.sleep(1)
        return

    try:
        raw = input(f"{Fore.CYAN}How many accounts? → ").strip()
        count = int(raw) if raw.isdigit() and int(raw) > 0 else 1
    except:
        count = 1

    threads = max(1, min(int(cfg.get("threads", 1)), 3))

    safe_print(f"\n{Fore.MAGENTA}Generating {count} account(s) | Threads: {threads}\n")

    results = []
    with ThreadPoolExecutor(max_workers=threads) as executor:
        futures = {executor.submit(create_account, cfg, i+1): i+1 for i in range(count)}
        for future in as_completed(futures):
            try:
                res = future.result()
                if res:
                    results.append(res)
            except Exception as e:
                safe_print(f"{Fore.RED}Thread crashed: {e}")

    safe_print(f"\n{Fore.GREEN}Finished. Generated: {len(results)} | Saved → accounts.txt")
    safe_print(f"{Fore.YELLOW}Format: email:password:username:token")
    safe_print(f"\n{Fore.YELLOW}Press Enter to close...")
    try:
        input()
    except:
        time.sleep(8)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        safe_print(f"\n{Fore.RED}Fatal Error: {e}")
        traceback.print_exc()
        safe_print(f"\n{Fore.YELLOW}Window stays open 20s...")
        time.sleep(20)
