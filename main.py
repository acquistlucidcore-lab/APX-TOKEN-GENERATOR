import os
import time
import json
import random
import string
import requests
from concurrent.futures import ThreadPoolExecutor
from colorama import Fore, init
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

init(autoreset=True)

BANNER = f"""
{Fore.MAGENTA}
██╗   ██╗███████╗███████╗██████╗ ███████╗██████╗ 
██║   ██║██╔════╝██╔════╝██╔══██╗██╔════╝██╔══██╗
██║   ██║█████╗  ███████╗██████╔╝█████╗  ██████╔╝
╚██╗ ██╔╝██╔══╝  ╚════██║██╔═══╝ ██╔══╝  ██╔══██╗
 ╚████╔╝ ███████╗███████║██║     ███████╗██║  ██║
  ╚═══╝  ╚══════╝╚══════╝╚═╝     ╚══════╝╚═╝  ╚═╝
{Fore.CYAN}          TOKEN GENERATOR  |  by APX
{Fore.WHITE}"""

def load_config():
    if not os.path.exists("config.json"):
        with open("config.json", "w") as f:
            json.dump({"invite_code": "", "threads": 1, "headless": False, "proxy": ""}, f, indent=2)
    with open("config.json") as f:
        return json.load(f)

def random_string(length=10):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

def generate_username():
    prefixes = ["shadow", "neon", "void", "apex", "ghost", "cyber", "dark", "lunar", "storm", "blaze"]
    return f"{random.choice(prefixes)}{random.randint(100,9999)}"

def generate_password():
    return random_string(12) + "A1!"

def create_temp_mail():
    # mail.tm
    domains = requests.get("https://api.mail.tm/domains").json()["hydra:member"]
    domain = domains[0]["domain"]
    address = f"{random_string(12)}@{domain}"
    password = random_string(16)
    
    r = requests.post("https://api.mail.tm/accounts", json={"address": address, "password": password})
    if r.status_code != 201:
        raise Exception("Temp mail create failed")
    
    token_r = requests.post("https://api.mail.tm/token", json={"address": address, "password": password})
    token = token_r.json()["token"]
    return address, password, token

def wait_for_verification_link(mail_token, timeout=120):
    headers = {"Authorization": f"Bearer {mail_token}"}
    start = time.time()
    while time.time() - start < timeout:
        msgs = requests.get("https://api.mail.tm/messages", headers=headers).json()
        if msgs.get("hydra:totalItems", 0) > 0:
            msg_id = msgs["hydra:member"][0]["id"]
            full = requests.get(f"https://api.mail.tm/messages/{msg_id}", headers=headers).json()
            body = full.get("text") or full.get("html") or ""
            # Discord verification link extract
            import re
            match = re.search(r'https://click\.discord\.com/ls/click\?upn=[^\s"<>]+', body)
            if not match:
                match = re.search(r'https://discord\.com/verify[^\s"<>]+', body)
            if match:
                return match.group(0)
        time.sleep(3)
    return None

def download_random_pfp(path="pfp.jpg"):
    # simple random avatar from picsum (Pinterest heavy, this is reliable)
    try:
        r = requests.get("https://picsum.photos/400", timeout=10)
        with open(path, "wb") as f:
            f.write(r.content)
        return path
    except:
        return None

