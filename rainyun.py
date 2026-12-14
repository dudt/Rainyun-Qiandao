import logging
import os
import random
import time
import sys
import threading
import json
import hashlib
import re
import subprocess
from datetime import datetime, timedelta
from urllib.parse import urlparse

logger = logging.getLogger(__name__)
timeout = int(os.getenv("TIMEOUT", "15000")) // 1000
debug = os.getenv("DEBUG", "false").lower() == "true"
linux = os.getenv("LINUX_MODE", "true").lower() == "true" or os.path.exists("/.dockerenv")
user = os.getenv("RAINYUN_USER", "username").split("|")[0]
pwd = os.getenv("RAINYUN_PASS", "password").split("|")[0]

selenium_modules = None

def import_selenium_modules():
    global selenium_modules
    if selenium_modules is None:
        from selenium import webdriver
        from selenium.webdriver import ActionChains
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
        from selenium.webdriver.chrome.webdriver import WebDriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.support.wait import WebDriverWait
        from selenium.common.exceptions import (
            ElementClickInterceptedException,
            NoSuchElementException,
            StaleElementReferenceException,
            TimeoutException,
        )
        
        selenium_modules = {
            'webdriver': webdriver,
            'ActionChains': ActionChains,
            'Options': Options,
            'Service': Service,
            'WebDriver': WebDriver,
            'By': By,
            'EC': EC,
            'WebDriverWait': WebDriverWait,
            'TimeoutException': TimeoutException,
            'NoSuchElementException': NoSuchElementException,
            'ElementClickInterceptedException': ElementClickInterceptedException,
            'StaleElementReferenceException': StaleElementReferenceException,
        }
    return selenium_modules

def unload_selenium_modules():
    global selenium_modules
    if selenium_modules is not None:
        modules_to_remove = [
            'selenium',
            'selenium.webdriver',
            'selenium.webdriver.chrome',
            'selenium.webdriver.chrome.options',
            'selenium.webdriver.chrome.service',
            'selenium.webdriver.chrome.webdriver',
            'selenium.webdriver.common',
            'selenium.webdriver.common.by',
            'selenium.webdriver.support',
            'selenium.webdriver.support.expected_conditions',
            'selenium.webdriver.support.wait',
            'selenium.common',
            'selenium.common.exceptions'
        ]
        
        for module in modules_to_remove:
            if module in sys.modules:
                del sys.modules[module]
        
        selenium_modules = None

def setup_sigchld_handler():
    import signal
    
    def sigchld_handler(signum, frame):
        while True:
            try:
                pid, status = os.waitpid(-1, os.WNOHANG)
                if pid == 0:
                    break
            except ChildProcessError:
                break
            except Exception:
                break
    
    if os.name == 'posix':
        signal.signal(signal.SIGCHLD, sigchld_handler)
        logger.info("已设置子进程自动回收机制")

def cleanup_zombie_processes():
    try:
        if os.name == 'posix':
            try:
                result = subprocess.run(['pgrep', '-f', 'chrome|chromedriver'], 
                                      capture_output=True, text=True, timeout=5)
                if result.stdout:
                    pids = result.stdout.strip().split('\n')
                    zombie_count = 0
                    
                    for pid in pids:
                        if pid:
                            try:
                                stat_result = subprocess.run(['ps', '-p', pid, '-o', 'stat='], 
                                                           capture_output=True, text=True, timeout=2)
                                if 'Z' in stat_result.stdout:
                                    zombie_count += 1
                            except:
                                pass
                    
                    if zombie_count > 0:
                        logger.info(f"检测到 {zombie_count} 个僵尸进程")
                        subprocess.run(['pkill', '-9', '-f', 'chrome.*--type='], 
                                     timeout=5, stderr=subprocess.DEVNULL)
            except:
                pass
    except Exception as e:
        logger.debug(f"僵尸进程清理失败: {e}")

