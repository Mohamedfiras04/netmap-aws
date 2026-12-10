import sqlite3

DB_DATEI = "daten.db"


def verbinde():
    """Öffnet die Datenbank. row_factory erlaubt zeile["name"] statt zeile[1]."""
    conn = sqlite3.connect(DB_DATEI)
    conn.row_factory = sqlite3.Row
    return conn


def erstelle_tabellen():
    conn = verbinde()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS nutzer (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            login TEXT UNIQUE,
            passwort TEXT,
            token TEXT UNIQUE
        )
    """)

    # Jedes Gerät gehört genau einem Nutzer (nutzer_id)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS geraete (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nutzer_id INTEGER,
            ip TEXT,
            name TEXT,
            ports TEXT,
            zuletzt_gesehen TEXT,
            FOREIGN KEY (nutzer_id) REFERENCES nutzer(id)
        )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    erstelle_tabellen()
    print("Datenbank und Tabellen erstellt!")
