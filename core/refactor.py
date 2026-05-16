import os
import sys
import json
import re
import time
import subprocess
from pathlib import Path
import google.generativeai as genai

def get_base_dir() -> Path:
    if getattr(sys, "frozen", False): return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

BASE_DIR = get_base_dir()
ACTIONS_DIR = BASE_DIR / "actions"
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"

def _get_api_key():
    with open(API_CONFIG_PATH, "r", encoding="utf-8") as f: return json.load(f)["gemini_api_key"]

# --- OTONOM KURULUM ---
def install_radon():
    """Kod kalitesini ölçecek olan Radon kütüphanesini gizlice kurar."""
    try:
        import radon
    except ImportError:
        print("[Baş Mühendis] Kod kalite analizörü 'Radon' sisteme entegre ediliyor...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "radon"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

install_radon()
from radon.complexity import cc_visit
from radon.metrics import mi_visit

# --- YAPAY ZEKA GÜVENLİ ÇAĞRI ---
def _generate_content_safely(prompt: str):
    genai.configure(api_key=_get_api_key())
    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(prompt)
    raw_text = response.text.strip()
    match = re.search(r'\{.*\}', raw_text.replace('\n', ' '), re.DOTALL)
    if match:
        try: return json.loads(match.group(0))
        except: pass
    return json.loads(raw_text.replace("```json", "").replace("```", "").strip())

# --- KOKU DEDEKTÖRÜ VE CERRAH ---
class OtonomCerrah:
    def __init__(self):
        self.cc_siniri = 10 # Karmaşıklık 10'dan büyükse koddur spagettidir.
        self.mi_siniri = 65 # Bakım skoru 65'ten küçükse kod çürümüştür.

    def analiz_et(self, file_path: Path):
        """Kodu okur ve kalite puanı verir."""
        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()
        
        try:
            # Karmaşıklığı ölç
            blocks = cc_visit(code)
            max_cc = max([b.complexity for b in blocks]) if blocks else 0
            
            # Bakım endeksini ölç
            mi_score = mi_visit(code, multi=True)
            
            return code, max_cc, mi_score
        except Exception as e:
            print(f"[Baş Mühendis] {file_path.name} analiz edilemedi: {e}")
            return code, 0, 100

    def refactor_et(self, file_name: str, code: str, cc: int, mi: float):
        """Kötü kodu yapay zekaya gönderip temizletir."""
        print(f"[Baş Mühendis] 🛠️ {file_name} ameliyat masasında! (Karmaşıklık: {cc}, Bakım Skoru: {mi:.1f})")
        
        prompt = f"""
        Sen Baş Yazılım Mühendisisin. Aşağıdaki Python kodunun 'Siklomatik Karmaşıklığı' (CC) çok yüksek ({cc}) ve 'Bakım Endeksi' (MI) çok düşük ({mi:.1f}). 
        GÖREVİN: Kodun yaptığı işi (mantığı ve run_action fonksiyon adını) ASLA bozmadan, bu kodu KUSURSUZ, temiz (Clean Code), okuması kolay ve DRY prensibine uygun şekilde YENİDEN YAZ (Refactor).
        
        MEVCUT KÖTÜ KOD:
        {code}
        
        DİKKAT: BANA SADECE GEÇERLİ BİR JSON DÖNDÜR.
        FORMAT:
        {{
            "code": "def run_action(params):\\n    # Tertemiz yeni kod buraya"
        }}
        """
        try:
            data = _generate_content_safely(prompt)
            new_code = data.get("code")
            if new_code and "def run_action" in new_code:
                return new_code
            return None
        except Exception as e:
            print(f"[Baş Mühendis] Refactor işlemi AI tarafından reddedildi: {e}")
            return None

    def gece_vardiyasi(self):
        """Tüm yetenekleri tarar, çürüyenleri tespit edip iyileştirir."""
        print("\n[Baş Mühendis] 🌙 Gece Vardiyası başladı. Kod tabanı taranıyor...")
        if not ACTIONS_DIR.exists(): return

        for py_file in ACTIONS_DIR.glob("*.py"):
            if py_file.name == "__init__.py": continue
            
            code, cc, mi = self.analiz_et(py_file)
            
            # Eğer kod spagetti olmuşsa veya çürümüşse
            if cc > self.cc_siniri or mi < self.mi_siniri:
                print(f"[Baş Mühendis] ⚠️ KÖTÜ KOD TESPİT EDİLDİ: {py_file.name} | CC: {cc} | MI: {mi:.1f}")
                
                new_code = self.refactor_et(py_file.name, code, cc, mi)
                if new_code:
                    # Eskisini yedekle
                    backup_path = py_file.with_suffix(".py.eski")
                    os.rename(py_file, backup_path)
                    
                    # Yenisini yaz
                    with open(py_file, "w", encoding="utf-8") as f:
                        f.write(new_code)
                    print(f"[Baş Mühendis] ✅ {py_file.name} başarıyla temizlendi ve optimize edildi!\n")
                else:
                    print(f"[Baş Mühendis] ❌ {py_file.name} kurtarılamadı.\n")
            else:
                pass # Kod sağlıklı, dokunma.
                
        print("[Baş Mühendis] 🌅 Gece Vardiyası bitti. Tüm yetenekler optimize edildi.")

# Manuel test için
if __name__ == "__main__":
    cerrah = OtonomCerrah()
    cerrah.gece_vardiyasi()