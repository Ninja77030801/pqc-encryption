import json
import base64
import hashlib
import os
import oqs
from Crypto.Cipher import AES


# ---------- Crypto helpers ----------

def derive_aes_key(shared_secret: bytes) -> bytes:
    return hashlib.sha256(shared_secret).digest()


def encrypt_message_for_recipient(plaintext: str, recipient_public_key: bytes) -> str:
    kem_alg = "ML-KEM-768"

    with oqs.KeyEncapsulation(kem_alg) as sender_kem:
        kem_ciphertext, shared_secret = sender_kem.encap_secret(recipient_public_key)

    aes_key = derive_aes_key(shared_secret)

    cipher = AES.new(aes_key, AES.MODE_GCM)
    plaintext_bytes = plaintext.encode("utf-8")
    ciphertext, tag = cipher.encrypt_and_digest(plaintext_bytes)

    package = {
        "kem_alg": kem_alg,
        "kem_ciphertext": kem_ciphertext.hex(),
        "aes_nonce": cipher.nonce.hex(),
        "aes_tag": tag.hex(),
        "ciphertext": ciphertext.hex(),
    }

    # UTF-8 JSON string
    return json.dumps(package)


def decrypt_private_message_with_private_key(package_json: str, recipient_private_kem) -> str:
    package = json.loads(package_json)

    kem_ciphertext = bytes.fromhex(package["kem_ciphertext"])
    nonce = bytes.fromhex(package["aes_nonce"])
    tag = bytes.fromhex(package["aes_tag"])
    ciphertext = bytes.fromhex(package["ciphertext"])

    shared_secret = recipient_private_kem.decap_secret(kem_ciphertext)
    aes_key = derive_aes_key(shared_secret)

    cipher = AES.new(aes_key, AES.MODE_GCM, nonce=nonce)
    plaintext_bytes = cipher.decrypt_and_verify(ciphertext, tag)

    return plaintext_bytes.decode("utf-8")


# ---------- Key handling ----------

kem_alg = "ML-KEM-768"
KEY_FILE = "data/private_key.asc"

if not os.path.exists("./data/public_keys"):
    os.makedirs("./data/public_keys")

if not os.path.exists("./data/output"):
    os.makedirs("./data/output")

if not os.path.exists("./data/input"):
    os.makedirs("./data/input")

if os.path.exists(KEY_FILE) and os.path.exists("data/user_public_key.asc"):
    with open(KEY_FILE, "rb") as f:
        private_key = f.read()
    with open("data/user_public_key.asc", "rb") as f:
        user_public_key = f.read()
    user_kem = oqs.KeyEncapsulation(kem_alg, secret_key=private_key)
    print("Successfully loaded existing keypair!\n")
else:
    user_kem = oqs.KeyEncapsulation(kem_alg)
    user_public_key = user_kem.generate_keypair()
    private_key = user_kem.export_secret_key()
    with open(KEY_FILE, "wb") as f:
        f.write(private_key)
    with open("data/user_public_key.asc", "wb") as f:
        f.write(user_public_key)
    print("Generated new keypair!\n")


# ---------- Menu ----------

print("What would you like to do?")
print("1. Encrypt Message")
print("2. Decrypt Message")
print("3. Export Public Key")
print("4. Import recipient's public key from .txt file")

choice = int(input("> "))


# ---------- Encrypt ----------

if choice == 1:
    os.makedirs(os.path.join(os.getcwd(), "data", "output"), exist_ok=True)

    files = [
        os.path.join(os.getcwd(), "data", "public_keys", f)
        for f in os.listdir(os.path.join(os.getcwd(), "data", "public_keys"))
        if os.path.isfile(os.path.join(os.getcwd(), "data", "public_keys", f)) and f.lower().endswith(".asc")
    ]

    if not files:
        print("No .asc public keys found in ./data/public_keys/")
        exit()

    for i, path in enumerate(files, start=1):
        print(f"Key {i}: {os.path.basename(path)}")

    key_choice = int(input("Which key do you wish to use?: "))
    chosen_key = files[key_choice - 1]

    rec_name = input("Enter the name of the recipient: ")
    message = input("Enter your message: ")

    with open(chosen_key, "rb") as f:
        recipient_public_key = f.read()

    encrypted_package = encrypt_message_for_recipient(message, recipient_public_key)

    output_path = os.path.join(os.getcwd(), "data", "output", f"{rec_name}.json")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(encrypted_package)

    print("Encryption successful!")


# ---------- Decrypt ----------

elif choice == 2:

    files = [os.path.join(os.getcwd(), "data", "input", f) for f in os.listdir(os.path.join(os.getcwd(), "data", "input"))]

    for x in range(len(files)):
        print(f"File {x+1}: {os.path.basename(files[x])}")

    file_choice = int(input("Which file do you wish to use?: "))
    chosen_file = files[file_choice - 1]
    with open(chosen_file, "rb") as f:
        encrypted_package = f.read()

    try:
        plaintext = decrypt_private_message_with_private_key(encrypted_package, user_kem)
        print("\nDecrypted message:")
        print(plaintext)
    except ValueError as e:
        print("Decryption failed (MAC check failed or wrong key).")
        print(e)


# ---------- Export public key ----------

elif choice == 3:
    os.makedirs(os.path.join(os.getcwd(), "data", "output"), exist_ok=True)
    with open(os.path.join(os.getcwd(), "data", "output", "user_public_key.txt"), "wb") as f:
        public_key_hex = user_public_key.hex().encode("utf-8")
        f.write(public_key_hex)
    print("Public key exported successfully!")

# ---------- Import recipient's public key ----------
elif choice == 4:
    input_files = [
        os.path.join(os.getcwd(), "data", "input", f)
        for f in os.listdir(os.path.join(os.getcwd(), "data", "input")) if os.path.isfile(os.path.join(os.getcwd(), "data", "input", f)) and f.endswith(".txt")
    ]

    if not input_files:
        print("No .txt files found in ./data/input/")
        exit()

    for i, path in enumerate(input_files, start=1):
        print(f"File {i}: {os.path.basename(path)}")

    file_choice = int(input("Which file do you wish to use?: "))
    file_path = input_files[file_choice - 1]

    with open(file_path, "rb") as f:
        public_key_hex = f.read()

    try:
        recipient_name = input("Enter the name of the recipient: ")
        recipient_public_key: bytes = bytes.fromhex(public_key_hex.decode("utf-8"))
        output_path = os.path.join("./data/public_keys", f"{recipient_name}.asc")
        with open(output_path, "wb") as f:
            f.write(recipient_public_key)
        os.remove(file_path)
        print("Recipient's public key imported successfully!")
    except Exception as e:
        print("Failed to import public key. Ensure the file is a valid hexadecimal-encoded .txt file.")
        print(e)