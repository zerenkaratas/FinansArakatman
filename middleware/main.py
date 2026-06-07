import socket
import os
import threading
import json
import re
import uuid
import datetime
from abc import ABC, abstractmethod

# ==========================================
# 1. STRATEGY PATTERN (Biçim Özelleştirme)
# ==========================================
class OutputStrategy(ABC):
    @abstractmethod
    def format_and_save(self, log_dict: dict):
        pass

class HTMLFormatStrategy(OutputStrategy):
    def __init__(self, output_dir):
        self.filepath = os.path.join(output_dir, "sysadmin.html")
        # Dosya yoksa başlıkları (tablo iskeletini) oluştur
        if not os.path.exists(self.filepath):
            with open(self.filepath, 'w', encoding='utf-8') as f:
                f.write("<html><body><h2>Sistem Logları (System Admin)</h2>\n<table border='1'><tr><th>Zaman</th><th>Seviye</th><th>Kullanıcı</th><th>İşlem ID</th><th>TC</th><th>Mesaj</th></tr>\n")

    def format_and_save(self, log_dict: dict):
        html_line = f"<tr><td>{log_dict.get('timestamp','')}</td><td>{log_dict.get('level','')}</td><td>{log_dict.get('user','')}</td><td>{log_dict.get('transaction_id','')}</td><td>{log_dict.get('tc','')}</td><td>{log_dict.get('message','')}</td></tr>\n"
        with open(self.filepath, 'a', encoding='utf-8') as f:
            f.write(html_line)

class CSVFormatStrategy(OutputStrategy):
    def __init__(self, output_dir):
        self.filepath = os.path.join(output_dir, "cybersec.csv")
        if not os.path.exists(self.filepath):
            with open(self.filepath, 'w', encoding='utf-8') as f:
                f.write("Zaman,Seviye,Kullanici,TC,Email,KrediKarti,IslemID,Kritiklik,Mesaj\n")

    def format_and_save(self, log_dict: dict):
        csv_line = f"{log_dict.get('timestamp','')},{log_dict.get('level','')},{log_dict.get('user','')},{log_dict.get('tc','')},{log_dict.get('email','')},{log_dict.get('cc','')},{log_dict.get('transaction_id','')},{log_dict.get('severity','')},{log_dict.get('message','')}\n"
        with open(self.filepath, 'a', encoding='utf-8') as f:
            f.write(csv_line)

class JSONFormatStrategy(OutputStrategy):
    def __init__(self, output_dir):
        self.filepath = os.path.join(output_dir, "webdev.json")

    def format_and_save(self, log_dict: dict):
        with open(self.filepath, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_dict, ensure_ascii=False) + "\n")


# ==========================================
# 2. OBSERVER PATTERN (Gözlemci / Dağıtıcı)
# ==========================================
class LogPublisher:
    def __init__(self):
        self._observers: list[OutputStrategy] = []

    def register_observer(self, observer: OutputStrategy):
        self._observers.append(observer)

    def notify_observers(self, log_dict: dict):
        # İşlenen logu tüm dinleyicilere (HTML, CSV, JSON stratejileri) fırlat
        for observer in self._observers:
            observer.format_and_save(log_dict)


# ==========================================
# 3. CHAIN OF RESPONSIBILITY PATTERN (Filtreleme & İşleme)
# ==========================================
class PipelineContext:
    def __init__(self, raw_log: str):
        self.raw_log = raw_log
        self.log_dict = {}
        self.should_drop = False

class Handler(ABC):
    def __init__(self):
        self.next_handler = None

    def set_next(self, handler):
        self.next_handler = handler
        return handler

    def handle(self, context: PipelineContext):
        if context.should_drop:
            return context
        self.process(context)
        if self.next_handler and not context.should_drop:
            self.next_handler.handle(context)
        return context

    @abstractmethod
    def process(self, context: PipelineContext):
        pass

class ParserHandler(Handler):
    def process(self, context: PipelineContext):
        # Örnek raw log: "2026-05-31 14:45:15 [INFO] - Kullanıcı: Ahmet Yılmaz, TC: 938..., Email: ahmet@x.com, Kart: 1234... - İşlem: Mesaj"
        pattern = r"(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (?P<level>\[.*?\]) - Kullanıcı: (?P<user>.*?), TC: (?P<tc>\d+), Email: (?P<email>.*?), Kart: (?P<cc>[\d\-]+) - İşlem: (?P<message>.*)"
        match = re.match(pattern, context.raw_log)
        if match:
            context.log_dict = match.groupdict()
        else:
            context.should_drop = True # Format uymuyorsa at

