import streamlit as st
from streamlit_autorefresh import st_autorefresh
import extra_streamlit_components as stx
import random
import time
import json

# 💡 Χρησιμοποιούμε το επίσημο google-genai SDK
try:
    from google import genai
    from google.genai import types
except ImportError:
    st.error("🚨 Παρακαλώ εγκαταστήστε το νέο SDK: `pip install google-genai`")
    st.stop()

st.set_page_config(page_title="Όνομα Ζώο Φυτό", page_icon="📝", layout="centered")

CATEGORIES = ["όνομα", "ζώο", "φυτό", "πράγμα", "επάγγελμα", "χρώμα", "χώρα-πόλη"]

cookie_manager = stx.CookieManager()


# =====================================================================
# ΚΕΝΤΡΙΚΗ ΜΝΗΜΗ ΠΑΙΧΝΙΔΙΟΥ (Κοινή για όλους τους παίκτες)
# =====================================================================
@st.cache_resource
def get_shared_game_data():
    return {
        "players": {},  # {username: {"score": 0, "answers": {...}, "ready": False, "voted": False}}
        "host": None,
        "current_letter": "",
        "used_letters": [],
        "game_phase": "LOBBY",
        "voting_mode": "PLAYERS",  # 🔥 "PLAYERS" ή "GEMINI"
        "gemini_api_key": "",  # 🔥 Αποθήκευση του κλειδιού στη μνήμη
        "all_votes": {},
        "round_penalties": {},
        "stop_triggered": False,
        "stop_timestamp": 0,
        "stop_by": None # 🔥 Καταγραφή του παίκτη που πάτησε STOP
    }


game = get_shared_game_data()
alphabet = list("ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ")

st.title("📝 Όνομα, Ζώο, Φυτό! (Multiplayer)")

if "username" not in st.session_state:
    st.session_state["username"] = None

saved_cookie_user = cookie_manager.get(cookie="zoofyto_user")

if st.session_state["username"] is None and saved_cookie_user:
    if saved_cookie_user in game["players"]:
        st.session_state["username"] = saved_cookie_user

if st.session_state["username"] is not None and st.session_state["username"] not in game["players"]:
    st.warning("🚨 Αποβλήθηκες από το παιχνίδι από τον Host!")
    cookie_manager.delete(cookie="zoofyto_user")
    st.session_state["username"] = None
    time.sleep(0.5)
    if st.button("Επιστροφή στο Login"):
        st.rerun()
    st.stop()

# =====================================================================
# 1. ΟΘΟΝΗ ΣΥΝΔΕΣΗΣ (LOGIN)
# =====================================================================
if st.session_state["username"] is None or st.session_state["username"] not in game["players"]:
    st.subheader("👤 Ταυτοποίηση Παίκτη")
    username_input = st.text_input("Γράψε το όνομά σου για να παίξεις:", max_chars=12).strip()

    will_be_host = (len(game["players"]) == 0 or game["host"] is None or game["host"] not in game["players"])

    host_password = ""
    if will_be_host:
        st.info("👑 Θα είσαι ο Host αυτού του δωματίου. Απαιτείται κωδικός πρόσβασης.")
        host_password = st.text_input("Εισάγετε τον Κωδικό Host:", type="password")

    if st.button("🎯 Είσοδος στο Παιχνίδι", type="primary"):
        if not username_input:
            st.error("Βάλε ένα έγκυρο όνομα.")
        elif username_input in game["players"]:
            st.error("Αυτό το όνομα χρησιμοποιείται ήδη!")
        elif len(game["players"]) >= 5:
            st.error("Το δωμάτιο είναι γεμάτο (Μέγιστο 5 παίκτες).")
        elif will_be_host and host_password != "1234":
            st.error("❌ Λάθος Κωδικός Host! Δεν μπορείς να δημιουργήσεις το δωμάτιο.")
        else:
            empty_answers = {cat: "" for cat in CATEGORIES}
            game["players"][username_input] = {
                "score": 0,
                "answers": empty_answers,
                "ready": False,
                "voted": False
            }
            st.session_state["username"] = username_input
            cookie_manager.set(cookie="zoofyto_user", val=username_input, max_age=86400)

            if will_be_host:
                game["host"] = username_input

            time.sleep(0.5)
            st.rerun()
    st.stop()

# =====================================================================
# 2. ΚΥΡΙΩΣ ΠΑΙΧΝΙΔΙ
# =====================================================================
my_user = st.session_state["username"]
is_host = (my_user == game["host"])

