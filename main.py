import os
import time
import json
import random
import string
import re
import requests
from concurrent.futures import ThreadPoolExecutor
from colorama import Fore, init
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains

init(autoreset=True)

BANNER = f"""
{Fore.MAGENTA}
██╗   ██╗███████╗███████╗██████╗ ███████╗██████╗ 
██║   ██║██╔════╝██╔════╝██╔══██╗██╔════╝██╔══██╗
██║   ██║█████╗  ███████╗██████╔╝█████╗  ██████╔╝
╚██╗ ██╔╝██╔══╝  ╚════██║██╔═══╝ ██╔══╝  ██╔══██╗
 ╚████╔╝ ███████╗███████║██║     ███████╗██║  ██║
  ╚═══╝  ╚══════╝╚══════╝╚═╝     ╚══════╝╚═╝  ╚═╝
{Fore.CYAN}          TOKEN GENERATOR  |  VESPER
{Fore.WHITE}"""

def load_config():
    if not os.path.exists("config.json"):
        with open("config.json", "w") as f:
            json.dump({
                "invite_code": "",
                "threads": 1,
                "headless": False,
                "proxy": ""
            }, f, indent=2)
    with open("config.json") as f:
        return json.load(f)

def random_string(length=12):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

def generate_username():
    # Clean usernames that Discord accepts
    adjectives = ["dark", "silent", "frozen", "neon", "shadow", "crystal", "void", "lunar", "storm", "blaze", "ghost", "cyber"]
    nouns = ["wolf", "fox", "raven", "blade", "hunter", "knight", "spirit", "reaper", "phoenix", "tiger"]
    return f"{random.choice(adjectives)}{random.choice(nouns)}{random.randint(10,99)}"

def generate_password():
    return random_string(10) + "X9!"

def create_temp_mail():
    """Create temp mail using mail.tm with multiple domain tries"""
    try:
        domains_resp = requests.get("https://api.mail.tm/domains", timeout=10)
        domains = domains_resp.json().get("hydra:member", [])
        if not domains:
            raise Exception("No domains available")
        
        # Try multiple domains
        random.shuffle(domains)
        for domain_obj in domains[:5]:
            domain = domain_obj["domain"]
            address = f"{random_string(10)}@{domain}"
            password = random_string(14)
            
            try:
                r = requests.post("https://api.mail.tm/accounts", 
                                  json={"address": address, "password": password},
                                  timeout=10)
                if r.status_code == 201:
                    token_r = requests.post("https://api.mail.tm/token",
                                           json={"address": address, "password": password},
                                           timeout=10)
                    if token_r.status_code == 200:
                        token = token_r.json()["token"]
                        return address, password, token
            except:
                continue
        raise Exception("Failed to create temp mail")
    except Exception as e:
        raise Exception(f"Temp mail error: {e}")

def wait_for_verification_link(mail_token, timeout=90):
    headers = {"Authorization": f"Bearer {mail_token}"}
    start = time.time()
    while time.time() - start < timeout:
        try:
            msgs = requests.get("https://api.mail.tm/messages", headers=headers, timeout=8).json()
            if msgs.get("hydra:totalItems", 0) > 0:
                msg_id = msgs["hydra:member"][0]["id"]
                full = requests.get(f"https://api.mail.tm/messages/{msg_id}", headers=headers, timeout=8).json()
                body = str(full.get("text", "")) + str(full.get("html", ""))
                
                # Multiple patterns for Discord verification
                patterns = [
                    r'https://click\.discord\.com/ls/click\?upn=[^\s"\'<>]+',
                    r'https://discord\.com/verify[^\s"\'<>]+',
                    r'https://discordapp\.com/verify[^\s"\'<>]+'
                ]
                for pattern in patterns:
                    match = re.search(pattern, body)
                    if match:
                        return match.group(0)
        except:
            pass
        time.sleep(2.5)
    return None

