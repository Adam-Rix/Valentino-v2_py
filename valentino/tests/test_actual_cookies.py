# test_actual_cookies.py
# v0.0.6
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

import os
import json

def get_cookies_hotel(hotel_id: int):
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(options=options)
    driver.implicitly_wait(5)

    domain = os.getenv("NEW_DOMAIN")
    login = os.getenv("HOTEL_LOGIN")
    password = os.getenv("HOTEL_PASSWORD")

    url = f"https://{domain}/user/signup"
    print("\n🌐 URL:", url)
    driver.get(url)

    try:
        driver.find_element(By.NAME, "_username").send_keys(login)
        driver.find_element(By.NAME, "_password").send_keys(password + Keys.RETURN)

        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[contains(text(), 'Пользователь с такими логином и паролем не найден')]")
            )
        )

        raise RuntimeError("And again fronts have changed the locator(s) //"
                           "Or another genius has changed creds"
                           )
    except TimeoutException:
        pass

    # our hotel
    hotel_url = f"https://{domain}?module_id={hotel_id}&filter[layout]=1"
    print("🏨 Open hotel page:", hotel_url)
    driver.get(hotel_url)

    # Waiting for page readyState
    WebDriverWait(driver, 20).until(
        lambda d: d.execute_script("return document.readyState") == "complete"
    )

    # expected_cookies = {
    #     "PHPSESSID", "module_id", "REMEMBERME",
    #     "_csrf", "_ga", "_ga_T8CT2QY7VV", "_ga_WQRQVEJ084",
    #     "_ym_d", "_ym_uid", "carrotquest_auth_token",
    #     "carrotquest_device_guid", "carrotquest_uid"
    # }

    expected_cookies = {
        "PHPSESSID",
        "module_id",
        "REMEMBERME",
        "_csrf"
    }

    # waiting for ALL cookies are present
    def cookies_acomplished(d):
        names = {c['name'] for c in d.get_cookies()}

        missings = expected_cookies - names
        if not missings:
            return True
        else:
            print("⏳ Still missing cookies:", missings)
            return False

    try:
        WebDriverWait(driver, 60).until(cookies_acomplished)
        selenium_cookies = driver.get_cookies()
    except TimeoutException:
        raise RuntimeError("Cookies timeout")
    finally:
        driver.quit()

    cookie_dict = {cookie['name']: cookie['value'] for cookie in selenium_cookies}

    # DEBUG ###########
    print("\n🍪 Cookies after redirect:")
    for k, v in cookie_dict.items():
        print(f"{k} = {v}")

    # req_keys = [
    #     "PHPSESSID", "module_id", "REMEMBERME",
    #     "_csrf", "_ga", "_ga_T8CT2QY7VV", "_ga_WQRQVEJ084",
    #     "_ym_d", "_ym_uid", "carrotquest_auth_token",
    #     "carrotquest_device_guid", "carrotquest_uid"
    # ]

    req_keys = [
        "PHPSESSID",
        "module_id",
        "REMEMBERME",
        "_csrf"
    ]

    return {key: cookie_dict.get(key) for key in req_keys}


def replace_cookies_in_file(new_cookies: dict):
    path = os.getenv("PATH_TO_COOKIES")

    with open(path, "r", encoding="utf-8") as f:
        cookies = json.load(f)

    cookies.update(new_cookies)

    with open(path, "w", encoding="utf-8") as f:
        print(f"Writing to {path} cookies:\n{json.dumps(cookies, indent=2)}")
        json.dump(cookies, f, indent=2)


def test_cookie_replacement():
    hotel_id = 5201
    path = os.getenv("PATH_TO_COOKIES")
    new_cookies = get_cookies_hotel(hotel_id)

    # required_keys = [
    #     "PHPSESSID", "module_id", "REMEMBERME",
    #     "_csrf", "_ga", "_ga_T8CT2QY7VV", "_ga_WQRQVEJ084",
    #     "_ym_d", "_ym_uid", "carrotquest_auth_token",
    #     "carrotquest_device_guid", "carrotquest_uid"
    # ]

    required_keys = [
        "PHPSESSID",
        "module_id",
        "REMEMBERME",
        "_csrf"
    ]

    for key in required_keys:
        assert new_cookies.get(key), f"{key} is absent"

    replace_cookies_in_file(new_cookies)

    with open(path, "r", encoding="utf-8") as f:
        cookies = json.load(f)

    print("💾 Saved cookies:")
    print(json.dumps(cookies, indent=2))
