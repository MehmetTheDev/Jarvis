import datetime
import io
import ipaddress
import json
import socket

import segno

from . import paths


def lan_address() -> str:
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("10.254.254.254", 1))
        address = probe.getsockname()[0]
        if not address.startswith("127."):
            return address
    except OSError:
        pass
    finally:
        probe.close()
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return "127.0.0.1"


def free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.bind((host, port))
            return True
        except OSError:
            return False


def first_free(host: str, start: int, avoid=()) -> int:
    for port in range(start, start + 60):
        if port not in avoid and free(host, port):
            return port
    raise RuntimeError("Boş port bulunamadı")


def certificate(address: str) -> tuple:
    crt, key, meta = paths.CERTS / "jarvis.crt", paths.CERTS / "jarvis.key", paths.CERTS / "jarvis.json"
    host = socket.gethostname()
    wanted = {"address": address, "host": host}
    if crt.exists() and key.exists() and meta.exists():
        try:
            if json.loads(meta.read_text()) == wanted:
                return crt, key
        except ValueError:
            pass
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    paths.CERTS.mkdir(parents=True, exist_ok=True)
    secret = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Jarvis"), x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Jarvis")])
    names = [x509.DNSName("localhost"), x509.DNSName(host), x509.DNSName(f"{host}.local"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]
    try:
        names.append(x509.IPAddress(ipaddress.ip_address(address)))
    except ValueError:
        pass
    now = datetime.datetime.now(datetime.timezone.utc)
    signed = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(secret.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=397))
        .add_extension(x509.SubjectAlternativeName(names), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(secret, hashes.SHA256())
    )
    key.write_bytes(secret.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    crt.write_bytes(signed.public_bytes(serialization.Encoding.PEM))
    meta.write_text(json.dumps(wanted))
    try:
        key.chmod(0o600)
    except OSError:
        pass
    return crt, key


def qr_svg(text: str) -> str:
    return segno.make(text, error="m").svg_inline(scale=7, dark="#03121a", light="#ffffff", border=2, omitsize=True)


def qr_text(text: str) -> str:
    buffer = io.StringIO()
    segno.make(text, error="m").terminal(out=buffer, compact=True, border=1)
    return buffer.getvalue()
