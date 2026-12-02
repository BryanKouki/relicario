"""Certificado próprio para o acesso pela rede: uma CA guardada (instalável nos aparelhos para o aviso
sumir) e um certificado do servidor refeito a cada abertura com os IPs atuais (rede local e Tailscale)."""
import datetime as dt
import ipaddress
import socket
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID


def local_ips():
    ips = {'127.0.0.1'}
    try:
        ips |= {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    except OSError:
        pass
    try:  # IP da rota padrão; UDP connect não envia nada
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(('10.255.255.255', 1))
            ips.add(s.getsockname()[0])
    except OSError:
        pass
    return sorted(ips, key=lambda i: (i.startswith('127.'), i))


def _pem(key):
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption())


def _name(cn):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn), x509.NameAttribute(NameOID.ORGANIZATION_NAME, 'Relicário')])


def ensure(folder: Path):
    """Devolve (cert.pem, key.pem, relicario-ca.crt)."""
    now = dt.datetime.now(dt.timezone.utc)
    ca_crt, ca_key = folder / 'relicario-ca.crt', folder / 'relicario-ca.key'
    if ca_crt.exists() and ca_key.exists():
        ca = x509.load_pem_x509_certificate(ca_crt.read_bytes())
        key = serialization.load_pem_private_key(ca_key.read_bytes(), None)
    else:
        key = ec.generate_private_key(ec.SECP256R1())
        ca = (x509.CertificateBuilder().subject_name(_name('Relicário CA')).issuer_name(_name('Relicário CA'))
              .public_key(key.public_key()).serial_number(x509.random_serial_number())
              .not_valid_before(now - dt.timedelta(days=1)).not_valid_after(now + dt.timedelta(days=3650))
              .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
              .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
              .sign(key, hashes.SHA256()))
        ca_key.write_bytes(_pem(key))
        ca_crt.write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    host = socket.gethostname()
    leaf_key = ec.generate_private_key(ec.SECP256R1())
    san = [x509.DNSName(host), x509.DNSName('localhost')] + [x509.IPAddress(ipaddress.ip_address(i)) for i in local_ips()]
    leaf = (x509.CertificateBuilder().subject_name(_name(host)).issuer_name(ca.subject)
            .public_key(leaf_key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(days=1)).not_valid_after(now + dt.timedelta(days=397))
            .add_extension(x509.SubjectAlternativeName(san), critical=False)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .sign(key, hashes.SHA256()))
    crt, k = folder / 'servidor.pem', folder / 'servidor.key'
    crt.write_bytes(leaf.public_bytes(serialization.Encoding.PEM))
    k.write_bytes(_pem(leaf_key))
    return crt, k, ca_crt