if is_host:
    st.success("👑 Είσαι ο **Host (Διαχειριστής)** του παιχνιδιού!")
else:
    st.info(
        f"🎮 Παίκτης: **{my_user}** | 👑 Host: **{game['host']}** | 🗳️ Βαθμολόγηση: **{'Gemini AI' if game['voting_mode'] == 'GEMINI' else 'Παίκτες'}**")

# --- SIDEBAR SCOREBOARD ---
st.sidebar.title(f"👤 {my_user}")
if st.sidebar.button("🚪 Έξοδος από το Παιχνίδι"):
    if my_user in game["players"]:
        del game["players"][my_user]
    if game["host"] == my_user:
        game["host"] = None
    st.session_state["username"] = None
    cookie_manager.delete(cookie="zoofyto_user")
    time.sleep(0.5)
    st.rerun()

st.sidebar.write("---")
st.sidebar.subheader("👥 Scoreboard")

for name, data in list(game["players"].items()):
    if game["game_phase"] == "VOTING":
        status = "🤖 AI..." if game["voting_mode"] == "GEMINI" else ("✅ Ψήφισε" if data["voted"] else "⏳ Ψηφίζει...")
    elif game["game_phase"] == "PLAYING":
        status = "✅ Έτοιμος" if data["ready"] else "⏳ Γράφει..."
    else:
        status = "💤"

    display_name = f"👑 {name}" if name == game["host"] else name
    st.sidebar.write(f"{status} **{display_name}**: {data['score']:.1f} pts")

    if is_host and name != my_user and game["game_phase"] != "GAME_OVER":
        if st.sidebar.button(f"❌ Αποβολή {name}", key=f"kick_{name}", type="secondary"):
            if name in game["players"]:
                del game["players"][name]
            st.rerun()

# --- ΦΑΣΗ 1: LOBBY ---
if game["game_phase"] == "LOBBY":
    st.subheader("🛋️ Lobby Αναμονής")
    st.write(f"Συνδεδεμένοι παίκτες: **{len(game['players'])}/5**")

    if is_host:
        st.write("---")
        st.subheader("⚙️ Ρυθμίσεις Βαθμολογίας Γύρου")

        # 🔥 Επιλογή Λειτουργίας Βαθμολόγησης
        chosen_mode = st.radio(
            "Τρόπος Βαθμολόγησης:",
            options=["PLAYERS", "GEMINI"],
            format_func=lambda x: "👥 Από τους Παίκτες (Ανώνυμα)" if x == "PLAYERS" else "🤖 Αυτόματα από το Gemini AI",
            key="voting_mode_radio"
        )

        api_key_input = ""
        if chosen_mode == "GEMINI":
            api_key_input = st.text_input(
                "Εισάγετε το Gemini API Key σας:",
                value=game["gemini_api_key"],
                type="password",
                help="Απαιτείται για την αυτόματη αξιολόγηση των απαντήσεων."
            )

        st.write("---")
        if st.button("🚀 ΞΕΚΙΝΑ ΤΟΝ ΓΥΡΟ", type="primary"):
            if len(game["players"]) < 1:
                st.error("Χρειάζεται τουλάχιστον 1 παίκτης για να ξεκινήσει το παιχνίδι.")
            elif chosen_mode == "GEMINI" and not api_key_input.strip():
                st.error("❌ Πρέπει να δώσετε ένα έγκυρο Gemini API Key!")
            else:
                # Αποθήκευση ρυθμίσεων στην κοινή μνήμη
                game["voting_mode"] = chosen_mode
                if chosen_mode == "GEMINI":
                    game["gemini_api_key"] = api_key_input.strip()

                available_letters = [l for l in alphabet if l not in game["used_letters"]]
                if not available_letters:
                    game["used_letters"] = []
                    available_letters = alphabet.copy()

                chosen_letter = random.choice(available_letters)
                game["used_letters"].append(chosen_letter)

                game["current_letter"] = chosen_letter
                game["game_phase"] = "PLAYING"
                game["stop_triggered"] = False
                game["stop_timestamp"] = 0
                game["stop_by"] = None
                game["all_votes"].clear()
                game["round_penalties"].clear()
                for p in game["players"]:
                    game["players"][p]["answers"] = {cat: "" for cat in CATEGORIES}
                    game["players"][p]["ready"] = False
                    game["players"][p]["voted"] = False

                for cat in CATEGORIES:
                    if f"input_{cat}" in st.session_state:
                        st.session_state[f"input_{cat}"] = ""
                st.rerun()
    else:
        st.info(f"⏳ Αναμονή από τον Host (**{game['host']}**) να ξεκινήσει το παιχνίδι...")

