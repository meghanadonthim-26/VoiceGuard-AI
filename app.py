# ==============================================================
# VOICEGUARD AI - COMPLETE AI VOICE CLONING DETECTION WEBSITE
# Home | Dashboard | Analysis | History | About
# ==============================================================

import os
import csv
import html
import sqlite3
import tempfile
import subprocess
import gradio as gr

from datetime import datetime
from transformers import pipeline


# ==============================================================
# 1. MODEL LOADING
# ==============================================================

print("Loading VoiceGuard AI detection model...")

MODEL_NAME = "Hemgg/Deepfake-audio-detection"

detector = pipeline(
    "audio-classification",
    model=MODEL_NAME
)

print("VoiceGuard AI model loaded successfully!")


# ==============================================================
# 2. DATABASE INITIALIZATION
# ==============================================================

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voiceguard.db")

def initialize_database():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detection_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT,
            result TEXT,
            ai_score REAL,
            human_score REAL,
            date_time TEXT
        )
    """)

    conn.commit()
    conn.close()


initialize_database()

print("VoiceGuard AI database ready!")


# ==============================================================
# 3. AUDIO CONVERSION
# ==============================================================

def convert_audio(file_path):

    if not file_path:
        raise ValueError("Please upload an audio or video file.")

    temp_file = tempfile.NamedTemporaryFile(
        suffix=".wav",
        delete=False
    )

    wav_path = temp_file.name
    temp_file.close()

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i", file_path,
            "-vn",
            "-ac", "1",
            "-ar", "16000",
            wav_path
        ],
        capture_output=True,
        check=True
    )

    return wav_path


def prepare_audio_preview(file_path):

    if not file_path:
        return None

    try:
        return convert_audio(file_path)

    except Exception:
        return None


# ==============================================================
# 4. VOICE DETECTION FUNCTION
# ==============================================================

def detect_voice(file_path):

    if not file_path:
        return (
            "Please upload an audio or video file.",
            None,
            ""
        )

    wav_path = None

    try:

        wav_path = convert_audio(file_path)

        predictions = detector(wav_path)

        scores = {
            item["label"]: float(item["score"])
            for item in predictions
        }

        ai_score = scores.get("AIVoice", 0)
        human_score = scores.get("HumanVoice", 0)

        predicted_label = max(scores, key=scores.get)

        confidence = scores[predicted_label] * 100

        if predicted_label == "AIVoice":

            result = "AI-GENERATED VOICE DETECTED"
            color = "#ff6464"
            icon = "⚠️"

        else:

            result = "HUMAN VOICE DETECTED"
            color = "#38d9a9"
            icon = "✓"

        # Save result to existing database

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO detection_history
            (filename, result, ai_score, human_score, date_time)
            VALUES (?, ?, ?, ?, ?)
        """, (
            os.path.basename(file_path),
            predicted_label,
            ai_score * 100,
            human_score * 100,
            datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        ))

        conn.commit()
        conn.close()

        result_html = f"""
        <div class="vg-result">

            <div style="font-size:45px;">{icon}</div>

            <h2 style="color:{color};">
                {result}
            </h2>

            <p style="color:#c7c3e3;">
                Model prediction confidence:
                <b>{confidence:.2f}%</b>
            </p>

            <div class="vg-score-row">
                <span>AI Voice</span>
                <b>{ai_score*100:.2f}%</b>
            </div>

            <div class="vg-progress">
                <div style="
                    width:{ai_score*100:.2f}%;
                    background:#a178f0;
                    height:100%;
                    border-radius:20px;
                "></div>
            </div>

            <div class="vg-score-row">
                <span>Human Voice</span>
                <b>{human_score*100:.2f}%</b>
            </div>

            <div class="vg-progress">
                <div style="
                    width:{human_score*100:.2f}%;
                    background:#579de8;
                    height:100%;
                    border-radius:20px;
                "></div>
            </div>

            <p style="color:#aaa;font-size:12px;margin-top:20px;">
                These are model estimates, not definitive proof
                of whether a voice is authentic.
            </p>

        </div>
        """

        return (
            f"### {icon} {result}",
            scores,
            result_html
        )

    except Exception as e:

        return (
            f"### Analysis error: {str(e)}",
            None,
            ""
        )

    finally:

        if wav_path and os.path.exists(wav_path):

            try:
                os.remove(wav_path)
            except OSError:
                pass