def get_random_user_agent(account_id: str) -> str:
    import datetime
    base_date = datetime.date(2022, 3, 29)
    base_version = 100
    days_diff = (datetime.date.today() - base_date).days
    current_ver = base_version + (days_diff // 32)
    
    user_agents = [
        f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{current_ver}.0.0.0 Safari/537.36",
        f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{current_ver-1}.0.0.0 Safari/537.36",
        f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{current_ver-2}.0.0.0 Safari/537.36",
    ]
    
    account_hash = hashlib.md5(account_id.encode()).hexdigest()
    seed = int(account_hash[:8], 16)
    rng = random.Random(seed)
    return rng.choice(user_agents)

def generate_fingerprint_script(account_id: str):
    account_hash = hashlib.md5(account_id.encode()).hexdigest()
    seed = int(account_hash[:8], 16)
    rng = random.Random(seed)
    
    webgl_vendors = [
        ("Intel Inc.", "Intel Iris Xe Graphics"),
        ("Intel Inc.", "Intel UHD Graphics 770"),
        ("NVIDIA Corporation", "NVIDIA GeForce RTX 4070/PCIe/SSE2"),
        ("NVIDIA Corporation", "NVIDIA GeForce RTX 3060/PCIe/SSE2"),
        ("AMD", "AMD Radeon RX 7800 XT"),
    ]
    vendor, renderer = rng.choice(webgl_vendors)
    
    hardware_concurrency = rng.choice([4, 6, 8, 12, 16])
    device_memory = rng.choice([8, 16, 32])
    languages = [["zh-CN", "zh"], ["zh-CN", "en-US"]]
    language = rng.choice(languages)
    canvas_noise_seed = rng.randint(1, 1000000)
    audio_noise = rng.uniform(0.00001, 0.0001)
    plugins_length = rng.randint(0, 5)
    
    fingerprint_script = f"""
    (function() {{
        'use strict';
        
        const getParameterProxyHandler = {{
            apply: function(target, thisArg, args) {{
                const param = args[0];
                if (param === 37445) return '{vendor}';
                if (param === 37446) return '{renderer}';
                return Reflect.apply(target, thisArg, args);
            }}
        }};
        
        try {{
            const originalGetParameter = WebGLRenderingContext.prototype.getParameter;
            WebGLRenderingContext.prototype.getParameter = new Proxy(originalGetParameter, getParameterProxyHandler);
        }} catch(e) {{}}
        
        try {{
            const originalGetParameter2 = WebGL2RenderingContext.prototype.getParameter;
            WebGL2RenderingContext.prototype.getParameter = new Proxy(originalGetParameter2, getParameterProxyHandler);
        }} catch(e) {{}}
        
        const noiseSeed = {canvas_noise_seed};
        function seededRandom(seed) {{
            const x = Math.sin(seed) * 10000;
            return x - Math.floor(x);
        }}
        
        const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
        HTMLCanvasElement.prototype.toDataURL = function(type, quality) {{
            const canvas = this;
            const ctx = canvas.getContext('2d');
            if (ctx) {{
                const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
                const data = imageData.data;
                for (let i = 0; i < data.length; i += 4) {{
                    if (seededRandom(noiseSeed + i) < 0.01) {{
                        data[i] = data[i] ^ 1;
                        data[i+1] = data[i+1] ^ 1;
                    }}
                }}
                ctx.putImageData(imageData, 0, 0);
            }}
            return originalToDataURL.apply(this, arguments);
        }};
        
        const audioNoise = {audio_noise};
        if (window.OfflineAudioContext) {{
            const originalGetChannelData = AudioBuffer.prototype.getChannelData;
            AudioBuffer.prototype.getChannelData = function(channel) {{
                const result = originalGetChannelData.call(this, channel);
                for (let i = 0; i < result.length; i += 100) {{
                    const noise = Math.sin({canvas_noise_seed} + i) * audioNoise;
                    result[i] = result[i] + noise;
                }}
                return result;
            }};
        }}
        
        Object.defineProperty(navigator, 'hardwareConcurrency', {{ get: () => {hardware_concurrency} }});
        Object.defineProperty(navigator, 'deviceMemory', {{ get: () => {device_memory} }});
        Object.defineProperty(navigator, 'languages', {{ get: () => {language} }});
        Object.defineProperty(navigator, 'language', {{ get: () => '{language[0]}' }});
        Object.defineProperty(navigator, 'plugins', {{
            get: () => {{
                return {{ length: {plugins_length}, item: () => null, namedItem: () => null, refresh: () => {{}}, [Symbol.iterator]: function* () {{}} }};
            }}
        }});
        Object.defineProperty(navigator, 'webdriver', {{ get: () => undefined }});
        window.chrome = {{ runtime: {{}}, loadTimes: function() {{}}, csi: function() {{}}, app: {{}} }};
    }})();
    """
    return fingerprint_script

def resolve_chromedriver_path():
    import shutil

    env_path = os.getenv("CHROMEDRIVER_PATH", "").strip()
    if env_path:
        if os.path.isfile(env_path):
            return env_path
        resolved = shutil.which(env_path)
        if resolved:
            return resolved

    docker_path = "/usr/bin/chromedriver"
    if os.path.exists(docker_path):
        return docker_path

    return None

def init_selenium(account_id: str, proxy: str = None):
    modules = import_selenium_modules()
    webdriver = modules['webdriver']
    Options = modules['Options']
    Service = modules['Service']

    ops = Options()
    clean_browser = os.getenv("CLEAN_BROWSER", "true").lower() != "false"

    if clean_browser:
        # Cap 会检测 Selenium/CDP/stealth 篡改：干净模式保留真实浏览器特征，
        # 关闭 automation 标志，不注入 stealth，也不做 canvas/WebGL 指纹伪造。
        ops.add_argument("--disable-blink-features=AutomationControlled")
        ops.add_experimental_option("excludeSwitches", ["enable-automation"])
        ops.add_experimental_option("useAutomationExtension", False)

    ops.add_argument("--no-sandbox")
    ops.add_argument("--disable-dev-shm-usage")
    if not clean_browser:
        ops.add_argument("--disable-extensions")
        ops.add_argument("--disable-plugins")

    if proxy:
        ops.add_argument(f"--proxy-server=http://{proxy}")
        logger.info(f"浏览器已配置代理: {proxy}")

    if clean_browser:
        # 使用 Chrome 原生 UA；Cap 对伪造 UA 的权重很高
        logger.info("使用 Chrome 原生 User-Agent（CLEAN_BROWSER=true）")
    else:
        user_agent = get_random_user_agent(account_id)
        ops.add_argument(f"--user-agent={user_agent}")
        logger.info(f"使用 User-Agent: {user_agent[:50]}...")

    if debug:
        ops.add_experimental_option("detach", True)

    ops.add_argument("--window-size=1280,900" if clean_browser else "--window-size=1920,1080")

    if linux:
        if not clean_browser:
            ops.add_argument("--headless")
            ops.add_argument("--disable-gpu")
        elif not os.environ.get("DISPLAY"):
            logger.warning("CLEAN_BROWSER 在 Linux 下需要 DISPLAY/Xvfb，当前未检测到 DISPLAY")

    chromedriver_path = resolve_chromedriver_path()
    if chromedriver_path:
        logger.info(f"使用 ChromeDriver: {chromedriver_path}")
        service = Service(chromedriver_path)
    else:
        logger.info("使用 Selenium Manager 自动管理 ChromeDriver")
        service = Service()

    return webdriver.Chrome(service=service, options=ops)

MODAL_CONFIRM_LOCATORS = (
    ("xpath", "//footer[contains(@id,'modal') and contains(@id,'footer')]//button[contains(normalize-space(.), '确认')]"),
    ("xpath", "//button[contains(normalize-space(.), '确认') and contains(@class,'btn')]"),
)


def _find_visible_tcaptcha_iframe(driver):
    modules = import_selenium_modules()
    By = modules['By']
    try:
        iframes = driver.find_elements(By.CSS_SELECTOR, "iframe[id^='tcaptcha_iframe']")
    except Exception:
        return None
    for fr in iframes:
        try:
            if fr.is_displayed() and fr.size.get("width", 0) > 0 and fr.size.get("height", 0) > 0:
                return fr
        except Exception:
            continue
    return None


def dismiss_modal_confirm(driver, timeout):
    modules = import_selenium_modules()
    WebDriverWait = modules['WebDriverWait']
    EC = modules['EC']
    By = modules['By']
    TimeoutException = modules['TimeoutException']

    wait = WebDriverWait(driver, min(timeout, 5))
    try:
        confirm = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, MODAL_CONFIRM_LOCATORS[0][1])
            )
        )
        try:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", confirm)
        except Exception:
            pass
        time.sleep(0.2)
        confirm.click()
        logger.info("已关闭弹窗：确认")
        time.sleep(0.5)
        return True
    except TimeoutException:
        return False
    except Exception:
        try:
            confirm = driver.find_element(By.XPATH, MODAL_CONFIRM_LOCATORS[1][1])
            driver.execute_script("arguments[0].click();", confirm)
            logger.info("已关闭弹窗：确认")
            time.sleep(0.5)
            return True
        except Exception:
            return False