# --- ΦΑΣΗ 2: PLAYING ---
elif game["game_phase"] == "PLAYING":
    st.subheader(f"🔤 Γράμμα Γύρου: `{game['current_letter']}`")

    time_left = 20
    if game["stop_triggered"]:
        elapsed = time.time() - game["stop_timestamp"]
        time_left = int(20 - elapsed)
        if time_left < 0: time_left = 0

    if game["stop_triggered"]:
        if time_left > 0:
            st.error(f"🚨 Κάποιος πατήσε STOP! Απομένουν **{time_left}** δευτερόλεπτα!")
        else:
            st.error("🚨 Ο χρόνος τελείωσε! Γίνεται αυτόματη υποβολή...")

    if game["stop_triggered"] and time_left <= 0 and not game["players"].get(my_user, {}).get("ready", False):
        if my_user in game["players"]:
            game["players"][my_user]["answers"] = {
                cat: st.session_state.get(f"input_{cat}", "").strip().upper() for cat in CATEGORIES
            }
            game["players"][my_user]["ready"] = True

        if game["players"] and all(p_data["ready"] for p_data in game["players"].values()):
            game["all_votes"] = {p: {cat: {} for cat in CATEGORIES} for p in game["players"]}
            game["game_phase"] = "VOTING"
        st.rerun()

    if not game["players"].get(my_user, {}).get("ready", False):
        with st.form("game_form", clear_on_submit=False):
            onoma_input = st.text_input("👤 Όνομα:", value=st.session_state.get("input_όνομα", ""), key="input_όνομα")
            zoo_input = st.text_input("🦁 Ζώο:", value=st.session_state.get("input_ζώο", ""), key="input_ζώο")
            fyto_input = st.text_input("🌿 Φυτό:", value=st.session_state.get("input_φυτό", ""), key="input_φυτό")
            pragma_input = st.text_input("📦 Πράγμα:", value=st.session_state.get("input_πράγμα", ""),
                                         key="input_πράγμα")
            epaggelma_input = st.text_input("👨‍🍳 Επάγγελμα:", value=st.session_state.get("input_επάγγελμα", ""),
                                            key="input_επάγγελμα")
            xroma_input = st.text_input("🎨 Χρώμα:", value=st.session_state.get("input_χρώμα", ""), key="input_χρώμα")
            xora_input = st.text_input("🌍 Χώρα-Πόλη:", value=st.session_state.get("input_χώρα-πόλη", ""),
                                       key="input_χώρα-πόλη")

            submitted = st.form_submit_button("STOP / Υποβολή")

            if submitted:
                if my_user in game["players"]:
                    game["players"][my_user]["answers"] = {
                        "όνομα": onoma_input.strip().upper(),
                        "ζώο": zoo_input.strip().upper(),
                        "φυτό": fyto_input.strip().upper(),
                        "πράγμα": pragma_input.strip().upper(),
                        "επάγγελμα": epaggelma_input.strip().upper(),
                        "χρώμα": xroma_input.strip().upper(),
                        "χώρα-πόλη": xora_input.strip().upper()
                    }
                    game["players"][my_user]["ready"] = True

                if not game["stop_triggered"]:
                    game["stop_triggered"] = True
                    game["stop_timestamp"] = time.time()
                    game["stop_by"] = my_user # 🔥 Καταγράφουμε ποιος βάρεσε το STOP

                if game["players"] and all(p_data["ready"] for p_data in game["players"].values()):
                    game["all_votes"] = {p: {cat: {} for cat in CATEGORIES} for p in game["players"]}
                    game["game_phase"] = "VOTING"
                st.rerun()
    else:
        st.info("⏳ Έχεις υποβάλει επιτυχώς! Περιμένεις τους υπόλοιπους παίκτες...")

