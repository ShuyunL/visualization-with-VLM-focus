import json
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
import numpy as np
from collections import Counter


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


def create_behavior_barcode(json_path, output_path='behavior_barcode.png'):
    """
    Create a barcode-style behavior timeline visualization.

    Args:
        json_path: Path to the JSON data file
        output_path: Path to save the output image
    """
    # Load data
    data = load_json_data(json_path)

    # Count behaviors and extract unique ones
    behavior_counts = Counter()
    behavior_entries = {}

    for entry in data:
        behavior = entry.get('behavior', '').lower()
        if behavior:
            behavior_counts[behavior] += 1
            if behavior not in behavior_entries:
                behavior_entries[behavior] = []
            behavior_entries[behavior].append(entry)

    # Sort behaviors by count (descending)
    sorted_behaviors = [b for b, _ in behavior_counts.most_common()]

    # Create behavior to y-position mapping
    behavior_to_y = {behavior: i for i, behavior in enumerate(sorted_behaviors)}

    # Define color palette (similar to the reference image)
    colors = [
        '#E24A33',  # Red-orange
        '#348ABD',  # Blue
        '#988ED5',  # Purple
        '#8EBA42',  # Green
        '#FBC15E',  # Yellow-orange
        '#FFB5B8',  # Pink
        '#777777',  # Gray
        '#59C9C9',  # Cyan
        '#D97800',  # Orange
        '#8B4513',  # Brown
        '#9ACD32',  # Yellow-green
        '#DA70D6',  # Orchid
    ]

    behavior_colors = {behavior: colors[i % len(colors)] for i, behavior in enumerate(sorted_behaviors)}

    # Find time range
    min_time = float('inf')
    max_time = 0
    for entry in data:
        start = parse_time_to_seconds(entry['start_time'])
        end = parse_time_to_seconds(entry['end_time'])
        min_time = min(min_time, start)
        max_time = max(max_time, end)

    # Setup the figure
    fig, ax = plt.subplots(figsize=(14, 8))
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')

    # Plot each behavior occurrence as a thin vertical bar
    bar_width = 1.5  # Width of each bar in seconds

    for entry in data:
        behavior = entry.get('behavior', '').lower()
        if not behavior or behavior not in behavior_to_y:
            continue

        start_time = parse_time_to_seconds(entry['start_time'])
        end_time = parse_time_to_seconds(entry['end_time'])
        confidence = entry.get('confidence', 0.8)
        y_pos = behavior_to_y[behavior]
        color = behavior_colors[behavior]

        # Alpha based on confidence
        alpha = 1.0 if confidence >= 0.85 else 0.6

        # Draw thin bars for the duration
        duration = end_time - start_time
        num_bars = max(1, int(duration / bar_width))

        for i in range(num_bars):
            x = start_time + (i * bar_width)
            ax.axvline(x=x, ymin=(y_pos - 0.35 + 0.5) / len(sorted_behaviors),
                       ymax=(y_pos + 0.35 + 0.5) / len(sorted_behaviors),
                       color=color, linewidth=1.5, alpha=alpha)

    # Configure axes
    ax.set_xlim(min_time - 5, max_time + 5)
    ax.set_ylim(-0.5, len(sorted_behaviors) - 0.5)

    # Set y-axis labels with counts
    ax.set_yticks(range(len(sorted_behaviors)))
    y_labels = [f"{b.replace('_', ' ').capitalize()} ({behavior_counts[b]})" for b in sorted_behaviors]
    ax.set_yticklabels(y_labels, fontsize=9, color='#333333')

    # Set x-axis labels (time)
    time_ticks = np.linspace(min_time, max_time, 10)
    time_labels = []
    for t in time_ticks:
        minutes = int(t // 60)
        seconds = int(t % 60)
        time_labels.append(f'{minutes:02d}:{seconds:02d}')

    ax.set_xticks(time_ticks)
    ax.set_xticklabels(time_labels, fontsize=9, color='#666666')

    # Add title and subtitle
    fig.suptitle('Behavior Timeline Analysis', fontsize=16, color='#1a1a1a',
                 fontweight='bold', x=0.12, ha='left')
    ax.set_title('Behaviors sorted by frequency of occurrence. Each colored vertical stripe represents a behavior detected at that time.',
                 fontsize=9, color='#666666', loc='left', pad=10)

    # Style the plot
    ax.set_xlabel('Time (MM:SS)', fontsize=10, color='#666666')

    # Remove top and right spines
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#cccccc')
    ax.spines['bottom'].set_color('#cccccc')

    # Add vertical grid lines
    ax.grid(axis='x', color='#e0e0e0', linestyle='-', linewidth=0.5, alpha=0.7)
    ax.set_axisbelow(True)

    ax.tick_params(axis='both', colors='#666666', length=0)

    # Add legend outside the chart on the right bottom side
    legend_elements = [Line2D([0], [0], color=behavior_colors[b], linewidth=3,
                              label=b.replace('_', ' ').capitalize()) for b in sorted_behaviors]
    ax.legend(handles=legend_elements, loc='lower left', bbox_to_anchor=(1.02, 0),
              ncol=1, fontsize=8, frameon=True, facecolor='white', edgecolor='#cccccc')

    plt.tight_layout()
    plt.subplots_adjust(top=0.88, right=0.85)
    plt.savefig(output_path, dpi=150, facecolor='white', edgecolor='none')
    plt.close()

    print(f'Chart saved to: {output_path}')
    return output_path


if __name__ == '__main__':
    # Default paths
    json_path = 'Dataset/behaviorData.json'
    output_path = 'behavior_barcode.png'

    create_behavior_barcode(json_path, output_path)
