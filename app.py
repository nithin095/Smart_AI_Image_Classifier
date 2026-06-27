from flask import Flask, request, jsonify, send_from_directory, render_template_string
import os
import uuid
import requests
from werkzeug.utils import secure_filename

app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# 🔑 PUT YOUR API KEY HERE (from imagga.com)
API_KEY = "acc_9a01706ee844bf7"
API_SECRET = "4f4ef3dd2dfcc66190758a448beff09f"


def classify_image_api(image_path):
    url = "https://api.imagga.com/v2/tags"

    try:
        with open(image_path, 'rb') as img:
            response = requests.post(
                url,
                auth=(API_KEY, API_SECRET),
                files={'image': img}
            )

        print("Response:", response.text)

        data = response.json()

        if 'result' not in data:
            return ["Error: API not working"]

        results = []
        for tag in data['result']['tags'][:3]:
            label = tag['tag']['en']
            confidence = tag['confidence']
            results.append(f"{label} ({confidence:.2f}%)")

        return results

    except Exception as e:
        print("Error:", e)
        return ["Server Error"]


HTML = """
<!DOCTYPE html>
<html>
<head>
<title>AI Image Classifier</title>

<style>
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Segoe UI', sans-serif;
    background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
    color: #fff;
    text-align: center;
    min-height: 100vh;
}

/* Header */
.header {
    padding: 30px;
    font-size: 32px;
    font-weight: bold;
}

/* Upload Area */
.upload-area {
    border: 2px dashed #00c6ff;
    border-radius: 15px;
    padding: 40px;
    width: 350px;
    margin: auto;
    transition: 0.3s;
    cursor: pointer;
}

.upload-area:hover {
    background: rgba(255,255,255,0.05);
}

/* Preview */
.preview img {
    margin-top: 15px;
    width: 200px;
    border-radius: 10px;
}

/* Button */
button {
    margin-top: 15px;
    padding: 10px 25px;
    border: none;
    border-radius: 8px;
    background: linear-gradient(to right, #00c6ff, #0072ff);
    color: white;
    cursor: pointer;
    font-weight: bold;
}

button:hover {
    transform: scale(1.05);
}

/* Loading Spinner */
.loader {
    display: none;
    margin: 20px auto;
    border: 5px solid #ccc;
    border-top: 5px solid #00c6ff;
    border-radius: 50%;
    width: 40px;
    height: 40px;
    animation: spin 1s linear infinite;
}

@keyframes spin {
    100% { transform: rotate(360deg); }
}

/* Gallery */
#gallery {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    margin-top: 30px;
}

/* Card */
.card {
    background: rgba(255,255,255,0.08);
    margin: 15px;
    padding: 15px;
    border-radius: 15px;
    width: 230px;
    transition: 0.3s;
    animation: fadeIn 0.5s ease;
}

.card:hover {
    transform: translateY(-10px);
}

.card img {
    width: 100%;
    border-radius: 10px;
}

.result {
    margin-top: 10px;
    font-size: 14px;
    line-height: 1.5;
}

/* Animation */
@keyframes fadeIn {
    from {opacity:0; transform: translateY(20px);}
    to {opacity:1; transform: translateY(0);}
}
</style>

</head>

<body>

<div class="header">🤖 Smart AI Image Classifier</div>

<div class="upload-area" id="dropArea">
    <p>📂 Drag & Drop Image or Click</p>
    <input type="file" id="fileInput" hidden>
</div>

<div class="preview" id="preview"></div>

<button onclick="upload()">Upload</button>

<div class="loader" id="loader"></div>

<div id="gallery"></div>

<script>
const dropArea = document.getElementById("dropArea");
const fileInput = document.getElementById("fileInput");
const preview = document.getElementById("preview");

// Click open file
dropArea.onclick = () => fileInput.click();

// Drag events
dropArea.addEventListener("dragover", (e) => {
    e.preventDefault();
});

dropArea.addEventListener("drop", (e) => {
    e.preventDefault();
    fileInput.files = e.dataTransfer.files;
    showPreview();
});

fileInput.addEventListener("change", showPreview);

function showPreview(){
    let file = fileInput.files[0];
    if(!file) return;

    let reader = new FileReader();
    reader.onload = () => {
        preview.innerHTML = `<img src="${reader.result}">`;
    };
    reader.readAsDataURL(file);
}

async function upload(){
    let file = fileInput.files[0];
    if(!file){
        alert("Select image first");
        return;
    }

    let fd = new FormData();
    fd.append("file", file);

    document.getElementById("loader").style.display = "block";

    let res = await fetch("/upload", {
        method: "POST",
        body: fd
    });

    let data = await res.json();

    document.getElementById("loader").style.display = "none";

    if(data.success){
        let card = document.createElement("div");
        card.className = "card";

        let resultsHTML = data.results.join("<br>");

        card.innerHTML = `
            <img src="/uploads/${data.filename}">
            <div class="result">${resultsHTML}</div>
        `;

        document.getElementById("gallery").prepend(card);
    }
}
</script>

</body>
</html>
"""


@app.route('/')
def home():
    return render_template_string(HTML)


@app.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "No file received"})

    file = request.files['file']

    if file.filename == "":
        return jsonify({"success": False, "error": "No file selected"})

    filename = str(uuid.uuid4()) + "_" + secure_filename(file.filename)
    path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(path)

    results = classify_image_api(path)

    return jsonify({
        "success": True,
        "filename": filename,
        "results": results
    })


@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


if __name__ == '__main__':
    print("🚀 Open: http://127.0.0.1:5000")
    app.run(debug=True)