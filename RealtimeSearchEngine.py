import requests
from bs4 import BeautifulSoup
from groq import Groq
from json import load, dump
import datetime
from dotenv import dotenv_values
import os

# Get project root (one level above Backend)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
chatlog_path = os.path.join(BASE_DIR, "Data", "ChatLog.json")

# Make sure Data folder exists
os.makedirs(os.path.dirname(chatlog_path), exist_ok=True)

# Load environment variables
env_vars = dotenv_values(os.path.join(BASE_DIR, ".env"))

Username = env_vars.get("Username")
Assistantname = env_vars.get("Assistantname")
GroqAPIKey = env_vars.get("GroqAPIKey")

client = Groq(api_key=GroqAPIKey)

System = f"""Hello, I am {Username}. You are {Assistantname}, an advanced AI chatbot with real-time information.
*** Provide short, direct, and professional answers. Avoid unnecessary details. ***
*** Use clear grammar with proper punctuation. ***
*** Keep responses concise—preferably one or two sentences. ***"""

# Load chat log
try:
    with open(chatlog_path, "r") as f:
        messages = load(f)
except:
    with open(chatlog_path, "w") as f:
        dump([], f)
    messages = []


def GoogleSearch(query):
    """Fetch top 5 Google results using requests + BeautifulSoup"""
    url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers)

    soup = BeautifulSoup(response.text, "html.parser")
    results = []

    for g in soup.find_all("div", class_="tF2Cxc")[:5]:
        title = g.find("h3").text if g.find("h3") else "No title"
        description = g.find("div", class_="VwiC3b").text if g.find("div", class_="VwiC3b") else "No description"
        link = g.find("a")["href"] if g.find("a") else "No URL"
        results.append({"title": title, "description": description, "url": link})

    Answer = f"The search results for '{query}' are:\n[start]\n"
    for r in results:
        Answer += f"Title: {r['title']}\n"
        Answer += f"Description: {r['description']}\n"
        Answer += f"URL: {r['url']}\n\n"
    Answer += "[end]"
    return Answer


def AnswerModifier(Answer):
    lines = Answer.split("\n")
    non_empty_lines = [line for line in lines if line.strip()]
    modified_answer = "\n".join(non_empty_lines)
    return modified_answer


SystemChatBot = [
    {"role": "system", "content": System},
    {"role": "user", "content": "hi"},
    {"role": "assistant", "content": "Hello, how can I help you?"},
]


def Information():
    current_date_time = datetime.datetime.now()
    day = current_date_time.strftime("%A")
    date = current_date_time.strftime("%d")
    month = current_date_time.strftime("%B")
    year = current_date_time.strftime("%Y")
    hour = current_date_time.strftime("%H")
    minute = current_date_time.strftime("%M")
    second = current_date_time.strftime("%S")

    data = f"Use This Real-time Information if needed:\n"
    data += f"Day: {day}\nDate: {date}\nMonth: {month}\nYear: {year}\n"
    data += f"Time: {hour} hours, {minute} minutes, {second} seconds.\n"

    return data


def RealtimeSearchEngine(prompt):
    global SystemChatBot, messages

    with open(chatlog_path, "r") as f:
        messages = load(f)

    messages.append({"role": "user", "content": f"{prompt}"})
    SystemChatBot.append({"role": "system", "content": GoogleSearch(prompt)})

    completion = client.chat.completions.create(
        model="groq/compound",
        messages=SystemChatBot
        + [{"role": "system", "content": Information()}]
        + messages,
        max_tokens=2048,
        temperature=0.7,
        top_p=1,
        stream=True,
        stop=None,
    )

    Answer = ""

    for chunk in completion:
        if chunk.choices[0].delta.content:
            Answer += chunk.choices[0].delta.content

    Answer = Answer.strip().replace("</s>", " ")
    messages.append({"role": "assistant", "content": Answer})

    with open(chatlog_path, "w") as f:
        dump(messages, f, indent=4)

    SystemChatBot.pop()
    return AnswerModifier(Answer)


if __name__ == "__main__":
    while True:
        prompt = input("Enter your query: ")
        print(RealtimeSearchEngine(prompt))