def create_account(cfg, index=0):
    print(f"{Fore.YELLOW}[{index}] Starting...")
    driver = None
    try:
        email, mail_pass, mail_token = create_temp_mail()
        username = generate_username()
        password = generate_password()
        print(f"{Fore.CYAN}[{index}] Email: {email}")
        print(f"{Fore.CYAN}[{index}] Username: {username}")

        options = uc.ChromeOptions()
        if cfg.get("headless"):
            options.add_argument("--headless=new")
        if cfg.get("proxy"):
            options.add_argument(f'--proxy-server={cfg["proxy"]}')
        
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        
        driver = uc.Chrome(options=options, use_subprocess=True)
        driver.set_window_size(480, 750)
        
        driver.get("https://discord.com/register")
        time.sleep(1.5)

        wait = WebDriverWait(driver, 15)

        # Email
        email_input = wait.until(EC.presence_of_element_located((By.NAME, "email")))
        email_input.clear()
        email_input.send_keys(email)
        time.sleep(0.3)

        # Display name
        try:
            display = driver.find_element(By.NAME, "global_name")
            display.clear()
            display.send_keys(username)
        except:
            pass

        # Username
        user_input = driver.find_element(By.NAME, "username")
        user_input.clear()
        user_input.send_keys(username)
        time.sleep(0.2)

        # Password
        pass_input = driver.find_element(By.NAME, "password")
        pass_input.clear()
        pass_input.send_keys(password)
        time.sleep(0.3)

        # === FIXED 18+ DATE OF BIRTH ===
        try:
            # Month - January to December
            month_select = Select(wait.until(EC.presence_of_element_located(
                (By.XPATH, "//select[contains(@aria-label,'Month') or contains(@id,'month') or contains(@name,'month')]")
            )))
            month_select.select_by_index(random.randint(1, 12))
            
            # Day
            day_select = Select(driver.find_element(
                By.XPATH, "//select[contains(@aria-label,'Day') or contains(@id,'day') or contains(@name,'day')]"
            ))
            day_select.select_by_index(random.randint(1, 28))
            
            # Year - 1990 to 2005 (18+ guaranteed)
            year_select = Select(driver.find_element(
                By.XPATH, "//select[contains(@aria-label,'Year') or contains(@id,'year') or contains(@name,'year')]"
            ))
            year_select.select_by_value(str(random.randint(1990, 2005)))
            
            print(f"{Fore.GREEN}[{index}] DOB set (18+)")
        except Exception as e:
            print(f"{Fore.RED}[{index}] DOB error: {e}")
            # Fallback: try clicking and typing
            try:
                selects = driver.find_elements(By.TAG_NAME, "select")
                if len(selects) >= 3:
                    Select(selects[0]).select_by_index(random.randint(1, 12))
                    Select(selects[1]).select_by_index(random.randint(1, 28))
                    Select(selects[2]).select_by_value(str(random.randint(1990, 2005)))
            except:
                pass

        time.sleep(0.5)

        # Submit
        try:
            submit = driver.find_element(By.XPATH, "//button[@type='submit']")
            submit.click()
        except:
            pass

        print(f"{Fore.YELLOW}[{index}] CAPTCHA appearing... Solve it manually (40 seconds)")
        time.sleep(40)

        # Wait a bit more after captcha
        time.sleep(3)

        # Email verification
        print(f"{Fore.CYAN}[{index}] Waiting for verification email...")
        link = wait_for_verification_link(mail_token, timeout=80)
        if link:
            driver.get(link)
            print(f"{Fore.GREEN}[{index}] Email verified successfully")
            time.sleep(3)
        else:
            print(f"{Fore.RED}[{index}] Verification link not found")

        # Optional server join
        if cfg.get("invite_code"):
            try:
                driver.get(f"https://discord.com/invite/{cfg['invite_code']}")
                time.sleep(2.5)
                join_btn = wait.until(EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(.,'Accept Invite') or contains(.,'Join') or contains(.,'Continue')]")
                ))
                join_btn.click()
                print(f"{Fore.GREEN}[{index}] Joined server")
                time.sleep(2)
            except:
                print(f"{Fore.YELLOW}[{index}] Could not join server")

        # Extract token
        token = None
        try:
            token = driver.execute_script("""
                let token = localStorage.getItem('token');
                if (token) return token.replace(/"/g, '');
                return null;
            """)
        except:
            pass

        if not token:
            try:
                token = driver.execute_script("""
                    return window.localStorage.token ? window.localStorage.token.replace(/"/g,'') : null;
                """)
            except:
                pass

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

    try:
        choice = input(f"\n{Fore.CYAN}Option → ").strip()
    except RuntimeError:
        choice = "1"
        print(f"{Fore.YELLOW}No console input detected, starting generation...")

    if choice != "1":
        return

    try:
        count_str = input(f"{Fore.CYAN}How many accounts? → ").strip()
        count = int(count_str) if count_str else 1
    except (RuntimeError, ValueError):
        count = 1
        print(f"{Fore.YELLOW}Defaulting to 1 account")

    threads = min(int(cfg.get("threads", 1)), 3)

    print(f"{Fore.MAGENTA}\nGenerating {count} account(s) | Threads: {threads}\n")

    with ThreadPoolExecutor(max_workers=threads) as executor:
        futures = [executor.submit(create_account, cfg, i+1) for i in range(count)]
        for f in futures:
            f.result()

    print(f"\n{Fore.GREEN}Done. Check accounts.txt")
    
    try:
        input("Press Enter to exit...")
    except RuntimeError:
        time.sleep(6)

if __name__ == "__main__":
    main()
