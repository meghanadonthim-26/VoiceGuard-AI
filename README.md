# 🛡️ VoiceGuard AI
### AI-Powered Voice Cloning Detection Platform

VoiceGuard AI is an intelligent audio security platform designed to identify whether a voice recording is **Human-generated or AI-generated** using deep learning.

## ✨ Features

- 🎙️ **AI Voice Detection** – Analyze audio recordings to identify AI-generated voices.
- 📊 **Confidence Scores** – View AI and Human voice prediction scores.
- 📁 **Audio Upload** – Upload audio files for analysis.
- 📈 **Dashboard** – Explore voice detection statistics.
- 🕘 **Detection History** – Review previous analysis results.
- 📥 **Export History** – Download detection records.

## 🧠 AI Model

- Model: `Hemgg/Deepfake-audio-detection`
- Framework: Hugging Face Transformers
- Task: Audio Classification
- Classes: `AIVoice` and `HumanVoice`

## 🛠️ Technologies Used

- Python
- Gradio
- PyTorch
- Hugging Face Transformers
- SQLite
- FFmpeg

## 🚀 Run Locally

1. Clone this repository:

   ```bash
   git clone https://github.com/YOUR-USERNAME/VoiceGuard-AI.git
   ```

2. Open the project folder:

   ```bash
   cd VoiceGuard-AI
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the application:

   ```bash
   python app.py
   ```

## 📂 Project Structure

```text
VoiceGuard-AI/
│
├── app.py
├── requirements.txt
└── README.md
```

## ⚠️ Disclaimer

VoiceGuard AI provides automated predictions based on its machine learning model. Results should be treated as indicative, not as definitive proof that an audio recording is genuine or manipulated.

## 👩‍💻 Project

**VoiceGuard AI – AI Voice Security Platform**


