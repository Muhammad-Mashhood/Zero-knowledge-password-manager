"""
Cryptographic utilities for the Zero-Knowledge Password Manager
Uses RSA-4096 for master key encryption and AES-256-GCM for vault encryption
"""

import os
import base64
import hashlib
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend


class CryptoManager:
    """Handles all cryptographic operations for the password manager"""
    
    SALT_LENGTH = 32
    NONCE_LENGTH = 12
    KEY_LENGTH = 32  # 256 bits for AES-256
    PBKDF2_ITERATIONS = 600000  # OWASP recommendation
    RSA_KEY_SIZE = 4096
    
    @staticmethod
    def generate_rsa_keypair():
        """Generate RSA-4096 key pair"""
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=CryptoManager.RSA_KEY_SIZE,
            backend=default_backend()
        )
        public_key = private_key.public_key()
        return private_key, public_key
    
    @staticmethod
    def derive_key_from_password(password: str, salt: bytes) -> bytes:
        """
        Derive encryption key from master password using PBKDF2-HMAC-SHA256
        
        Args:
            password: Master password
            salt: Cryptographic salt
            
        Returns:
            32-byte encryption key
        """
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=CryptoManager.KEY_LENGTH,
            salt=salt,
            iterations=CryptoManager.PBKDF2_ITERATIONS,
            backend=default_backend()
        )
        return kdf.derive(password.encode())
    
    @staticmethod
    def encrypt_with_aes_gcm(data: bytes, key: bytes) -> tuple[bytes, bytes]:
        """
        Encrypt data using AES-256-GCM
        
        Args:
            data: Plaintext data
            key: 32-byte encryption key
            
        Returns:
            Tuple of (nonce, ciphertext)
        """
        nonce = os.urandom(CryptoManager.NONCE_LENGTH)
        aesgcm = AESGCM(key)
        ciphertext = aesgcm.encrypt(nonce, data, None)
        return nonce, ciphertext
    
    @staticmethod
    def decrypt_with_aes_gcm(nonce: bytes, ciphertext: bytes, key: bytes) -> bytes:
        """
        Decrypt data using AES-256-GCM
        
        Args:
            nonce: Nonce used during encryption
            ciphertext: Encrypted data
            key: 32-byte encryption key
            
        Returns:
            Decrypted plaintext
        """
        aesgcm = AESGCM(key)
        return aesgcm.decrypt(nonce, ciphertext, None)
    
    @staticmethod
    def encrypt_with_rsa(data: bytes, public_key) -> bytes:
        """
        Encrypt data with RSA-4096 public key using OAEP padding
        
        Args:
            data: Data to encrypt (max ~446 bytes for RSA-4096)
            public_key: RSA public key
            
        Returns:
            Encrypted data
        """
        ciphertext = public_key.encrypt(
            data,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        return ciphertext
    
    @staticmethod
    def decrypt_with_rsa(ciphertext: bytes, private_key) -> bytes:
        """
        Decrypt data with RSA-4096 private key
        
        Args:
            ciphertext: Encrypted data
            private_key: RSA private key
            
        Returns:
            Decrypted data
        """
        plaintext = private_key.decrypt(
            ciphertext,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        return plaintext
    
    @staticmethod
    def serialize_private_key(private_key, password: str) -> bytes:
        """
        Serialize RSA private key with password protection
        
        Args:
            private_key: RSA private key
            password: Password to encrypt the key
            
        Returns:
            PEM-encoded encrypted private key
        """
        return private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.BestAvailableEncryption(password.encode())
        )
    
    @staticmethod
    def deserialize_private_key(key_bytes: bytes, password: str):
        """
        Deserialize encrypted RSA private key
        
        Args:
            key_bytes: PEM-encoded encrypted private key
            password: Password to decrypt the key
            
        Returns:
            RSA private key object
        """
        return serialization.load_pem_private_key(
            key_bytes,
            password=password.encode(),
            backend=default_backend()
        )
    
    @staticmethod
    def serialize_public_key(public_key) -> bytes:
        """
        Serialize RSA public key
        
        Args:
            public_key: RSA public key
            
        Returns:
            PEM-encoded public key
        """
        return public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
    
    @staticmethod
    def deserialize_public_key(key_bytes: bytes):
        """
        Deserialize RSA public key
        
        Args:
            key_bytes: PEM-encoded public key
            
        Returns:
            RSA public key object
        """
        return serialization.load_pem_public_key(
            key_bytes,
            backend=default_backend()
        )
