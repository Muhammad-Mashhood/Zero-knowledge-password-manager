"""
Vault Manager for Zero-Knowledge Password Manager
Handles encrypted storage and retrieval of credentials and secure notes
"""

import os
import json
import base64
from typing import Optional, List, Dict
from crypto_utils import CryptoManager


class VaultManager:
    """Manages encrypted vault operations"""
    
    def __init__(self, vault_dir: str = "vault_data"):
        self.vault_dir = vault_dir
        self.vault_file = os.path.join(vault_dir, "vault.enc")
        self.salt_file = os.path.join(vault_dir, "salt.bin")
        self.config_file = os.path.join(vault_dir, "config.json")
        self.rsa_private_file = os.path.join(vault_dir, "master.key")
        
        # Ensure vault directory exists
        os.makedirs(vault_dir, exist_ok=True)
    
    def vault_exists(self) -> bool:
        """Check if vault has been initialized"""
        return os.path.exists(self.vault_file) and os.path.exists(self.salt_file)
    
    def initialize_vault(self, master_password: str) -> bool:
        """
        Initialize a new vault with master password
        
        Args:
            master_password: Master password for the vault
            
        Returns:
            True if successful
        """
        try:
            # Generate salt for PBKDF2
            salt = os.urandom(CryptoManager.SALT_LENGTH)
            
            # Generate RSA-4096 keypair
            private_key, public_key = CryptoManager.generate_rsa_keypair()
            
            # Save encrypted RSA private key
            encrypted_private_key = CryptoManager.serialize_private_key(private_key, master_password)
            with open(self.rsa_private_file, 'wb') as f:
                f.write(encrypted_private_key)
            
            # Save salt
            with open(self.salt_file, 'wb') as f:
                f.write(salt)
            
            # Save vault metadata
            config = {
                'version': '2.0',
                'verification': 'decryption-based'
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f)
            
            # Create empty vault
            empty_vault = {
                'credentials': [],
                'notes': []
            }
            self._save_vault(empty_vault, master_password)
            
            return True
        except Exception as e:
            print(f"Error initializing vault: {e}")
            return False
    
    def verify_master_password(self, master_password: str) -> bool:
        """
        Verify master password by attempting to decrypt the vault.
        This provides zero-knowledge verification - no password hash stored.
        
        Args:
            master_password: Password to verify
            
        Returns:
            True if password is correct (vault decrypts successfully)
        """
        try:
            # Attempt to load vault with provided password
            # If decryption succeeds, password is correct
            vault_data = self._load_vault(master_password)
            return vault_data is not None
        except Exception as e:
            print(f"Error verifying password: {e}")
            return False
    
    def _save_vault(self, vault_data: dict, master_password: str) -> bool:
        """
        Encrypt and save vault data using hybrid encryption (RSA-4096 + AES-256-GCM)
        
        Args:
            vault_data: Dictionary containing credentials and notes
            master_password: Master password
            
        Returns:
            True if successful
        """
        try:
            # Load salt
            with open(self.salt_file, 'rb') as f:
                salt = f.read()
            
            # Step 1: PBKDF2 - Derive key from master password
            derived_key = CryptoManager.derive_key_from_password(master_password, salt)
            
            # Step 2: Generate a random AES session key for this vault save
            session_key = os.urandom(CryptoManager.KEY_LENGTH)
            
            # Step 3: Load RSA private key (decrypt it with derived key from master password)
            with open(self.rsa_private_file, 'rb') as f:
                encrypted_rsa_key = f.read()
            private_key = CryptoManager.deserialize_private_key(encrypted_rsa_key, master_password)
            public_key = private_key.public_key()
            
            # Step 4: RSA-4096 - Encrypt the AES session key with RSA public key
            encrypted_session_key = CryptoManager.encrypt_with_rsa(session_key, public_key)
            
            # Step 5: Serialize vault data
            vault_json = json.dumps(vault_data).encode()
            
            # Step 6: AES-256-GCM - Encrypt vault data with session key
            nonce, ciphertext = CryptoManager.encrypt_with_aes_gcm(vault_json, session_key)
            
            # Step 7: Save encrypted vault (format: [encrypted_session_key_length][encrypted_session_key][nonce][ciphertext])
            with open(self.vault_file, 'wb') as f:
                # Write length of encrypted session key (4 bytes)
                f.write(len(encrypted_session_key).to_bytes(4, byteorder='big'))
                # Write RSA-encrypted session key
                f.write(encrypted_session_key)
                # Write AES nonce
                f.write(nonce)
                # Write AES ciphertext
                f.write(ciphertext)
            
            return True
        except Exception as e:
            print(f"Error saving vault: {e}")
            return False
    
    def _load_vault(self, master_password: str) -> Optional[dict]:
        """
        Load and decrypt vault data using hybrid decryption (RSA-4096 + AES-256-GCM)
        Also supports legacy format for backward compatibility
        
        Args:
            master_password: Master password
            
        Returns:
            Decrypted vault data or None if failed
        """
        try:
            # Load salt
            with open(self.salt_file, 'rb') as f:
                salt = f.read()
            
            # Step 1: PBKDF2 - Derive key from master password
            derived_key = CryptoManager.derive_key_from_password(master_password, salt)
            
            # Load encrypted vault file
            with open(self.vault_file, 'rb') as f:
                encrypted_data = f.read()
            
            # Check if this is new hybrid format (has 4-byte length prefix)
            if len(encrypted_data) >= 4:
                # Try to read as new format
                key_length = int.from_bytes(encrypted_data[:4], byteorder='big')
                
                # Validate if this looks like new format (RSA-4096 encrypted key is 512 bytes)
                if key_length == 512 and len(encrypted_data) >= (4 + 512 + CryptoManager.NONCE_LENGTH):
                    # NEW HYBRID FORMAT
                    # Step 2: Load RSA private key
                    with open(self.rsa_private_file, 'rb') as f:
                        encrypted_rsa_key = f.read()
                    private_key = CryptoManager.deserialize_private_key(encrypted_rsa_key, master_password)
                    
                    # Extract components
                    encrypted_session_key = encrypted_data[4:4+512]
                    nonce = encrypted_data[4+512:4+512+CryptoManager.NONCE_LENGTH]
                    ciphertext = encrypted_data[4+512+CryptoManager.NONCE_LENGTH:]
                    
                    # Step 3: RSA-4096 - Decrypt the AES session key
                    session_key = CryptoManager.decrypt_with_rsa(encrypted_session_key, private_key)
                    
                    # Step 4: AES-256-GCM - Decrypt vault data
                    vault_json = CryptoManager.decrypt_with_aes_gcm(nonce, ciphertext, session_key)
                    vault_data = json.loads(vault_json.decode())
                    
                    return vault_data
            
            # LEGACY FORMAT - Fall back to direct AES decryption
            # This handles old vaults created before hybrid encryption
            nonce = encrypted_data[:CryptoManager.NONCE_LENGTH]
            ciphertext = encrypted_data[CryptoManager.NONCE_LENGTH:]
            vault_json = CryptoManager.decrypt_with_aes_gcm(nonce, ciphertext, derived_key)
            vault_data = json.loads(vault_json.decode())
            
            # Auto-migrate to new hybrid format on next save
            return vault_data
            
        except Exception as e:
            print(f"Error loading vault: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def add_credential(self, master_password: str, service: str, username: str, 
                      password: str, url: str = "", notes: str = "") -> bool:
        """
        Add a new credential to the vault
        
        Args:
            master_password: Master password
            service: Service name
            username: Username
            password: Password
            url: Optional URL
            notes: Optional notes
            
        Returns:
            True if successful
        """
        vault_data = self._load_vault(master_password)
        if vault_data is None:
            return False
        
        credential = {
            'id': len(vault_data['credentials']) + 1,
            'service': service,
            'username': username,
            'password': password,
            'url': url,
            'notes': notes
        }
        
        vault_data['credentials'].append(credential)
        return self._save_vault(vault_data, master_password)
    
    def get_credentials(self, master_password: str) -> Optional[List[Dict]]:
        """
        Retrieve all credentials from vault
        
        Args:
            master_password: Master password
            
        Returns:
            List of credentials or None if failed
        """
        vault_data = self._load_vault(master_password)
        if vault_data is None:
            return None
        return vault_data.get('credentials', [])
    
    def delete_credential(self, master_password: str, credential_id: int) -> bool:
        """
        Delete a credential from the vault
        
        Args:
            master_password: Master password
            credential_id: ID of credential to delete
            
        Returns:
            True if successful
        """
        vault_data = self._load_vault(master_password)
        if vault_data is None:
            return False
        
        vault_data['credentials'] = [
            c for c in vault_data['credentials'] if c['id'] != credential_id
        ]
        
        return self._save_vault(vault_data, master_password)
    
    def add_note(self, master_password: str, title: str, content: str) -> bool:
        """
        Add a secure note to the vault
        
        Args:
            master_password: Master password
            title: Note title
            content: Note content
            
        Returns:
            True if successful
        """
        vault_data = self._load_vault(master_password)
        if vault_data is None:
            return False
        
        note = {
            'id': len(vault_data['notes']) + 1,
            'title': title,
            'content': content
        }
        
        vault_data['notes'].append(note)
        return self._save_vault(vault_data, master_password)
    
    def get_notes(self, master_password: str) -> Optional[List[Dict]]:
        """
        Retrieve all notes from vault
        
        Args:
            master_password: Master password
            
        Returns:
            List of notes or None if failed
        """
        vault_data = self._load_vault(master_password)
        if vault_data is None:
            return None
        return vault_data.get('notes', [])
    
    def delete_note(self, master_password: str, note_id: int) -> bool:
        """
        Delete a note from the vault
        
        Args:
            master_password: Master password
            note_id: ID of note to delete
            
        Returns:
            True if successful
        """
        vault_data = self._load_vault(master_password)
        if vault_data is None:
            return False
        
        vault_data['notes'] = [
            n for n in vault_data['notes'] if n['id'] != note_id
        ]
        
        return self._save_vault(vault_data, master_password)
    
    def search_credentials(self, master_password: str, query: str) -> Optional[List[Dict]]:
        """
        Search credentials by service name or username
        
        Args:
            master_password: Master password
            query: Search query
            
        Returns:
            List of matching credentials or None if failed
        """
        credentials = self.get_credentials(master_password)
        if credentials is None:
            return None
        
        query = query.lower()
        return [
            c for c in credentials 
            if query in c['service'].lower() or query in c['username'].lower()
        ]
