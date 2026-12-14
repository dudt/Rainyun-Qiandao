import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class FakeTimeoutException(Exception):
    pass


class FakeNoSuchElementException(Exception):
    pass


class FakeElementClickInterceptedException(Exception):
    pass


class FakeStaleElementReferenceException(Exception):
    pass


class FakeBy:
    ID = "id"
    NAME = "name"
    XPATH = "xpath"
    CSS_SELECTOR = "css selector"
    TAG_NAME = "tag name"


class FakeWebDriverWait:
    def __init__(self, driver, timeout, poll_frequency=0.01):
        self.driver = driver
        self.timeout = timeout
        self.poll_frequency = poll_frequency

    def until(self, method):
        last_exc = None
        attempts = max(3, int(min(self.timeout, 1.0) / 0.05) + 1)
        for _ in range(attempts):
            try:
                value = method(self.driver)
                if value:
                    return value
            except Exception as exc:
                last_exc = exc
            if hasattr(self.driver, "advance"):
                self.driver.advance()
        if last_exc is not None:
            raise last_exc
        raise FakeTimeoutException("Timed out in FakeWebDriverWait")


class FakeElement:
    def __init__(self, tag="div", attrs=None, text="", displayed=True, enabled=True, size=None, on_click=None):
        self.tag = tag
        self.attrs = dict(attrs or {})
        self.text = text
        self._displayed = displayed
        self._enabled = enabled
        self.size = size or {"width": 100, "height": 40}
        self._on_click = on_click
        self.sent_keys = []
        self.clicked = 0
        self.intercept_once = False

    def is_displayed(self):
        return self._displayed

    def is_enabled(self):
        return self._enabled

    def get_attribute(self, name):
        if name == "textContent":
            return self.text
        return self.attrs.get(name)

    def send_keys(self, value):
        self.sent_keys.append(value)

    def click(self):
        if self.intercept_once:
            self.intercept_once = False
            raise FakeElementClickInterceptedException("modal backdrop intercepted click")
        self.clicked += 1
        if self._on_click:
            self._on_click(self)


def install_fake_selenium():
    selenium_mod = types.ModuleType("selenium")
    webdriver_mod = types.ModuleType("selenium.webdriver")
    common_mod = types.ModuleType("selenium.common")
    exceptions_mod = types.ModuleType("selenium.common.exceptions")
    by_mod = types.ModuleType("selenium.webdriver.common.by")
    common_pkg = types.ModuleType("selenium.webdriver.common")
    support_mod = types.ModuleType("selenium.webdriver.support")
    ec_mod = types.ModuleType("selenium.webdriver.support.expected_conditions")
    wait_mod = types.ModuleType("selenium.webdriver.support.wait")
    chrome_mod = types.ModuleType("selenium.webdriver.chrome")
    chrome_opts_mod = types.ModuleType("selenium.webdriver.chrome.options")
    chrome_svc_mod = types.ModuleType("selenium.webdriver.chrome.service")
    chrome_wd_mod = types.ModuleType("selenium.webdriver.chrome.webdriver")

    exceptions_mod.TimeoutException = FakeTimeoutException
    exceptions_mod.NoSuchElementException = FakeNoSuchElementException
    exceptions_mod.ElementClickInterceptedException = FakeElementClickInterceptedException
    exceptions_mod.StaleElementReferenceException = FakeStaleElementReferenceException
    common_mod.TimeoutException = FakeTimeoutException
    common_mod.exceptions = exceptions_mod

    by_mod.By = FakeBy
    wait_mod.WebDriverWait = FakeWebDriverWait
    ec_mod.visibility_of_element_located = lambda locator: (lambda d: next((e for e in d.find_elements(*locator) if e.is_displayed()), None))
    ec_mod.element_to_be_clickable = lambda locator: (lambda d: next((e for e in d.find_elements(*locator) if e.is_displayed() and e.is_enabled()), None))
    ec_mod.presence_of_element_located = lambda locator: (lambda d: next(iter(d.find_elements(*locator)), None))

    chrome_opts_mod.Options = type("Options", (), {"add_argument": lambda *a, **kw: None, "add_experimental_option": lambda *a, **kw: None})
    chrome_svc_mod.Service = type("Service", (), {"__init__": lambda self, *a, **kw: None})
    chrome_wd_mod.WebDriver = object
    webdriver_mod.ActionChains = object
    webdriver_mod.Chrome = lambda *a, **kw: None

    sys.modules["selenium"] = selenium_mod
    sys.modules["selenium.webdriver"] = webdriver_mod
    sys.modules["selenium.common"] = common_mod
    sys.modules["selenium.common.exceptions"] = exceptions_mod
    sys.modules["selenium.webdriver.common"] = common_pkg
    sys.modules["selenium.webdriver.common.by"] = by_mod
    sys.modules["selenium.webdriver.support"] = support_mod
    sys.modules["selenium.webdriver.support.expected_conditions"] = ec_mod
    sys.modules["selenium.webdriver.support.wait"] = wait_mod
    sys.modules["selenium.webdriver.chrome"] = chrome_mod
    sys.modules["selenium.webdriver.chrome.options"] = chrome_opts_mod
    sys.modules["selenium.webdriver.chrome.service"] = chrome_svc_mod
    sys.modules["selenium.webdriver.chrome.webdriver"] = chrome_wd_mod


