# 🏗️ Cryptographic Architecture

## System Overview

This password manager implements a **hybrid encryption system** combining:
- 🔴 **RSA-4096** (Asymmetric) - For key encryption
- 🟢 **AES-256-GCM** (Symmetric) - For data encryption  
- 🔵 **PBKDF2** (Key Derivation) - For password-based keys
- ✅ **Decryption-Based Verification** - True zero-knowledge password checking

---

## Complete Encryption Flow

### 📝 Creating a New Vault

```
┌─────────────────────────────────────────────────────────────────┐
│ Step 1: User Creates Master Password                           │
└─────────────────────────────────────────────────────────────────┘
User Input: "MySecurePassword123!"
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ Step 2: Generate Cryptographic Salt                            │
└─────────────────────────────────────────────────────────────────┘
Generate: 32 random bytes
Save to: vault_data/salt.bin
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ Step 3: Generate RSA-4096 Keypair                              │
└─────────────────────────────────────────────────────────────────┘
🔴 RSA-4096 Key Generation
    ├─ Public Key (4096 bits)
    └─ Private Key (4096 bits)
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ Step 4: Encrypt RSA Private Key                                │
└─────────────────────────────────────────────────────────────────┘
Master Password + Serialization Encryption
    ↓
Encrypted RSA Private Key
    ↓
Save to: vault_data/master.key
                    ↓
├─────────────────────────────────────────────────────────────────┐
│ Step 5: Save Vault Metadata                                    │
└─────────────────────────────────────────────────────────────────┘
{"version": "2.0", "verification": "decryption-based"}
    ↓
Save to: vault_data/config.json
    ↓
┌─────────────────────────────────────────────────────────────────┐
│ Step 6: Initialize Empty Vault                                 │
└─────────────────────────────────────────────────────────────────┘
Create: {"credentials": [], "notes": []}
    ↓
Encrypt with hybrid system (see below)
    ↓
Save to: vault_data/vault.enc
```

---

### 💾 Saving Credentials (Hybrid Encryption)

```
┌─────────────────────────────────────────────────────────────────┐
│ USER ACTION: Add Gmail Password                                │
└─────────────────────────────────────────────────────────────────┘
Input:
  Service: "Gmail"
  Username: "user@gmail.com"  
  Password: "MyGmailP@ss123"
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 1: Derive Key from Master Password                        │
└─────────────────────────────────────────────────────────────────┘
🔵 PBKDF2-HMAC-SHA256
    Input: Master Password + Salt (from salt.bin)
    Iterations: 600,000
    Output: 32-byte Derived Key
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 2: Generate Random AES Session Key                        │
└─────────────────────────────────────────────────────────────────┘
🟢 Generate Random Bytes
    Output: 32-byte AES Session Key (e.g., 0x4a7f2e...)
    Purpose: This key will encrypt the vault data
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 3: Load and Decrypt RSA Private Key                       │
└─────────────────────────────────────────────────────────────────┘
Load: vault_data/master.key (encrypted RSA private key)
    ↓
Decrypt with Master Password
    ↓
🔴 RSA Private Key (in memory only)
    ↓
Derive Public Key from Private Key
    ↓
🔴 RSA Public Key (in memory only)
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 4: Encrypt Session Key with RSA Public Key                │
└─────────────────────────────────────────────────────────────────┘
🔴 RSA-4096 Encryption (OAEP-SHA256)
    Input: 32-byte AES Session Key
    Public Key: RSA-4096 Public Key
    Output: 512-byte Encrypted Session Key
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 5: Prepare Vault Data                                     │
└─────────────────────────────────────────────────────────────────┘
Vault Data:
{
  "credentials": [
    {
      "id": 1,
      "service": "Gmail",
      "username": "user@gmail.com",
      "password": "MyGmailP@ss123",
      "url": "https://gmail.com",
      "notes": ""
    }
  ],
  "notes": []
}
    ↓
Convert to JSON bytes
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 6: Encrypt Vault Data with AES-256-GCM                    │
└─────────────────────────────────────────────────────────────────┘
🟢 AES-256-GCM Encryption
    Input: JSON bytes
    Key: 32-byte AES Session Key
    Nonce: 12 random bytes (generated)
    Output: Ciphertext + Authentication Tag
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 7: Save to Disk                                           │
└─────────────────────────────────────────────────────────────────┘
vault.enc format:
    [4 bytes: encrypted session key length]
    [512 bytes: RSA-encrypted session key]
    [12 bytes: AES nonce]
    [N bytes: AES-encrypted vault data]
                    ↓
💾 Saved to: vault_data/vault.enc
```

---

### 🔓 Loading Credentials (Hybrid Decryption)

