"""
Utility to reset vault - use this if you have an old vault format
Run this if you get "Ciphertext length must be equal to key size" error
"""

import os
import shutil

vault_dir = "vault_data"

if os.path.exists(vault_dir):
    response = input(f"⚠️  WARNING: This will DELETE all data in {vault_dir}/\nAre you sure? (type 'yes' to confirm): ")
    
    if response.lower() == 'yes':
        shutil.rmtree(vault_dir)
        print(f"✅ Deleted {vault_dir}/")
        print("✅ You can now create a new vault with the updated encryption system")
    else:
        print("❌ Cancelled - no changes made")
else:
    print(f"ℹ️  {vault_dir}/ does not exist - nothing to delete")
