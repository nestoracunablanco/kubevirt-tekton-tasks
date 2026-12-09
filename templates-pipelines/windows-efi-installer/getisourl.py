#!/usr/bin/env python3

import argparse
import sys
import urllib.request

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.select import Select

WINDOWS11_PAGE = "https://www.microsoft.com/en-us/software-download/windows11"
SERVER2022_PAGE = "https://www.microsoft.com/en-us/evalcenter/download-windows-server-2022"


def get_windows11_url(driver):
    driver.get(WINDOWS11_PAGE)

    select_object = Select(driver.find_element(By.ID, "product-edition"))
    select_object.select_by_index(1)

    button_element = driver.find_element(By.ID, "submit-product-edition")
    button_element.click()

    select_object = Select(driver.find_element(By.ID, "product-languages"))
    select_object.select_by_visible_text("English (United States)")

    button_element = driver.find_element(By.ID, "submit-sku")
    button_element.click()

    download_links = driver.find_elements(By.PARTIAL_LINK_TEXT, "64-bit")
    if len(download_links) != 1:
        raise ValueError(
            f"expected exactly one 64-bit download link, found {len(download_links)}"
        )
    href = download_links[0].get_attribute("href")
    if not href:
        raise ValueError("download link has no href attribute")
    return href


def get_server2022_url(driver):
    driver.get(SERVER2022_PAGE)

    download_links = driver.find_elements(
        By.CSS_SELECTOR,
        "a[aria-label*='ISO'][aria-label*='en-US'][aria-label*='64-bit']",
    )
    if len(download_links) != 1:
        raise ValueError(
            f"expected exactly one en-US 64-bit ISO link, found {len(download_links)}"
        )
    href = download_links[0].get_attribute("href")
    if not href:
        raise ValueError("download link has no href attribute")
    return resolve_redirect(href)


def resolve_redirect(url):
    # the page links to an fwlink; resolve it to the final download URL so the
    # result can be used the same way as the Windows 11 direct link. Fall back
    # to the fwlink itself if it cannot be resolved.
    for request in (
        urllib.request.Request(url, method="HEAD"),
        urllib.request.Request(url, headers={"Range": "bytes=0-0"}),
    ):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.url
        except Exception:
            continue
    return url


parser = argparse.ArgumentParser(
    description="Obtain the download URL of a Windows ISO."
)
parser.add_argument(
    "product",
    nargs="?",
    default="windows11",
    choices=["windows11", "server2022"],
    help="which ISO to obtain the download URL for (default: windows11)",
)
args = parser.parse_args()

options = Options()
options.add_argument("--headless")

driver = webdriver.Chrome(options=options)
driver.implicitly_wait(10)

try:
    if args.product == "server2022":
        href = get_server2022_url(driver)
    else:
        href = get_windows11_url(driver)
    print(href)
except Exception as e:
    print(f"Failed to obtain the download URL: {e}", file=sys.stderr)
    sys.exit(1)
finally:
    driver.quit()