def create_account(cfg, index=0):
    print(f"{Fore.YELLOW}[{index}] Starting account...")
    driver = None
    try:
        email, mail_pass, mail_token = create_temp_mail()
        username = generate_username()
        password = generate_password()
        print(f"{Fore.CYAN}[{index}] Email: {email} | User: {username}")

        options = uc.ChromeOptions()
        if cfg.get("headless"):
            options.add_argument("--headless=new")
        if cfg.get("proxy"):
            options.add_argument(f'--proxy-server={cfg["proxy"]}')
        
        driver = uc.Chrome(options=options, use_subprocess=True)
        driver.set_window_size(500, 800)
        
        # Register page
        driver.get("https://discord.com/register")
        time.sleep(2)

        wait = WebDriverWait(driver, 20)

        # Email
        email_input = wait.until(EC.presence_of_element_located((By.NAME, "email")))
        email_input.send_keys(email)

        # Display name
        try:
            display = driver.find_element(By.NAME, "global_name")
            display.send_keys(username)
        except:
            pass

        # Username
        user_input = driver.find_element(By.NAME, "username")
        user_input.clear()
        user_input.send_keys(username)

        # Password
        pass_input = driver.find_element(By.NAME, "password")
        pass_input.send_keys(password)

        # Date of birth
        try:
            month = Select(driver.find_element(By.XPATH, "//div[contains(text(),'Month')]/following::select[1] | //select[contains(@aria-label,'Month')]"))
            month.select_by_index(random.randint(1, 12))
            day = Select(driver.find_element(By.XPATH, "//div[contains(text(),'Day')]/following::select[1] | //select[contains(@aria-label,'Day')]"))
            day.select_by_index(random.randint(1, 28))
            year = Select(driver.find_element(By.XPATH, "//div[contains(text(),'Year')]/following::select[1] | //select[contains(@aria-label,'Year')]"))
            year.select_by_value(str(random.randint(1995, 2005)))
        except Exception as e:
            print(f"{Fore.RED}DOB select issue: {e}")

        # Checkbox / Continue
        time.sleep(1)
        try:
            continue_btn = driver.find_element(By.XPATH, "//button[@type='submit']")
            continue_btn.click()
        except:
            pass

        print(f"{Fore.YELLOW}[{index}] CAPTCHA asche... solve koro manually (30-90s wait)")
        # Manual captcha wait
        time.sleep(45)  # Nono complete korbe

        # After captcha, wait for email verify page or success
        time.sleep(5)

        # Email verification
        print(f"{Fore.CYAN}[{index}] Waiting verification email...")
        link = wait_for_verification_link(mail_token)
        if link:
            driver.get(link)
            print(f"{Fore.GREEN}[{index}] Email verified")
            time.sleep(4)
        else:
            print(f"{Fore.RED}[{index}] Verify link paoa jayni")

        # Optional invite join
        if cfg.get("invite_code"):
            driver.get(f"https://discord.com/invite/{cfg['invite_code']}")
            time.sleep(3)
            try:
                join_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(.,'Accept Invite') or contains(.,'Join')]")))
                join_btn.click()
                print(f"{Fore.GREEN}[{index}] Server joined")
            except:
                pass

        # Get token from localStorage
        token = driver.execute_script("""
            let token = null;
            const iframe = document.createElement('iframe');
            document.body.appendChild(iframe);
            token = iframe.contentWindow.localStorage.getItem('token');
            if (!token) {
                // fallback
                for (let key of Object.keys(localStorage)) {
                    if (key.includes('token')) {
                        token = localStorage.getItem(key);
                        break;
                    }
                }
            }
            return token ? token.replace(/"/g, '') : null;
        """)

        if not token:
            # another common way
            token = driver.execute_script("return (webpackChunkdiscord_app.push([[''],{},e=>{m=[];for(let c in e.c)m.push(e.c[c])}]),m).find(m=>m?.exports?.default?.getToken!==void 0).exports.default.getToken()")

        account_line = f"{email}:{password}:{username}:{token or 'NO_TOKEN'}"
        with open("accounts.txt", "a", encoding="utf-8") as f:
            f.write(account_line + "\n")

        print(f"{Fore.GREEN}[{index}] SUCCESS → {account_line}")
        return account_line

    except Exception as e:
        print(f"{Fore.RED}[{index}] Error: {e}")
        return None
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass

def main():
    os.system("cls" if os.name == "nt" else "clear")
    print(BANNER)
    cfg = load_config()

    print(f"{Fore.WHITE}[1] Generate Accounts")
    print(f"{Fore.WHITE}[2] Exit")
    choice = input(f"\n{Fore.CYAN}Option → ").strip()

    if choice != "1":
        return

    count = int(input(f"{Fore.CYAN}Koyta account? → ") or "1")
    threads = min(int(cfg.get("threads", 1)), 4)  # max 4 as requested

    print(f"{Fore.MAGENTA}\nGenerating {count} accounts | threads={threads}\n")

    with ThreadPoolExecutor(max_workers=threads) as executor:
        futures = [executor.submit(create_account, cfg, i+1) for i in range(count)]
        for f in futures:
            f.result()

    print(f"\n{Fore.GREEN}Done. accounts.txt check koro.")
    input("Enter chapo exit...")

if __name__ == "__main__":
    main()
