import os
import subprocess
import datetime
import sys
from pathlib import Path

# Pop-up kilitleri (Sistemin donmasını engeller)
os.environ["GIT_TERMINAL_PROMPT"] = "0"
os.environ["GIT_ASKPASS"] = "echo"

def get_base_dir() -> Path:
    if getattr(sys, "frozen", False): return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

BASE_DIR = get_base_dir()

def update_system_from_github():
    """Hem yeni güncellemeleri çeker (Pull), hem de Jarvis'in ürettiği kodları yedekler (Push)."""
    print("[GitHub Senkronizasyonu] Sistem bulut ile eşitleniyor...")
    try:
        # 1. Varsa internetten yeni komutları çek
        subprocess.run(["git", "pull", "origin", "main"], cwd=BASE_DIR, capture_output=True)
        
        # 2. Jarvis'in ürettiği yeni 'actions' (Yetenekler) dosyalarını bul
        subprocess.run(["git", "add", "actions/"], cwd=BASE_DIR, capture_output=True)
        
        # 3. Eğer yeni bir yetenek eklenmişse veya tamir edilmişse, bunu tespit et
        status = subprocess.run(["git", "status", "--porcelain"], cwd=BASE_DIR, capture_output=True, text=True)
        
        if status.stdout.strip():
            # Değişiklik var! Kendi kendine commit at ve GitHub'a yolla
            zaman = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            commit_msg = f"🤖 Jarvis Otonom Güncelleme: {zaman}"
            
            subprocess.run(["git", "commit", "-m", commit_msg], cwd=BASE_DIR, capture_output=True)
            subprocess.run(["git", "push", "origin", "main"], cwd=BASE_DIR, capture_output=True)
            
            print(f"[GitHub Senkronizasyonu] Başarılı! Jarvis'in yeni kodları buluta (GitHub) yedeklendi.")
        else:
            print("[GitHub Senkronizasyonu] Bulut ile tamamen senkronizeyiz.")
            
    except Exception as e:
        print(f"[GitHub Senkronizasyonu] Sessiz Hata: {e}")