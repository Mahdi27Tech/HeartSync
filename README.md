# Bloom – Dating App

## Local Development

```bash
pip install -r requirements.txt
python app.py
```
Visit http://localhost:5000

---

## Deploy to PythonAnywhere

### 1. Upload your files
- In PythonAnywhere dashboard → **Files**
- Upload the entire `dating_app/` folder to `/home/yourusername/dating_app/`

### 2. Install dependencies
Open a **Bash console** on PythonAnywhere:
```bash
cd ~/dating_app
pip install --user -r requirements.txt
```

### 3. Configure the Web App
- Go to **Web** tab → **Add a new web app**
- Choose **Manual configuration** → **Python 3.10** (or 3.11)
- Set **Source code**: `/home/yourusername/dating_app`
- Set **Working directory**: `/home/yourusername/dating_app`

### 4. Edit the WSGI file
Click the WSGI file link and replace its content with the content of `wsgi.py`.
Change `yourusername` to your actual PythonAnywhere username.

### 5. Static files
In the **Web** tab → **Static files**, add:
- URL: `/static/`  → Directory: `/home/yourusername/dating_app/static`
- URL: `/uploads/` → Directory: `/home/yourusername/dating_app/uploads`

### 6. Secret key
In `app.py`, change:
```python
app.config['SECRET_KEY'] = 'change-this-in-production-xyz789'
```
to a long random string.

### 7. Reload
Click **Reload** on the Web tab. Your app is live! 🌸

---

## Notes on WebSockets (SocketIO)
PythonAnywhere's free tier does **not** support WebSockets.
The chat will fall back to **long-polling** automatically — it still works, just with slight delay.
For true real-time WebSockets, upgrade to a paid plan or use a different host.

## Project Structure
```
dating_app/
├── app.py            ← Flask app, routes, SocketIO events
├── requirements.txt
├── wsgi.py           ← PythonAnywhere WSGI entry point
├── static/
│   ├── css/style.css
│   └── js/swipe.js
├── templates/        ← All HTML templates
└── uploads/          ← User profile photos (auto-created)
```
