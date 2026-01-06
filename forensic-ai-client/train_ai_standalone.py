import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix
import hashlib
import json
import time
import os

# --- CẤU HÌNH ---
WORKSPACE_PATH = os.path.expanduser("~/Workspace/vsc/forensic-chain")
DATASET_PATH = os.path.join(WORKSPACE_PATH, "KDDTrain+.txt")
OUTPUT_DIR = os.path.join(WORKSPACE_PATH, "forensic-ai-client")
EVIDENCE_FILE = os.path.join(OUTPUT_DIR, "evidence_records.json")

# --- PHẦN AI & XỬ LÝ DỮ LIỆU ---

# 1. Định nghĩa tên cột
col_names = ["duration","protocol_type","service","flag","src_bytes",
    "dst_bytes","land","wrong_fragment","urgent","hot","num_failed_logins",
    "logged_in","num_compromised","root_shell","su_attempted","num_root",
    "num_file_creations","num_shells","num_access_files","num_outbound_cmds",
    "is_host_login","is_guest_login","count","srv_count","serror_rate",
    "srv_serror_rate","rerror_rate","srv_rerror_rate","same_srv_rate",
    "diff_srv_rate","srv_diff_host_rate","dst_host_count","dst_host_srv_count",
    "dst_host_same_srv_rate","dst_host_diff_srv_rate","dst_host_same_src_port_rate",
    "dst_host_srv_diff_host_rate","dst_host_serror_rate","dst_host_srv_serror_rate",
    "dst_host_rerror_rate","dst_host_srv_rerror_rate","label","difficulty"]

print(">>> Đang tải dữ liệu...")
try:
    df = pd.read_csv(DATASET_PATH, header=None, names=col_names)
except FileNotFoundError:
    print(f"❌ Lỗi: Không tìm thấy file {DATASET_PATH}")
    exit()

df.drop(['difficulty'], axis=1, inplace=True)

# Vẽ biểu đồ
plt.figure(figsize=(10,6))
df['binary_label'] = df['label'].apply(lambda x: 'normal' if x == 'normal' else 'attack')
sns.countplot(x='binary_label', data=df)
plt.title('Thống kê số lượng Normal vs Attack')
chart_path = os.path.join(OUTPUT_DIR, 'distribution_chart.png')
plt.savefig(chart_path)
print(f">>> Đã lưu biểu đồ: {chart_path}")

# Preprocessing
le = LabelEncoder()
for col in ['protocol_type', 'service', 'flag', 'binary_label']:
    df[col] = le.fit_transform(df[col])

X = df.drop(['label', 'binary_label'], axis=1)
y = df['binary_label']

# Train/Test Split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train Model
print("\n>>> Đang huấn luyện Random Forest...")
clf = RandomForestClassifier(n_estimators=10, random_state=42)
clf.fit(X_train, y_train)

y_pred = clf.predict(X_test)
acc = accuracy_score(y_test, y_pred)
print(f"\n>>> Độ chính xác: {acc*100:.2f}%")

# --- TÌM TẤN CÔNG & LƯU VÀO FILE JSON ---
print("\n>>> Đang quét tìm tấn công để lưu bằng chứng...")

attack_indices = np.where(y_pred == 0)[0]

# Đọc evidence records hiện có (nếu có)
evidence_records = []
if os.path.exists(EVIDENCE_FILE):
    with open(EVIDENCE_FILE, 'r') as f:
        evidence_records = json.load(f)

if len(attack_indices) > 0:
    # Lấy tối đa 5 mẫu tấn công
    num_samples = min(5, len(attack_indices))
    
    for i in range(num_samples):
        idx = attack_indices[i]
        sample_data = X_test.iloc[idx]
        
        # Tạo metadata
        raw_data_str = sample_data.to_json()
        raw_data_hash = hashlib.sha256(raw_data_str.encode()).hexdigest()
        
        evidence_payload = {
            "evidenceID": f"EV_AI_{int(time.time())}_{i}",
            "caseID": "CASE_AUTO_KDD",
            "description": "Phat hien tan cong mang (Tu dong)",
            "aiModel": "RandomForest",
            "prediction": "Attack",
            "confidence": f"{acc:.2f}",
            "rawDataHash": raw_data_hash,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "raw_data_sample": {
                "duration": float(sample_data['duration']),
                "protocol_type": int(sample_data['protocol_type']),
                "service": int(sample_data['service']),
                "src_bytes": float(sample_data['src_bytes']),
                "dst_bytes": float(sample_data['dst_bytes'])
            }
        }
        
        evidence_records.append(evidence_payload)
        print(f"✅ Đã ghi nhận bằng chứng: {evidence_payload['evidenceID']}")
    
    # Lưu vào file JSON
    with open(EVIDENCE_FILE, 'w') as f:
        json.dump(evidence_records, f, indent=2)
    
    print(f"\n✅ Đã lưu {num_samples} bằng chứng vào: {EVIDENCE_FILE}")
    print(f"📊 Tổng số bằng chứng trong hệ thống: {len(evidence_records)}")
    
else:
    print("❌ Không phát hiện tấn công nào trong tập test.")

print("\n" + "="*60)
print("🎯 KẾT QUẢ:")
print(f"   - Model AI: Random Forest")
print(f"   - Độ chính xác: {acc*100:.2f}%")
print(f"   - Số tấn công phát hiện: {len(attack_indices)}")
print(f"   - Số bằng chứng đã lưu: {len(evidence_records)}")
print(f"   - File bằng chứng: {EVIDENCE_FILE}")
print("="*60)
