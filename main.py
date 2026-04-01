import pygame
import random
import sqlite3
import os
import sys

pygame.init()
GENISLIK, YUKSEKLIK = 600, 700
ekran = pygame.display.set_mode((GENISLIK, YUKSEKLIK))

# Başlangıç değişkenleri
gemi_x = 0
gemi_y = 0
mermiler = []
dusmanlar = []
skor = 0
oyun_baslangic = None
saved = False

gemi_resmi = pygame.image.load("PNG/playerShip1_blue.png")
gemi_resmi = pygame.transform.scale(gemi_resmi, (50, 50))

dusman_resmi = pygame.image.load("PNG/Meteors/meteorBrown_big4.png")
dusman_resmi = pygame.transform.scale(dusman_resmi, (40, 40))

arka_plan = pygame.image.load("Backgrounds/purple.png")
arka_plan = pygame.transform.scale(arka_plan, (GENISLIK, YUKSEKLIK))

def get_db_path():
    if sys.platform.startswith("win"):
        base = os.getenv("APPDATA") or os.path.expanduser("~")
        appdir = os.path.join(base, "UzayOyunu")
    else:
        appdir = os.path.join(os.path.expanduser("~"), ".local", "share", "uzay_oyunu")
    os.makedirs(appdir, exist_ok=True)
    return os.path.join(appdir, "scores.db")

# --- VERİTABANI ---
DB_PATH = get_db_path()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            score INTEGER NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def save_score(name, score):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO scores (name, score) VALUES (?, ?)", (name, score))
    conn.commit()
    conn.close()


def top_scores(limit=10):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT name, score FROM scores ORDER BY score DESC, timestamp ASC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

init_db()

# Değişkenler
font = pygame.font.SysFont("Arial", 30)
font_small = pygame.font.SysFont("Arial", 20)

saat = pygame.time.Clock()

state = 'menu'

# Menu / input
player_name = ''
name_active = True

# Oyun ile ilgili değişkenler (oyun başlatıldığında resetlenecek)
GUN = 60  # oyun süresi saniye

def reset_game():
    global gemi_x, gemi_y, mermiler, dusmanlar, skor, oyun_baslangic, saved
    gemi_x = GENISLIK // 2
    gemi_y = YUKSEKLIK - 80
    mermiler = []
    dusmanlar = []
    skor = 0
    oyun_baslangic = None
    saved = False

reset_game()

calisiyor = True
while calisiyor:
    ekran.fill((0, 0, 0))  # Resim yoksa siyah kalsın
    ekran.blit(arka_plan, (0, 0)) # Arka planı çiz

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            calisiyor = False

        if state == 'menu':
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_BACKSPACE:
                    player_name = player_name[:-1]
                elif event.key == pygame.K_RETURN:
                    # Başlat
                    if player_name.strip() == '':
                        player_name = 'Player'
                    reset_game()
                    oyun_baslangic = pygame.time.get_ticks()
                    state = 'playing'
                else:
                    if event.unicode.isprintable():
                        player_name += event.unicode

        elif state == 'playing':
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    mermiler.append([gemi_x + 22, gemi_y])

        elif state == 'gameover':
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    state = 'menu'

    # ------ DURUMA GÖRE OYUN AKIŞI ------
    if state == 'menu':
        # Menü gösterimi: isim giriş kutusu ve en iyi skorlar
        title = font.render("Uzay Oyunu", True, (255, 255, 255))
        ekran.blit(title, (GENISLIK // 2 - title.get_width() // 2, 50))

        prompt = font_small.render("İsim: ", True, (255, 255, 255))
        ekran.blit(prompt, (50, 130))

        # İsim kutusu
        pygame.draw.rect(ekran, (255, 255, 255), (50, 160, 300, 40), 2)
        name_surface = font_small.render(player_name, True, (255, 255, 255))
        ekran.blit(name_surface, (60, 170))

        hint = font_small.render("Enter ile başla - Backspace ile sil", True, (200, 200, 200))
        ekran.blit(hint, (50, 210))

        # Skor tablosu sağ tarafta
        scores = top_scores(10)
        table_title = font_small.render("Yüksek Skorlar", True, (255, 215, 0))
        ekran.blit(table_title, (380, 120))
        y = 160
        for i, row in enumerate(scores):
            name, s = row
            line = font_small.render(f"{i+1}. {name} - {s}", True, (255, 255, 255))
            ekran.blit(line, (380, y))
            y += 28

    elif state == 'playing':
        # Hareketler
        tuslar = pygame.key.get_pressed()
        if tuslar[pygame.K_LEFT] and gemi_x > 0: gemi_x -= 10
        if tuslar[pygame.K_RIGHT] and gemi_x < GENISLIK - 50: gemi_x += 10

        # Mermi ve Düşman Mantığı
        for m in mermiler[:]:
            m[1] -= 10
            if m[1] < 0: mermiler.remove(m)

        if random.randint(1, 40) == 1:
            dusmanlar.append([random.randint(0, GENISLIK - 40), -40])

        for d in dusmanlar[:]:
            d[1] += 4
            # Çizim ve Çarpışma
            ekran.blit(dusman_resmi, (d[0], d[1]))

            # Mermi çarpışma kontrolü
            for m in mermiler[:]:
                if (d[0] < m[0] < d[0] + 40) and (d[1] < m[1] < d[1] + 40):
                    if d in dusmanlar: dusmanlar.remove(d)
                    if m in mermiler: mermiler.remove(m)
                    skor += 10

        # Oyuncuyu Çiz
        ekran.blit(gemi_resmi, (gemi_x, gemi_y))

        # Mermileri Çiz
        for m in mermiler:
            pygame.draw.rect(ekran, (255, 255, 0), (m[0], m[1], 5, 10))

        # Süre hesapla
        if oyun_baslangic is None:
            oyun_baslangic = pygame.time.get_ticks()
        gecen = (pygame.time.get_ticks() - oyun_baslangic) / 1000
        kalan = max(0, GUN - int(gecen))

        # Skoru ve süreyi yaz
        yazi = font.render(f"Skor: {skor}", True, (255, 255, 255))
        ekran.blit(yazi, (10, 10))
        sure_yazi = font.render(f"Süre: {kalan}s", True, (255, 255, 255))
        ekran.blit(sure_yazi, (GENISLIK - sure_yazi.get_width() - 10, 10))

        # Süre bittiğinde oyunu sonlandır
        if gecen >= GUN:
            state = 'gameover'

    elif state == 'gameover':
        # Oyun bitti ekranı
        over = font.render("Oyun Bitti", True, (255, 50, 50))
        ekran.blit(over, (GENISLIK // 2 - over.get_width() // 2, 200))

        score_text = font_small.render(f"Skorun: {skor}", True, (255, 255, 255))
        ekran.blit(score_text, (GENISLIK // 2 - score_text.get_width() // 2, 260))

        hint2 = font_small.render("Enter ile ana menüye dön", True, (200, 200, 200))
        ekran.blit(hint2, (GENISLIK // 2 - hint2.get_width() // 2, 320))

        # Skoru veritabanına kaydet
        if not saved:
            save_score(player_name if player_name.strip() != '' else 'Player', skor)
            saved = True

    pygame.display.flip()
    saat.tick(60)

pygame.quit()