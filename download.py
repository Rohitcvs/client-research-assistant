"""Step 1: download a company's latest annual report (10-K) from the SEC."""
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

# Every company has an ID number at the SEC, called a CIK.
COMPANIES = {
    "nike": "0000320187",
    "target": "0000027419",
    "delta": "0000027904",
}
DATA = Path("data")


def find_latest_10k(filings):
    """Return the position of the newest 10-K. The SEC lists newest first."""
    for position, form in enumerate(filings["form"]):
        if form == "10-K":
            return position
    raise ValueError("No 10-K found for this company")


def download(company):
    cik = COMPANIES[company]
    headers = {"User-Agent": os.environ["SEC_USER_AGENT"]}

    # 1. Ask the SEC for this company's list of filings.
    response = requests.get(
        f"https://data.sec.gov/submissions/CIK{cik}.json", headers=headers, timeout=30
    )
    response.raise_for_status()
    info = response.json()
    filings = info["filings"]["recent"]

    # 2. Find the newest annual report and build its web address.
    i = find_latest_10k(filings)
    folder = filings["accessionNumber"][i].replace("-", "")
    url = (
        f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{folder}/"
        f"{filings['primaryDocument'][i]}"
    )

    # 3. Download it and save it.
    report = requests.get(url, headers=headers, timeout=60)
    report.raise_for_status()
    DATA.mkdir(exist_ok=True)
    path = DATA / f"{company}.html"
    path.write_bytes(report.content)
    print(f"{info['name']}: 10-K filed {filings['filingDate'][i]} saved to {path}")


if __name__ == "__main__":
    load_dotenv()
    download(sys.argv[1])