```
┌─────────────────────────────────────────────────────────────────┐
│ USER ACTION: Unlock Vault                                      │
└─────────────────────────────────────────────────────────────────┘
Input: Master Password "MySecurePassword123!"
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 1: Derive Key from Master Password                        │
└─────────────────────────────────────────────────────────────────┘
🔵 PBKDF2-HMAC-SHA256
    Input: Master Password + Salt (from salt.bin)
    Iterations: 600,000 (~1000ms)
    Output: 32-byte Derived Key (same as encryption)
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 2: Load and Decrypt RSA Private Key                       │
└─────────────────────────────────────────────────────────────────┘
Load: vault_data/master.key
    ↓
Decrypt with Derived Key
    ↓
✅ Success? Password correct : ❌ Wrong password (exit)
    ↓
🔴 RSA-4096 Private Key (in memory only)
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 3: Read Encrypted Vault File                              │
└─────────────────────────────────────────────────────────────────┘
Load: vault_data/vault.enc
    ↓
Parse:
    ├─ 4 bytes → Key Length (e.g., 512)
    ├─ 512 bytes → RSA-encrypted Session Key
    ├─ 12 bytes → AES Nonce
    └─ Remaining → AES Ciphertext
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 4: Decrypt Session Key with RSA Private Key               │
└─────────────────────────────────────────────────────────────────┘
🔴 RSA-4096 Decryption (OAEP-SHA256)
    Input: 512-byte Encrypted Session Key
    Private Key: RSA-4096 Private Key
    Output: 32-byte AES Session Key
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 5: Decrypt Vault Data with AES-256-GCM                    │
└─────────────────────────────────────────────────────────────────┘
🟢 AES-256-GCM Decryption
    Input: Ciphertext
    Key: 32-byte AES Session Key
    Nonce: 12-byte nonce from file
    Output: JSON bytes
    Verify: Authentication tag (tamper detection)
                    ↓
┌─────────────────────────────────────────────────────────────────┐
│ STEP 7: Parse JSON and Display                                 │
└─────────────────────────────────────────────────────────────────┘
Parse JSON bytes
    ↓
Vault Data in Memory:
{
  "credentials": [
    {"service": "Gmail", "password": "MyGmailP@ss123", ...}
  ]
}
    ↓
✅ Display to User
```

---

## Security Properties

### 🛡️ Defense in Depth

| Layer | Technology | Protection |
|-------|------------|------------|
| **Layer 1** | SHA-256 Hash | Prevents password storage |
| **Layer 2** | PBKDF2 (600K iterations) | Slows brute-force attacks |
| **Layer 3** | RSA-4096 | Encrypts encryption keys |
| **Layer 4** | AES-256-GCM | Encrypts actual data + tamper detection |
| **Layer 5** | Zero-Knowledge | Server/system never sees plaintext |

### 🔐 Attack Resistance

```
Attack Scenario: Attacker steals vault_data folder
────────────────────────────────────────────────────

Files Obtained:
  ✓ vault.enc (encrypted vault)
  ✓ master.key (encrypted RSA private key)
  ✓ salt.bin (public salt)
  ✓ config.json (password hash)

Decryption Requirements:
  ❌ Master password (attacker doesn't have)
  
Attack Vectors:
  1. Brute Force Master Password
     → PBKDF2 makes each attempt take ~1 second
     → 600,000 iterations per attempt
     → Infeasible for strong passwords
     
  2. Extract RSA Private Key
     → Encrypted with master password
     → Back to problem #1
     
  3. Crack RSA-4096 Directly
     → Not feasible with current technology
     → Would take millions of years
     
  4. Crack AES-256-GCM
     → Session key encrypted with RSA
     → Back to problem #3
     
  5. Rainbow Table Attack
     → Unique salt per vault
     → Pre-computed tables useless
     
Result: ✅ VAULT REMAINS SECURE
```

---

## File Structure

```
vault_data/
│
├── vault.enc (512 bytes)
│   ├─ [4 bytes] Length of encrypted session key
│   ├─ [512 bytes] RSA-4096 encrypted AES session key
│   ├─ [12 bytes] AES-GCM nonce
│   └─ [Variable] AES-256-GCM encrypted vault data
│
├── master.key (~3400 bytes)
│   └─ PEM-encoded RSA-4096 private key
│      Encrypted with master password (PKCS8 + AES)
│
├── salt.bin (32 bytes)
│   └─ Random bytes for PBKDF2
│      (Not secret, but unique per vault)
│
└── config.json (~100 bytes)
    └─ {"version": "2.0", "verification": "decryption-based"}
       Vault metadata (no password data stored)
```

---

## Performance Characteristics

| Operation | Time | Bottleneck |
|-----------|------|------------|
| Create Vault | ~2-3s | RSA-4096 key generation |
| Unlock Vault | ~1-2s | PBKDF2 600K iterations |
| Save Credential | ~1s | PBKDF2 + RSA + AES operations |
| View Credential | <50ms | Already decrypted in memory |
| Generate Password | <10ms | Random number generation |

**Note:** PBKDF2 delay is intentional security feature - makes brute force impractical.

---

## Comparison with Industry Standards

| Feature | This Project | LastPass | 1Password | Bitwarden |
|---------|-------------|----------|-----------|-----------|
| Master Key Derivation | PBKDF2 (600K) | PBKDF2 (100K) | PBKDF2 (100K) | PBKDF2 (100K) |
| Data Encryption | AES-256-GCM | AES-256-CBC | AES-256-GCM | AES-256-CBC |
| Key Encryption | RSA-4096 | RSA-2048 | SRP | RSA-2048 |
| Zero-Knowledge | ✅ Yes | ✅ Yes | ✅ Yes | ✅ Yes |
| Open Source | ✅ Yes | ❌ No | ❌ No | ✅ Yes |
| Local Only | ✅ Yes | ❌ Cloud | ❌ Cloud | ❌ Cloud |

**Advantage:** Higher PBKDF2 iterations + RSA-4096 for stronger security!

---

## Future Enhancements

Potential cryptographic improvements:

1. **Argon2id** - Replace PBKDF2 (memory-hard, GPU-resistant)
2. **ChaCha20-Poly1305** - Alternative to AES-GCM
3. **Ed25519** - For digital signatures
4. **X25519** - For key exchange
5. **Post-Quantum Crypto** - Prepare for quantum computers

---

## Educational Value

This project demonstrates:

✅ Hybrid encryption (RSA + AES)  
✅ Key derivation functions (PBKDF2)  
✅ Authenticated encryption (GCM)  
✅ Zero-knowledge architecture  
✅ Defense in depth  
✅ Cryptographic best practices  

Perfect for information security coursework! 🎓
