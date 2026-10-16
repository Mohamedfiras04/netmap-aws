import sqlite3

# Verbindung zur Datenbank (erstellt die Datei, falls sie nicht existiert)
conn = sqlite3.connect("daten.db")
cursor = conn.cursor()

# Tabelle erstellen
cursor.execute("""
    CREATE TABLE IF NOT EXISTS geraete (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        token TEXT,
        ip TEXT,
        name TEXT,
        ports TEXT
    )
""")
cursor.execute("""
    CREATE TABLE IF NOT EXISTS nutzer (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        login TEXT UNIQUE,
        passwort TEXT,
        token TEXT
    )
""")
conn.commit()   # Änderungen speichern
conn.close()    # Verbindung schließen

print("Datenbank und Tabelle erstellt!")