# ==============================================================
# 5. HISTORY FUNCTIONS
# ==============================================================

def load_history():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, filename, result, ai_score,
               human_score, date_time
        FROM detection_history
        ORDER BY id DESC
    """)

    rows = cursor.fetchall()

    conn.close()

    return rows


def filter_history(search_text="", result_filter="All"):

    rows = load_history()

    search_text = (search_text or "").lower().strip()

    filtered = []

    for row in rows:

        record_id, filename, result, ai, human, date = row

        if search_text and search_text not in str(filename).lower():
            continue

        if result_filter == "AI Voice" and result != "AIVoice":
            continue

        if result_filter == "Human Voice" and result != "HumanVoice":
            continue

        filtered.append(row)

    return filtered


def export_history():

    rows = load_history()

    file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voiceguard_history.csv")

    with open(file_path, "w", newline="", encoding="utf-8") as file:

        writer = csv.writer(file)

        writer.writerow([
            "ID",
            "Filename",
            "Result",
            "AI Score",
            "Human Score",
            "Date Time"
        ])

        writer.writerows(rows)

    return file_path


def delete_history_record(record_id, confirmed):

    if not confirmed:
        return load_history(), "Please confirm before deleting.", False

    try:

        record_id = int(record_id)

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute(
            "DELETE FROM detection_history WHERE id = ?",
            (record_id,)
        )

        deleted = cursor.rowcount

        conn.commit()
        conn.close()

        if deleted:
            message = f"Record #{record_id} deleted successfully."
        else:
            message = f"No record found with ID {record_id}."

        return load_history(), message, False

    except Exception as e:

        return load_history(), f"Delete error: {str(e)}", False


def clear_all_history(confirmed):

    if not confirmed:
        return load_history(), "Please confirm before clearing history.", False

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("DELETE FROM detection_history")

    conn.commit()
    conn.close()

    return [], "All history records have been cleared.", False


# ==============================================================
# 6. DASHBOARD STATISTICS
# ==============================================================

def dashboard_data():

    rows = load_history()

    total = len(rows)

    ai_count = sum(1 for row in rows if row[2] == "AIVoice")

    human_count = sum(1 for row in rows if row[2] == "HumanVoice")

    ai_percent = (ai_count / total * 100) if total else 0

    human_percent = (human_count / total * 100) if total else 0

    chart_html = f"""
    <div class="vg-card">

        <h3>Detection Overview</h3>

        <div class="vg-score-row">
            <span>AI Voice</span>
            <b>{ai_percent:.1f}%</b>
        </div>

        <div class="vg-progress">
            <div style="
                width:{ai_percent}%;
                background:#a178f0;
                height:100%;
                border-radius:20px;
            "></div>
        </div>

        <div class="vg-score-row">
            <span>Human Voice</span>
            <b>{human_percent:.1f}%</b>
        </div>

        <div class="vg-progress">
            <div style="
                width:{human_percent}%;
                background:#579de8;
                height:100%;
                border-radius:20px;
            "></div>
        </div>

        <p style="color:#999;font-size:12px;">
            Statistics calculated from saved detection records.
        </p>

    </div>
    """

    recent = rows[:5]

    return (
        total,
        ai_count,
        human_count,
        f"{human_percent:.1f}%",
        chart_html,
        recent
    )


# ==============================================================
# 7. PROFESSIONAL WEBSITE DESIGN
# ==============================================================

custom_css = """

