# main.py – Company Chatbot with Persistent Company List + Gemini 2.5 Flash
import streamlit as st
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re
import os
from dotenv import load_dotenv
import google.generativeai as genai
import csv
from datetime import datetime
import pandas as pd

# ------------------- CONFIG -------------------
SCRAPE_TIMEOUT = 10
GEMINI_MODEL = "gemini-2.5-flash"
COMPANY_FILE = "companies.csv"
CHAT_FILE = "chat_history.csv"
SCRAPE_FILE = "scrape_data.csv"

# ------------------- LOAD ENV -------------------
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    st.error("`.env` file mein `GEMINI_API_KEY=...` daalo!")
    st.info("Get your key: https://aistudio.google.com/app/apikey")
    st.stop()

genai.configure(api_key=api_key)

# ------------------- HELPERS -------------------
def clean_text(text):
    return re.sub(r'\s+', ' ', text).strip() if text else ""

def scrape_website(name, url):
    if not url.startswith("http"):
        url = "https://" + url
    url = url.rstrip("/")

    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        res = requests.get(url, timeout=SCRAPE_TIMEOUT, headers=headers)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, 'html.parser')

        desc = ""
        meta = soup.find("meta", {"name": re.compile("description", re.I)})
        if meta and (content := meta.get("content")):
            desc = clean_text(content)
        else:
            for p in soup.find_all("p"):
                txt = clean_text(p.get_text())
                if txt and 30 < len(txt) < 500:
                    desc = txt
                    break
            if not desc:
                desc = f"Welcome to {name}!"

        logo = None
        for sel in [
            "img[alt*='logo' i]", ".logo img", "header img",
            'link[rel="icon"]', 'link[rel="shortcut icon"]',
            'meta[property="og:image"]'
        ]:
            tag = soup.select_one(sel)
            if tag:
                src = tag.get("src") or tag.get("href") or tag.get("content")
                if src:
                    logo = urljoin(url, src)
                    break

        body = soup.find("body")
        context = clean_text(body.get_text())[:4000] if body else f"{name} website."

        return {
            "name": name,
            "website": url,
            "description": desc[:300] + "..." if len(desc) > 300 else desc,
            "logo": logo,
            "context": context
        }

    except Exception as e:
        st.warning(f"Website load nahi hui: {str(e)}")
        return {
            "name": name,
            "website": url,
            "description": f"Welcome to {name}!",
            "logo": None,
            "context": f"{name} is at {url}."
        }

# ------------------- SAVE DATA -------------------
def save_company(data):
    """Save company info to companies.csv"""
    file_exists = os.path.isfile(COMPANY_FILE)
    with open(COMPANY_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "website", "description", "logo", "context"])
        if not file_exists:
            writer.writeheader()
        writer.writerow(data)

def save_scrape_data(data, filename=SCRAPE_FILE):
    """Save scraped website data to a separate CSV file"""
    file_exists = os.path.isfile(filename)
    with open(filename, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["timestamp","company_name","website","description","logo","context"])
        if not file_exists:
            writer.writeheader()
        writer.writerow({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "company_name": data["name"],
            "website": data["website"],
            "description": data["description"],
            "logo": data["logo"] or "",
            "context": data["context"]
        })

def load_companies():
    """Load company list from CSV"""
    if os.path.isfile(COMPANY_FILE):
        return pd.read_csv(COMPANY_FILE).to_dict("records")
    return []

def save_chat_to_csv(role, company, content):
    """Append single chat message to CSV file"""
    file_exists = os.path.isfile(CHAT_FILE)
    with open(CHAT_FILE, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp", "role", "company", "content"])
        writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), role, company, content])

# ------------------- GEMINI ANSWER -------------------
def ask_gemini(question, company_data):
    prompt = f"""
You are the official chatbot for **{company_data['name']}**.
Website: {company_data['website']}
About: {company_data['description']}

Answer in short, natural Urdu or English (match user).
Use website context if needed.

Context:
{company_data['context'][:3000]}

Question: {question}
Answer in 1-2 sentences.
"""
    try:
        model = genai.GenerativeModel(GEMINI_MODEL)
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"Error: {str(e)[:100]}... Try again!"

# ------------------- STREAMLIT UI -------------------
def main():
    st.set_page_config(page_title="Company Chatbot", layout="centered")
    st.title("💼 Adaptive Company Chatbot")
    st.caption("Website + Gemini 2.5 Flash | Companies auto-saved and reusable!")

    if "company" not in st.session_state:
        st.session_state.company = None
        st.session_state.messages = []

    companies = load_companies()

    st.markdown("### 🔍 Select or Add Company")

    # Select existing company
    selected = st.selectbox(
        "Saved Companies", 
        [c["name"] for c in companies] if companies else ["(No company saved yet)"]
    )

    if companies and selected != "(No company saved yet)":
        chosen = next(c for c in companies if c["name"] == selected)
        if st.button("Use This Company"):
            st.session_state.company = chosen
            st.session_state.messages = []
            st.success(f"Using existing company: {chosen['name']}")

    st.divider()

    # Add new company
    with st.form("new_company"):
        col1, col2 = st.columns(2)
        name = col1.text_input("Company Name", placeholder="e.g. Karachi University")
        website = col2.text_input("Website URL", placeholder="www.uok.edu.pk")
        submit = st.form_submit_button("➕ Add Company")

        if submit and name and website:
            with st.spinner("Scraping website..."):
                data = scrape_website(name, website)
                save_company(data)
                save_scrape_data(data)  # ← new addition: full scrape saved
                st.session_state.company = data
                st.session_state.messages = []
                st.success(f"✅ Company added: {data['name']}!")

    # ------------------- CHAT AREA -------------------
    if st.session_state.company:
        c = st.session_state.company
        st.divider()
        st.markdown(f"### 🤖 {c['name']} Assistant")
        if c["logo"]:
            st.image(c["logo"], width=60)
        st.caption(c["description"])

        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        if prompt := st.chat_input("Poocho kuch bhi..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            save_chat_to_csv("user", c["name"], prompt)

            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                with st.spinner("Gemini soch raha hai..."):
                    reply = ask_gemini(prompt, c)
                st.markdown(reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})
                save_chat_to_csv("assistant", c["name"], reply)

if __name__ == "__main__":
    main()
