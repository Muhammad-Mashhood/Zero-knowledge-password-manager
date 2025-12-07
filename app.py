"""
Secure Zero-Knowledge Password Manager
Streamlit UI Application
"""

import streamlit as st
import pyperclip
from vault_manager import VaultManager
from password_generator import PasswordGenerator


# Page configuration
st.set_page_config(
    page_title="🔐 Secure Password Manager",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .stButton>button {
        width: 100%;
    }
    .credential-card {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f0f2f6;
        margin: 0.5rem 0;
    }
    .password-display {
        font-family: monospace;
        background-color: #e0e0e0;
        padding: 0.5rem;
        border-radius: 0.25rem;
        word-break: break-all;
    }
    .crypto-step {
        padding: 0.8rem;
        margin: 0.3rem 0;
        border-radius: 0.5rem;
        border-left: 4px solid;
        background-color: #f8f9fa;
        font-family: monospace;
        font-size: 0.9em;
    }
    .crypto-pbkdf2 { border-left-color: #3498db; }
    .crypto-rsa { border-left-color: #e74c3c; }
    .crypto-aes { border-left-color: #2ecc71; }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'master_password' not in st.session_state:
    st.session_state.master_password = None
if 'vault_manager' not in st.session_state:
    st.session_state.vault_manager = VaultManager()
if 'show_passwords' not in st.session_state:
    st.session_state.show_passwords = {}


def logout():
    """Logout and clear session"""
    st.session_state.authenticated = False
    st.session_state.master_password = None
    st.session_state.show_passwords = {}
    st.rerun()


def copy_to_clipboard(text: str):
    """Copy text to clipboard"""
    try:
        pyperclip.copy(text)
        st.success("✅ Copied to clipboard!", icon="✅")
    except:
        st.warning("⚠️ Could not copy to clipboard. Please copy manually.")


def show_crypto_operations(operation: str):
    """Display cryptographic operations being performed"""
    st.markdown("### 🔐 Cryptographic Operations in Progress")
    
    if operation == "create_vault":
        st.info("🔵 **PBKDF2-HMAC-SHA256**: Generating 32-byte salt...")
        st.error("🔴 **RSA-4096**: Generating 4096-bit keypair (public + private keys)...")
        st.info("🔵 **PBKDF2**: Encrypting RSA private key with master password...")
        st.success("🟢 **AES-256-GCM**: Initializing encrypted vault...")
        
    elif operation == "unlock_vault":
        st.info("🔵 **PBKDF2-HMAC-SHA256**: Deriving encryption key (600,000 iterations)...")
        st.error("🔴 **RSA-4096**: Decrypting RSA private key...")
        st.error("🔴 **RSA-4096**: Decrypting AES session key...")
        st.success("🟢 **AES-256-GCM**: Decrypting vault data...")
        st.info("✅ **Verification**: Successful decryption = Correct password")
        
    elif operation == "save_credential":
        st.info("🔵 **PBKDF2**: Deriving key from master password...")
        st.success("🟢 **AES-256**: Generating random session key...")
        st.error("🔴 **RSA-4096**: Encrypting session key with RSA public key...")
        st.success("🟢 **AES-256-GCM**: Encrypting vault with session key...")
        st.success("🟢 **AES-GCM**: Generating authentication tag...")


def authentication_page():
    """Display authentication page"""
    st.title("🔐 Secure Password Manager")
    st.markdown("### Zero-Knowledge Encryption with RSA-4096 & AES-256-GCM")
    
    vault_manager = st.session_state.vault_manager
    
    if not vault_manager.vault_exists():
        st.info("👋 Welcome! Let's create your secure vault.")
        
        with st.form("create_vault"):
            st.subheader("Create Master Password")
            st.warning("⚠️ **Important**: Your master password cannot be recovered if lost!")
            
            master_password = st.text_input(
                "Master Password", 
                type="password",
                help="Choose a strong, memorable password"
            )
            confirm_password = st.text_input(
                "Confirm Master Password", 
                type="password"
            )
            
            submitted = st.form_submit_button("🔐 Create Vault", use_container_width=True)
            
            if submitted:
                if len(master_password) < 8:
                    st.error("❌ Master password must be at least 8 characters long")
                elif master_password != confirm_password:
                    st.error("❌ Passwords do not match")
                else:
                    # Show crypto operations
                    with st.expander("🔐 Cryptographic Operations", expanded=True):
                        show_crypto_operations("create_vault")
                    
                    with st.spinner("🔄 Creating secure vault..."):
                        if vault_manager.initialize_vault(master_password):
                            st.success("✅ Vault created successfully!")
                            st.info("🔐 **Encryption Stack:** PBKDF2 (600K iter) → RSA-4096 → AES-256-GCM")
                            import time
                            time.sleep(1.5)
                            st.rerun()
                        else:
                            st.error("❌ Failed to create vault")
    else:
        st.info("🔓 Enter your master password to unlock the vault")
        
        with st.form("unlock_vault"):
            master_password = st.text_input(
                "Master Password", 
                type="password",
                help="Enter your master password"
            )
            
            submitted = st.form_submit_button("🔓 Unlock Vault", use_container_width=True)
            
            if submitted:
                if vault_manager.verify_master_password(master_password):
                    # Show crypto operations
                    with st.expander("🔐 Decryption Operations", expanded=True):
                        show_crypto_operations("unlock_vault")
                    
                    with st.spinner("🔄 Decrypting vault..."):
                        st.session_state.authenticated = True
                        st.session_state.master_password = master_password
                        st.success("✅ Vault unlocked!")
                        st.info("🔐 **Decryption:** PBKDF2 (600K) → RSA-4096 → AES-256-GCM → Verified")
                        st.rerun()
                else:
                    st.error("❌ Invalid master password")


def credentials_page():
    """Display credentials management page"""
    st.header("🔑 Password Vault")
    
    # Show encryption status banner
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🔵 PBKDF2", "600K iter", help="Key derivation from master password")
    with col2:
        st.metric("🔴 RSA-4096", "Active", help="Encrypts AES session keys")
    with col3:
        st.metric("🟢 AES-256-GCM", "Active", help="Encrypts vault data + verification")
    
    st.markdown("---")
    
    vault_manager = st.session_state.vault_manager
    master_password = st.session_state.master_password
    
    # Add new credential section
    with st.expander("➕ Add New Credential", expanded=False):
        with st.form("add_credential"):
            col1, col2 = st.columns(2)
            with col1:
                service = st.text_input("Service Name *", placeholder="e.g., Gmail, GitHub")
                username = st.text_input("Username/Email *", placeholder="user@example.com")
            with col2:
                url = st.text_input("URL (optional)", placeholder="https://...")
                password = st.text_input("Password *", type="password")
            
            notes = st.text_area("Notes (optional)", placeholder="Additional information...")
            
            col1, col2 = st.columns([3, 1])
            with col1:
                submitted = st.form_submit_button("💾 Save Credential", use_container_width=True)
            with col2:
                if st.form_submit_button("🎲 Generate", use_container_width=True):
                    st.session_state.generate_password = True
            
            if submitted:
                if not service or not username or not password:
                    st.error("❌ Please fill in all required fields")
                else:
                    # Show crypto operations first
                    with st.expander("🔐 Encryption Process", expanded=True):
                        show_crypto_operations("save_credential")
                    
                    with st.spinner("🔄 Encrypting and saving..."):
                        if vault_manager.add_credential(master_password, service, username, password, url, notes):
                            st.success(f"✅ Credential for '{service}' saved successfully!")
                            st.info("🔐 **Protected by:** PBKDF2 → RSA-4096 (key) → AES-256-GCM (data)")
                            st.rerun()
                        else:
                            st.error("❌ Failed to save credential. Check console for details.")
    
    # Search bar
    search_query = st.text_input("🔍 Search credentials", placeholder="Search by service or username...")
    
    # Display credentials
    if search_query:
        credentials = vault_manager.search_credentials(master_password, search_query)
    else:
        credentials = vault_manager.get_credentials(master_password)
    
    if credentials:
        st.markdown(f"### 📋 Stored Credentials ({len(credentials)})")
        
        for cred in credentials:
            with st.container():
                col1, col2, col3 = st.columns([3, 1, 1])
                
                with col1:
                    st.markdown(f"**🏢 {cred['service']}**")
                    st.markdown(f"👤 **Username:** {cred['username']}")
                    if cred.get('url'):
                        st.markdown(f"🔗 [{cred['url']}]({cred['url']})")
                
                with col2:
                    # Toggle password visibility
                    show_key = f"show_{cred['id']}"
                    if show_key not in st.session_state.show_passwords:
                        st.session_state.show_passwords[show_key] = False
                    
                    if st.button("👁️ Show" if not st.session_state.show_passwords[show_key] else "🙈 Hide", 
                               key=f"toggle_{cred['id']}", use_container_width=True):
                        st.session_state.show_passwords[show_key] = not st.session_state.show_passwords[show_key]
                        st.rerun()
                    
                    if st.button("📋 Copy", key=f"copy_{cred['id']}", use_container_width=True):
                        copy_to_clipboard(cred['password'])
                
                with col3:
                    if st.button("🗑️ Delete", key=f"delete_{cred['id']}", use_container_width=True):
                        if vault_manager.delete_credential(master_password, cred['id']):
                            st.success("✅ Credential deleted")
                            st.rerun()
                        else:
                            st.error("❌ Failed to delete")
                
                # Show password if toggled
                if st.session_state.show_passwords.get(show_key, False):
                    st.markdown(f"🔑 **Password:** `{cred['password']}`")
                
                if cred.get('notes'):
                    st.markdown(f"📝 {cred['notes']}")
                
                st.divider()
    else:
        st.info("📭 No credentials stored yet. Add your first credential above!")


def password_generator_page():
    """Display password generator page"""
    st.header("🎲 Password Generator")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Generate Secure Password")
        
        length = st.slider("Password Length", min_value=8, max_value=64, value=16)
        
        col_a, col_b, col_c, col_d = st.columns(4)
        with col_a:
            use_uppercase = st.checkbox("Uppercase (A-Z)", value=True)
        with col_b:
            use_lowercase = st.checkbox("Lowercase (a-z)", value=True)
        with col_c:
            use_digits = st.checkbox("Digits (0-9)", value=True)
        with col_d:
            use_symbols = st.checkbox("Symbols (!@#$)", value=True)
        
        if st.button("🎲 Generate Password", use_container_width=True):
            password = PasswordGenerator.generate(
                length=length,
                use_uppercase=use_uppercase,
                use_lowercase=use_lowercase,
                use_digits=use_digits,
                use_symbols=use_symbols
            )
            st.session_state.generated_password = password
        
        if 'generated_password' in st.session_state:
            st.markdown("### Generated Password")
            st.code(st.session_state.generated_password, language=None)
            
            col_copy, col_strength = st.columns(2)
            with col_copy:
                if st.button("📋 Copy to Clipboard", use_container_width=True):
                    copy_to_clipboard(st.session_state.generated_password)
            
            # Show password strength
            strength = PasswordGenerator.calculate_strength(st.session_state.generated_password)
            with col_strength:
                color_map = {"red": "🔴", "orange": "🟠", "yellow": "🟡", "green": "🟢"}
                st.metric("Strength", f"{color_map.get(strength['color'], '')} {strength['strength']}")
    
    with col2:
        st.subheader("Passphrase Generator")
        st.info("💡 Passphrases are easier to remember and very secure!")
        
        word_count = st.slider("Number of Words", min_value=3, max_value=8, value=4)
        separator = st.selectbox("Separator", ["-", "_", " ", "."])
        
        if st.button("🎲 Generate Passphrase", use_container_width=True):
            passphrase = PasswordGenerator.generate_passphrase(word_count=word_count, separator=separator)
            st.session_state.generated_passphrase = passphrase
        
        if 'generated_passphrase' in st.session_state:
            st.markdown("### Generated Passphrase")
            st.code(st.session_state.generated_passphrase, language=None)
            
            if st.button("📋 Copy Passphrase", use_container_width=True):
                copy_to_clipboard(st.session_state.generated_passphrase)


def notes_page():
    """Display secure notes page"""
    st.header("📝 Secure Notes")
    
    vault_manager = st.session_state.vault_manager
    master_password = st.session_state.master_password
    
    # Add new note section
    with st.expander("➕ Add New Note", expanded=False):
        with st.form("add_note"):
            title = st.text_input("Title *", placeholder="Note title")
            content = st.text_area("Content *", placeholder="Your secure note...", height=150)
            
            submitted = st.form_submit_button("💾 Save Note", use_container_width=True)
            
            if submitted:
                if not title or not content:
                    st.error("❌ Please fill in all fields")
                else:
                    if vault_manager.add_note(master_password, title, content):
                        st.success(f"✅ Note '{title}' saved successfully!")
                        st.rerun()
                    else:
                        st.error("❌ Failed to save note")
    
    # Display notes
    notes = vault_manager.get_notes(master_password)
    
    if notes:
        st.markdown(f"### 📋 Your Notes ({len(notes)})")
        
        for note in notes:
            with st.expander(f"📄 {note['title']}"):
                st.markdown(note['content'])
                
                if st.button("🗑️ Delete Note", key=f"delete_note_{note['id']}"):
                    if vault_manager.delete_note(master_password, note['id']):
                        st.success("✅ Note deleted")
                        st.rerun()
                    else:
                        st.error("❌ Failed to delete note")
    else:
        st.info("📭 No notes stored yet. Add your first note above!")


def security_info_page():
    """Display security information page"""
    st.header("🛡️ Security Information")
    
    st.markdown("""
    ### Zero-Knowledge Architecture
    
    This password manager implements **zero-knowledge encryption**, meaning:
    - ✅ All data is encrypted **before** being stored
    - ✅ Your master password **never leaves your device**
    - ✅ No one (including the system) can access your data without your master password
    - ✅ Even if the vault file is stolen, it remains encrypted
    
    ### Hybrid Encryption Architecture
    
    This system uses **hybrid encryption** combining the strengths of both symmetric and asymmetric cryptography:
    
    ```
    Master Password
         ↓
    PBKDF2 (600K iterations)
         ↓
    Derived Key → Decrypt RSA Private Key
         ↓
    Random AES Session Key (256-bit)
         ↓
    RSA-4096 encrypts Session Key
         ↓
    AES-256-GCM encrypts Vault Data
         ↓
    [Encrypted Session Key + Encrypted Data] → Disk
    ```
    
    ### Encryption Standards
    
    #### 🔴 RSA-4096 (Asymmetric Encryption)
    - **4096-bit RSA** keypair generation
    - **Purpose:** Encrypts the AES session keys
    - **Algorithm:** OAEP padding with SHA-256
    - **Key Storage:** Private key encrypted with master password
    - **Security:** Can withstand quantum computing threats longer than RSA-2048
    
    #### 🟢 AES-256-GCM (Symmetric Encryption)
    - **256-bit AES** in Galois/Counter Mode
    - **Purpose:** Encrypts your actual vault data (passwords & notes)
    - **Features:** Authenticated encryption (detects tampering)
    - **Nonce:** Unique 96-bit random nonce per operation
    - **Speed:** Very fast for large data encryption
    
    #### 🔵 PBKDF2-HMAC-SHA256 (Key Derivation)
    - **600,000 iterations** (OWASP recommendation 2023)
    - **Purpose:** Derives encryption keys from your master password
    - **Salt:** 256-bit random salt (unique per vault)
    - **Protection:** Makes brute-force attacks extremely slow
    - **Output:** 256-bit derived key
    
    #### ✅ Decryption-Based Verification
    - **Purpose:** Verifies master password by attempting decryption
    - **Method:** If vault decrypts successfully → password is correct
    - **Security:** No password hash stored anywhere (true zero-knowledge)
    - **Property:** Attacker must run slow PBKDF2 for every password guess
    
    ### Security Best Practices
    
    1. **Choose a strong master password**
       - At least 12 characters
       - Mix of uppercase, lowercase, numbers, and symbols
       - Don't use personal information
       - Consider using a passphrase
    
    2. **Never share your master password**
       - It cannot be recovered if lost
       - No one should ever ask for it
    
    3. **Keep your vault file secure**
       - Regular backups to secure locations
       - Don't store in cloud without additional encryption
    
    4. **Use unique passwords**
       - Never reuse passwords across services
       - Use the password generator for strong, unique passwords
    
    ### How Hybrid Encryption Works
    
    **Why Hybrid Encryption?**
    
    1. **RSA Alone:** Too slow for large data, limited data size (~446 bytes for RSA-4096)
    2. **AES Alone:** Requires secure key storage (chicken-egg problem)
    3. **Hybrid Solution:** RSA encrypts small AES keys, AES encrypts large vault data ✅
    
    **Encryption Flow (Saving Data):**
    
    1. 🔵 **PBKDF2:** Master password → Derived key (600K iterations)
    2. 🟢 **AES:** Generate random 256-bit session key
    3. 🔴 **RSA-4096:** Encrypt session key with public key
    4. 🟢 **AES-256-GCM:** Encrypt vault data with session key
    5. 💾 **Save:** [RSA-encrypted key + AES-encrypted data] to disk
    
    **Decryption Flow (Loading Data):**
    
    1. 🔵 **PBKDF2:** Master password → Derived key (600K iterations)
    2. 🔴 **RSA-4096:** Decrypt RSA private key with derived key
    3. 🔴 **RSA-4096:** Decrypt session key with private key
    4. 🟢 **AES-256-GCM:** Decrypt vault data with session key
    5. ✅ **Verification:** Successful decryption = Correct password!
    6. ✅ **Result:** Your passwords in memory (never on disk!)
    
    ### Data Storage
    
    All encrypted data is stored locally in the `vault_data/` directory:
    - `vault.enc` - RSA-encrypted session key + AES-encrypted vault data
    - `salt.bin` - PBKDF2 salt (32 bytes, not secret)
    - `master.key` - RSA-4096 private key (encrypted with master password)
    - `config.json` - Vault metadata (version, verification method)
    
    ### Security Properties
    
    | Component | Algorithm | Key Size | Purpose |
    |-----------|-----------|----------|---------|
    | Key Derivation | PBKDF2-HMAC-SHA256 | 256-bit output | Master password → Encryption key |
    | Key Encryption | RSA-OAEP-SHA256 | 4096-bit | Protect AES session keys |
    | Data Encryption | AES-GCM | 256-bit | Encrypt vault data |
    | Password Verification | Decryption-Based | N/A | Try decrypt → Success = Correct password |
    
    ### Open Source
    
    This project uses industry-standard cryptographic libraries:
    - **cryptography** - Python's most trusted crypto library
    - Implements FIPS-compliant algorithms
    - Regularly audited and updated
    """)


def main():
    """Main application"""
    
    # Authentication check
    if not st.session_state.authenticated:
        authentication_page()
        return
    
    # Sidebar navigation
    with st.sidebar:
        st.title("🔐 Password Manager")
        st.markdown("---")
        
        page = st.radio(
            "Navigation",
            ["🔑 Credentials", "🎲 Generator", "📝 Notes", "🛡️ Security Info"],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        st.markdown("### 🔐 Active Encryption")
        st.markdown("🔴 **RSA-4096** (Key Encryption)")
        st.markdown("🟢 **AES-256-GCM** (Data Encryption)")
        st.markdown("🔵 **PBKDF2** (600K iterations)")
        st.markdown("✅ **Decryption-Based Verification**")
        
        st.markdown("---")
        st.markdown("### Session")
        if st.button("🚪 Logout", use_container_width=True):
            logout()
        
        st.markdown("---")
        st.markdown("**Zero-Knowledge:** ✅")
        st.markdown("**Hybrid Encryption:** ✅")
    
    # Display selected page
    if page == "🔑 Credentials":
        credentials_page()
    elif page == "🎲 Generator":
        password_generator_page()
    elif page == "📝 Notes":
        notes_page()
    elif page == "🛡️ Security Info":
        security_info_page()


if __name__ == "__main__":
    main()
