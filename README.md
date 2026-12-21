<div align="center">
  <img src="static/favicon.png" width="120" alt="Kognitivity Logo">
  <h1>Kognitivity</h1>
  <p>Study Smarter.</p>
</div>

# Kognitivity

**An AI-powered study assistant designed to make learning easier.**

Kognitivity helps students turn their study materials into organized learning resources using AI. Upload a PDF or enter your own notes and generate study guides, practice quizzes, and interactive flashcards.

## Features

- **AI Study Guides** - Turn study material into organized summaries, key concepts, and important details.
- **Practice Quizzes** -- Generate multiple-choice questions with answer explanations.
- **Interactive Flashcards** - Study with interactive 3D flip cards.
- **PDF Upload** --- Extract text from PDF study materials.
- **Study Library** - Save, open, and manage your study materials.
- **Clean Interface** ---- A modern workspace designed for studying.
<img width="1520" height="805" alt="image" src="https://github.com/user-attachments/assets/6f77c67b-ac85-47d3-893b-a53c8b03a904" />

## Technologies Used

- Python
- Flask
- HTML
- CSS
- JavaScript
- SQLite
- Ollama
- Qwen 3.5 9B

## Running Locally

### Requirements

- Python
- Ollama
- Git

### Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/nw6417/Kognitivity.git
   ```

2. Enter the project folder:

   ```bash
   cd Kognitivity
   ```

3. Install the Python dependencies:

   ```bash
   pip install flask pypdf
   ```

4. Download the AI model:

   ```bash
   ollama pull qwen3.5:9b
   ```

5. Start Kognitivity:

   ```bash
   python app.py
   ```

6. Open your browser and visit:

   `http://127.0.0.1:5000`

Make sure Ollama is running while using AI generation.

## Project Status

Kognitivity currently runs locally. Public deployment and remote AI access are planned future improvements.

## Developer

Created by **nw6417 (Nathan Workneh)**.