def wait_captcha_or_modal(driver, timeout):
    modules = import_selenium_modules()
    WebDriverWait = modules['WebDriverWait']
    TimeoutException = modules['TimeoutException']

    def _detect(d):
        if _is_checkin_completed(d):
            return "done"
        if _find_visible_element(d, CAP_CAPTCHA_DIALOG_LOCATORS):
            return "cap"
        if _find_visible_tcaptcha_iframe(d):
            return "captcha"
        btn = _find_visible_element(d, MODAL_CONFIRM_LOCATORS)
        if btn is not None and btn.is_enabled():
            try:
                driver.execute_script("arguments[0].click();", btn)
                logger.info("已关闭弹窗：确认")
                time.sleep(0.5)
                return "modal"
            except Exception:
                return False
        return False

    try:
        return WebDriverWait(driver, min(max(timeout, 10), 20)).until(_detect)
    except TimeoutException:
        return "none"

def save_cookies(driver, account_id):
    if not account_id:
        return
    os.makedirs("temp/cookies", exist_ok=True)
    account_hash = hashlib.md5(account_id.encode()).hexdigest()[:16]
    cookie_path = os.path.join("temp", "cookies", f"{account_hash}.json")
    
    try:
        cookies = driver.get_cookies()
        with open(cookie_path, 'w', encoding='utf-8') as f:
            json.dump(cookies, f, ensure_ascii=False)
        logger.info("Cookie 已保存到本地")
    except Exception as e:
        logger.warning(f"保存 Cookie 失败: {e}")

def load_cookies(driver, account_id):
    if not account_id:
        return False
    account_hash = hashlib.md5(account_id.encode()).hexdigest()[:16]
    cookie_path = os.path.join("temp", "cookies", f"{account_hash}.json")
    
    if not os.path.exists(cookie_path):
        logger.info("未找到本地 Cookie，将使用账号密码登录")
        return False
    
    try:
        with open(cookie_path, 'r', encoding='utf-8') as f:
            cookies = json.load(f)
        
        driver.get("https://app.rainyun.com/")
        time.sleep(1)
        
        for cookie in cookies:
            if 'expiry' in cookie:
                cookie['expiry'] = int(cookie['expiry'])
            try:
                driver.add_cookie(cookie)
            except Exception:
                pass
        
        logger.info("已加载本地 Cookie")
        return True
    except Exception as e:
        logger.warning(f"加载 Cookie 失败: {e}")
        return False

def process_captcha(driver, wait, max_retries=10, _attempt=0):
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.wait import WebDriverWait
    from selenium.common.exceptions import TimeoutException
    import ICR
    
    try:
        wait.until(EC.presence_of_element_located((By.ID, "slideBg")))
    except TimeoutException:
        logger.info("未检测到可处理验证码内容，跳过验证码处理")
        return

    download_captcha_img(driver, wait)
    
    positions = ICR.find_part_positions("temp/captcha.jpg", "temp/sprite.jpg", 'template')
    
    if positions:
        logger.info(f"识别到 {len(positions)} 个图案位置")
        
        for i, (x, y) in enumerate(positions):
            logger.info(f"图案 {i + 1} 位于 ({int(x)}, {int(y)})")
            slideBg = wait.until(EC.visibility_of_element_located((By.XPATH, '//*[@id="slideBg"]')))
            style = slideBg.get_attribute("style")
            
            import re
            bg_width = float(re.search(r'width:\s*([\d.]+)px', style).group(1))
            bg_height = float(re.search(r'height:\s*([\d.]+)px', style).group(1))
            
            import cv2
            captcha = cv2.imread("temp/captcha.jpg")
            raw_w, raw_h = captcha.shape[1], captcha.shape[0]
            
            final_x = int(x / raw_w * bg_width - bg_width / 2)
            final_y = int(y / raw_h * bg_height - bg_height / 2)
            
            from selenium.webdriver import ActionChains
            ActionChains(driver).move_to_element_with_offset(slideBg, final_x, final_y).click().perform()
        
        confirm = wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="tcStatus"]/div[2]/div[2]/div/div')))
        logger.info("提交验证码")
        confirm.click()
        time.sleep(5)
        result = wait.until(EC.visibility_of_element_located((By.XPATH, '//*[@id="tcOperation"]')))
        if result.get_attribute("class") == 'tc-opera pointer show-success':
            logger.info("验证码通过")
            return
        else:
            logger.error("验证码未通过，正在重试")
    else:
        logger.error("验证码识别失败，正在重试")

    if _attempt >= max_retries:
        raise RuntimeError(f"验证码连续 {max_retries + 1} 次尝试仍未通过")
    
    reload = wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="reload"]')))
    time.sleep(5)
    reload.click()
    time.sleep(5)
    process_captcha(driver, wait, max_retries=max_retries, _attempt=_attempt + 1)

def download_captcha_img(driver, wait):
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.wait import WebDriverWait
    
    if os.path.exists("temp"):
        for filename in os.listdir("temp"):
            file_path = os.path.join("temp", filename)
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.remove(file_path)
    
    try:
        current_ua = driver.execute_script("return navigator.userAgent;")
    except Exception:
        current_ua = None
    
    slideBg = wait.until(EC.visibility_of_element_located((By.XPATH, '//*[@id="slideBg"]')))
    img1_style = slideBg.get_attribute("style")
    img1_url = get_url_from_style(img1_style)
    logger.info("开始下载验证码图片(1): " + img1_url)
    download_image(img1_url, "captcha.jpg", user_agent=current_ua)
    
    sprite = wait.until(EC.visibility_of_element_located((By.XPATH, '//*[@id="instruction"]/div/img')))
    img2_url = sprite.get_attribute("src")
    logger.info("开始下载验证码图片(2): " + img2_url)
    download_image(img2_url, "sprite.jpg", user_agent=current_ua)

