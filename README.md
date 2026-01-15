# VLM Visualization Project

This project contains Python scripts for visualizing behavior and emotion data derived from VLM (Vision-Language Model) analysis.

## Project Structure

- **`Dataset/`**: Contains the JSON data files (`behaviorData.json`, `emotionData.json`, etc.).
- **`behavior_emotion_timeline.py`**: Generates an interactive HTML timeline combining behavior and emotion data using Plotly.
- **`behavior_barcode.py`**: Generates a barcode-style visualization for behaviors.
- **`emotion_barcode.py`**: Generates a barcode-style visualization for emotions.
- **`emotion_timeline.py`**: Generates a timeline visualization specific to emotions.

## Setup

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd <repository-directory>
    ```

2.  **Create and activate a virtual environment (optional but recommended):**
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## Usage

### Interactive Timeline
To generate the interactive behavior and emotion timeline:
```bash
python3 behavior_emotion_timeline.py
```
This will create a file named `behavior_emotion_timeline.html` which can be opened in any web browser.

### Barcode Visualizations
To generate barcode visualizations:
```bash
python3 behavior_barcode.py
python3 emotion_barcode.py
```

## Data Format

The scripts expect JSON data in the `Dataset/` directory. Ensure your data files (`PersonA_behavior.json`, `PersonA_emotion.json`, etc.) are correctly placed.
