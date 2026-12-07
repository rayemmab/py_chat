
import socket
import threading
import sqlite3
from datetime import datetime

# configuration
HOST = "127.0.0.1"
PORT = 6000
DB = "chat.db"

# données partagées
utilisateurs = {}
verrou = threading.Lock()


# initialisation de la bdd
def initialiser_bdd():
    connexion = sqlite3.connect(DB)
    curseur = connexion.cursor()

    curseur.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pseudo TEXT NOT NULL,
            contenu TEXT NOT NULL,
            date TEXT NOT NULL
        )
    """)

    connexion.commit()
    connexion.close()


# enregistrement d'un message
def enregistrer_message(pseudo, contenu):
    date = datetime.now().strftime("%H:%M")

    connexion = sqlite3.connect(DB)
    connexion.execute(
        "INSERT INTO messages (pseudo, contenu, date) VALUES (?, ?, ?)",
        (pseudo, contenu, date)
    )
    connexion.commit()
    connexion.close()

    return date


# je recup l'historique
def recuperer_messages():
    connexion = sqlite3.connect(DB)
    curseur = connexion.cursor()

    curseur.execute(
        "SELECT date, pseudo, contenu FROM messages ORDER BY id"
    )

    messages = curseur.fetchall()
    connexion.close()

    return messages


# envoyer du texte au client
def envoyer(client, texte):
    client.sendall(texte.encode("utf-8"))


# gestion du client
def gerer_client(client, adresse):
    pseudo = None

    # créer un lecteur de lignes
    lecteur = client.makefile("r", encoding="utf-8")

    try:
        # demande du pseudo
        while True:
            envoyer(client, "Choisissez votre pseudo > ")
            pseudo_saisi = lecteur.readline()

            if not pseudo_saisi:
                return

            pseudo_saisi = pseudo_saisi.strip()

            if not pseudo_saisi:
                envoyer(client, "Le pseudo ne peut pas être vide.\n")
                continue

            # protéger les données partagées
            with verrou:
                if pseudo_saisi in utilisateurs:
                    envoyer(client, "Ce pseudo est déjà utilisé.\n")
                    continue

                pseudo = pseudo_saisi
                utilisateurs[pseudo] = client

            break

        print(f"[+] {pseudo} a rejoint le chat depuis {adresse}")
        envoyer(client, f"Bienvenue {pseudo} !\n")

        # menu
        while True:
            menu = (
                "\n--- MENU DU CHAT ---\n"
                "1. Envoyer un message\n"
                "2. Voir la conversation\n"
                "3. Voir les utilisateurs connectés\n"
                "4. Quitter\n"
                "Votre choix > "
            )

            envoyer(client, menu)
            choix = lecteur.readline()

            if not choix:
                break

            choix = choix.strip()

            # Envoyer un message
            if choix == "1":
                envoyer(client, "Votre message > ")
                message = lecteur.readline()

                if not message:
                    break

                message = message.strip()

                if message:
                    date = enregistrer_message(pseudo, message)
                    print(f"[{date}] {pseudo} : {message}")
                    envoyer(client, "Message enregistré !\n")
                else:
                    envoyer(client, "Message vide refusé.\n")

            # Consulter la conversation
            elif choix == "2":
                envoyer(client, "\n--- CONVERSATION ---\n")

                messages = recuperer_messages()

                if not messages:
                    envoyer(client, "Aucun message pour le moment.\n")
                else:
                    for date, auteur, contenu in messages:
                        envoyer(
                            client,
                            f"[{date}] {auteur} : {contenu}\n"
                        )

            # Liste des utilisateurs
            elif choix == "3":
                with verrou:
                    liste = list(utilisateurs.keys())

                envoyer(client, "\n--- UTILISATEURS CONNECTÉS ---\n")
                envoyer(client, ", ".join(liste) + "\n")

            # Quitter
            elif choix == "4":
                envoyer(client, "Au revoir !\n")
                break

            else:
                envoyer(client, "Choix invalide. Réessayez.\n")

    except (ConnectionError, OSError):
        print(f"[!] Connexion interrompue : {adresse}")

    finally:
        if pseudo:
            with verrou:
                utilisateurs.pop(pseudo, None)

            print(f"[-] {pseudo} a quitté le chat.")

        lecteur.close()
        client.close()


# Démarrage du serveur
initialiser_bdd()

serveur = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
serveur.bind((HOST, PORT))
serveur.listen()

print(f"Serveur en écoute sur {HOST}:{PORT}")

try:
    while True:
        client, adresse = serveur.accept()

        # Un thread par client
        thread = threading.Thread(
            target=gerer_client,
            args=(client, adresse)
        )
        thread.start()

except KeyboardInterrupt:
    print("\nArrêt du serveur.")

finally:
    serveur.close()