def download_image(url, filename, user_agent=None):
    import requests
    
    os.makedirs("temp", exist_ok=True)
    
    headers = {}
    if user_agent:
        headers['User-Agent'] = user_agent
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            path = os.path.join("temp", filename)
            with open(path, "wb") as f:
                f.write(response.content)
            return True
        else:
            logger.error(f"下载图片失败！状态码: {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"下载图片异常: {e}")
        return False

def get_url_from_style(style):
    import re
    return re.search(r'url\(["\']?(.*?)["\']?\)', style).group(1)

DAILY_TASK_LOCATORS = (
    ("css", "button.daily-check-in-task"),
    ("xpath", "//button[contains(@class,'daily-check-in-task') or (.//span[contains(., '每日签到')] and @aria-haspopup='dialog')]"),
)

LOGIN_BUTTON_LOCATORS = (
    ("css", "form.auth-login-form button[type='submit']"),
    ("xpath", "//form//button[@type='submit' and (contains(normalize-space(.), '登 录') or contains(normalize-space(.), '登录'))]"),
    ("xpath", '//*[@id="app"]/div[1]/div[1]/div/div[2]/fade/div/div/span/form/button'),
)

POINTS_LOCATORS = (
    ("xpath", "//h3[.//a[contains(@href, 'withdraw')] or .//small[contains(., '提现')]]"),
    ("xpath", "//p[contains(@class,'card-text')]//h3[contains(., '分')]"),
    ("xpath", '//*[@id="app"]/div[1]/div[3]/div[2]/div/div/div[2]/div[1]/div[1]/div/p/div/h3'),
)

REWARD_BUTTON_LOCATORS = {
    "point": (
        ("xpath", "//div[contains(@class,'daily-check-in__rewards')]//button[contains(@class,'daily-check-in__reward')][.//span[contains(@class,'daily-check-in__icon--point')] or contains(., '500 积分') or contains(., '积分')]"),
        ("css", ".daily-check-in__rewards .daily-check-in__reward"),
    ),
    "ticket": (
        ("xpath", "//div[contains(@class,'daily-check-in__rewards')]//button[contains(@class,'daily-check-in__reward')][.//span[contains(@class,'daily-check-in__icon--ticket')] or contains(., '抽奖券')]"),
    ),
}

# 2026-12 起雨云把提交任务的人机验证从腾讯 tcaptcha 换成了 Cap（cap.rainyun.cn）。
# Cap 是一个 Web Component（cap-widget），内部使用 Shadow DOM + Web Worker 做 PoW，
# 不再是 iframe，所以旧的 tcaptcha 检测逻辑完全看不到它。
CAP_CAPTCHA_DIALOG_LOCATORS = (
    ("css", ".cap-captcha-dialog"),
    ("css", "body .modal-dialog.cap-captcha-dialog"),
)

CAP_WIDGET_LOCATORS = (
    ("css", ".cap-captcha-dialog cap-widget"),
    ("css", "cap-widget"),
)


def _to_selenium_by(kind: str):
    modules = import_selenium_modules()
    By = modules['By']
    return By.CSS_SELECTOR if kind == "css" else By.XPATH


def _find_visible_element(driver, locators):
    for kind, selector in locators:
        by = _to_selenium_by(kind)
        try:
            elements = driver.find_elements(by, selector)
        except Exception:
            continue
        for el in elements:
            try:
                if el.is_displayed():
                    return el
            except Exception:
                continue
    return None


def _find_any_element(driver, locators):
    for kind, selector in locators:
        by = _to_selenium_by(kind)
        try:
            elements = driver.find_elements(by, selector)
        except Exception:
            continue
        if elements:
            return elements[0]
    return None


def _wait_first_visible(driver, timeout, locators):
    modules = import_selenium_modules()
    WebDriverWait = modules['WebDriverWait']
    return WebDriverWait(driver, timeout).until(lambda d: _find_visible_element(d, locators))


def _cap_widget_state(driver):
    """读取 Cap 组件状态：是否存在、是否已拿到 token、内部状态机当前状态。"""
    script = """
        const dialog = document.querySelector('.cap-captcha-dialog');
        const host = (dialog && dialog.querySelector('cap-widget')) || document.querySelector('cap-widget');
        if (!host) { return {present: false, token: null, state: null}; }
        let state = null;
        try {
            const root = host.shadowRoot;
            const box = root && root.querySelector('.captcha');
            state = box ? box.getAttribute('data-state') : null;
        } catch (e) {}
        return {present: true, token: host.token || null, state: state};
    """
    try:
        result = driver.execute_script(script)
    except Exception:
        return {"present": False, "token": None, "state": None}
    if not isinstance(result, dict):
        return {"present": False, "token": None, "state": None}
    return result


def _start_cap_captcha(driver, widget):
    """点击 Cap 组件的 Shadow DOM 触发按钮（.captcha-trigger）。

    注意：直接调用 host.solve() 在部分环境会被 Cap 判定为自动化；雨云当前是
    点击触发模式，必须模拟点击 .captcha-trigger 才会走正常的人机验证流程。
    """
    script = """
        const host = arguments[0];
        if (!host) { return 'no-host'; }
        const root = host.shadowRoot;
        if (!root) { return 'no-shadow-root'; }
        const trigger = root.querySelector('.captcha-trigger');
        if (!trigger) { return 'no-trigger'; }
        if (trigger.hasAttribute('disabled')) { return 'disabled'; }
        trigger.click();
        return 'clicked';
    """
    try:
        return driver.execute_script(script, widget) or "unknown"
    except Exception:
        return "error"


def solve_cap_captcha(driver, timeout, logger_adapter=None):
    """等待并完成 Cap 人机验证，成功后返回 True。"""
    modules = import_selenium_modules()
    WebDriverWait = modules['WebDriverWait']
    TimeoutException = modules['TimeoutException']

    widget = _find_visible_element(driver, CAP_WIDGET_LOCATORS)
    if widget is None:
        try:
            widget = _wait_first_visible(driver, min(max(timeout, 5), 15), CAP_WIDGET_LOCATORS)
        except TimeoutException:
            return False
    if widget is None:
        return False

    def _ensure_started(d):
        info = _cap_widget_state(d)
        if info.get("token"):
            return "token"
        current_widget = _find_visible_element(d, CAP_WIDGET_LOCATORS)
        if current_widget is None:
            return False
        state = _start_cap_captcha(d, current_widget)
        if state == "clicked":
            return "clicked"
        return False

    try:
        started = WebDriverWait(driver, 10).until(_ensure_started)
    except TimeoutException:
        return False
    if started == "clicked" and logger_adapter:
        logger_adapter.info("已点击 Cap 验证按钮，等待浏览器完成工作量证明...")

    def _outcome(d):
        info = _cap_widget_state(d)
        if not info:
            return False
        if info.get("token"):
            return "token"
        if info.get("state") == "error":
            return "error"
        return False

    try:
        outcome = WebDriverWait(driver, max(timeout * 2, 45)).until(_outcome)
    except TimeoutException:
        return False
    if outcome == "error":
        if logger_adapter:
            logger_adapter.warning("Cap 验证组件返回错误（可能被识别为自动化浏览器）")
        return False

    # 拿到 token 后弹窗会在 800ms 左右关闭，随后前端自动带 cap_token 重试提交
    try:
        WebDriverWait(driver, 5).until(
            lambda d: _find_visible_element(d, CAP_CAPTCHA_DIALOG_LOCATORS) is None
        )
    except TimeoutException:
        pass
    return True


def _click_safely(driver, element, modal_timeout=1):
    modules = import_selenium_modules()
    ElementClickInterceptedException = modules['ElementClickInterceptedException']

    try:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    except Exception:
        pass

    try:
        element.click()
        return
    except ElementClickInterceptedException:
        dismiss_modal_confirm(driver, modal_timeout)
        try:
            element.click()
            return
        except Exception:
            pass
    except Exception:
        pass

    driver.execute_script("arguments[0].click();", element)


def _is_login_url(url: str) -> bool:
    if not url:
        return False
    return "/auth/login" in (urlparse(url).path or "")


def _is_logged_in_url(url: str) -> bool:
    if not url:
        return False
    path = urlparse(url).path or ""
    return "/auth/login" not in path and ("/dashboard" in path or "/account" in path)


def _is_earn_url(url: str) -> bool:
    if not url:
        return False
    return "/account/reward/earn" in (urlparse(url).path or "")


def wait_for_earn_or_login(driver, timeout, has_cookies=False):
    modules = import_selenium_modules()
    By = modules['By']

    end_time = time.time() + max(timeout, 10)
    login_seen_at = None
    grace_seconds = min(4.0, max(2.0, timeout / 3.0))

    while time.time() < end_time:
        current_url = driver.current_url or ""
        if not _is_login_url(current_url):
            if _find_visible_element(driver, DAILY_TASK_LOCATORS):
                return "earn"
            login_seen_at = None
        else:
            login_fields = []
            try:
                login_fields = driver.find_elements(By.NAME, "login-field")
            except Exception:
                pass
            if any(el.is_displayed() for el in login_fields):
                if not has_cookies:
                    return "login"
                if login_seen_at is None:
                    login_seen_at = time.time()
                elif time.time() - login_seen_at >= grace_seconds:
                    return "login"
        time.sleep(0.3)

    return "login" if _is_login_url(driver.current_url or "") else "earn"


def _is_checkin_completed(driver):
    modules = import_selenium_modules()
    By = modules['By']

    try:
        titles = driver.find_elements(By.CSS_SELECTOR, ".daily-check-in__title")
        for title in titles:
            if title.is_displayed() and "今日已签到" in (title.text or ""):
                return True
    except Exception:
        pass

    # 提交成功但父组件状态还没刷新时，弹窗内部会立刻显示“已领取 xxx，明天再来”
    try:
        statuses = driver.find_elements(By.CSS_SELECTOR, ".daily-check-in__status")
        for status_el in statuses:
            if not status_el.is_displayed():
                continue
            text = " ".join((status_el.text or status_el.get_attribute("textContent") or "").split())
            if "已领取" in text or "明天再来" in text:
                return True
    except Exception:
        pass

    daily_btn = _find_any_element(driver, DAILY_TASK_LOCATORS)
    if daily_btn is not None:
        try:
            text = " ".join((daily_btn.get_attribute("textContent") or "").split())
            if "已完成" in text:
                return True
        except Exception:
            pass

    return False


def _collect_checkin_diagnostics(driver):
    """签到超时时收集现场信息，方便定位是验证码未过还是接口报错。"""
    parts = []
    try:
        parts.append(f"url={driver.current_url}")
    except Exception:
        pass

    try:
        cap_present = _find_visible_element(driver, CAP_CAPTCHA_DIALOG_LOCATORS) is not None
        parts.append(f"cap_dialog={cap_present}")
    except Exception:
        pass

    try:
        text = driver.execute_script(
            "const el = document.querySelector('.daily-check-in') || document.body;"
            "return el ? (el.innerText || '').replace(/\\s+/g, ' ').slice(0, 300) : '';"
        )
        if text:
            parts.append(f"text={text}")
    except Exception:
        pass

    try:
        modules = import_selenium_modules()
        By = modules['By']
        toasts = driver.find_elements(
            By.CSS_SELECTOR, ".Vue-Toastification__toast, .Vue-Toastification__toast-body, .toast-body"
        )
        toast_text = " ".join(
            " ".join((el.text or "").split()) for el in toasts if el.is_displayed()
        ).strip()
        if toast_text:
            parts.append(f"toast={toast_text[:200]}")
    except Exception:
        pass

    if debug:
        try:
            os.makedirs("temp", exist_ok=True)
            screenshot_path = os.path.join("temp", "checkin-failure.png")
            driver.save_screenshot(screenshot_path)
            parts.append(f"screenshot={screenshot_path}")
        except Exception:
            pass

    return " | ".join(parts)


def _close_checkin_modal(driver):
    modules = import_selenium_modules()
    By = modules['By']

    for selector in (".daily-check-in-modal button.close", ".daily-check-in-modal .close"):
        try:
            buttons = driver.find_elements(By.CSS_SELECTOR, selector)
            for btn in buttons:
                if btn.is_displayed() and btn.is_enabled():
                    _click_safely(driver, btn)
                    time.sleep(0.3)
                    return
        except Exception:
            continue


def extract_current_points(driver, timeout=5, required=True):
    modules = import_selenium_modules()
    WebDriverWait = modules['WebDriverWait']
    TimeoutException = modules['TimeoutException']

    el = None
    if timeout and timeout > 0:
        try:
            el = WebDriverWait(driver, timeout).until(lambda d: _find_any_element(d, POINTS_LOCATORS))
        except TimeoutException:
            if required:
                raise
            return None
    else:
        el = _find_any_element(driver, POINTS_LOCATORS)
        if el is None and required:
            raise ValueError("未找到积分显示元素")

    if el is None:
        return None

    points_raw = el.get_attribute("textContent") or el.text or ""
    digits = "".join(re.findall(r'\d+', points_raw))
    if not digits:
        if required:
            raise ValueError(f"无法解析积分数值: {points_raw!r}")
        return None
    return int(digits)


def perform_daily_checkin(driver, wait, timeout, logger_adapter, reward_choice=None):
    modules = import_selenium_modules()
    By = modules['By']
    WebDriverWait = modules['WebDriverWait']
    TimeoutException = modules['TimeoutException']

    raw_reward = (reward_choice or os.getenv("CHECKIN_REWARD", "point")).strip().lower()
    reward_key = "ticket" if raw_reward in ("ticket", "抽奖券") else "point"
    reward_label = "抽奖券 × 1" if reward_key == "ticket" else "500 积分"

    daily_btn = _wait_first_visible(driver, timeout, DAILY_TASK_LOCATORS)
    btn_text = " ".join((daily_btn.text or "").split())
    logger_adapter.info(f"签到按钮文字: [{btn_text}]")

    if "已完成" in btn_text:
        logger_adapter.info(f"今日已签到（按钮显示: {btn_text}）")
        return "already_done"

    points_before = extract_current_points(driver, timeout=1, required=False)

    logger_adapter.info("点击每日签到卡片，打开奖励选择弹窗")
    _click_safely(driver, daily_btn)

    wait.until(lambda d: any(el.is_displayed() for el in d.find_elements(By.CSS_SELECTOR, ".daily-check-in")))

    def _modal_ready(d):
        if _is_checkin_completed(d):
            return "done"
        reward_btn = _find_visible_element(d, REWARD_BUTTON_LOCATORS[reward_key])
        if reward_btn is not None and reward_btn.is_enabled():
            return reward_btn
        return False

    modal_state = WebDriverWait(driver, timeout).until(_modal_ready)
    if modal_state == "done":
        logger_adapter.info("今日已签到（弹窗显示已完成）")
        _close_checkin_modal(driver)
        return "already_done"

    logger_adapter.info(f"选择每日签到奖励: {reward_label}")
    _click_safely(driver, modal_state)

    state = wait_captcha_or_modal(driver, timeout)
    if state == "done":
        logger_adapter.info("每日签到已提交成功")
    elif state == "cap" and not _is_checkin_completed(driver):
        logger_adapter.info("检测到 Cap 人机验证，正在自动完成...")
        if not solve_cap_captcha(driver, timeout, logger_adapter):
            raise RuntimeError("Cap 人机验证未通过（超时）")
        logger_adapter.info("Cap 人机验证已通过，等待签到结果...")
    elif state == "captcha" and not _is_checkin_completed(driver):
        logger_adapter.info("处理验证码")
        try:
            captcha_iframe = WebDriverWait(driver, min(timeout, 5)).until(_find_visible_tcaptcha_iframe)
            driver.switch_to.frame(captcha_iframe)
            process_captcha(driver, wait)
        except TimeoutException:
            if not _is_checkin_completed(driver):
                raise
            logger_adapter.info("验证码已自动通过")
        finally:
            driver.switch_to.default_content()
    elif state == "captcha":
        logger_adapter.info("验证码已自动通过")
    else:
        logger_adapter.info("未触发验证码")

    try:
        WebDriverWait(driver, max(timeout, 20)).until(_is_checkin_completed)
    except TimeoutException:
        # 网络较慢时 Cap 弹窗可能在上一轮检测窗口之后才出现，这里补处理一次
        if _find_visible_element(driver, CAP_CAPTCHA_DIALOG_LOCATORS):
            logger_adapter.info("等待期间检测到 Cap 人机验证，补处理...")
            if solve_cap_captcha(driver, timeout, logger_adapter):
                try:
                    WebDriverWait(driver, max(timeout, 20)).until(_is_checkin_completed)
                except TimeoutException:
                    pass

        # 提交请求若被前端静默丢弃（按钮重新可用），再补点一次奖励按钮
        if not _is_checkin_completed(driver):
            retry_btn = _find_visible_element(driver, REWARD_BUTTON_LOCATORS[reward_key])
            if retry_btn is not None and retry_btn.is_enabled():
                logger_adapter.info("未检测到签到结果，重试点击奖励按钮...")
                _click_safely(driver, retry_btn)
                try:
                    WebDriverWait(driver, max(timeout, 20)).until(_is_checkin_completed)
                except TimeoutException:
                    pass

        if not _is_checkin_completed(driver):
            status_hint = ""
            try:
                title_el = _find_any_element(driver, (("css", ".daily-check-in__title"),))
                status_el = _find_any_element(driver, (("css", ".daily-check-in__status"),))
                status_hint = " ".join(
                    part.strip()
                    for part in (
                        title_el.text if title_el else "",
                        status_el.text if status_el else "",
                    )
                    if part and part.strip()
                )
            except Exception:
                pass
            diagnostics = _collect_checkin_diagnostics(driver)
            raise RuntimeError(
                f"每日签到提交后未检测到完成状态（{status_hint or '超时'}；{diagnostics}）"
            )

    logger_adapter.info(f"每日签到成功，已领取 {reward_label}")

    if reward_key == "point" and points_before is not None:
        def _points_updated(d):
            pts = extract_current_points(d, timeout=0, required=False)
            return pts is not None and pts != points_before

        try:
            WebDriverWait(driver, 3).until(_points_updated)
        except TimeoutException:
            pass
    else:
        time.sleep(1)

    _close_checkin_modal(driver)
    return "claimed"


def run_checkin(account_user=None, account_pwd=None):
    modules = import_selenium_modules()
    By = modules['By']
    EC = modules['EC']
    WebDriverWait = modules['WebDriverWait']
    TimeoutException = modules['TimeoutException']
    
    current_user = account_user or user
    current_pwd = account_pwd or pwd
    driver = None
    retry_stats = {'count': 0}

    masked_user = f"{current_user[:3]}***{current_user[-3:] if len(current_user) > 6 else current_user}"
    
    class PrefixAdapter(logging.LoggerAdapter):
        def process(self, msg, kwargs):
            return '[%s] %s' % (self.extra['prefix'], msg), kwargs

    logger_adapter = PrefixAdapter(logger, {'prefix': masked_user})
    
    try:
        logger_adapter.info(f"开始执行签到任务...")
        
        logger_adapter.info("初始化 Selenium（账号专属配置）")
        driver = init_selenium(current_user)

        clean_browser = os.getenv("CLEAN_BROWSER", "true").lower() != "false"
        if clean_browser:
            # Cap 会把 stealth/指纹脚本当成自动化特征：干净模式不注入它们，
            # 只清理 ChromeDriver 可能注入的 cdc_ / $cdc_ 全局标记。
            cleanup_js = """
            (function () {
              function clean() {
                try {
                  Object.keys(window).forEach(function (k) {
                    if (k.indexOf('cdc_') === 0 || k.indexOf('$cdc_') === 0) {
                      try { delete window[k]; } catch (e) {}
                    }
                  });
                } catch (e) {}
                try {
                  Object.keys(document).forEach(function (k) {
                    if (k.indexOf('cdc_') === 0 || k.indexOf('$cdc_') === 0) {
                      try { delete document[k]; } catch (e) {}
                    }
                  });
                } catch (e) {}
              }
              clean();
              setTimeout(clean, 0);
              setTimeout(clean, 100);
              setInterval(clean, 500);
              document.addEventListener('DOMContentLoaded', clean);
            })();
            """
            driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": cleanup_js})
            logger_adapter.info("干净浏览器模式：跳过 stealth/指纹脚本，仅清理 cdc_ 标记")
        else:
            with open("stealth.min.js", mode="r") as f:
                js = f.read()
            driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": js})

            fingerprint_js = generate_fingerprint_script(current_user)
            driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": fingerprint_js})
            logger_adapter.info("已注入浏览器指纹脚本（账号专属指纹）")
        
        wait = WebDriverWait(driver, timeout)
        
        has_cookies = load_cookies(driver, current_user)
        logger_adapter.info("正在跳转积分页...")
        driver.get("https://app.rainyun.com/account/reward/earn")
        page_state = wait_for_earn_or_login(driver, timeout, has_cookies=has_cookies)
        
        if page_state == "login" or _is_login_url(driver.current_url or ""):
            logger_adapter.info("Cookie 已失效，使用账号密码登录")
            
            try:
                username = wait.until(EC.visibility_of_element_located((By.NAME, 'login-field')))
                password = wait.until(EC.visibility_of_element_located((By.NAME, 'login-password')))
                login_button = _wait_first_visible(driver, timeout, LOGIN_BUTTON_LOCATORS)
                username.send_keys(current_user)
                password.send_keys(current_pwd)
                _click_safely(driver, login_button)
            except TimeoutException:
                logger_adapter.error("页面加载超时")
                return {
                    'status': False, 'msg': '页面加载超时', 'points': 0,
                    'username': masked_user,
                    'retries': retry_stats['count']
                }
            
            try:
                login_event = WebDriverWait(driver, timeout).until(
                    lambda d: _find_visible_tcaptcha_iframe(d)
                    or ("cap" if _find_visible_element(d, CAP_CAPTCHA_DIALOG_LOCATORS) else False)
                    or ("redirected" if _is_logged_in_url(d.current_url or "") else False)
                )
                if login_event == "cap":
                    logger_adapter.warning("触发 Cap 人机验证！")
                    if not solve_cap_captcha(driver, timeout, logger_adapter):
                        logger_adapter.warning("Cap 人机验证未自动通过")
                elif login_event != "redirected":
                    logger_adapter.warning("触发验证码！")
                    try:
                        driver.switch_to.frame(login_event)
                        process_captcha(driver, wait)
                    finally:
                        driver.switch_to.default_content()
                else:
                    logger_adapter.info("未触发验证码")
            except TimeoutException:
                logger_adapter.info("未触发验证码")
            
            try:
                WebDriverWait(driver, timeout).until(
                    lambda d: _is_logged_in_url(d.current_url or "")
                )
            except TimeoutException:
                pass
            dismiss_modal_confirm(driver, min(timeout, 3))
            
            if _is_logged_in_url(driver.current_url or ""):
                logger_adapter.info("登录成功！")
                save_cookies(driver, current_user)
                if not _is_earn_url(driver.current_url or ""):
                    driver.get("https://app.rainyun.com/account/reward/earn")
                    wait_for_earn_or_login(driver, timeout, has_cookies=True)
            else:
                logger_adapter.error(f"登录失败，当前页面: {driver.current_url}")
                return {
                    'status': False, 'msg': '登录失败', 'points': 0,
                    'username': masked_user,
                    'retries': retry_stats['count']
                }
        else:
            logger_adapter.info("Cookie 有效，免密登录成功！")
        
        if not _is_earn_url(driver.current_url or ""):
            driver.get("https://app.rainyun.com/account/reward/earn")
            wait_for_earn_or_login(driver, timeout, has_cookies=True)

        perform_daily_checkin(driver, wait, timeout, logger_adapter)

        current_points = extract_current_points(driver, timeout=timeout, required=True)
        logger_adapter.info(f"当前剩余积分: {current_points} | 约为 {current_points / 2000:.2f} 元")
        logger_adapter.info("签到任务执行成功！")
        return {
            'status': True,
            'msg': '签到成功',
            'points': current_points,
            'username': masked_user,
            'retries': retry_stats['count']
        }
            
    except Exception as e:
        logger_adapter.error(f"签到任务执行失败: {e}")
        import traceback
        logger_adapter.error(f"详细错误信息: {traceback.format_exc()}")
        return {
            'status': False,
            'msg': f'执行异常: {str(e)[:50]}...',
            'points': 0,
            'username': masked_user,
            'retries': retry_stats['count']
        }
    finally:
        if driver is not None:
            try:
                logger_adapter.info("正在关闭 WebDriver...")
                try:
                    driver.quit()
                    logger_adapter.info("WebDriver 已安全关闭")
                except Exception as e:
                    logger_adapter.error(f"关闭 WebDriver 时出错: {e}")
                
                time.sleep(1)
                
                try:
                    if hasattr(driver, 'service') and driver.service.process:
                        process = driver.service.process
                        pid = process.pid
                        
                        if os.name == 'posix' and pid:
                            try:
                                subprocess.run(['pkill', '-9', '-P', str(pid)], stderr=subprocess.DEVNULL)
                            except Exception:
                                pass

                        if process.poll() is None:
                            process.terminate()
                            try:
                                process.wait(timeout=2)
                            except subprocess.TimeoutExpired:
                                process.kill()
                                process.wait()
                            logger_adapter.info(f"已终止 ChromeDriver 进程 (PID: {pid})")
                except Exception as e:
                    logger_adapter.debug(f"清理 ChromeDriver 进程时出错: {e}")
                        
            except Exception as e:
                logger_adapter.error(f"WebDriver 清理过程出现异常: {e}")
        
        try:
            unload_selenium_modules()
        except:
            pass

def parse_accounts():
    usernames_raw = os.getenv("RAINYUN_USER", "").replace("\r\n", "\n").replace("\r", "\n")
    passwords_raw = os.getenv("RAINYUN_PASS", "").replace("\r\n", "\n").replace("\r", "\n")
    
    usernames = [u for u in usernames_raw.split("\n") if u.strip()]
    passwords = [p for p in passwords_raw.split("\n") if p.strip()]
    
    if len(usernames) != len(passwords):
        logger.warning("用户名和密码数量不匹配，只使用匹配的部分")
        min_len = min(len(usernames), len(passwords))
        usernames = usernames[:min_len]
        passwords = passwords[:min_len]
    
    accounts = [(u.strip(), p.strip()) for u, p in zip(usernames, passwords) if u.strip() and p.strip()]
    
    if not accounts:
        single_user = os.getenv("RAINYUN_USER", "username")
        single_pwd = os.getenv("RAINYUN_PASS", "password")
        accounts = [(single_user, single_pwd)]
    
    logger.info(f"检测到 {len(accounts)} 个账号")
    for i, (username, _) in enumerate(accounts, 1):
        masked_user = f"{username[:3]}***{username[-3:] if len(username) > 6 else username}"
        logger.info(f"账号 {i}: {masked_user}")
    
    return accounts

def run_all_accounts():
    import concurrent.futures

    max_retries = int(os.getenv("CHECKIN_MAX_RETRIES", "2"))
    max_workers = int(os.getenv("MAX_WORKERS", "3"))
    stagger_delay = int(os.getenv("MAX_DELAY", "15"))
    
    accounts = parse_accounts()
    results = {}
    
    for i, (username, password) in enumerate(accounts):
        results[username] = {
            'password': password,
            'result': None,
            'retry_count': 0,
            'index': i + 1
        }
    
    pending_accounts = list(accounts)
    current_attempt = 0
    
    while pending_accounts and current_attempt <= max_retries:
        if current_attempt == 0:
            logger.info(f"========== 开始执行签到任务（共 {len(pending_accounts)} 个账号，并发数: {max_workers}） ==========")
        else:
            logger.info(f"========== 第 {current_attempt} 次重试（共 {len(pending_accounts)} 个失败账号） ==========")
        
        failed_accounts = []
        future_to_account = {}
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            for i, (username, password) in enumerate(pending_accounts):
                if i > 0 and stagger_delay > 0:
                     lower_bound = 5
                     upper_bound = max(5, stagger_delay)
                     actual_delay = random.randint(lower_bound, upper_bound)
                     logger.info(f"随机等待 {actual_delay} 秒后启动下一个账号任务...")
                     time.sleep(actual_delay)
                
                account_idx = results[username]['index']
                retry_info = f"（第 {results[username]['retry_count'] + 1} 次尝试）" if results[username]['retry_count'] > 0 else ""
                logger.info(f"========== 启动账号 {account_idx}/{len(accounts)} {retry_info} ==========")
                
                future = executor.submit(run_checkin, username, password)
                future_to_account[future] = username

            for future in concurrent.futures.as_completed(future_to_account):
                username = future_to_account[future]
                account_idx = results[username]['index']
                
                try:
                    result = future.result()
                    results[username]['result'] = result
                    
                    if result['status']:
                        logger.info(f"✅ 账号 {account_idx} 签到成功")
                    else:
                        logger.error(f"❌ 账号 {account_idx} 签到失败: {result['msg']}")
                        results[username]['retry_count'] += 1
                        if results[username]['retry_count'] <= max_retries:
                            failed_accounts.append((username, results[username]['password']))
                except Exception as e:
                    logger.error(f"❌ 账号 {account_idx} 执行异常: {e}")
                    results[username]['retry_count'] += 1
                    if results[username]['retry_count'] <= max_retries:
                        failed_accounts.append((username, results[username]['password']))

        pending_accounts = failed_accounts
        current_attempt += 1
        
        if pending_accounts:
            retry_wait = 60
            logger.info(f"等待 {retry_wait} 秒后开始重试 {len(pending_accounts)} 个失败账号...")
            time.sleep(retry_wait)
    
    final_results = [results[username]['result'] for username, _ in accounts]
    success_count = len([r for r in final_results if r and r['status']])
    
    retry_accounts = [(username, results[username]['retry_count']) for username, _ in accounts if results[username]['retry_count'] > 0]
    if retry_accounts:
        logger.info(f"重试统计: {len(retry_accounts)} 个账号进行了重试")
        for username, count in retry_accounts:
            masked_user = f"{username[:3]}***{username[-3:] if len(username) > 6 else username}"
            final_status = "成功" if results[username]['result'] and results[username]['result']['status'] else "失败"
            logger.info(f"  - {masked_user}: 重试 {count} 次, 最终{final_status}")
    
    failed_count = len(accounts) - success_count
    notify_only_failure = os.getenv("NOTIFY_ONLY_FAILURE", "false").lower() == "true"
    
    if accounts:
        if notify_only_failure and failed_count == 0:
            logger.info("所有账号签到成功，跳过推送通知（NOTIFY_ONLY_FAILURE=true）")
        else:
            try:
                import notify
                logger.info("正在发送通知...")
                
                notification_title = f"雨云签到: {success_count}/{len(accounts)} 成功"
                notification_content = f"雨云自动签到结果汇总：\n\n总账户数: {len(accounts)}\n成功账户数: {success_count}\n失败账户数: {failed_count}\n\n详细结果：\n"
                
                for i, result in enumerate(final_results, 1):
                    if result:
                        if result['status']:
                            notification_content += f"\n{i}. {result['username']}: ✅ 成功 - 积分 {result['points']}"
                        else:
                            notification_content += f"\n{i}. {result['username']}: ❌ 失败 - {result['msg']}"
                
                notify.send(notification_title, notification_content)
            except Exception as e:
                logger.warning(f"发送通知失败: {e}")
    
    logger.info("任务完成，执行最终清理...")
    cleanup_zombie_processes()
    
    return success_count > 0


if __name__ == "__main__":
    timeout = int(os.getenv("TIMEOUT", "15000")) // 1000
    max_delay = int(os.getenv("MAX_DELAY", "5"))
    debug = os.getenv("DEBUG", "false").lower() == "true"
    linux = os.getenv("LINUX_MODE", "true").lower() == "true" or os.path.exists("/.dockerenv")
    
    user = os.getenv("RAINYUN_USER", "username").split("|")[0]
    pwd = os.getenv("RAINYUN_PASS", "password").split("|")[0]
    
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)

    ver = "2.8 (Clean Browser + Xvfb)"
    logger.info("------------------------------------------------------------------")
    logger.info(f"雨云自动签到工作流 v{ver}")
    logger.info("------------------------------------------------------------------")
    
    setup_sigchld_handler()
    cleanup_zombie_processes()
    
    run_all_accounts()
