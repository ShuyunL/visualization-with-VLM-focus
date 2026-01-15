import json
import re
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import textwrap
import os

# --- 1. Time Parsing Function ---
def parse_time_to_seconds(time_str):
    if pd.isna(time_str): return None
    try:
        time_str = str(time_str).strip()
        if time_str.replace('.', '', 1).isdigit(): return float(time_str)
        parts = time_str.split(':')
        seconds = 0
        if len(parts) == 1:
            seconds = float(parts[0])
        elif len(parts) == 2:
            seconds = int(parts[0]) * 60 + float(parts[1])
        elif len(parts) == 3:
            seconds = int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
        return seconds
    except (ValueError, AttributeError, IndexError):
        return None

# --- 2. Custom JSON Loader ---
def load_concatenated_json(file_path, data_type):
    data = []
    if not os.path.exists(file_path):
        print(f"⚠️ Warning: File not found: {file_path}")
        return pd.DataFrame()
        
    with open(file_path, 'r') as f:
        content = f.read().strip()
        
    decoder = json.JSONDecoder()
    pos = 0
    while pos < len(content):
        # Skip whitespace
        while pos < len(content) and content[pos].isspace():
            pos += 1
        if pos >= len(content):
            break
            
        try:
            obj, idx = decoder.raw_decode(content[pos:])
            pos += idx
            data.append(obj)
        except json.JSONDecodeError:
            # If we can't decode, try to skip to the next brace (robustness)
            print(f"⚠️ specific JSON decode error at position {pos}")
            pos += 1

    rows = []
    for entry in data:
        # Attempt to identify Person ID from description
        desc = entry.get('description', '')
        person_id = "Unknown"
        # Look for "PersonX" pattern
        match = re.search(r'(Person[A-Z])', desc)
        if match:
            person_id = match.group(1)
        
        # Determine the label (behavior or emotion)
        label_key = 'behavior' if data_type == 'behavior' else 'emotion'
        display_label = entry.get(label_key, 'N/A')
        
        row = {
            'person_id': person_id,
            'category': data_type,
            'start_time': entry.get('start_time'),
            'end_time': entry.get('end_time'),
            'display_label': str(display_label).replace('_', ' '),
            'target': entry.get('target', 'none'),
            'description': desc,
            'confidence': entry.get('confidence', 0),
            # Keep original fields if needed for debugging
            'raw_label': display_label
        }
        rows.append(row)
        
    return pd.DataFrame(rows)

# --- 3. Main Execution ---
print("🚀 Starting data loading...")

# Load the specific datasets
df_beh = load_concatenated_json('Dataset/PersonA_behavior.json', 'behavior')
df_emo = load_concatenated_json('Dataset/PersonA_emotion.json', 'emotion')

all_dfs = []
if not df_beh.empty: all_dfs.append(df_beh)
if not df_emo.empty: all_dfs.append(df_emo)

if not all_dfs:
    print("❌ Error: No data loaded.")
    exit()

df_all = pd.concat(all_dfs, ignore_index=True)
print(f"✅ Loaded {len(df_all)} records.")

# --- 4. Data Processing ---
print("⚙️ Processing data for visualization...")

TIME_START_COL = 'start_time'
TIME_END_COL = 'end_time'

df_all['start_seconds'] = df_all[TIME_START_COL].apply(parse_time_to_seconds)
df_all['end_seconds'] = df_all[TIME_END_COL].apply(parse_time_to_seconds)

df_all.dropna(subset=['start_seconds', 'end_seconds'], inplace=True)
df_all = df_all[df_all['end_seconds'] >= df_all['start_seconds']]

# Sort
df_all.sort_values(by=['person_id', 'start_seconds'], inplace=True)

# Calculate milliseconds for robust Plotly handling (avoids timedelta issues)
df_all['start_ms'] = (df_all['start_seconds'] * 1000).astype(int)
df_all['end_ms'] = (df_all['end_seconds'] * 1000).astype(int)
df_all['duration_ms'] = df_all['end_ms'] - df_all['start_ms']

# Swimlane definition
df_all['swimlane'] = df_all['person_id'] + ": " + df_all['category'].str.capitalize()
df_all['swimlane'] = df_all['swimlane'].str.replace('Emotion', 'Affect')

# Text wrapping for hover
df_all['description_wrapped'] = df_all['description'].apply(
    lambda d: '<br>'.join(textwrap.wrap(str(d), width=80))
)

# Normalize targets
people_ids = df_all['person_id'].unique()
df_all['target'] = df_all['target'].astype(str).fillna('none')
for pid in people_ids:
    # Ensure "Person A" becomes "PersonA" if spaces exist
    clean_pid = pid.replace(" ", "")
    df_all['target'] = df_all['target'].str.replace(f"Person {clean_pid[-1]}", clean_pid, case=False)

print("👍 Data processing complete.")

# --- 5. Visualization ---
print("🎨 Generating interactive chart...")

# Define color map (reusing from emotion_barcode.py)
color_map = {
    'PersonA': '#FF9933',  # Updated color
    'PersonB': '#348ABD',  # Blue
    'PersonC': '#988ED5',  # Purple
    'PersonD': '#8EBA42',  # Green
    'Unknown': '#777777'   # Gray
}

