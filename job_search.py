# Automated Job Search Script, fetches job listings based on keywords and saves them to CSV.

import requests
import pandas as pd
from datetime import datetime
from pathlib import Path
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
import time

# CONFIG
KEYWORDS = ["project manager", "energy", "data analysis", "policy analysis"]
DATA_PATH = Path("data/applied_jobs.csv")

# REMOTIVE API
def fetch_remotive_jobs(keywords=KEYWORDS):
    url = f"https://remotive.com/api/remote-jobs?search={'+'.join(keywords)}&limit=20"
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        jobs = resp.json().get("jobs", [])
        return pd.DataFrame([{
            "title": j.get("title", ""),
            "company": j.get("company_name", ""),
            "category": j.get("category", ""),
            "url": j.get("url", ""),
            "source": "Remotive",
            "date_fetched": datetime.now().strftime("%Y-%m-%d")
        } for j in jobs])
    except Exception as e:
        print(f"❌ Remotive API error: {e}")
        return pd.DataFrame()

# WELCOME TO THE JUNGLE RSS
def fetch_wtj_jobs(keywords=KEYWORDS):
    try:
        base_url = "https://www.welcometothejungle.com/en/jobs?format=rss"
        resp = requests.get(base_url)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.content, features="xml")
        items = soup.find_all("item")
        jobs = []
        for item in items:
            title = item.title.text
            link = item.link.text
            if any(k.lower() in title.lower() for k in keywords):
                jobs.append({
                    "title": title,
                    "company": item.find("company").text if item.find("company") else "",
                    "url": link,
                    "category": "",
                    "source": "WTJ",
                    "date_fetched": datetime.now().strftime("%Y-%m-%d")
                })
        return pd.DataFrame(jobs)
    except Exception as e:
        print(f"❌ WTJ RSS error: {e}")
        return pd.DataFrame()

# SELENIUM - Dunkerque sites
def fetch_selenium_jobs(url, company, category, card_selector, title_selector):
    options = Options()
    options.add_argument("--headless")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    jobs = []
    try:
        driver.get(url)
        time.sleep(3)
        cards = driver.find_elements(By.CSS_SELECTOR, card_selector)
        for card in cards:
            title = card.find_element(By.CSS_SELECTOR, title_selector).text
            link = card.find_element(By.TAG_NAME, "a").get_attribute("href")
            jobs.append({
                "title": title,
                "company": company,
                "url": link,
                "category": category,
                "source": company,
                "date_fetched": datetime.now().strftime("%Y-%m-%d")
            })
    except Exception as e:
        print(f"❌ Selenium error ({company}): {e}")
    finally:
        driver.quit()
    return pd.DataFrame(jobs)

def fetch_cud_jobs():
    return fetch_selenium_jobs(
        url="https://cud.gestmax.fr/search",
        company="CUD",
        category="Public Sector",
        card_selector=".offer-list .offer",
        title_selector="h3"
    )

def fetch_port_jobs():
    return fetch_selenium_jobs(
        url="https://www.dunkerque-port.fr/offres-emploi/",
        company="Port de Dunkerque",
        category="Port / Logistics",
        card_selector=".offre",
        title_selector="h3"
    )

# SAVE JOBS
def save_jobs(df: pd.DataFrame):
    if df.empty:
        print("⚠️ No jobs to save.")
        return
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DATA_PATH.exists():
        old = pd.read_csv(DATA_PATH)
        df = pd.concat([old, df]).drop_duplicates(subset=["url"])
    df.to_csv(DATA_PATH, index=False)
    print(f"✅ Saved {len(df)} jobs to {DATA_PATH}")

# MAIN
if __name__ == "__main__":
    remotive = fetch_remotive_jobs()
    wtj = fetch_wtj_jobs()
    cud = fetch_cud_jobs()
    port = fetch_port_jobs()

    all_jobs = pd.concat([remotive, wtj, cud, port], ignore_index=True)
    save_jobs(all_jobs)