# --- ΦΑΣΗ 3: VOTING (ΑΝΩΝΥΜΗ Ή AI ΒΑΘΜΟΛΟΓΗΣΗ) ---
elif game["game_phase"] == "VOTING":

    # 🔥 ΕΠΙΛΟΓΗ ΒΑΘΜΟΛΟΓΗΣΗΣ ΑΠΟ GEMINI AI
    if game["voting_mode"] == "GEMINI":
        st.subheader("🤖 Το Gemini AI βαθμολογεί τις απαντήσεις...")
        st.info("Παρακαλώ περιμένετε, η επεξεργασία γίνεται σε πραγματικό χρόνο.")

        if "ai_processing" not in st.session_state:
            st.session_state["ai_processing"] = True

            try:
                client = genai.Client(api_key=game["gemini_api_key"])

                round_data = {}
                for p_name, p_data in game["players"].items():
                    round_data[p_name] = p_data["answers"]

                prompt = f"""
                Είσαι ο κριτής στο ελληνικό παιχνίδι "Όνομα Ζώο Φυτό".
                Το γράμμα αυτού του γύρου είναι το: "{game['current_letter']}".

                Ακολουθούν οι απαντήσεις των παικτών σε μορφή JSON:
                {json.dumps(round_data, ensure_ascii=False, indent=2)}

                Κανόνες Βαθμολόγησης (Εφάρμοσε αυστηρά με τη σειρά):
                1. Να είσαι επιεικής με μικρά ορθογραφικά λάθη, αναριθμητισμούς ή αν ξεφύγει κάποιο γράμμα κατά την γρήγορη πληκτρολόγηση (π.χ. "ΛΟΙΝΤΑΡΙ" αντί "ΛΙΟΝΤΑΡΙ"). Αν η λέξη είναι προφανής και έγκυρη, θεώρησέ την ΣΩΣΤΗ.
                2. Αν η απάντηση είναι κενή, τελείως λανθασμένη/ανύπαρκτη ή ξεκινάει από τελείως άσχετο γράμμα, δώσε 0 πόντους.
                3. Αν σε μια κατηγορία ΜΟΝΟ ΕΝΑΣ παίκτης από όλο το τραπέζι έχει δώσει σωστή απάντηση (όλοι οι άλλοι έχουν κενό ή 0), αυτός ο παίκτης παίρνει 20 πόντους.
                4. Αν η απάντηση είναι σωστή και δεν την έχει γράψει κανένας άλλος, αλλά έχουν απαντήσει σωστά κι άλλοι παίκτες (με διαφορετικές λέξεις) στην ίδια κατηγορία, δώσε 10 πόντους.
                5. Αν η απάντηση είναι σωστή αλλά την έχει γράψει και κάποιος άλλος παίκτης στην ίδια κατηγορία (ίδια λέξη), δώσε 5 πόντους στον καθένα.

                Επίστρεψε ΑΠΟΚΛΕΙΣΤΙΚΑ ΚΑΙ ΜΟΝΟ ένα έγκυρο JSON αντικείμενο (χωρίς markdown block ή άλλο κείμενο) στην παρακάτω δομή:
                {{
                  "παίκτης_1": {{"όνομα": 10, "ζώο": 5, ...}},
                  "παίκτης_2": {{"όνομα": 0, "ζώο": 5, ...}}
                }}
                """

                response = client.models.generate_content(
                    model='gemini-3.5-flash',
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json"
                    )
                )

                # 👁️ Debug print στο terminal
                print("\n" + "=" * 40)
                print("🤖 ΑΠΑΝΤΗΣΗ GEMINI ΓΙΑ ΑΥΤΟΝ ΤΟΝ ΓΥΡΟ:")
                print(response.text)
                print("=" * 40 + "\n")

                ai_results = json.loads(response.text)
                game["round_penalties"].clear()

                for p in game["players"]:
                    game["round_penalties"][p] = 0.0
                    zeros_count = 0
                    round_gain = 0.0

                    for cat in CATEGORIES:
                        score = float(ai_results.get(p, {}).get(cat, 0))
                        # Αρχικοποιούμε το εσωτερικό dict αν δεν υπάρχει
                        if cat not in game["all_votes"][p]:
                            game["all_votes"][p][cat] = {}
                        game["all_votes"][p][cat]["AI"] = score
                        round_gain += score
                        if score == 0:
                            zeros_count += 1

                    # 🔥 ΕΛΕΓΧΟΣ ΠΟΙΝΗΣ STOP:
                    if zeros_count >= 2 and game.get("stop_by") == p:
                        game["round_penalties"][p] = 20.0
                        round_gain -= 20.0

                    game["players"][p]["score"] += round_gain

                game["game_phase"] = "RESULTS"
                st.rerun()

            except Exception as e:
                st.error(f"❌ Σφάλμα κατά την επικοινωνία με το Gemini API: {e}")
                if st.button("Δοκιμάστε ξανά"):
                    if "ai_processing" in st.session_state:
                        del st.session_state["ai_processing"]
                    st.rerun()
            finally:
                if "ai_processing" in st.session_state:
                    del st.session_state["ai_processing"]

    # 👥 ΚΛΑΣΙΚΗ ΑΝΩΝΥΜΗ ΨΗΦΟΦΟΡΙΑ ΑΠΟ ΠΑΙΚΤΕΣ
    else:
        st.subheader(f"🗳️ Ανώνυμη Βαθμολόγηση (Γράμμα: {game['current_letter']})")

        if not game["players"].get(my_user, {}).get("voted", False):
            st.write("Βαθμολόγησε τις απαντήσεις των άλλων παικτών:")

            other_players = [p for p in game["players"] if p != my_user]
            if not other_players: other_players = [my_user]

            with st.form("voting_form"):
                temp_votes = {}

                for category in CATEGORIES:
                    st.markdown(f"### 📌 Κατηγορία: {category.upper()}")
                    my_ans = game["players"][my_user]["answers"].get(category, "")
                    if not my_ans: my_ans = "[ΚΕΝΟ / ΚΑΜΙΑ ΑΠΑΝΤΗΣΗ]"
                    st.markdown(f"💡 **Η δική σου απάντηση:** `{my_ans}`")

                    shuffled_targets = other_players.copy()
                    random.seed(hash(my_user + category))
                    random.shuffle(shuffled_targets)

                    for target in shuffled_targets:
                        if target in game["players"]:
                            ans = game["players"][target]["answers"][category]
                            if not ans: ans = "[ΚΕΝΟ / ΚΑΜΙΑ ΑΠΑΝΤΗΣΗ]"

                            vote_key = f"{target}_{category}"

                            if ans == "[ΚΕΝΟ / ΚΑΜΙΑ ΑΠΑΝΤΗΣΗ]":
                                st.text(f"📝 Απάντηση: {ans} ➡️ 0 πόντοι")
                                temp_votes[vote_key] = 0
                            else:
                                score_selection = st.radio(
                                    f"Απάντηση: **{ans}**",
                                    options=[0, 5, 10, 20],
                                    index=2,
                                    horizontal=True,
                                    key=f"radio_{vote_key}_{my_user}"
                                )
                                temp_votes[vote_key] = score_selection
                    st.write("---")

                submit_votes = st.form_submit_button("Υποβολή Βαθμολογίας")

                if submit_votes:
                    for vote_key, score in temp_votes.items():
                        target, category = vote_key.split("_")
                        if target in game["all_votes"]:
                            game["all_votes"][target][category][my_user] = score

                    if my_user in game["players"]:
                        game["players"][my_user]["voted"] = True

                    if game["players"] and all(p_data["voted"] for p_data in game["players"].values()):
                        avg_scores = {p: {cat: 0.0 for cat in CATEGORIES} for p in game["players"]}
                        for p in list(game["players"].keys()):
                            for category in CATEGORIES:
                                votes_dict = game["all_votes"].get(p, {}).get(category, {})
                                if votes_dict:
                                    avg_scores[p][category] = sum(votes_dict.values()) / len(votes_dict)

                        game["round_penalties"].clear()
                        for voter in list(game["players"].keys()):
                            total_deviation = 0.0
                            other_players_voted = 0

                            for target in list(game["players"].keys()):
                                if target == voter: continue

                                player_has_votes = False
                                for category in CATEGORIES:
                                    target_votes = game["all_votes"].get(target, {}).get(category, {})
                                    if voter in target_votes:
                                        user_vote = target_votes[voter]
                                        actual_avg = avg_scores[target][category]
                                        total_deviation += abs(user_vote - actual_avg)
                                        player_has_votes = True

                                if player_has_votes: other_players_voted += 1

                            penalty = total_deviation / other_players_voted if other_players_voted > 0 else 0.0
                            game["round_penalties"][voter] = penalty

                        for p in list(game["players"].keys()):
                            round_gain = sum(avg_scores[p][cat] for cat in CATEGORIES)
                            penalty_loss = game["round_penalties"].get(p, 0.0)
                            game["players"][p]["score"] += (round_gain - penalty_loss)

                        game["game_phase"] = "RESULTS"
                    st.rerun()
        else:
            st.info("⏳ Περιμένεις να ψηφίσουν και οι υπόλοιποι παίκτες...")

