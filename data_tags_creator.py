#!/usr/bin/env python3
"""Data Tags Creator Tool — Flask web application."""

import io
import os
import zipfile
from flask import Flask, render_template_string, request, send_file, jsonify

app = Flask(__name__)

BUSINESS_LINES = ["LAND", "MAI", "MSC"]

ENTITIES = [
    "Netherlands", "Germany", "Norway", "South Africa", "Italy",
    "UK- Wallingford", "UK- Aberdeen", "UK- Portchester",
    "Belgium", "France", "Hungary",
]

SERVICE_LINES = [
    "Marine Geophysical", "Marine Geotechnical", "Marine Geoconsulting",
    "Metocean", "Positioning Services & Construction Support",
    "Marine Inspection & Monitoring", "Satellite Positioning",
    "USV Services (EUAF Only)", "Land Site Screening & Consulting",
    "Onshore Site Investigation", "Nearshore Site Investigation",
    "Land Inspection & Monitoring",
]

TAG_FIELDS = [
    ("Client Name",        "client_name",        "text"),
    ("Entity",             "entity",             "select"),
    ("Project Name",       "project_name",       "text"),
    ("Project Code",       "project_code",       "text"),
    ("Program Code",       "program_code",       "text"),
    ("Project Start Year", "project_startyear",  "text"),
    ("Project End Year",   "project_endyear",    "text"),
    ("Business Line",      "business_line",      "select"),
    ("Service Line",       "service_line",       "select"),
]

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Data Tags Creator Tool</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: Arial, sans-serif; background: #f0f4f8; min-height: 100vh; }

  .header {
    background: #003087;
    color: white;
    padding: 20px 32px;
    display: flex;
    align-items: center;
    gap: 16px;
  }
  .header h1 { font-size: 22px; letter-spacing: 1px; }
  .header p  { font-size: 12px; color: #aac8ff; margin-top: 4px; }

  .container {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0;
    max-width: 960px;
    margin: 24px auto;
    background: white;
    border-radius: 8px;
    box-shadow: 0 2px 12px rgba(0,0,0,.12);
    overflow: hidden;
  }

  /* LEFT PANEL */
  .left { padding: 28px 28px 24px; border-right: 1px solid #e0e0e0; }
  .panel-title { font-size: 13px; font-weight: bold; color: #003087;
                 text-transform: uppercase; letter-spacing: .5px; margin-bottom: 16px; }

  .field-row {
    display: grid;
    grid-template-columns: 180px 1fr;
    align-items: center;
    gap: 10px;
    margin-bottom: 10px;
  }
  label { font-size: 13px; color: #333; }
  input[type=text], select {
    width: 100%;
    padding: 7px 10px;
    border: 1px solid #bbb;
    border-radius: 4px;
    font-size: 13px;
    background: #d4edda;
    color: #1a1a1a;
    outline: none;
    transition: border-color .2s;
  }
  select { background: #d4edda; }
  input[type=text]:focus, select:focus { border-color: #003087; }

  .divider { border: none; border-top: 1px solid #ddd; margin: 18px 0; }

  .btn-create {
    width: 100%;
    padding: 13px;
    background: #e07b00;
    color: white;
    border: none;
    border-radius: 5px;
    font-size: 15px;
    font-weight: bold;
    cursor: pointer;
    letter-spacing: .5px;
    transition: background .2s;
  }
  .btn-create:hover { background: #c06a00; }

  /* RIGHT PANEL */
  .right { padding: 28px; background: #fafbff; }

  .tag-list { list-style: none; margin-top: 4px; }
  .tag-list li {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 7px 10px;
    border-radius: 5px;
    font-family: 'Courier New', monospace;
    font-size: 12px;
    color: #222;
    background: #eef3ff;
    margin-bottom: 6px;
    border-left: 3px solid #003087;
    word-break: break-all;
  }
  .tag-list li .icon { font-size: 14px; flex-shrink: 0; }
  .tag-empty { color: #aaa; font-style: italic; font-size: 13px; margin-top: 8px; }

  .hint {
    margin-top: 20px;
    padding: 10px 14px;
    background: #fffbe6;
    border-left: 3px solid #e07b00;
    border-radius: 4px;
    font-size: 12px;
    color: #555;
  }

  .footer {
    text-align: center;
    padding: 14px;
    background: #003087;
    color: #aac8ff;
    font-size: 11px;
    max-width: 960px;
    margin: 0 auto 32px;
    border-radius: 0 0 8px 8px;
    box-shadow: 0 2px 12px rgba(0,0,0,.12);
  }

  .success-banner {
    display: none;
    background: #d4edda;
    border: 1px solid #28a745;
    color: #155724;
    padding: 12px 18px;
    border-radius: 5px;
    margin-bottom: 14px;
    font-size: 13px;
  }
  .success-banner.show { display: block; }
</style>
</head>
<body>

<div class="header">
  <div>
    <h1>DATA TAGS CREATOR TOOL</h1>
    <p>Fill in the green fields, then download the generated .cntag files</p>
  </div>
</div>

<div class="container">
  <!-- LEFT: Input Form -->
  <div class="left">
    <div class="panel-title">Input Fields</div>
    <div id="successBanner" class="success-banner"></div>
    <form id="tagForm" method="POST" action="/download">
      {% for label, key, ftype in fields %}
      <div class="field-row">
        <label for="{{ key }}">{{ label }}</label>
        {% if ftype == 'select' %}
          {% if key == 'entity' %}
            <select id="{{ key }}" name="{{ key }}">
              {% for e in entities %}
              <option value="{{ e }}">{{ e }}</option>
              {% endfor %}
            </select>
          {% elif key == 'business_line' %}
            <select id="{{ key }}" name="{{ key }}">
              {% for b in business_lines %}
              <option value="{{ b }}">{{ b }}</option>
              {% endfor %}
            </select>
          {% elif key == 'service_line' %}
            <select id="{{ key }}" name="{{ key }}">
              {% for s in service_lines %}
              <option value="{{ s }}">{{ s }}</option>
              {% endfor %}
            </select>
          {% endif %}
        {% else %}
          <input type="text" id="{{ key }}" name="{{ key }}"
                 placeholder="Enter {{ label.lower() }}" autocomplete="off">
        {% endif %}
      </div>
      {% endfor %}

      <hr class="divider">
      <button type="button" class="btn-create" onclick="downloadTags()">
        ▶&nbsp; Download .cntag Files (ZIP)
      </button>
    </form>
  </div>

  <!-- RIGHT: Preview -->
  <div class="right">
    <div class="panel-title">Generated Tag Files Preview</div>
    <ul class="tag-list" id="preview">
      <li class="tag-empty" id="emptyMsg">Fill in fields to see tag preview…</li>
    </ul>
    <div class="hint">
      Each tag becomes a <code>.cntag</code> file named after the field and value.
      Click <strong>Download</strong> to get all files in a ZIP archive.
    </div>
  </div>
</div>

<div class="footer">
  Powered by Data Tags Creator Tool &nbsp;|&nbsp; .cntag files are saved in the downloaded ZIP
</div>

<script>
const TAG_FIELDS = {{ tag_keys | tojson }};

function getTagNames() {
  const tags = [];
  for (const {key, prefix} of TAG_FIELDS) {
    const el = document.getElementById(key);
    if (!el) continue;
    const val = el.value.trim();
    if (val) {
      const safe = val.replace(/ /g, '_');
      tags.push(`${prefix}.${safe}.cntag`);
    }
  }
  return tags;
}

function updatePreview() {
  const tags = getTagNames();
  const list = document.getElementById('preview');
  const emptyMsg = document.getElementById('emptyMsg');

  // Remove old tag items
  list.querySelectorAll('.tag-item').forEach(el => el.remove());

  if (tags.length === 0) {
    emptyMsg.style.display = '';
    return;
  }
  emptyMsg.style.display = 'none';

  for (const tag of tags) {
    const li = document.createElement('li');
    li.className = 'tag-item';
    li.innerHTML = `<span class="icon">📄</span><span>${tag}</span>`;
    list.appendChild(li);
  }
}

function downloadTags() {
  const tags = getTagNames();
  if (tags.length === 0) {
    alert('Please fill in at least one field before downloading.');
    return;
  }
  document.getElementById('tagForm').submit();
}

// Attach live preview
document.querySelectorAll('input[type=text], select').forEach(el => {
  el.addEventListener('input', updatePreview);
  el.addEventListener('change', updatePreview);
});

// Initial preview with dropdown defaults
updatePreview();
</script>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def index():
    tag_keys = [{"key": key, "prefix": key} for _, key, _ in TAG_FIELDS]
    return render_template_string(
        HTML,
        fields=TAG_FIELDS,
        entities=ENTITIES,
        business_lines=BUSINESS_LINES,
        service_lines=SERVICE_LINES,
        tag_keys=tag_keys,
    )


@app.route("/download", methods=["POST"])
def download():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for _, key, _ in TAG_FIELDS:
            value = request.form.get(key, "").strip()
            if value:
                safe_value = value.replace(" ", "_")
                filename = f"{key}.{safe_value}.cntag"
                zf.writestr(filename, "")   # empty file — tag name carries the metadata
    buf.seek(0)

    return send_file(
        buf,
        as_attachment=True,
        download_name="data_tags.zip",
        mimetype="application/zip",
    )


if __name__ == "__main__":
    print("\n  Data Tags Creator Tool")
    print("  ─────────────────────────────────────")
    print("  Open your browser at: http://localhost:5050")
    print("  Press Ctrl+C to stop.\n")
    app.run(debug=False, port=5050)
