# 💼 Adaptive Company Chatbot

An AI-powered chatbot built with **Streamlit** and **Gemini 2.5 Flash** that can scrape company websites, save data to CSV, and provide context-aware answers based on the website content.

---

## 🚀 Features
- 🌐 Scrapes company websites for description, logo, and main content
- 💾 Automatically saves company data to `companies.csv`
- 💬 Chat with AI using Gemini 2.5 Flash
- 🧠 Persistent chat history saved in `chat_history.csv`
- 🔁 Reuse saved companies without re-scraping
- 📊 Separate `scrape_data.csv` stores website content and metadata

---

## 🛠️ Tech Stack
- **Frontend:** Streamlit (Python)
- **AI Engine:** Google Gemini 2.5 Flash
- **Backend:** Python, BeautifulSoup, Requests
- **Data Storage:** CSV files
- **Environment Variables:** `.env` for GEMINI_API_KEY

---

## ⚙️ Setup Instructions

1. **Clone the Repository**
```bash
git clone https://github.com/<your-username>/adaptive-company-chatbot.git
cd adaptive-company-chatbot