# --- ΦΑΣΗ 4: RESULTS ---
elif game["game_phase"] == "RESULTS":
    st.subheader("📊 Αποτελέσματα Γύρου & Βαθμολογίες")
    st.write(f"Γράμμα γύρου: **{game['current_letter']}** | Λειτουργία: **{game['voting_mode']}**")

    results_data = []
    for name, data in list(game["players"].items()):
        row = {"Παίκτης": name}
        for category in CATEGORIES:
            votes = game["all_votes"].get(name, {}).get(category, {}).values()
            avg = sum(votes) / len(votes) if votes else 0
            ans = data['answers'][category] if data['answers'][category] else "-"

            if game["voting_mode"] == "GEMINI":
                row[category.capitalize()] = f"{ans} (AI: {avg:.0f})"
            else:
                row[category.capitalize()] = f"{ans} (M.O: {avg:.1f})"

        if game["voting_mode"] == "PLAYERS":
            current_penalty = game["round_penalties"].get(name, 0.0)
            row["Penalty Απόκλισης"] = f"-{current_penalty:.1f} pts"
        elif game["voting_mode"] == "GEMINI":
            current_penalty = game["round_penalties"].get(name, 0.0)
            if current_penalty > 0:
                row["Ποινή STOP (>=2 λάθη)"] = f"-{current_penalty:.1f} pts"

        row["Συνολικό Σκορ"] = f"{data['score']:.1f} pts"
        results_data.append(row)

    st.table(results_data)

    if is_host:
        if st.button("🔄 Επόμενος Γύρος", type="primary"):
            available_letters = [l for l in alphabet if l not in game["used_letters"]]
            if not available_letters:
                game["used_letters"] = []
                available_letters = alphabet.copy()

            chosen_letter = random.choice(available_letters)
            game["used_letters"].append(chosen_letter)

            game["current_letter"] = chosen_letter
            game["game_phase"] = "PLAYING"
            game["stop_triggered"] = False
            game["stop_timestamp"] = 0
            game["stop_by"] = None
            game["all_votes"].clear()
            game["round_penalties"].clear()
            for p in game["players"]:
                game["players"][p]["answers"] = {cat: "" for cat in CATEGORIES}
                game["players"][p]["ready"] = False
                game["players"][p]["voted"] = False

            for cat in CATEGORIES:
                if f"input_{cat}" in st.session_state:
                    st.session_state[f"input_{cat}"] = ""
            st.rerun()
    else:
        st.info(f"⏳ Αναμονή από τον Host (**{game['host']}**) για να ξεκινήσει τον επόμενο γύρο...")

