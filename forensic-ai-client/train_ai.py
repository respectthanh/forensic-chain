import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
import hashlib
import json
import time

# 1. ĐỊNH NGHĨA TÊN CỘT (Vì file txt không có header)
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
# Load dữ liệu
df = pd.read_csv('KDDTrain+.txt', header=None, names=col_names)

# Bỏ cột 'difficulty' (cột cuối cùng không dùng để train)
df.drop(['difficulty'], axis=1, inplace=True)

print(f"Dataset Shape: {df.shape}")
print("Phân phối nhãn (Top 5):")
print(df['label'].value_counts().head())

# 2. VẼ BIỂU ĐỒ (Yêu cầu thầy: Thống kê mẫu bình thường/bất thường)
plt.figure(figsize=(10,6))
# Gom nhóm: 'normal' giữ nguyên, còn lại gán thành 'attack' để vẽ cho gọn
df['binary_label'] = df['label'].apply(lambda x: 'normal' if x == 'normal' else 'attack')
sns.countplot(x='binary_label', data=df)
plt.title('Thống kê số lượng Normal vs Attack')
plt.savefig('distribution_chart.png') # Lưu ảnh để báo cáo
print(">>> Đã lưu biểu đồ vào file 'distribution_chart.png'")

# 3. TIỀN XỬ LÝ (Preprocessing)
# Yêu cầu thầy: "Không dùng IP/Port". 
# NSL-KDD đã ẩn IP/Port, nhưng ta cần mã hóa các cột dạng chữ (protocol_type, service, flag)

# Label Encoding cho các cột category
le = LabelEncoder()
cols_to_encode = ['protocol_type', 'service', 'flag', 'binary_label']
for col in cols_to_encode:
    df[col] = le.fit_transform(df[col])

# Tách Feature (X) và Label (y)
X = df.drop(['label', 'binary_label'], axis=1) # Bỏ label gốc và binary label
y = df['binary_label'] # Train mô hình nhị phân (0: attack, 1: normal - hoặc ngược lại tùy encoder)

# Chia tập train/test
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 4. HUẤN LUYỆN MODEL (Random Forest)
print("\n>>> Đang huấn luyện mô hình Random Forest...")
clf = RandomForestClassifier(n_estimators=100, random_state=42)
clf.fit(X_train, y_train)

# Đánh giá
y_pred = clf.predict(X_test)
acc = accuracy_score(y_test, y_pred)
print(f"\n>>> Độ chính xác (Accuracy): {acc*100:.2f}%")
print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred))

# 5. GIẢ LẬP GỬI DỮ LIỆU SANG BLOCKCHAIN (Bước chuẩn bị)
# Chọn ngẫu nhiên 1 mẫu tấn công để test
attack_samples = X_test[y_pred == 0] # Giả sử 0 là attack (cần check lại mapping)
if len(attack_samples) > 0:
    sample_row = attack_samples.iloc[0]
    
    # Tạo metadata giả lập
    raw_data_str = sample_row.to_json()
    raw_data_hash = hashlib.sha256(raw_data_str.encode()).hexdigest()
    
    evidence_payload = {
        "evidenceID": f"EV_{int(time.time())}",
        "caseID": "CASE_AUTO_01",
        "description": "Auto-detected by AI System",
        "aiModel": "RandomForest",
        "prediction": "Attack",
        "confidence": f"{acc:.2f}",
        "rawDataHash": raw_data_hash
    }
    
    print("\n[MÔ PHỎNG] Dữ liệu chuẩn bị gửi lên Blockchain:")
    print(json.dumps(evidence_payload, indent=2))
else:
    print("Không tìm thấy mẫu tấn công nào trong tập test (Lạ nhỉ?)")

# Lưu model lại nếu cần
# import joblib
# joblib.dump(clf, 'rf_model.pkl')