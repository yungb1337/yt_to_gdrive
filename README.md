<div align="center">

# 🎥 YouTube to Google Drive Automator 🚀

[![Python](https://img.shields.io/badge/Python-3.12%2B-blue?style=for-the-badge&logo=python)](https://www.python.org/)
[![Google Drive](https://img.shields.io/badge/Google_Drive_API-Ready-00A4EF?style=for-the-badge&logo=google-drive)](https://developers.google.com/drive)
[![yt-dlp](https://img.shields.io/badge/yt--dlp-Enabled-FF0000?style=for-the-badge&logo=youtube)](https://github.com/yt-dlp/yt-dlp)
[![Clean Architecture](https://img.shields.io/badge/Architecture-Clean-brightgreen?style=for-the-badge)](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)

*A robust, ultra-fast Python synchronization engine that automatically mirrors YouTube playlists directly into your Google Drive.*

[Features](#-features) • [Installation](#-installation) • [Configuration](#-configuration) • [Usage](#-usage) • [Colab](#-google-colab-support)

</div>

---

## ✨ Features

- **🧠 Smart Syncing:** Scans existing files in Google Drive to avoid duplicate downloads. Uses strict 11-character YouTube ID matching.
- **📁 Dynamic Folder Creation:** Define a single Master Parent Folder, and the engine will automatically generate case-insensitive sub-folders for every new playlist using its official YouTube title!
- **🎞️ Quality Control:** Choose between high-efficiency 1080p caps or maximum uncompressed resolution (`DOWNLOAD_HIGHEST_RES=YES`).
- **🌐 Resumable Uploads:** Uses Google Drive API's chunked media upload for bulletproof reliability on massive gigabyte files.
- **🍪 Bot Bypass (Cookies):** Native support for `cookies.txt` to bypass YouTube bot protections and download private/age-restricted videos.
- **☁️ Google Colab Ready:** Instantly deployable on Google Colab for blazing fast cloud-to-cloud transfers without using your local bandwidth.

---

## 🛠️ Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/yt_to_gdrive.git
   cd yt_to_gdrive
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables**:
   ```bash
   cp .env.example .env
   ```

---

## ⚙️ Configuration

Open your `.env` file and customize your synchronization logic:

```env
# 1. Define your playlists
YOUTUBE_PLAYLISTS=
MorningVibes=https://youtube.com/playlist?list=PLxxxxx
Tutorials=https://youtube.com/playlist?list=PLyyyyy

# 2. Automated Folder Generation (Recommended)
# Define a master parent folder ID, and the script will automatically
# create and manage sub-folders inside it for each playlist!
PARENT_DRIVE_FOLDER_ID=129k7A4P-ddnl2dF7R4VGwmU7UeCiGw6R

# 3. Settings
DOWNLOAD_HIGHEST_RES=YES
DELETE_LOCAL_AFTER_UPLOAD=true
MAX_CONCURRENT_DOWNLOADS=1
```

### 🔐 Google Cloud Setup (OAuth)
1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Navigate to **APIs & Services** > **Library** and enable the **Google Drive API**.
3. Go to **APIs & Services** > **OAuth consent screen** and configure it.
4. Add the scope: `https://www.googleapis.com/auth/drive`.
5. Go to **Credentials** > **Create Credentials** > **OAuth client ID** (Choose **Desktop app**).
6. Click **Download JSON** and save it exactly as `credentials.json` in the root of this project.

---

## 🚀 Usage

Simply run the main engine:

```bash
python main.py
```

### 🍪 Using Cookies (Bypassing YouTube Blocks)
If YouTube blocks your IP or you want to download a private playlist, export your browser cookies as `cookies.txt` and place it in the root folder, then run:
```bash
python main.py --cookies cookies.txt
```

### 🛡️ Command Line Flags
| Flag | Description |
|------|-------------|
| `--dry-run` | Scans playlists and Drive folders but does not download or upload anything. |
| `--playlist "MorningVibes"` | Syncs only the specific playlist mapped to that name in your `.env`. |
| `--force` | Forces downloading and uploading even if the video is already found in Drive. |

---

## ☁️ Google Colab Support

Don't want to use your own internet bandwidth? Run this directly in the cloud!
We have provided a native `yt_to_gdrive_colab.ipynb` notebook.

1. Upload the entire folder to Google Drive.
2. Open `yt_to_gdrive_colab.ipynb` via Google Colab.
3. The notebook will automatically trigger Google's native authorization popup, bypassing the need for manual OAuth port forwarding.
4. It fully supports `cookies.txt` passing for seamless cloud execution.

---

<div align="center">
  <i>Built with ❤️ using Python, Clean Architecture, and Google Drive APIs.</i>
</div>