# --- ΦΑΣΗ 5: GAME OVER ---
elif game["game_phase"] == "GAME_OVER":
    st.subheader("🏆 Τελικά Αποτελέσματα Παιχνιδιού!")

    if game["players"]:
        sorted_players = sorted(game["players"].items(), key=lambda x: x[1]["score"], reverse=True)
        winner_name, winner_data = sorted_players[0]
        st.balloons()
        st.success(f"🥇 Μεγάλος Νικητής είναι ο **{winner_name}** με **{winner_data['score']:.1f}** πόντους!")

        st.write("### 📜 Τελική Κατάταξη:")
        for idx, (name, data) in enumerate(sorted_players):
            st.write(f"{idx + 1}. **{name}**: {data['score']:.1f} πόντοι")

    st.write("---")
    if is_host:
        if st.button("🎮 Δημιουργία Νέου Παιχνιδιού", type="primary"):
            game["used_letters"] = []
            game["current_letter"] = ""
            game["all_votes"].clear()
            game["round_penalties"].clear()
            game["stop_triggered"] = False
            game["stop_timestamp"] = 0
            game["stop_by"] = None
            for p in game["players"]:
                game["players"][p]["score"] = 0
                game["players"][p]["answers"] = {cat: "" for cat in CATEGORIES}
                game["players"][p]["ready"] = False
                game["players"][p]["voted"] = False

            for cat in CATEGORIES:
                if f"input_{cat}" in st.session_state:
                    st.session_state[f"input_{cat}"] = ""

            game["game_phase"] = "LOBBY"
            st.rerun()

st_autorefresh(interval=1000, key="game_refresh")