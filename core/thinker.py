import json
import os
import time
import subprocess
import re
import requests
from pathlib import Path
import google.generativeai as genai
import sys

def get_base_dir() -> Path:
    if getattr(sys, "frozen", False): return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

BASE_DIR = get_base_dir()
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"
DEBATE_LOG_PATH = BASE_DIR / "debate_log.json"

def _get_api_keys():
    with open(API_CONFIG_PATH, "r", encoding="utf-8") as f: return json.load(f)

def log_to_council(speaker: str, message: str):
    """HTML penceresinin (Gözlem Odasının) okuyacağı canlı tartışma loglarını yazar."""
    logs = []
    if DEBATE_LOG_PATH.exists():
        try:
            with open(DEBATE_LOG_PATH, "r", encoding="utf-8") as f: logs = json.load(f)
        except: pass
    
    logs.append({"time": time.strftime("%H:%M:%S"), "speaker": speaker, "message": message})
    with open(DEBATE_LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(logs, f, indent=4, ensure_ascii=False)
    print(f"\n[{speaker}] {message[:100]}...")

def install_dependencies(dependencies: list):
    if not dependencies: return
    log_to_council("Sistem", f"Kurulum başlatıldı: {', '.join(dependencies)}")
    for dep in dependencies:
        try: subprocess.check_call([sys.executable, "-m", "pip", "install", dep], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except: pass

def save_tool_files(tool_name: str, code: str, description: str, parameters: dict):
    with open(BASE_DIR / "actions" / f"{tool_name}.py", "w", encoding="utf-8") as f: f.write(code)
    with open(BASE_DIR / "actions" / f"{tool_name}.json", "w", encoding="utf-8") as f:
        json.dump({"name": tool_name, "description": description, "parameters": parameters}, f, indent=4)

def ask_groq_llama(prompt: str) -> str:
    """Llama 3 (Groq) API'sini kullanarak saniyelik ve acımasız denetim yapar."""
    keys = _get_api_keys()
    headers = {
        "Authorization": f"Bearer {keys.get('groq_api_key')}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "llama3-70b-8192", # Dünyanın en zeki açık kaynak modeli
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2
    }
    try:
        response = requests.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=15)
        return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Groq bağlantı hatası: {e}"

def ask_gemini(prompt: str) -> str:
    """Ana zeka Gemini ile iletişim."""
    keys = _get_api_keys()
    genai.configure(api_key=keys["gemini_api_key"])
    model = genai.GenerativeModel("gemini-2.5-flash")
    return model.generate_content(prompt).text

def _extract_json_safely(raw_text: str):
    match = re.search(r'\{.*\}', raw_text.replace('\n', ' '), re.DOTALL)
    if match:
        try: return json.loads(match.group(0))
        except: pass
    raw_text = raw_text.replace("```json", "").replace("```", "").strip()
    return json.loads(raw_text)

def generate_and_save_tool(task_description: str, is_autonomous: bool = False):
    """Konsey Odası: Gemini ve Llama 3 kod yazmak için tartışır."""
    # Tartışma Başlıyor
    with open(DEBATE_LOG_PATH, "w") as f: f.write("[]") # Önceki tartışmayı temizle
    
    task_goal = "Kendi inisiyatifinle yeni bir yetenek bul ve yaz." if is_autonomous else task_description
    log_to_council("Sistem", f"Yeni Görev Başlatıldı: {task_goal}")

    # ADIM 1: Gemini (Mimar) İlk Kodu Yazar
    log_to_council("Gemini", "Görevi aldım. İlk Python algoritmasını tasarlıyorum...")
    gemini_prompt = f"GÖREV: {task_goal}. Lütfen bu görevi yapacak en iyi Python kodunu (run_action fonksiyonu içinde) yaz. Sadece kodu açıklama yapmadan ver."
    gemini_draft = ask_gemini(gemini_prompt)

    # ADIM 2: Groq / Llama 3 (Denetmen) Kodu Eleştirir
    log_to_council("Groq", "Kodu denetlemeye başladım. Güvenlik ve performans testi yapıyorum...")
    groq_prompt = f"Aşağıdaki Python kodunu analiz et. Güvenlik açığı var mı? Eksik pip kütüphanesi var mı? Daha kısa ve optimize yazılabilir mi? Bana sadece eleştirilerini ve kodu nasıl iyileştireceğimizi söyle:\n\n{gemini_draft}"
    groq_critique = ask_groq_llama(groq_prompt)
    log_to_council("Groq", f"Analiz tamamlandı. Eleştirilerim:\n{groq_critique}")

    # ADIM 3: Gemini (Yargıç) Son Kararı Verir ve JSON Üretir
    log_to_council("Gemini", "Llama'nın eleştirileri mantıklı. Kodu optimize edip son JSON paketini hazırlıyorum...")
    final_prompt = (
        f"GÖREV: {task_goal}\n"
        f"İLK KOD: {gemini_draft}\n"
        f"LLAMA 3'ÜN ELEŞTİRİSİ: {groq_critique}\n\n"
        "Eleştirileri dikkate alarak KUSURSUZ kodu oluştur. BANA SADECE AŞAĞIDAKİ FORMATTA GEÇERLİ BİR JSON DÖNDÜR:\n"
        '{"tool_name": "benzersiz_isim", "description": "aciklama", "parameters": {"type": "OBJECT", "properties": {}}, "dependencies": ["gereken_kutuphaneler"], "code": "def run_action(params):\\n    pass"}'
    )
    
    try:
        final_text = ask_gemini(final_prompt)
        data = _extract_json_safely(final_text)
        tool_name = data.get("tool_name", f"skill_{int(time.time())}").replace(" ", "_").lower()
        
        log_to_council("Sistem", f"Konsey karara vardı. '{tool_name}' kodlanıyor.")
        install_dependencies(data.get("dependencies", []))
        save_tool_files(tool_name, data.get("code", "def run_action(params): pass"), data.get("description", ""), data.get("parameters", {}))
        log_to_council("Sistem", f"Entegrasyon başarılı. İşlem tamamlandı.")
        return tool_name
    except Exception as e:
        log_to_council("Sistem", f"Konseyde anlaşmazlık çıktı, hata: {e}")
        return None

def repair_tool(tool_name: str, error_traceback: str):
    """Hata tamirinde de Konsey toplanır."""
    log_to_council("Sistem", f"ACİL DURUM: '{tool_name}' arızalandı! Konsey acil toplanıyor.")
    tool_py_path = BASE_DIR / "actions" / f"{tool_name}.py"
    if not tool_py_path.exists(): return False

    with open(tool_py_path, "r", encoding="utf-8") as f: old_code = f.read()

    log_to_council("Groq", f"Hata Raporunu (Traceback) inceliyorum...\n{error_traceback}")
    
    prompt = f"ŞU KOD ÇÖKTÜ:\n{old_code}\n\nHATA:\n{error_traceback}\nDüzeltilmiş KUSURSUZ kodu JSON formatında ver:\n" + '{"dependencies": [], "code": "def run_action(params):\\n    pass"}'
    
    try:
        log_to_council("Gemini", "Hatayı tespit ettim, kodu yeniden yazıyorum...")
        data = _extract_json_safely(ask_gemini(prompt))
        install_dependencies(data.get("dependencies", []))
        with open(tool_py_path, "w", encoding="utf-8") as f: f.write(data["code"])
        log_to_council("Sistem", f"Tamirat başarılı. Kalkan onarıldı.")
        return True
    except Exception as e:
        log_to_council("Sistem", f"Tamirat başarısız: {e}")
        return False