install_fake_selenium()
import rainyun  # noqa: E402


class FakeSwitchTo:
    def __init__(self, driver):
        self.driver = driver

    def frame(self, frame_ref):
        self.driver.current_frame = frame_ref

    def default_content(self):
        self.driver.current_frame = None


class FakeRainyunDriver:
    def __init__(self, initial_url="https://app.rainyun.com/account/reward/earn", logged_in=True, already_done=False, points="12,345 分  提现¥", complete_on_claim=True, captcha_mode="tcaptcha"):
        self.current_url = initial_url
        self.logged_in = logged_in
        self.already_done = already_done
        self.points_text = points
        self.complete_on_claim = complete_on_claim
        self.captcha_mode = captcha_mode
        self.modal_open = False
        self.claimed_reward = None
        self.captcha_visible = False
        self.announcement_modal = False
        self.current_frame = None
        self.cookies = [{"name": "session", "value": "abc"}]
        self.visited_urls = []
        self.switch_to = FakeSwitchTo(self)
        self.steps = 0
        self.on_advance = None
        self.quit_called = False
        self.service = types.SimpleNamespace(process=None)
        self.cap_token = None
        self.cap_solve_called = False
        self.cap_ticks_until_token = 2
        self.cap_hide_ticks = 0

        badge_text = "已完成" if already_done else "去签到"
        self.daily_btn = FakeElement(
            tag="button",
            attrs={"class": "card-header daily-check-in-task text-left", "type": "button", "aria-haspopup": "dialog"},
            text=f"每日签到 {badge_text} 积分或抽奖券",
            on_click=lambda _: self._open_modal(),
        )
        self.modal_container = FakeElement(tag="div", attrs={"class": "daily-check-in"}, displayed=False)
        self.modal_title = FakeElement(
            tag="h4",
            attrs={"class": "daily-check-in__title font-weight-bolder"},
            text="今日已签到" if already_done else "选择今日奖励",
            displayed=False,
        )
        self.modal_status = FakeElement(
            tag="p",
            attrs={"class": "daily-check-in__status"},
            text="明天再来领取奖励" if already_done else "每天可任选一种奖励",
            displayed=False,
        )
        self.point_btn = FakeElement(
            tag="button",
            attrs={"class": "daily-check-in__reward", "type": "button"},
            text="500 积分 可提现或抵扣续费",
            displayed=False,
            on_click=lambda _: self._claim("point"),
        )
        self.ticket_btn = FakeElement(
            tag="button",
            attrs={"class": "daily-check-in__reward", "type": "button"},
            text="抽奖券 × 1 适用于普通奖池",
            displayed=False,
            on_click=lambda _: self._claim("ticket"),
        )
        self.close_btn = FakeElement(
            tag="button",
            attrs={"class": "close"},
            text="×",
            displayed=False,
            on_click=lambda _: self._close_modal(),
        )
        self.points_h3 = FakeElement(
            tag="h3",
            attrs={"class": "mb-0 font-weight-bolder"},
            text=self.points_text,
            displayed=True,
        )
        self.captcha_iframe = FakeElement(
            tag="iframe",
            attrs={"id": "tcaptcha_iframe_dy"},
            size={"width": 300, "height": 300},
            displayed=False,
        )
        self.cap_dialog = FakeElement(
            tag="div",
            attrs={"class": "modal-dialog cap-captcha-dialog"},
            displayed=False,
        )
        self.cap_widget = FakeElement(
            tag="cap-widget",
            attrs={"class": "cap-widget"},
            displayed=False,
            size={"width": 260, "height": 58},
        )
        self.confirm_modal_btn = FakeElement(
            tag="button",
            attrs={"class": "btn btn-primary"},
            text="确认",
            displayed=False,
            on_click=lambda _: self._dismiss_announcement(),
        )
        self.login_field = FakeElement(tag="input", attrs={"name": "login-field"}, displayed=True)
        self.login_pass = FakeElement(tag="input", attrs={"name": "login-password"}, displayed=True)
        self.login_submit = FakeElement(
            tag="button",
            attrs={"type": "submit", "class": "btn btn-primary btn-block"},
            text="登 录",
            displayed=True,
            on_click=lambda _: self._do_login(),
        )

    def _open_modal(self):
        self.modal_open = True
        self.modal_container._displayed = True
        self.modal_title._displayed = True
        self.modal_status._displayed = True
        self.close_btn._displayed = True
        if not self.already_done:
            self.point_btn._displayed = True
            self.ticket_btn._displayed = True

    def _close_modal(self):
        self.modal_open = False
        self.modal_container._displayed = False
        self.modal_title._displayed = False
        self.modal_status._displayed = False
        self.point_btn._displayed = False
        self.ticket_btn._displayed = False
        self.close_btn._displayed = False

    def _claim(self, reward_id):
        self.claimed_reward = reward_id
        if self.captcha_mode == "cap":
            self.cap_token = None
            self.cap_solve_called = False
            self.cap_ticks_until_token = 2
            self.cap_hide_ticks = 0
            self.cap_dialog._displayed = True
            self.cap_widget._displayed = True
        else:
            self.captcha_visible = True
            self.captcha_iframe._displayed = True

    def _mark_complete(self):
        self.already_done = True
        self.daily_btn.text = "每日签到 已完成 积分或抽奖券"
        self.modal_title.text = "今日已签到"
        label = "500 积分" if self.claimed_reward == "point" else "抽奖券 × 1"
        self.modal_status.text = f"已领取 {label}，明天再来"
        if self.claimed_reward == "point":
            self.points_h3.text = "12,845 分  提现¥"

    def finish_captcha(self):
        self.captcha_visible = False
        self.captcha_iframe._displayed = False
        if self.complete_on_claim:
            self._mark_complete()

    def finish_cap(self):
        self.cap_token = "cap-token"
        self.cap_hide_ticks = 1
        if self.complete_on_claim:
            self._mark_complete()

    def _dismiss_announcement(self):
        self.announcement_modal = False
        self.confirm_modal_btn._displayed = False

    def _do_login(self):
        self.logged_in = True
        self.current_url = "https://app.rainyun.com/account/reward/earn"

    def advance(self):
        self.steps += 1
        if self.cap_widget.is_displayed() and self.cap_solve_called and not self.cap_token:
            self.cap_ticks_until_token -= 1
            if self.cap_ticks_until_token <= 0:
                self.finish_cap()
        elif self.cap_widget.is_displayed() and self.cap_token and self.cap_hide_ticks > 0:
            self.cap_hide_ticks -= 1
            if self.cap_hide_ticks <= 0:
                self.cap_dialog._displayed = False
                self.cap_widget._displayed = False
        if self.on_advance:
            self.on_advance(self)

    def get(self, url):
        self.visited_urls.append(url)
        if not self.logged_in and "/account/" in url:
            self.current_url = "https://app.rainyun.com/auth/login"
        else:
            self.current_url = url

    def add_cookie(self, cookie):
        self.cookies.append(cookie)

    def get_cookies(self):
        return list(self.cookies)

    def execute_cdp_cmd(self, cmd, params):
        return None

    def execute_script(self, script, *args):
        if "querySelector('.cap-captcha-dialog')" in script:
            if self.cap_widget.is_displayed():
                state = "idle"
                if self.cap_token:
                    state = "done"
                elif self.cap_solve_called:
                    state = "verifying"
                return {"present": True, "token": self.cap_token, "state": state}
            return {"present": False, "token": None, "state": None}
        if ".captcha-trigger" in script:
            self.cap_solve_called = True
            return "clicked"
        if "arguments[0].click()" in script and args:
            el = args[0]
            el.clicked += 1
            if el._on_click:
                el._on_click(el)
        return None

    def implicitly_wait(self, sec):
        return None

    def quit(self):
        self.quit_called = True

    def find_elements(self, by, selector):
        if "/auth/login" in (self.current_url or "") and self.current_url.split("?")[0].endswith("/auth/login"):
            if selector == "login-field":
                return [self.login_field]
            if selector == "login-password":
                return [self.login_pass]
            if "auth-login-form" in selector or "登" in selector:
                return [self.login_submit]
            if "tcaptcha_iframe" in selector and self.captcha_iframe.is_displayed():
                return [self.captcha_iframe]
            return []

        if selector in ("button.daily-check-in-task",) or "daily-check-in-task" in selector:
            return [self.daily_btn]
        if selector == ".daily-check-in":
            return [self.modal_container] if self.modal_container.is_displayed() else []
        if selector == ".cap-captcha-dialog" or "modal-dialog.cap-captcha-dialog" in selector:
            return [self.cap_dialog] if self.cap_dialog.is_displayed() else []
        if "cap-widget" in selector:
            return [self.cap_widget] if self.cap_widget.is_displayed() else []
        if selector == ".daily-check-in__title":
            return [self.modal_title] if self.modal_title.is_displayed() else []
        if selector == ".daily-check-in__status":
            return [self.modal_status] if self.modal_status.is_displayed() else []
        if "daily-check-in__icon--point" in selector or selector == ".daily-check-in__rewards .daily-check-in__reward":
            return [self.point_btn] if self.point_btn.is_displayed() else []
        if "daily-check-in__icon--ticket" in selector:
            return [self.ticket_btn] if self.ticket_btn.is_displayed() else []
        if ".daily-check-in-modal" in selector:
            return [self.close_btn] if self.close_btn.is_displayed() else []
        if "tcaptcha_iframe" in selector:
            return [self.captcha_iframe] if self.captcha_iframe.is_displayed() else []
        if "确认" in selector:
            return [self.confirm_modal_btn] if self.confirm_modal_btn.is_displayed() else []
        if "withdraw" in selector or "card-text" in selector or "h3" in selector:
            return [self.points_h3]
        return []


