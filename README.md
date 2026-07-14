# 📝 Name, Animal, Plant! (Multiplayer Edition)

A modern, real-time web version of the beloved traditional Greek word game **"Όνομα, Ζώο, Φυτό" (Name, Animal, Plant)**. Built with **Streamlit**, this application supports seamless multiplayer gameplay for up to 5 players, featuring an automated AI scoring judge powered by **Gemini AI**!

🚀 **Play it live on Streamlit Community Cloud here:** [https://onoma-zoo-fyto.streamlit.app/](https://onoma-zoo-fyto.streamlit.app/)

---

## 🌟 Key Features

*   **Real-Time Multiplayer:** Play instantly with your friends from any device (mobile, tablet, or PC) without needing to install anything.
*   **Dual Scoring Modes:**
    *   **👥 Anonymous Player Voting:** Players review and score each other's answers anonymously. Includes a smart deviation penalty system to prevent biased or unfair voting.
    *   **🤖 Gemini AI Judge:** Let the AI handle the grading. The `gemini-2.5-flash` model evaluates answers instantly, showing leniency for typos while strictly applying game rules.
*   **Intense "STOP" Mechanic:** Once a player completes their list and hits submit, a 20-second panic countdown starts for everyone else.
*   **STOP Penalty (AI Mode):** If the player who triggered the "STOP" countdown finishes with $\ge 2$ empty or incorrect answers, they suffer a strict 20-point penalty!
*   **Host Management Lobby:** The first player to connect is designated as the Host. The Host manages the scoring mode, enters the API Key, starts the rounds, and can kick players if needed.

---

## 🛠️ Tech Stack

*   **Python 3**
*   **Streamlit** (User Interface & App State)
*   **Google GenAI SDK** (For `gemini-2.5-flash` integration)
*   **Extra Streamlit Components** (For secure local cookie/user session handling)
*   **Streamlit Autorefresh** (For continuous real-time state synchronization)

---

## 💻 Local Installation & Setup

If you wish to run this game locally on your computer:

1. **Clone this repository:**
   ```bash
   git clone [https://github.com/YOUR_GITHUB_USERNAME/onoma-zoo-fyto.git](https://github.com/YOUR_GITHUB_USERNAME/onoma-zoo-fyto.git)
   cd onoma-zoo-fyto