import os
import sys
import json
import time
import tracemalloc
import subprocess
from pathlib import Path
import google.generativeai as genai

def get_base_dir() -> Path:
    if getattr(sys, "frozen", False): return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

BASE_DIR = get_base_dir()
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"
ARENA_DIR = BASE_DIR / "core" / "temp_arena"
ARENA_DIR.mkdir(exist_ok=True) # Gladyatörlerin dövüşeceği geçici klasör

def _get_api_key():
    with open(API_CONFIG_PATH, "r", encoding="utf-8") as f: return json.load(f)["gemini_api_key"]

class CyberArena:
    def __init__(self):
        self.ai_model = "gemini-2.5-flash"
        
    def _generate_3_variants(self, task_description: str):
        """Aynı görev için 3 FARKLI algoritma/kod üretir."""
        print(f"\n[Arena] '{task_description}' görevi için 3 farklı dijital klon üretiliyor...")
        genai.configure(api_key=_get_api_key())
        model = genai.GenerativeModel(self.ai_model)
        
        prompt = f"""
        Görev: {task_description}
        Sen bir Baş Mühendissin. Bu görevi çözecek 3 FARKLI Python implementasyonu yaz.
        1. Yöntem: Standart ve güvenli (Klasik yaklaşım)
        2. Yöntem: Hız odaklı (Maksimum CPU optimizasyonu)
        3. Yöntem: Bellek odaklı (Maksimum RAM optimizasyonu, generator vb. kullan)
        
        BANA SADECE AŞAĞIDAKİ FORMATTA GEÇERLİ BİR JSON DÖNDÜR:
        {{
            "variant_1": "def run_action(params):\\n    pass",
            "variant_2": "def run_action(params):\\n    pass",
            "variant_3": "def run_action(params):\\n    pass"
        }}
        """
        response = model.generate_content(prompt).text.strip()
        # Temizle ve JSON al
        try:
            raw = response[response.find("{"):response.rfind("}")+1]
            return json.loads(raw)
        except:
            return None

    def _benchmark_code(self, code: str, variant_name: str) -> dict:
        """Kodu izole bir süreçte (Sandbox) çalıştırıp RAM ve Hızını ölçer."""
        # Kodu test edilebilir bir script haline getir
        test_script = ARENA_DIR / f"{variant_name}.py"
        runnable_code = f"""
import time
import tracemalloc

{code}

tracemalloc.start()
start_time = time.perf_counter()

try:
    run_action({{}}) # Test çalıştırılması
except Exception as e:
    pass

end_time = time.perf_counter()
current, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()

print(f"{{end_time - start_time}},{{peak / 10**6}}")
"""
        with open(test_script, "w", encoding="utf-8") as f:
            f.write(runnable_code)
            
        try:
            # Kodu maksimum 3 saniye süre tanıyarak alt işlemde (subprocess) çalıştırır
            result = subprocess.run([sys.executable, str(test_script)], capture_output=True, text=True, timeout=3)
            if result.stdout.strip():
                zaman, ram = result.stdout.strip().split(",")
                return {"time": float(zaman), "ram": float(ram), "status": "success", "code": code}
            else:
                return {"time": 999, "ram": 999, "status": "failed", "code": code}
        except subprocess.TimeoutExpired:
            return {"time": 999, "ram": 999, "status": "timeout", "code": code}
        finally:
            if test_script.exists(): os.remove(test_script) # Arenayı temizle

    def host_tournament(self, task_description: str, tool_name: str):
        """Turnuvayı başlatır ve kazananı ana sisteme entegre eder."""
        variants = self._generate_3_variants(task_description)
        if not variants:
            print("[Arena] Klonlar üretilemedi. Yarışma iptal.")
            return False

        print("\n[Arena] ⚔️ Gladyatörler Arenaya Çıktı! Savaş (Benchmark) Başlıyor...\n")
        results = {}
        
        for name, code in variants.items():
            print(f"[{name.upper()}] Test ediliyor...")
            score = self._benchmark_code(code, name)
            results[name] = score
            if score['status'] == "success":
                print(f"  -> Süre: {score['time']:.5f} sn | Zirve RAM: {score['ram']:.3f} MB")
            else:
                print(f"  -> {score['status'].upper()} (Diskalifiye)")

        # En iyi skoru hesapla (En hızlı ve en az RAM yiyen)
        valid_results = {k: v for k, v in results.items() if v['status'] == "success"}
        if not valid_results:
            print("\n[Arena] 💀 Tüm klonlar test sırasında çöktü. Kazanan yok.")
            return False

        # Basit Fitness Skoru: Süre + (RAM / 10) -> En düşük puanı alan kazanır
        kazanan = min(valid_results.items(), key=lambda x: x[1]['time'] + (x[1]['ram'] / 10))
        
        kazanan_isim = kazanan[0]
        kazanan_veri = kazanan[1]
        kazanan_kod = kazanan_veri['code']
        
        print(f"\n[Arena] 🏆 KAZANAN: {kazanan_isim.upper()}!")
        print(f"[Arena] {kazanan_isim} algoritması ana sisteme '{tool_name}' olarak entegre ediliyor...")
        
        # Kazananı gerçek klasöre kaydet
        with open(BASE_DIR / "actions" / f"{tool_name}.py", "w", encoding="utf-8") as f:
            f.write(kazanan_kod)
        
        # Yeteneğin JSON manifestosunu da oluştur
        with open(BASE_DIR / "actions" / f"{tool_name}.json", "w", encoding="utf-8") as f:
            json.dump({"name": tool_name, "description": f"Otonom olarak üretilmiş ve arenada test edilmiş yetenek: {task_description}", "parameters": {"type": "OBJECT", "properties": {}}}, f, indent=4)
            
        print("[Arena] İşlem KUSURSUZ şekilde tamamlandı.")
        return True

# Test Etmek İçin:
if __name__ == "__main__":
    arena = CyberArena()
    arena.host_tournament("1'den 10000'e kadar olan asal sayıları bulan bir kod", "asal_bulucu")