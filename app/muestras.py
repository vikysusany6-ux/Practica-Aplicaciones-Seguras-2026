import hashlib
import secrets


def huella_de_ficha_ficticia():
    return hashlib.sha256(b"ficha-ficticia-utp").hexdigest()


def codigo_de_demostracion():
    return secrets.randbelow(900000) + 100000