package main

import (
	"encoding/json"
	"testing"
	"time"

	"github.com/hyperledger/fabric-chaincode-go/pkg/cid" // <--- Đã thêm thư viện này
	"github.com/hyperledger/fabric-chaincode-go/shim"
	"github.com/hyperledger/fabric-contract-api-go/contractapi"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/mock"
	"github.com/golang/protobuf/ptypes/timestamp"
)

// --- MOCK OBJECTS (Giả lập Blockchain) ---

// 1. MockStub: Giả lập "sổ cái" (Ledger)
type MockStub struct {
	shim.ChaincodeStubInterface
	mock.Mock
}

func (m *MockStub) GetState(key string) ([]byte, error) {
	args := m.Called(key)
	if args.Get(0) == nil {
		return nil, args.Error(1)
	}
	return args.Get(0).([]byte), args.Error(1)
}

func (m *MockStub) PutState(key string, value []byte) error {
	args := m.Called(key, value)
	return args.Error(0)
}

func (m *MockStub) GetTxTimestamp() (*timestamp.Timestamp, error) {
	now := time.Now()
	return &timestamp.Timestamp{Seconds: int64(now.Second()), Nanos: int32(now.Nanosecond())}, nil
}

func (m *MockStub) DelState(key string) error {
	args := m.Called(key)
	return args.Error(0)
}

// 2. MockClientIdentity: Giả lập "Chứng minh thư" người dùng
type MockClientIdentity struct {
	cid.ClientIdentity // <--- SỬA: Dùng cid.ClientIdentity thay vì contractapi.ClientIdentity
}

// Chỉ cần implement hàm GetMSPID để test logic xác thực
func (c *MockClientIdentity) GetMSPID() (string, error) {
	return "Org1MSP", nil
}

// Cần implement hàm GetID để thỏa mãn interface (dù không dùng trong test này)
func (c *MockClientIdentity) GetID() (string, error) {
	return "user1", nil
}

// 3. MockContext: Giả lập môi trường giao dịch
type MockContext struct {
	contractapi.TransactionContextInterface
	mock.Mock
	stub *MockStub
}

func (m *MockContext) GetStub() shim.ChaincodeStubInterface {
	return m.stub
}

// SỬA: Trả về đúng kiểu cid.ClientIdentity
func (m *MockContext) GetClientIdentity() cid.ClientIdentity {
	return &MockClientIdentity{}
}

// --- TEST CASES (Kịch bản kiểm thử) ---

// Test 1: Kiểm tra thuật toán "Evidence Creation" (Tạo bằng chứng)
func TestCreateEvidence(t *testing.T) {
	// Setup
	chaincode := new(SmartContract)
	ctx := new(MockContext)
	stub := new(MockStub)
	ctx.stub = stub

	evidenceID := "EVID001"
	
	// Kỳ vọng: Khi chưa có dữ liệu, GetState trả về nil
	stub.On("GetState", evidenceID).Return(nil, nil)
	
	// Kỳ vọng: PutState sẽ được gọi để lưu dữ liệu mới
	stub.On("PutState", evidenceID, mock.Anything).Return(nil)

	// Thực hiện test
	err := chaincode.CreateEvidence(ctx, evidenceID, "CASE123", "Hard drive samsung")

	// Khẳng định (Assert)
	assert.Nil(t, err, "Việc tạo bằng chứng không được báo lỗi")
}

// Test 2: Kiểm tra thuật toán "Evidence Transfer" (Chuyển bằng chứng)
func TestTransferEvidence(t *testing.T) {
	chaincode := new(SmartContract)
	ctx := new(MockContext)
	stub := new(MockStub)
	ctx.stub = stub

	evidenceID := "EVID001"

	// Giả lập dữ liệu cũ đang nằm ở "Org1MSP"
	existingEvidence := Evidence{
		EvidenceID: evidenceID,
		Owner: "Org1MSP", // Người sở hữu hiện tại
		Creator: "Org1MSP",
	}
	bytes, _ := json.Marshal(existingEvidence)

	// Kỳ vọng: GetState trả về dữ liệu cũ
	stub.On("GetState", evidenceID).Return(bytes, nil)
	
	// Kỳ vọng: PutState được gọi để cập nhật chủ mới
	stub.On("PutState", evidenceID, mock.Anything).Return(nil)

	// Thực hiện chuyển cho "Org2MSP" (Tòa án)
	err := chaincode.TransferEvidence(ctx, evidenceID, "Org2MSP")

	assert.Nil(t, err)
}

// Test 3: Kiểm tra lỗi khi người lạ cố tình chuyển bằng chứng
func TestTransferEvidence_Fail_WrongOwner(t *testing.T) {
	chaincode := new(SmartContract)
	ctx := new(MockContext)
	stub := new(MockStub)
	ctx.stub = stub

	evidenceID := "EVID001"

	// Giả lập dữ liệu đang thuộc về "Org2MSP" (Tòa án)
	// Nhưng người gọi hàm (trong MockClientIdentity) lại là "Org1MSP"
	existingEvidence := Evidence{
		EvidenceID: evidenceID,
		Owner: "Org2MSP", 
	}
	bytes, _ := json.Marshal(existingEvidence)

	stub.On("GetState", evidenceID).Return(bytes, nil)

	// Thực hiện test
	err := chaincode.TransferEvidence(ctx, evidenceID, "Org3MSP")

	// Khẳng định: Phải báo lỗi
	assert.Error(t, err, "Phải báo lỗi vì người chuyển không phải là chủ sở hữu")
	assert.Contains(t, err.Error(), "only the current owner", "Thông báo lỗi phải đúng")
}