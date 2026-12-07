
import socket

HOST = "127.0.0.1"
PORT = 6000


def recevoir_jusqua_prompt(client):
    """Recevoir les données jusqu'à la fin du prompt."""
    donnees = bytearray()

    while not donnees.endswith(b"> "):
        bloc = client.recv(1)

        if not bloc:
            return None

        donnees.extend(bloc)

    # Décoder seulement après avoir reçu tous les octets
    return donnees.decode("utf-8")


# Création et connexion du client
client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

try:
    client.connect((HOST, PORT))
    print("Connecté au serveur !")

    while True:
        reponse = recevoir_jusqua_prompt(client)

        if reponse is None:
            print("Connexion fermée par le serveur.")
            break

        print(reponse, end="", flush=True)

        saisie = input()

        client.sendall((saisie + "\n").encode("utf-8"))

        if saisie.strip() == "4":
            print("Déconnexion...")
            break

except ConnectionRefusedError:
    print("Impossible de joindre le serveur.")

except (ConnectionError, OSError):
    print("La connexion a été interrompue.")

finally:
    client.close()