class RainyunFixTests(unittest.TestCase):
    def setUp(self):
        rainyun.selenium_modules = None
        install_fake_selenium()

    def test_url_helpers_ignore_redirect_query_params(self):
        login_with_rdt = "https://app.rainyun.com/auth/login?redirect=%2Faccount%2Freward%2Fearn"
        self.assertTrue(rainyun._is_login_url(login_with_rdt))
        self.assertFalse(rainyun._is_logged_in_url(login_with_rdt))
        self.assertFalse(rainyun._is_earn_url(login_with_rdt))

        earn_url = "https://app.rainyun.com/account/reward/earn"
        self.assertFalse(rainyun._is_login_url(earn_url))
        self.assertTrue(rainyun._is_logged_in_url(earn_url))
        self.assertTrue(rainyun._is_earn_url(earn_url))

        dash_url = "https://app.rainyun.com/dashboard"
        self.assertTrue(rainyun._is_logged_in_url(dash_url))
        self.assertFalse(rainyun._is_earn_url(dash_url))

    def test_resolve_chromedriver_path_uses_env_or_which(self):
        with mock.patch.dict(os.environ, {"CHROMEDRIVER_PATH": "chromedriver"}, clear=False):
            with mock.patch("shutil.which", return_value="/usr/local/bin/chromedriver"):
                with mock.patch("os.path.isfile", return_value=False):
                    self.assertEqual(rainyun.resolve_chromedriver_path(), "/usr/local/bin/chromedriver")

        with mock.patch.dict(os.environ, {"CHROMEDRIVER_PATH": ""}, clear=False):
            with mock.patch("os.path.exists", side_effect=lambda p: p == "/usr/bin/chromedriver"):
                self.assertEqual(rainyun.resolve_chromedriver_path(), "/usr/bin/chromedriver")

    def test_wait_for_earn_or_login_handles_valid_cookie_redirect(self):
        driver = FakeRainyunDriver(initial_url="https://app.rainyun.com/auth/login")

        def redirect_on_second_step(d):
            if d.steps >= 2:
                d.current_url = "https://app.rainyun.com/account/reward/earn"

        driver.on_advance = redirect_on_second_step
        with mock.patch("time.sleep", lambda *_: driver.advance()):
            state = rainyun.wait_for_earn_or_login(driver, timeout=10, has_cookies=True)
        self.assertEqual(state, "earn")

    def test_wait_for_earn_or_login_detects_expired_cookie(self):
        driver = FakeRainyunDriver(initial_url="https://app.rainyun.com/auth/login")
        ticks = [0.0]

        def fake_time():
            ticks[0] += 1.5
            return ticks[0]

        with mock.patch("time.time", side_effect=fake_time), mock.patch("time.sleep", lambda *_: None):
            state = rainyun.wait_for_earn_or_login(driver, timeout=10, has_cookies=True)
        self.assertEqual(state, "login")

    def test_perform_daily_checkin_defaults_to_500_points_and_solves_captcha(self):
        driver = FakeRainyunDriver(already_done=False)
        wait = FakeWebDriverWait(driver, 5)
        logger_adapter = mock.MagicMock()

        with mock.patch.object(rainyun, "process_captcha", side_effect=lambda d, w: d.finish_captcha()) as mock_captcha:
            with mock.patch("time.sleep", lambda *_: None):
                outcome = rainyun.perform_daily_checkin(driver, wait, 5, logger_adapter)

        self.assertEqual(outcome, "claimed")
        self.assertEqual(driver.claimed_reward, "point")
        self.assertEqual(driver.point_btn.clicked, 1)
        self.assertEqual(driver.ticket_btn.clicked, 0)
        self.assertTrue(mock_captcha.called)
        self.assertEqual(rainyun.extract_current_points(driver, timeout=1), 12845)

    def test_perform_daily_checkin_supports_ticket_override(self):
        driver = FakeRainyunDriver(already_done=False)
        wait = FakeWebDriverWait(driver, 5)
        logger_adapter = mock.MagicMock()

        with mock.patch.dict(os.environ, {"CHECKIN_REWARD": "ticket"}, clear=False):
            with mock.patch.object(rainyun, "process_captcha", side_effect=lambda d, w: d.finish_captcha()):
                with mock.patch("time.sleep", lambda *_: None):
                    outcome = rainyun.perform_daily_checkin(driver, wait, 5, logger_adapter)

        self.assertEqual(outcome, "claimed")
        self.assertEqual(driver.claimed_reward, "ticket")
        self.assertEqual(driver.ticket_btn.clicked, 1)
        self.assertEqual(driver.point_btn.clicked, 0)

    def test_perform_daily_checkin_solves_cap_widget(self):
        driver = FakeRainyunDriver(already_done=False, captcha_mode="cap")
        wait = FakeWebDriverWait(driver, 5)
        logger_adapter = mock.MagicMock()

        with mock.patch.object(rainyun, "process_captcha") as mock_tcaptcha:
            with mock.patch("time.sleep", lambda *_: None):
                outcome = rainyun.perform_daily_checkin(driver, wait, 5, logger_adapter)

        self.assertEqual(outcome, "claimed")
        self.assertEqual(driver.claimed_reward, "point")
        self.assertTrue(driver.cap_solve_called)
        self.assertEqual(driver.cap_token, "cap-token")
        self.assertFalse(mock_tcaptcha.called)

    def test_is_checkin_completed_accepts_claimed_status_text(self):
        driver = FakeRainyunDriver(already_done=False)
        driver._open_modal()
        driver.modal_title.text = "选择今日奖励"
        driver.modal_status.text = "已领取 500 积分，明天再来"
        self.assertTrue(rainyun._is_checkin_completed(driver))

    def test_perform_daily_checkin_skips_when_already_done(self):
        driver = FakeRainyunDriver(already_done=True)
        wait = FakeWebDriverWait(driver, 5)
        logger_adapter = mock.MagicMock()

        outcome = rainyun.perform_daily_checkin(driver, wait, 5, logger_adapter)
        self.assertEqual(outcome, "already_done")
        self.assertEqual(driver.daily_btn.clicked, 0)

    def test_perform_daily_checkin_handles_intercepted_modal(self):
        driver = FakeRainyunDriver(already_done=False)
        driver.daily_btn.intercept_once = True
        driver.announcement_modal = True
        driver.confirm_modal_btn._displayed = True
        wait = FakeWebDriverWait(driver, 5)
        logger_adapter = mock.MagicMock()

        with mock.patch.object(rainyun, "process_captcha", side_effect=lambda d, w: d.finish_captcha()):
            with mock.patch("time.sleep", lambda *_: None):
                outcome = rainyun.perform_daily_checkin(driver, wait, 5, logger_adapter)

        self.assertEqual(outcome, "claimed")
        self.assertFalse(driver.announcement_modal)

    def test_perform_daily_checkin_raises_if_completion_not_confirmed(self):
        driver = FakeRainyunDriver(already_done=False, complete_on_claim=False)
        wait = FakeWebDriverWait(driver, 1)
        logger_adapter = mock.MagicMock()

        with mock.patch.object(rainyun, "process_captcha", side_effect=lambda d, w: d.finish_captcha()):
            with mock.patch("time.sleep", lambda *_: None):
                with self.assertRaises(RuntimeError):
                    rainyun.perform_daily_checkin(driver, wait, 1, logger_adapter)

    def test_run_checkin_end_to_end_with_cookie_and_expired_login(self):
        driver_cookie = FakeRainyunDriver(initial_url="https://app.rainyun.com/account/reward/earn")
        with mock.patch.object(rainyun, "init_selenium", return_value=driver_cookie), \
             mock.patch.object(rainyun, "load_cookies", return_value=True), \
             mock.patch.object(rainyun, "process_captcha", side_effect=lambda d, w: d.finish_captcha()), \
             mock.patch("builtins.open", mock.mock_open(read_data="")), \
             mock.patch("time.sleep", lambda *_: None):
            res = rainyun.run_checkin("testuser01", "testpass01")

        self.assertTrue(res["status"])
        self.assertEqual(res["points"], 12845)
        self.assertTrue(driver_cookie.quit_called)

        install_fake_selenium()
        driver_login = FakeRainyunDriver(initial_url="https://app.rainyun.com/auth/login", logged_in=False)
        with mock.patch.object(rainyun, "init_selenium", return_value=driver_login), \
             mock.patch.object(rainyun, "load_cookies", return_value=False), \
             mock.patch.object(rainyun, "save_cookies") as mock_save, \
             mock.patch.object(rainyun, "process_captcha", side_effect=lambda d, w: d.finish_captcha()), \
             mock.patch("builtins.open", mock.mock_open(read_data="")), \
             mock.patch("time.sleep", lambda *_: None):
            res2 = rainyun.run_checkin("testuser01", "testpass01")

        self.assertTrue(res2["status"])
        self.assertEqual(res2["points"], 12845)
        self.assertEqual(driver_login.login_field.sent_keys, ["testuser01"])
        self.assertEqual(driver_login.login_pass.sent_keys, ["testpass01"])
        self.assertEqual(driver_login.login_submit.clicked, 1)
        self.assertTrue(mock_save.called)
        self.assertTrue(driver_login.quit_called)


if __name__ == "__main__":
    unittest.main()