class FilterHandler(Handler):
    def process(self, context: PipelineContext):
        # 3- Performans (Filtreleme): INFO ve WARN gibi önemsiz logları filtrele
        level = context.log_dict.get('level', '')
        if "[INFO]" in level or "[WARN]" in level:
            context.should_drop = True

class SecurityHandler(Handler):
    def process(self, context: PipelineContext):
        # 1- Güvenlik (Anonimleştirme): Kredi kartı, TC, E-posta maskeleme
        if 'tc' in context.log_dict:
            context.log_dict['tc'] = context.log_dict['tc'][:2] + "*******" + context.log_dict['tc'][-2:]
        if 'cc' in context.log_dict:
            context.log_dict['cc'] = "****-****-****-" + context.log_dict['cc'][-4:]
        if 'email' in context.log_dict:
            parts = context.log_dict['email'].split('@')
            if len(parts) == 2:
                context.log_dict['email'] = parts[0][:2] + "***@" + parts[1]

class EnrichmentHandler(Handler):
    def process(self, context: PipelineContext):
        # 2- Zenginleştirme: Özel etiketler ekleme (transaction_no, hata kritiklik durumu vb)
        context.log_dict['transaction_id'] = str(uuid.uuid4())
        context.log_dict['severity'] = "CRITICAL" if "[ERROR]" in context.log_dict.get('level', '') else "LOW"
        context.log_dict['processed_at'] = datetime.datetime.now().isoformat()
        # debug flag vb. eklenebilir
        context.log_dict['debug'] = False


# ==========================================
# ANA ÇALIŞMA MANTIĞI (TCP SUNUCU)
# ==========================================
def build_pipeline() -> Handler:
    parser = ParserHandler()
    filter_h = FilterHandler()
    security = SecurityHandler()
    enrich = EnrichmentHandler()

    # Zinciri birbirine bağla: Parser -> Filter -> Security -> Enrich
    parser.set_next(filter_h).set_next(security).set_next(enrich)
    return parser

def handle_client_connection(client_socket, address, pipeline: Handler, publisher: LogPublisher):
    print(f"Jeneratör bağlantısı kabul edildi: {address}")
    buffer = ""
    try:
        while True:
            data = client_socket.recv(8192)
            if not data:
                break
            buffer += data.decode('utf-8')
            while '\n' in buffer:
                line, buffer = buffer.split('\n', 1)
                line = line.strip()
                if not line:
                    continue
                
                # Zincirden (Pipeline) geçir
                context = PipelineContext(line)
                pipeline.handle(context)

                # Filtreden geçmeyi başardıysa (örn ERROR logu ise)
                if not context.should_drop:
                    # Gözlemcilere fırlat (HTML, CSV, JSON dosyalarına kaydet)
                    publisher.notify_observers(context.log_dict)
                    print(f"✅ [İŞLENDİ] {context.log_dict['transaction_id']} | {context.log_dict['level']} - Kullanıcı: {context.log_dict['user']}")
                else:
                    # Performans amacıyla atılanları görmek için burayı açabiliriz ama çok log basar
                    pass

    except Exception as e:
        print(f"Bağlantı hatası {address}: {e}")
    finally:
        client_socket.close()

def main():
    host = "0.0.0.0"
    port = int(os.environ.get("MIDDLEWARE_PORT", 5000))
    
    # Çıktı klasörünü oluştur
    output_dir = "/outputs"
    os.makedirs(output_dir, exist_ok=True)

    # 1. Gözlemcileri (Yazarları) ve Stratejileri kur
    publisher = LogPublisher()
    publisher.register_observer(HTMLFormatStrategy(output_dir))
    publisher.register_observer(CSVFormatStrategy(output_dir))
    publisher.register_observer(JSONFormatStrategy(output_dir))

    # 2. İşleme Zincirini (Pipeline) kur
    pipeline = build_pipeline()

    # 3. TCP Sunucuyu başlat
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((host, port))
    server.listen(5)
    print(f"Ara katman (Middleware) {host}:{port} üzerinde log bekliyor...\n----------------------------------------------------")
    
    try:
        while True:
            client_socket, address = server.accept()
            client_thread = threading.Thread(
                target=handle_client_connection, 
                args=(client_socket, address, pipeline, publisher)
            )
            client_thread.start()
    except KeyboardInterrupt:
        print("\nAra katman kapatılıyor.")
    finally:
        server.close()

if __name__ == "__main__":
    main()
