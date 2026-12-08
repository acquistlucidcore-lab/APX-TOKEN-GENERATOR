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
# Discord often blocks pure disposable domains.
# We use multiple providers + domains that currently pass better.

def create_guerrilla():
    """Guerrilla Mail - often accepted better than pure 1secmail"""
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
    except Exception as e:
        pass
    return None, None, None, None

def create_mailtm():
    """mail.tm / mail.gw"""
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
                # Prefer domains that look less "temp"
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
                # provider_data = ("guerrilla", email, sid, sess)
                sid = provider_data[2]
                sess = provider_data[3]
                r = sess.get("https://api.guerrillamail.com/ajax.php",
                             params={"f": "check_email", "sid_token": sid, "seq": 0},
                             timeout=6)
                data = r.json()
                msgs = data.get("list", [])
                for msg in msgs:
                    mid = msg.get("mail_id")
                    if not mid:
                        continue
                    full = sess.get("https://api.guerrillamail.com/ajax.php",
                                    params={"f": "fetch_email", "sid_token": sid, "email_id": mid},
                                    timeout=6).json()
                    body = str(full.get("mail_body", "")) + " " + str(full.get("mail_excerpt", ""))
                    for p in patterns:
                        m = re.search(p, body)
                        if m:
                            return m.group(0)

            elif provider == "mailtm":
                token, base = provider_data[1], provider_data[2]
                headers = {"Authorization": f"Bearer {token}"}
                msgs = requests.get(f"{base}/messages", headers=headers, timeout=5).json()
                if msgs.get("hydra:totalItems", 0) > 0:
                    msg_id = msgs["hydra:member"][0]["id"]
                    full = requests.get(f"{base}/messages/{msg_id}", headers=headers, timeout=5).json()
                    body = str(full.get("text", "")) + " " + str(full.get("html", ""))
                    for p in patterns:
                        m = re.search(p, body)
                        if m:
                            return m.group(0)

            elif provider == "1secmail":
                login, domain = provider_data[1], provider_data[2]
                url = f"https://www.1secmail.com/api/v1/?action=getMessages&login={login}&domain={domain}"
                msgs = requests.get(url, timeout=5).json()
                if isinstance(msgs, list) and len(msgs) > 0:
                    msg_id = msgs[0]["id"]
                    full = requests.get(
                        f"https://www.1secmail.com/api/v1/?action=readMessage&login={login}&domain={domain}&id={msg_id}",
                        timeout=5
                    ).json()
                    body = str(full.get("textBody", "")) + " " + str(full.get("htmlBody", ""))
                    for p in patterns:
                        m = re.search(p, body)
                        if m:
                            return m.group(0)
        except:
            pass
        time.sleep(1.8)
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

def set_dob_fast(driver, index):
    year = str(random.randint(1990, 2003))
    month_idx = random.randint(1, 12)
    day_idx = random.randint(1, 28)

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

    try:
        month_el = WebDriverWait(driver, 4).until(
            EC.element_to_be_clickable((By.XPATH, "//div[contains(@class,'month') or contains(@class,'Month')]//div[@role='button' or contains(text(),'Select') or contains(@class,'select')]"))
        )
        month_el.click()
        time.sleep(0.25)
        opt = driver.find_element(By.XPATH, f"//div[@role='option' or contains(@class,'option')][{month_idx}]")
        opt.click()
        time.sleep(0.2)

        day_el = driver.find_element(By.XPATH, "//div[contains(@class,'day') or contains(@class,'Day')]//div[@role='button' or contains(text(),'Select')]")
        day_el.click()
        time.sleep(0.25)
        opt = driver.find_element(By.XPATH, f"//div[@role='option' or contains(@class,'option')][{day_idx}]")
        opt.click()
        time.sleep(0.2)

        year_el = driver.find_element(By.XPATH, "//div[contains(@class,'year') or contains(@class,'Year')]//div[@role='button' or contains(text(),'Select')]")
        year_el.click()
        time.sleep(0.25)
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
        email, d1, d2, provider = create_temp_mail()
        username = generate_username()
        password = generate_password()

        safe_print(f"{Fore.CYAN}[{index}] Email    : {email}")
        safe_print(f"{Fore.CYAN}[{index}] Username : {username}")
        safe_print(f"{Fore.CYAN}[{index}] Provider : {provider}")

        # Prepare provider_data for waiter
        if provider == "guerrilla":
            provider_data = ("guerrilla", email, d1, d2)  # email, sid, sess
        elif provider == "mailtm":
            provider_data = ("mailtm", d1, d2)  # token, base
        else:
            provider_data = ("1secmail", d1, d2)  # login, domain

        driver = create_driver(cfg)
        driver.get("https://discord.com/register")
        time.sleep(1.0)

        email_el = safe_find(driver, By.NAME, "email")
        if email_el:
            email_el.clear()
            email_el.send_keys(email)

        try:
            disp = driver.find_element(By.NAME, "global_name")
            disp.clear()
            disp.send_keys(username)
        except:
            pass

        user_el = safe_find(driver, By.NAME, "username")
        if user_el:
            user_el.clear()
            user_el.send_keys(username)

        pass_el = safe_find(driver, By.NAME, "password")
        if pass_el:
            pass_el.clear()
            pass_el.send_keys(password)

        time.sleep(0.3)

        if cfg.get("auto_dob", True):
            set_dob_fast(driver, index)

        time.sleep(0.25)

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

        # Check if Discord rejected the email
        try:
            page = driver.page_source.lower()
            if "email is invalid" in page or "invalid email" in page or "email address is invalid" in page:
                safe_print(f"{Fore.RED}[{index}] Discord rejected email as invalid → retry next provider next time")
                return None
        except:
            pass

        safe_print(f"{Fore.CYAN}[{index}] Waiting verification mail...")
        link = wait_for_verification_link(provider_data, timeout=55)

        if link:
            driver.get(link)
            safe_print(f"{Fore.GREEN}[{index}] Email verified")
            time.sleep(2.0)
        else:
            safe_print(f"{Fore.RED}[{index}] No verification link received")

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

        accounts_path = os.path.join(BASE_DIR, "accounts.txt")
        with open(accounts_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

        safe_print(f"{Fore.GREEN}[{index}] SUCCESS → {line}")
        return line

    except Exception as e:
        safe_print(f"{Fore.RED}[{index}] Failed: {e}")
        traceback.print_exc()
        return None
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass

def main():
    try:
        os.system("cls" if os.name == "nt" else "clear")
    except:
        pass

    safe_print(BANNER)
    safe_print(f"{Fore.WHITE}Working directory: {BASE_DIR}")

    cfg = load_config()

    safe_print(f"{Fore.WHITE}[1] Generate Accounts")
    safe_print(f"{Fore.WHITE}[2] Exit")

    try:
        choice = input(f"\n{Fore.CYAN}Option → ").strip()
    except Exception:
        choice = "1"
        safe_print(f"{Fore.YELLOW}Auto-start enabled")

    if choice != "1":
        safe_print("Exiting...")
        time.sleep(1.2)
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
    safe_print(f"{Fore.YELLOW}File location: {os.path.join(BASE_DIR, 'accounts.txt')}")
    pause("\nPress Enter to close...")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        safe_print(f"\n{Fore.RED}Fatal Error: {e}")
        traceback.print_exc()
        pause("\nWindow will stay open. Press Enter to exit...")
        time.sleep(3)
