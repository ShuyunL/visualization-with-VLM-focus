import json
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from datetime import datetime
import numpy as np


def parse_time_to_seconds(time_str):
    """Convert HH:MM:SS to total seconds."""
    parts = time_str.split(':')
    hours = int(parts[0])
    minutes = int(parts[1])
    seconds = int(parts[2])
    return hours * 3600 + minutes * 60 + seconds


def load_json_data(filepath):
    """Load JSON data from file (handles multiple JSON objects)."""
    with open(filepath, 'r') as f:
        content = f.read()

    # Handle multiple JSON objects in the file
    objects = []
    decoder = json.JSONDecoder()
    idx = 0
    content = content.strip()

    while idx < len(content):
        try:
            obj, end_idx = decoder.raw_decode(content[idx:])
            objects.append(obj)
            idx += end_idx
            # Skip whitespace
            while idx < len(content) and content[idx] in ' \n\r\t':
                idx += 1
        except json.JSONDecodeError:
            break

    return objects


def create_emotion_timeline(json_path, output_path='emotion_timeline.png'):
    """
    Create a Stripe-style emotion timeline visualization.

    Args:
        json_path: Path to the JSON data file
        output_path: Path to save the output image
    """
    # Load data
    data = load_json_data(json_path)

    # Extract unique emotions (excluding 'neutral' for cleaner visualization)
    all_emotions = set()
    for entry in data:
        emotion = entry.get('emotion', '').lower()
        if emotion and emotion != 'neutral':
            all_emotions.add(emotion)

    # Sort emotions alphabetically for consistent display
    emotions = sorted(list(all_emotions))

    # Create emotion to y-position mapping
    emotion_to_y = {emotion: i for i, emotion in enumerate(emotions)}

    # Find time range
    min_time = float('inf')
    max_time = 0
    for entry in data:
        start = parse_time_to_seconds(entry['start_time'])
        end = parse_time_to_seconds(entry['end_time'])
        min_time = min(min_time, start)
        max_time = max(max_time, end)

    # Setup the figure with white background
    plt.style.use('default')
    fig, ax = plt.subplots(figsize=(14, 6))
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')

    # Plot each emotion occurrence as a vertical bar
    bar_width = 2  # Width of each bar in seconds

    for entry in data:
        emotion = entry.get('emotion', '').lower()
        if emotion == 'neutral' or emotion not in emotion_to_y:
            continue

        start_time = parse_time_to_seconds(entry['start_time'])
        end_time = parse_time_to_seconds(entry['end_time'])
        confidence = entry.get('confidence', 0.8)
        y_pos = emotion_to_y[emotion]

        # Calculate color intensity based on confidence threshold
        # Stripe-style green color (#5B9A6B)
        base_color = np.array([0.357, 0.604, 0.420])
        # Low confidence: < 0.85, High confidence: >= 0.85
        alpha = 1.0 if confidence >= 0.85 else 0.5

        # Draw multiple thin bars for the duration
        duration = end_time - start_time
        num_bars = max(1, int(duration / bar_width))

        for i in range(num_bars):
            x = start_time + (i * bar_width)
            rect = mpatches.Rectangle(
                (x, y_pos - 0.4),
                bar_width * 0.8,
                0.8,
                linewidth=0,
                facecolor=(*base_color, alpha),
                edgecolor='none'
            )
            ax.add_patch(rect)

    # Configure axes
    ax.set_xlim(min_time - 10, max_time + 10)
    ax.set_ylim(-0.5, len(emotions) - 0.5)

    # Set y-axis labels (emotion names)
    ax.set_yticks(range(len(emotions)))
    ax.set_yticklabels([e.capitalize() for e in emotions], fontsize=10, color='#2d2d2d')

    # Set x-axis labels (time)
    time_ticks = np.linspace(min_time, max_time, 8)
    time_labels = []
    for t in time_ticks:
        minutes = int(t // 60)
        seconds = int(t % 60)
        time_labels.append(f'{minutes:02d}:{seconds:02d}')

    ax.set_xticks(time_ticks)
    ax.set_xticklabels(time_labels, fontsize=9, color='#555555')

    # Style the plot
    ax.set_title('State Timeline of Emotions', fontsize=14, color='#1a1a1a', pad=15, fontweight='bold')
    ax.set_xlabel('Time (MM:SS)', fontsize=10, color='#555555')

    # Remove spines
    for spine in ax.spines.values():
        spine.set_visible(False)

    # Add grid lines
    ax.grid(axis='x', color='#cccccc', linestyle='-', linewidth=0.5, alpha=0.3)
    ax.tick_params(axis='both', colors='#555555', length=0)

    # Add legend outside the chart on the right bottom side
    legend_elements = [
        mpatches.Patch(facecolor=(0.357, 0.604, 0.420, 0.5), label='Confidence < 0.85'),
        mpatches.Patch(facecolor=(0.357, 0.604, 0.420, 1.0), label='Confidence ≥ 0.85')
    ]
    ax.legend(handles=legend_elements, loc='lower left', bbox_to_anchor=(1.02, 0),
              facecolor='white', edgecolor='#cccccc', fontsize=8, framealpha=0.8)

    plt.tight_layout()
    plt.subplots_adjust(right=0.82)
    plt.savefig(output_path, dpi=150, facecolor='white', edgecolor='none')
    plt.close()

    print(f'Chart saved to: {output_path}')
    return output_path


if __name__ == '__main__':
    # Default paths
    json_path = 'Dataset/emotionData.json'
    output_path = 'emotion_timeline.png'

    create_emotion_timeline(json_path, output_path)
