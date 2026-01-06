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
import subprocess
import os

# --- CẤU HÌNH ĐƯỜNG DẪN FABRIC (QUAN TRỌNG) ---
# Đường dẫn fabric-samples nằm trong workspace forensic-chain
WORKSPACE_PATH = os.path.expanduser("~/Workspace/vsc/forensic-chain")
FABRIC_SAMPLES_PATH = os.path.join(WORKSPACE_PATH, "fabric-samples")
TEST_NETWORK_PATH = os.path.join(FABRIC_SAMPLES_PATH, "test-network")

# Đường dẫn file dataset (nằm ở thư mục gốc forensic-chain)
DATASET_PATH = os.path.join(WORKSPACE_PATH, "KDDTrain+.txt")

# Thiết lập biến môi trường để lệnh 'peer' chạy được
env = os.environ.copy()
env["PATH"] = f"{FABRIC_SAMPLES_PATH}/bin:" + env["PATH"]
env["FABRIC_CFG_PATH"] = f"{FABRIC_SAMPLES_PATH}/config/"
env["CORE_PEER_TLS_ENABLED"] = "true"
env["CORE_PEER_LOCALMSPID"] = "Org1MSP"
env["CORE_PEER_TLS_ROOTCERT_FILE"] = f"{TEST_NETWORK_PATH}/organizations/peerOrganizations/org1.example.com/peers/peer0.org1.example.com/tls/ca.crt"
env["CORE_PEER_MSPCONFIGPATH"] = f"{TEST_NETWORK_PATH}/organizations/peerOrganizations/org1.example.com/users/Admin@org1.example.com/msp"
env["CORE_PEER_ADDRESS"] = "localhost:7051"

# --- HÀM GỌI CLI TỪ PYTHON ---
def send_to_blockchain(evidence_data):
    print(f"\n[BLOCKCHAIN] Đang gửi Evidence ID: {evidence_data['evidenceID']}...")
    
    # Chuẩn bị tham số Args
    # Thứ tự: evidenceID, caseID, description, aiModel, prediction, confidence, rawDataHash
    args = [
        evidence_data["evidenceID"],
        evidence_data["caseID"],
        evidence_data["description"],
        evidence_data["aiModel"],
        evidence_data["prediction"],
        evidence_data["confidence"],
        evidence_data["rawDataHash"]
    ]
    
    args_json = json.dumps({"function": "CreateEvidence", "Args": args})
    
    # Lệnh shell đầy đủ
    cmd = [
        "peer", "chaincode", "invoke",
        "-o", "localhost:7050",
        "--ordererTLSHostnameOverride", "orderer.example.com",
        "--tls",
        "--cafile", f"{TEST_NETWORK_PATH}/organizations/ordererOrganizations/example.com/orderers/orderer.example.com/msp/tlscacerts/tlsca.example.com-cert.pem",
        "-C", "mychannel",
        "-n", "forensic",
        "--peerAddresses", "localhost:7051",
        "--tlsRootCertFiles", f"{TEST_NETWORK_PATH}/organizations/peerOrganizations/org1.example.com/peers/peer0.org1.example.com/tls/ca.crt",
        "--peerAddresses", "localhost:9051",
        "--tlsRootCertFiles", f"{TEST_NETWORK_PATH}/organizations/peerOrganizations/org2.example.com/peers/peer0.org2.example.com/tls/ca.crt",
        "-c", args_json
    ]

    try:
        # Gọi lệnh hệ thống
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ Gửi thành công! Status: 200")
            print(result.stderr)  # Peer CLI thường in log ra stderr
        else:
            print("❌ Lỗi khi gửi:")
            print(result.stderr)
            
    except Exception as e:
        print(f"❌ Lỗi Exception: {e}")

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
plt.savefig('distribution_chart.png')
print(">>> Đã lưu biểu đồ: distribution_chart.png")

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
clf = RandomForestClassifier(n_estimators=10, random_state=42)  # Giảm n_estimators train cho nhanh
clf.fit(X_train, y_train)

y_pred = clf.predict(X_test)
acc = accuracy_score(y_test, y_pred)
print(f"\n>>> Độ chính xác: {acc*100:.2f}%")

# --- KẾT NỐI: TÌM TẤN CÔNG & GỬI LÊN BLOCKCHAIN ---
print("\n>>> Đang quét tìm tấn công để lưu bằng chứng...")

# Lấy các mẫu được dự đoán là Attack (giả sử Label 0 là Attack - cần check lại thực tế)
# Trong LabelEncoder, 'attack' thường đứng trước 'normal' nên 'attack' -> 0, 'normal' -> 1
attack_indices = np.where(y_pred == 0)[0]

if len(attack_indices) > 0:
    # Lấy mẫu đầu tiên tìm thấy
    idx = attack_indices[0]
    sample_data = X_test.iloc[idx]
    
    # Tạo metadata
    raw_data_str = sample_data.to_json()
    raw_data_hash = hashlib.sha256(raw_data_str.encode()).hexdigest()
    
    evidence_payload = {
        "evidenceID": f"EV_AI_{int(time.time())}",
        "caseID": "CASE_AUTO_KDD",
        "description": "Phat hien tan cong mang (Tu dong)",
        "aiModel": "RandomForest",
        "prediction": "Attack",
        "confidence": f"{acc:.2f}",
        "rawDataHash": raw_data_hash
    }
    
    # GỌI HÀM GỬI ĐI
    send_to_blockchain(evidence_payload)
    
else:
    print("Không phát hiện tấn công nào trong tập test.")