.gradio-container {
    background:
        radial-gradient(ellipse at top right, #24164b 0%, transparent 38%),
        linear-gradient(135deg, #080817, #15132b, #090d20) !important;
    color: white !important;
    max-width: 1350px !important;
    margin: auto !important;
}

footer {
    display: none !important;
}

.vg-hero {
    min-height: 390px;
    padding: 50px 38px;
    border-radius: 24px;

    background:
        radial-gradient(ellipse at 80% 45%, #39217d 0%, transparent 40%),
        linear-gradient(120deg, #11102c, #171238 60%, #101c3c);

    border: 1px solid #51418c;
    box-shadow: 0 0 35px #5534aa22;

    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 25px;
}

.vg-hero h1 {
    font-size: clamp(35px, 5vw, 55px);
    color: white;
    margin: 12px 0;
}

.vg-hero p {
    color: #c4c1df;
    font-size: 16px;
    line-height: 1.8;
}

.vg-tag {
    color: #c3a5ff;
    letter-spacing: 2px;
    font-size: 11px;
    font-weight: bold;
}

.vg-shield {
    font-size: 120px;
    color: #a78bfa;
    text-shadow: 0 0 35px #815cff;
    animation: floatShield 3s ease-in-out infinite;
}

@keyframes floatShield {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-12px); }
}

.vg-wave {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 6px;
    height: 65px;
    margin-top: 15px;
}

.vg-wave span {
    width: 5px;
    border-radius: 10px;
    background: linear-gradient(#a78bfa, #4c8ee8);
    animation: wave 1s ease-in-out infinite alternate;
}

.vg-wave span:nth-child(2n) {
    animation-delay: .2s;
}
.vg-wave span:nth-child(3n) {
    animation-delay: .4s;
}
.vg-wave span:nth-child(4n) {
    animation-delay: .6s;
}

@keyframes wave {
    from { height: 12px; }
    to { height: 55px; }
}

.vg-card {
    background: linear-gradient(145deg, #1c1938, #12152d);
    border: 1px solid #39345f;
    border-radius: 17px;
    padding: 22px;
    margin-bottom: 12px;
}

.vg-result {
    background: linear-gradient(145deg, #1d193b, #10162e);
    border: 1px solid #51418c;
    border-radius: 18px;
    padding: 25px;
    text-align: center;
    margin-top: 15px;
}

.vg-score-row {
    display: flex;
    justify-content: space-between;
    color: #ddd;
    margin-top: 17px;
    margin-bottom: 8px;
}

.vg-progress {
    height: 10px;
    background: #30294c;
    border-radius: 20px;
    overflow: hidden;
}

.vg-small {
    color: #aaa;
    font-size: 13px;
}

button {
    transition: all .25s ease !important;
}

button:hover {
    box-shadow: 0 0 18px #916bff77 !important;
    transform: translateY(-2px);
}

button.primary {
    background: linear-gradient(90deg, #7546df, #4969dc) !important;
    border: none !important;
}

/* HIGH VISIBILITY NAVIGATION */

.gradio-container button[role="tab"] {
    color: #ffffff !important;
    opacity: 1 !important;
    font-size: 16px !important;
    font-weight: 700 !important;
    background: #24203f !important;
    border: 1px solid #51418c !important;
    border-radius: 10px !important;
    padding: 12px 18px !important;
}

.gradio-container button[role="tab"][aria-selected="true"] {
    background: linear-gradient(110deg, #7546df, #4969dc) !important;
    color: white !important;
}





"""


# ==============================================================
# 8. MAIN GRADIO WEBSITE
# ==============================================================

with gr.Blocks(
    theme=gr.themes.Base(
        primary_hue="violet",
        secondary_hue="blue",
        neutral_hue="slate"
    ),
    css=custom_css,
    title="VoiceGuard AI"
) as demo:

    # TOP NAVIGATION

    gr.HTML("""
    <div style="
        display:flex;
        justify-content:space-between;
        align-items:center;
        padding:18px 10px;
        border-bottom:1px solid #292449;
    ">

        <div style="
            font-size:23px;
            font-weight:800;
            color:#c3a5ff;
        ">
            🛡️ VoiceGuard AI
        </div>

        <div style="color:#c9c5e6;font-size:13px;">
            AI VOICE SECURITY PLATFORM
        </div>

    </div>
    """)

    
    with gr.Tabs() as tabs:

        # ======================================================
        # HOME
        # ======================================================

        with gr.Tab("🏠 Home"):

            gr.HTML("""
            <div class="vg-hero">

                <div style="max-width:650px;">

                    <div class="vg-tag">
                        ✦ AI-POWERED VOICE SECURITY
                    </div>

                    <h1>VoiceGuard AI</h1>

                    <h2 style="color:#c5b3ff;font-size:23px;">
                        Is That Voice Really Human?
                    </h2>

                    <p>
                        Detect AI-generated voices with intelligent
                        audio analysis. Upload, analyse and review
                        voice samples using our deep learning model.
                    </p>

                    <div style="
                        margin-top:25px;
                        color:#b9a2ff;
                        font-size:14px;
                    ">
                        ⚡ Instant Analysis
                        &nbsp;&nbsp; ◈ AI Detection
                        &nbsp;&nbsp; 🔒 Secure Processing
                    </div>

                    <p style="font-size:12px;color:#aaa;">
                        Select the Analysis tab above to get started.
                    </p>

                </div>

                <div style="text-align:center;">

                    <div class="vg-shield" style="
    width:180px;
    height:200px;
    display:flex;
    align-items:center;
    justify-content:center;
    background:transparent;
    font-size:initial;
">
    <svg viewBox="0 0 180 200" width="180" height="200"
         xmlns="http://www.w3.org/2000/svg"
         style="filter:drop-shadow(0 0 18px #9560ff);">

        <defs>
            <linearGradient id="shieldGradient" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#a78bfa"/>
                <stop offset="50%" stop-color="#6366f1"/>
                <stop offset="100%" stop-color="#38bdf8"/>
            </linearGradient>
        </defs>

        <path d="M90 10 L155 38 L150 105
                 Q145 155 90 188
                 Q35 155 30 105 L25 38 Z"
              fill="#171333"
              stroke="url(#shieldGradient)"
              stroke-width="5"
              stroke-linejoin="round"/>

        <path d="M90 25 L142 47 L138 103
                 Q133 145 90 172
                 Q47 145 42 103 L38 47 Z"
              fill="none"
              stroke="#8b5cf6"
              stroke-width="1.5"
              opacity=".5"/>

        <g stroke="#b9a2ff" stroke-width="5"
           stroke-linecap="round">
            <path d="M57 96 V105"/>
            <path d="M70 80 V120"/>
            <path d="M83 65 V135"/>
            <path d="M96 88 V112"/>
            <path d="M109 72 V128"/>
            <path d="M122 91 V109"/>
        </g>
    </svg>
</div>

                    <div class="vg-wave">
                        <span></span><span></span><span></span>
                        <span></span><span></span><span></span>
                        <span></span><span></span><span></span>
                        <span></span><span></span><span></span>
                    </div>

                </div>

            </div>
            """)
            get_started = gr.Button("🚀 Get Started", variant="primary", size="lg")


            gr.Markdown("## ✨ Explore VoiceGuard AI")

            with gr.Row():

                with gr.Column():
                    gr.HTML("""
                    <div class="vg-card">
                        <h3 style="color:#c4a5ff;">
                            🎙️ Voice Analysis
                        </h3>
                        <p class="vg-small">
                            Upload audio or video and identify
                            possible AI-generated voices.
                        </p>
                    </div>
                    """)

                with gr.Column():
                    gr.HTML("""
                    <div class="vg-card">
                        <h3 style="color:#8ebaff;">
                            📊 Smart Dashboard
                        </h3>
                        <p class="vg-small">
                            View detection statistics and
                            analyse your activity.
                        </p>
                    </div>
                    """)

                with gr.Column():
                    gr.HTML("""
                    <div class="vg-card">
                        <h3 style="color:#62d6b0;">
                            📜 Detection History
                        </h3>
                        <p class="vg-small">
                            Search, review and export
                            previous analysis records.
                        </p>
                    </div>
                    """)

            gr.Markdown(
                "### Intelligent detection. Clear results. "
                "Better awareness."
            )

        # ======================================================
        # DASHBOARD
        # ======================================================

        with gr.Tab("📊 Dashboard"):

            gr.Markdown("# Analytics Dashboard")

            gr.Markdown(
                "A live overview of your saved voice detection records."
            )

            with gr.Row():

                total_number = gr.Number(
                    label="Total Analyses",
                    value=0,
                    interactive=False
                )

                ai_number = gr.Number(
                    label="AI Voices Detected",
                    value=0,
                    interactive=False
                )

                human_number = gr.Number(
                    label="Human Voices Detected",
                    value=0,
                    interactive=False
                )

                human_share = gr.Textbox(
                    label="Human Detection Share",
                    value="0%",
                    interactive=False
                )

            dashboard_chart = gr.HTML()

            dashboard_recent = gr.Dataframe(
                headers=[
                    "ID",
                    "Filename",
                    "Result",
                    "AI Score",
                    "Human Score",
                    "Date Time"
                ],
                value=[],
                interactive=False,
                label="Recent Activity"
            )

            dashboard_refresh = gr.Button(
                "🔄 Refresh Dashboard",
                variant="primary"
            )

            dashboard_refresh.click(
                fn=dashboard_data,
                outputs=[
                    total_number,
                    ai_number,
                    human_number,
                    human_share,
                    dashboard_chart,
                    dashboard_recent
                ]
            )

        # ======================================================
        # VOICE ANALYSIS
        # ======================================================

        with gr.Tab("🎙️ Analysis", id="analysis"):
       

            gr.Markdown("# Voice Analysis")

            gr.Markdown(
                "Upload an audio or video sample to begin detection."
            )

            audio_file = gr.File(
                label="Upload Audio or Video",
                file_types=[
                    ".wav",
                    ".mp3",
                    ".mp4",
                    ".m4a",
                    ".ogg",
                    ".flac"
                ],
                type="filepath"
            )

            audio_preview = gr.Audio(
                label="Audio Preview",
                type="filepath"
            )

            audio_file.change(
                fn=prepare_audio_preview,
                inputs=audio_file,
                outputs=audio_preview
            )

            analyse_btn = gr.Button(
                "🔍 ANALYSE VOICE",
                variant="primary",
                size="lg"
            )

            result_text = gr.Markdown()

            prediction_label = gr.Label(
                label="Detection Probabilities",
                num_top_classes=2
            )

            result_html = gr.HTML()

            analyse_event = analyse_btn.click(
                fn=detect_voice,
                inputs=audio_file,
                outputs=[
                    result_text,
                    prediction_label,
                    result_html
                ]
            )

            analyse_event.then(
                fn=load_history,
                outputs=history_table if False else None
            ) if False else None

            analyse_event.then(
                fn=dashboard_data,
                outputs=[
                    total_number,
                    ai_number,
                    human_number,
                    human_share,
                    dashboard_chart,
                    dashboard_recent
                ]
            )

        # ======================================================
        # HISTORY
        # ======================================================

        with gr.Tab("📜 History"):

            gr.Markdown("# Detection History")

            gr.Markdown(
                "Search, filter, manage and export your previous analyses."
            )

            with gr.Row():

                history_search = gr.Textbox(
                    label="Search by filename",
                    placeholder="Enter filename..."
                )

                history_filter = gr.Dropdown(
                    choices=[
                        "All",
                        "AI Voice",
                        "Human Voice"
                    ],
                    value="All",
                    label="Filter by result"
                )

            history_table = gr.Dataframe(
                headers=[
                    "ID",
                    "Filename",
                    "Result",
                    "AI Score",
                    "Human Score",
                    "Date Time"
                ],
                value=load_history(),
                interactive=False,
                label="Saved Detection Records"
            )

            with gr.Row():

                search_btn = gr.Button(
                    "🔍 Search / Filter",
                    variant="primary"
                )

                refresh_history_btn = gr.Button(
                    "🔄 Refresh History"
                )

                download_btn = gr.DownloadButton(
                    "⬇️ Download CSV",
                    variant="primary"
                )

            search_btn.click(
                fn=filter_history,
                inputs=[
                    history_search,
                    history_filter
                ],
                outputs=history_table
            )

            refresh_history_btn.click(
                fn=load_history,
                outputs=history_table
            )

            download_btn.click(
                fn=export_history,
                outputs=download_btn
            )

            gr.Markdown("### Delete an Individual Record")

            with gr.Row():

                delete_id = gr.Textbox(
                    label="Record ID",
                    placeholder="Enter the ID to delete"
                )

                delete_confirm = gr.Checkbox(
                    label="I confirm this deletion"
                )

            delete_btn = gr.Button(
                "🗑️ Delete Selected Record",
                variant="stop"
            )

            delete_status = gr.Markdown()

            delete_btn.click(
                fn=delete_history_record,
                inputs=[
                    delete_id,
                    delete_confirm
                ],
                outputs=[
                    history_table,
                    delete_status,
                    delete_confirm
                ]
            )

            gr.Markdown("### Clear All History")

            clear_confirm = gr.Checkbox(
                label="I understand that this will delete all history records"
            )

            clear_btn = gr.Button(
                "⚠️ Clear All History",
                variant="stop"
            )

            clear_status = gr.Markdown()

            clear_btn.click(
                fn=clear_all_history,
                inputs=clear_confirm,
                outputs=[
                    history_table,
                    clear_status,
                    clear_confirm
                ]
            )

        # ======================================================
        # ABOUT
        # ======================================================

        with gr.Tab("ℹ️ About"):

            gr.Markdown("# About VoiceGuard AI")

            gr.HTML("""
            <div class="vg-card">

                <h2 style="color:#c3a5ff;">
                    AI-Powered Voice Cloning Detection
                </h2>

                <p style="color:#ccc;line-height:1.8;">
                    VoiceGuard AI is an AI-based system designed
                    to analyse audio samples and estimate whether
                    a voice is human-generated or AI-generated.
                </p>

                <h3 style="color:#a78bfa;">
                    How It Works
                </h3>

                <ol style="color:#ccc;line-height:2;">
                    <li>Upload an audio or video sample.</li>
                    <li>Convert the audio into the required format.</li>
                    <li>Analyse the sample using a deep learning model.</li>
                    <li>Display AI Voice and Human Voice scores.</li>
                    <li>Save the result in the detection history.</li>
                </ol>

                <h3 style="color:#a78bfa;">
                    Technology Stack
                </h3>

                <p style="color:#ccc;line-height:2;">
                    Python · Gradio · Hugging Face · Transformers
                    · SQLite · FFmpeg
                </p>

                <h3 style="color:#a78bfa;">
                    Important Information
                </h3>

                <p style="color:#aaa;line-height:1.8;">
                    Model predictions are estimates and may contain
                    errors. Results should not be treated as
                    definitive proof of voice authenticity.
                </p>
                

            </div>
            """)

    # ==========================================================
    # FOOTER
    # ==========================================================

    gr.HTML("""
    <div style="
        text-align:center;
        padding:28px;
        margin-top:20px;
        color:#8582a9;
        border-top:1px solid #292449;
    ">
        <h3 style="color:#b9a2ff;">
            🛡️ VOICEGUARD AI
        </h3>

        <p>AI Voice Cloning Detection System</p>

        <p style="font-size:12px;">
            Powered by Deep Learning | Built with Python
        </p>
    </div>
    """)

    # GET STARTED BUTTON CONNECTION

    def open_analysis():
        return gr.Tabs(selected="analysis")

    get_started.click(
        fn=open_analysis,
        inputs=None,
        outputs=tabs
    )



# ==============================================================
# 9. LAUNCH WEBSITE
# ==============================================================

print("Starting VoiceGuard AI website...")

demo.launch(
    server_name="0.0.0.0",
    server_port=int(os.environ.get("PORT", 7860))
)
