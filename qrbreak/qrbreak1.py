import qrcode
import numpy as np
import random
import string

# 1. The Target
target_url = "https://www.google.com"
qr = qrcode.QRCode(version=2, box_size=1, border=0)
qr.add_data(target_url)
qr.make(fit=True)
target_matrix = np.array(qr.get_matrix(), dtype=int).flatten()

print(f"Target Matrix Size: {len(target_matrix)} bits")

# 2. The "Malicious" Search (Brute Force 1000 attempts)
min_distance = float('inf')
best_url = ""

print("Searching for a visual collision...")

for i in range(1000):
    # Generate a random malicious URL variation
    rand_suffix = ''.join(random.choices(string.ascii_letters, k=5))
    malicious_url = f"https://evil.com/{rand_suffix}"
    
    # Generate QR
    q = qrcode.QRCode(version=2, box_size=1, border=0)
    q.add_data(malicious_url)
    q.make(fit=True) # Note: Might change version if data is too long
    
    # Check if versions match (crucial for pixel-to-pixel comparison)
    if q.version != qr.version:
        continue
        
    malicious_matrix = np.array(q.get_matrix(), dtype=int).flatten()
    
    # 3. Calculate Hamming Distance
    # (XOR gives 1 where bits differ, Sum counts them)
    distance = np.sum(np.bitwise_xor(target_matrix, malicious_matrix))
    
    if distance < min_distance:
        min_distance = distance
        best_url = malicious_url
        print(f"New best found! Dist: {distance} pixels. URL: {best_url}")

print("---")
print(f"Closest match requires changing {min_distance} pixels.")