# Use px.bar as a manual timeline to control data types strictly (ints/milliseconds)
fig = px.bar(
    df_all,
    x="duration_ms",
    base="start_ms",
    y="swimlane",
    orientation='h',
    color="person_id",
    hover_name="display_label",
    custom_data=['description_wrapped', 'display_label'], # added display_label to custom_data for hovertemplate
    text="display_label",
    title="Person Behavior & Emotion Timeline",
    color_discrete_map=color_map
)

# Calculate Y centers for arrows
y_swimlanes = sorted(df_all['swimlane'].unique(), reverse=True)
person_y_centers = {}
# Heuristic to find center of swimlane for each person
# Assuming format "PersonX: Category"
for person_id in people_ids:
    lanes = [lane for lane in y_swimlanes if person_id in lane]
    if lanes:
        # If multiple lanes, pick the 'Behavior' one or the middle one
        person_y_centers[person_id] = lanes[0] 

# Generate Arrows
initial_annotations = []
for index, row in df_all.iterrows():
    source_person = row['person_id']
    target_person = row['target']
    
    # Check if target is a valid person we have on the chart
    if target_person in person_y_centers and target_person != source_person:
        arrow_x = row['end_ms'] # Use ms integer
        source_y = row['swimlane']
        target_y = person_y_centers[target_person]

        annotation = go.layout.Annotation(
            x=arrow_x, y=target_y,
            ax=arrow_x, ay=source_y,
            xref='x', yref='y', axref='x', ayref='y',
            showarrow=True, arrowhead=2, arrowsize=1.5, arrowwidth=1.5,
            arrowcolor="black",
            opacity=1.0,
            text="",
            hovertext=f"{source_person} ➔ {target_person}<br>Action: {row['display_label']}",
            hoverlabel=dict(bgcolor="white", font_size=12, font_family="Rockwell")
        )
        initial_annotations.append(annotation)

fig.update_layout(annotations=initial_annotations)

# --- 6. Search / Highlight Dropdown ---
print("🔍 Adding search dropdown...")

unique_labels = sorted(df_all['display_label'].unique())
highlight_opacity = 1.0
dim_opacity = 0.25

updatemenu_buttons = [{
    'method': 'update',
    'label': '✅ Clear Highlight',
    'args': [
        {'marker.opacity': [highlight_opacity] * len(fig.data)},
        {'annotations': initial_annotations}
    ]
}]

for label in unique_labels:
    opacities_by_trace = []
    
    for trace in fig.data:
        # Re-extract labels. 
        # For px.bar, trace.text contains the labels if set.
        current_trace_labels = []
        if trace.text is not None:
             # If it's a numpy array or tuple
             current_trace_labels = trace.text
            
        opacities = [highlight_opacity if l == label else dim_opacity for l in current_trace_labels]
        opacities_by_trace.append(opacities)

    # Filter annotations
    updated_annotations = []
    for ann in initial_annotations:
        if f"Action: {label}" in ann.hovertext:
            new_ann = ann.to_plotly_json()
            new_ann['opacity'] = highlight_opacity
            updated_annotations.append(new_ann)
        else:
            new_ann = ann.to_plotly_json()
            new_ann['opacity'] = dim_opacity
            updated_annotations.append(new_ann)

    updatemenu_buttons.append({
        'method': 'update',
        'label': label,
        'args': [
            {'marker.opacity': opacities_by_trace},
            {'annotations': updated_annotations}
        ]
    })

# --- 7. Final Layout ---
# Calculate range for x-axis (add some padding)
min_time = df_all['start_ms'].min()
max_time = df_all['end_ms'].max()
padding = (max_time - min_time) * 0.05

fig.update_layout(
    title_font_size=22,
    height=800,
    xaxis=dict(
        title="Timeline",
        type='date', # Interpret integers as epoch milliseconds
        tickformat="%M:%S", # Format as time
        gridcolor='lightgrey',
        range=[min_time - padding, max_time + padding],
        rangeslider=dict(visible=True, thickness=0.1)
    ),
    yaxis=dict(title="Person & Category", autorange="reversed"), # reversed so top swimlane is first
    hovermode='closest',
    updatemenus=[{
        'buttons': updatemenu_buttons,
        'direction': 'down',
        'pad': {'r': 10, 't': 10},
        'showactive': True,
        'x': 1.0,
        'xanchor': 'right',
        'y': 1.15,
        'yanchor': 'top',
        'font': {'size': 11}
    }]
)

fig.update_traces(
    textposition='inside',
    insidetextanchor='middle',
    textfont=dict(color='white'),
    hovertemplate=(
        "<b>%{hovertext}</b><br><br>" +
        "%{customdata[0]}" +
        "<extra></extra>"
    )
)

# --- 8. Export ---
output_filename = 'behavior_emotion_timeline.html'
print(f"💾 Saving to {output_filename}...")
fig.write_html(output_filename, config={
    'displaylogo': False,
    'toImageButtonOptions': {
        'format': 'png',
        'filename': 'behavior_emotion_export',
        'scale': 3
    }
})

print(f"🎉 Done! Open '{output_filename}' to view the visualization.")
