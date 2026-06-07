import time
import random
import socket
import os

NAMES = ["Ahmet Yılmaz", "Ayşe Kaya", "Mehmet Demir", "Fatma Çelik", "Mustafa Şahin", "Zeynep Özdemir", "Ali Arslan", "Elif Çetin", "Caner Yıldız", "Büşra Aydın"]
DOMAINS = ["gmail.com", "yahoo.com", "hotmail.com", "finansbank.com.tr", "sirket.com.tr"]
LOG_LEVELS = ["[INFO]", "[WARN]", "[ERROR]"]
MESSAGES = [
    "Kullanıcı girişi başarılı.",
    "Para transferi işlemi başlatıldı.",
    "Hesap bakiyesi yetersiz.",
    "Kredi kartı doğrulama hatası.",
    "Şifre hatalı girildi.",
    "Yeni hesap oluşturuldu.",
    "API bağlantı zaman aşımı.",
    "Veritabanı bağlantısı koptu.",
    "EFT işlemi gerçekleştirildi.",
    "Kullanıcı oturumu sonlandırıldı."
]

def generate_tc_kimlik():
    return str(random.randint(10000000000, 99999999999))

def generate_credit_card():
    return f"{random.randint(4000, 5999)}-{random.randint(1000, 9999)}-{random.randint(1000, 9999)}-{random.randint(1000, 9999)}"

def generate_email(name):
    clean_name = name.lower().replace(" ", ".").replace("ı", "i").replace("ş", "s").replace("ğ", "g").replace("ç", "c").replace("ö", "o").replace("ü", "u")
    domain = random.choice(DOMAINS)
    return f"{clean_name}@{domain}"

def generate_log():
    log_level = random.choice(LOG_LEVELS)
    name = random.choice(NAMES)
    tc = generate_tc_kimlik()
    cc = generate_credit_card()
    email = generate_email(name)
    message = random.choice(MESSAGES)
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    return f"{timestamp} {log_level} - Kullanıcı: {name}, TC: {tc}, Email: {email}, Kart: {cc} - İşlem: {message}"

def connect_to_middleware(host, port):
    print(f"Ara katmana bağlanılıyor: {host}:{port}...")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    while True:
        try:
            sock.connect((host, port))
            print("Ara katmana bağlantı başarılı!")
            return sock
        except ConnectionRefusedError:
            print("Ara katman henüz hazır değil, 2 saniye içinde tekrar deneniyor...")
            time.sleep(2)

def main():
    host = os.environ.get("MIDDLEWARE_HOST", "localhost")
    port = int(os.environ.get("MIDDLEWARE_PORT", 5000))
    stress_mode = os.environ.get("STRESS_MODE", "false").lower() == "true"
    
    sock = connect_to_middleware(host, port)
    
    print("Log simülatörü başlatıldı. Çıkış için Ctrl+C'ye basın.\n")
    try:
        while True:
            if stress_mode:
                logs_per_second = random.randint(1000, 5000)
            else:
                logs_per_second = random.randint(1, 5)
                
            for _ in range(logs_per_second):
                log_line = generate_log() + "\n"
                try:
                    sock.sendall(log_line.encode('utf-8'))
                    if not stress_mode:
                        print(f"Gönderildi: {log_line.strip()}")
                except (BrokenPipeError, ConnectionResetError):
                    print("Bağlantı koptu. Tekrar bağlanılıyor...")
                    sock.close()
                    sock = connect_to_middleware(host, port)
            
            if not stress_mode:
                time.sleep(1)
            else:
                time.sleep(0.1) # Yüksek hızda gönderim
    except KeyboardInterrupt:
        print("\nLog simülatörü durduruldu.")
    finally:
        sock.close()

if __name__ == "__main__":
    main()
